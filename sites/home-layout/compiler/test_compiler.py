"""Real repository integration and dimension provenance checks."""
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import unquote

from build import HOMES, collect, compile_home, validate_target


class CompilerTests(unittest.TestCase):
    def test_room_indices_preserve_printed_units(self):
        _, sheets, _ = collect(HOMES / 'modern-block')
        self.assertEqual([len(sheet['hotspots']) for sheet in sheets], [15, 9])
        for sheet in sheets:
            self.assertTrue(all(item.get('dimensions') for item in sheet['hotspots']))
        first = sheets[0]['hotspots'][0]
        self.assertEqual(first['dimensions'], '39\'-4" × 23\'-0"')
        self.assertLess(first['x'], .6)  # Markers belong on the drawing, away from the index.

    def test_unmeasured_rooms_stay_unmeasured(self):
        _, sheets, _ = collect(HOMES / 'mountain-house')
        rooms = {r['title']: r for r in sheets[0]['hotspots']}
        self.assertEqual(rooms['Garage']['dimensions'], '24 x 24 FT')
        self.assertEqual(rooms['Primary Bedroom']['dimensions'], '14 x 14 ft zone')
        self.assertNotIn('dimensions', rooms['Kitchen'])

    def test_sidecar_replaces_only_named_levels(self):
        with tempfile.TemporaryDirectory() as temp:
            mapping = Path(temp) / 'hotspots.json'
            polygon = {'title': 'Room', 'polygon': [[.1, .1], [.7, .5], [.3, .7]]}
            mapping.write_text(json.dumps({'main': [polygon]}))
            _, sheets, _ = collect(HOMES / 'mountain-house', mapping)
            self.assertEqual(sheets[0]['hotspots'], [polygon])
            self.assertTrue(sheets[1]['hotspots'])
            mapping.write_text(json.dumps({'walkout': []}))
            _, sheets, _ = collect(HOMES / 'mountain-house', mapping)
            self.assertEqual(sheets[1]['hotspots'], [])
            mapping.write_text(json.dumps({'bad-id': []}))
            with self.assertRaisesRegex(ValueError, 'Unknown gallery levels'):
                collect(HOMES / 'mountain-house', mapping)
            mapping.write_text(json.dumps({'main': [dict(polygon, targetIndex=1)]}))
            with self.assertRaisesRegex(ValueError, 'targetIndex'):
                collect(HOMES / 'mountain-house', mapping)

    def test_never_replace_source_plans(self):
        home = HOMES / 'modern-block'
        with self.assertRaisesRegex(ValueError, 'outside the source files'):
            compile_home(home, home / 'outputs')

    def test_invalid_targets(self):
        for extra in [{'x': .91}, {'w': 0}, {'h': float('nan')}, {'polygon': [[1, 1]]},
                      {'polygon': [[0, 0], [1, 1], [0, 0]]}, {'href': 'javascript:alert(1)'}]:
            region = dict(title='Room', x=.1, y=.2, w=.3, h=.4)
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                validate_target({**region, **extra}, 'main')

    def test_real_portable_bundle(self):
        with tempfile.TemporaryDirectory() as temp:
            for slug in ('modern-block', 'mountain-house'):
                output = Path(temp) / slug
                sheets = compile_home(HOMES / slug, output)
                self.assertIn('<home-layout src="layout.json">', (output / 'index.html').read_text())
                self.assertEqual(json.loads((output / 'layout.json').read_text()), sheets)
                for sheet in sheets:
                    self.assertTrue((output / unquote(sheet['src'])).is_file())
                    downloads = [output / unquote(d['href']) for d in sheet['downloads']]
                    self.assertTrue(all(p.is_file() for p in downloads))
                    self.assertEqual({p.suffix for p in downloads}, {'.svg', '.pdf', '.png'})


if __name__ == '__main__':
    unittest.main()
