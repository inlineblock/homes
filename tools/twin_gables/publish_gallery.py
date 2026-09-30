"""Publish reviewed Twin Gables gallery records and pages, never generate images."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / 'homes/eichler-twin-gables'
sys.path.insert(0, str(Path(__file__).parent))
from compact_design import AREA, COURT

CAPTIONS = {
    '01-front': 'Private front arrival, twin gables and timber-covered framing',
    '02-rear': 'Vaulted living and kitchen opening to the rear garden terrace',
    '03-side': 'Coordinated side elevation, consistent eaves and window rhythm',
    '04-living': 'Vaulted living room and garden connection',
    '05-kitchen': 'Complete kitchen, preparation island and fitted storage',
    '06-courtyard': 'Open-air courtyard and sheltered internal galleries',
    '07-primary': 'Vaulted primary bedroom with screened street-facing glazing',
    '08-primary-bath': 'Primary ensuite double vanity and bathing finishes',
    '09-rear-terrace': 'Rear terrace for outdoor dining and sitting',
    '10-roof-site': 'Two parallel roof ridges and the open courtyard',
    '11-east-primary': 'Second equally complete primary bedroom',
    '12-east-bath': 'Matching double vanity in the second primary ensuite',
    '13-dressing': 'Fitted dressing room with mixed hanging, drawers and shoe storage',
    '14-bath-detail': 'Bathroom linen storage beside the separate shower',
    '15-butlers-pantry': 'Butler pantry with preparation island, sink and perimeter storage',
    '16-library-wall': 'Seamless full-height bookcases facing the shared living space',
    '17-wc-detail': 'Compact private toilet room and coordinated pocket entry',
    '18-office-guest': 'Guest office with a fitted clothes-storage alcove',
    '19-laundry': 'Two laundry stacks, stain-treatment sink and household storage',
    '20-entry': 'Courtyard arrival with fitted coat, shoe and drop storage',
    '21-gable-shades-closed': 'Motorized gable and lower-window shades in their closed state',
    '22-roof-section': 'Cutaway inspection of enclosed vaults and lower support-room ceilings',
    '23-crawl-access': 'Concept crawlspace access below the raised floor',
    '24-east-dressing': 'Second suite dressing room with usable corner storage',
}
EXTERIOR_ROLES = {
    '01-front': 'arrival', '02-rear': 'outdoor', '03-side': 'site',
    '06-courtyard': 'outdoor', '09-rear-terrace': 'outdoor', '10-roof-site': 'site',
    '23-crawl-access': 'site',
}
FEATURE_VIEWS = {
    'courtyard': ('Planted courtyard', ['06-courtyard']),
    'roof-framing': ('Twin gables with wood-covered steel framing', ['01-front', '04-living']),
    'dual-suites': (
        'Two primary suites with ensuite and fitted dressing storage',
        ['07-primary', '08-primary-bath', '13-dressing'],
    ),
    'butler-pantry': ('Fitted butler pantry', ['15-butlers-pantry']),
    'library-wall': ('Built-in library and kitchen joinery', ['16-library-wall']),
    'gable-shading': ('Operable gable shading', ['07-primary', '21-gable-shades-closed']),
    'raised-floor': ('Raised floor and crawlspace access', ['23-crawl-access']),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def home_file(relative_path):
    """Delivery references stay within this home and exclude working candidates."""
    path = Path(relative_path)
    if path.is_absolute() or 'work' in path.parts:
        raise ValueError(f'Cannot publish this path: {relative_path}')
    resolved = (HOME / path).resolve()
    resolved.relative_to(HOME.resolve())
    if not resolved.is_file():
        raise FileNotFoundError(resolved)
    return resolved


def native_records(render_receipt_path=None, selected_views=None):
    receipt_path = render_receipt_path or home_file('outputs/render-receipt.json')
    receipt = json.loads(receipt_path.read_text())
    native_hash = digest(home_file('model/eichler-twin-gables.blend'))
    accepted_sources = {native_hash}
    equivalence_path = HOME / 'model/metadata-equivalence.json'
    if equivalence_path.is_file():
        equivalence = json.loads(equivalence_path.read_text())
        fingerprint_fields = (
            'cameras_sha256', 'lights_sha256',
            'materials_and_dependencies_sha256',
        )
        fingerprints_match = all(
            equivalence['before'].get(field) == equivalence['after'].get(field)
            and equivalence['before'].get(field)
            for field in fingerprint_fields
        )
        comparison = equivalence.get('geometry_comparison', {})
        geometry_matches = equivalence['before'].get('geometry_sha256') == equivalence['after'].get('geometry_sha256')
        if comparison:
            geometry_matches = (
                comparison.get('same_topology') is True
                and comparison.get('same_instances_visibility_and_transforms') is True
                and comparison.get('maximum_world_component_delta_m', 1) <= 0.000001
                and comparison.get('maximum_uv_delta', 1) <= comparison.get('uv_tolerance', 0)
                and comparison.get('uv_tolerance', 1) <= 0.000001
            )
        if (equivalence.get('verified') is True and fingerprints_match and geometry_matches
                and equivalence.get('after_native_sha256') == native_hash):
            accepted_sources.add(equivalence['before_native_sha256'])
    records = []
    for view_name, evidence in sorted(receipt['views'].items()):
        if selected_views is not None and view_name not in selected_views:
            continue
        relative_path = f'outputs/images/{view_name}.png'
        image_hash = digest(home_file(relative_path))
        if evidence['native_sha256'] not in accepted_sources:
            raise ValueError(f'{view_name}: render belongs to another native model')
        if evidence['image_sha256'] != image_hash:
            raise ValueError(f'{view_name}: promoted image differs from its render receipt')
        record = {
            'path': relative_path,
            'caption': CAPTIONS.get(view_name, view_name.replace('-', ' ').title()),
            'view': 'exterior' if view_name in EXTERIOR_ROLES else 'interior',
            'sha256': image_hash,
            'source_model_sha256': evidence['native_sha256'],
            'operating_state': evidence.get('operating_state', 'canonical'),
        }
        if evidence['native_sha256'] != native_hash:
            record['metadata_equivalence'] = 'model/metadata-equivalence.json'
        if evidence.get('operating_state') == 'cutaway':
            record['view'] = 'cutaway'
        if view_name in EXTERIOR_ROLES:
            record['exterior_role'] = EXTERIOR_ROLES[view_name]
        records.append(record)
    return records


def reviewed_photos(native_renders):
    provenance = json.loads(home_file('outputs/photo-provenance.json').read_text())
    photographs = provenance['views']
    native_by_path = {record['path']: record for record in native_renders}
    seen_paths = set()
    for study in photographs:
        role = study['role']
        if role not in {'hero', 'exterior', 'interior'}:
            raise ValueError(f'Unknown photographic role: {role}')
        for field in ('caption', 'prompt', 'review', 'tool'):
            if not isinstance(study.get(field), str) or not study[field].strip():
                raise ValueError(f'{study.get("path")}: missing actual {field}')
        image_path = study['path']
        if Path(image_path).parent != Path('outputs/images') or Path(image_path).suffix != '.png':
            raise ValueError(f'Photographic studies belong in outputs/images as PNGs: {image_path}')
        if image_path in seen_paths or image_path in native_by_path:
            raise ValueError(f'Duplicate photograph or native substitution: {image_path}')
        seen_paths.add(image_path)
        source_path = study['source_render']
        if source_path not in native_by_path:
            raise ValueError(f'{image_path}: source is not a current registered native render')
        expected_view = 'interior' if role == 'interior' else 'exterior'
        if native_by_path[source_path]['view'] != expected_view:
            raise ValueError(f'{image_path}: photographic role differs from native source')
        if digest(home_file(source_path)) != study['source_sha256']:
            raise ValueError(f'{image_path}: stale native source hash')
        if digest(home_file(image_path)) != study['sha256']:
            raise ValueError(f'{image_path}: selected photograph hash differs')
    heroes = [study for study in photographs if study['role'] == 'hero']
    if len(heroes) != 1:
        raise ValueError('Exactly one reviewed photographic hero is required')
    required_sources = {
        'outputs/images/01-front.png', 'outputs/images/02-rear.png',
        'outputs/images/03-side.png', 'outputs/images/04-living.png',
        'outputs/images/05-kitchen.png', 'outputs/images/06-courtyard.png',
    }
    missing_sources = required_sources - {study['source_render'] for study in photographs}
    if missing_sources:
        raise ValueError('Photographic tour is incomplete: ' + ', '.join(sorted(missing_sources)))
    return photographs, heroes[0]


def photographic_record(study):
    return {
        'path': study['path'], 'caption': study['caption'],
        'source_render': study['source_render'], 'source_sha256': study['source_sha256'],
        'image_sha256': study['sha256'], 'kind': 'ai-photographic-study',
        'tool': study['tool'], 'provenance': 'outputs/photo-provenance.json',
    }


def build_gallery(project, native_renders, photographs, hero, review_note):
    native_paths = {record['path'] for record in native_renders}
    features = []
    for feature_id, (label, view_names) in FEATURE_VIEWS.items():
        paths = [f'outputs/images/{name}.png' for name in view_names]
        if all(path in native_paths for path in paths):
            features.append({'id': feature_id, 'label': label, 'renders': paths})
    home_file('outputs/plans/floor-plan.png')
    return {
        'schema_version': 1, 'home': project['id'], 'required_levels': ['ground-floor'],
        'renders': native_renders,
        'plans': [{'level': 'ground-floor', 'path': 'outputs/plans/floor-plan.png',
                   'caption': 'Dimensioned furnished ground-floor concept plan'}],
        'signature_features': features, 'photographic_hero': photographic_record(hero),
        'photographic_exteriors': [photographic_record(row) for row in photographs if row['role'] == 'exterior'],
        'photographic_interiors': [photographic_record(row) for row in photographs if row['role'] == 'interior'],
        'review_note': review_note,
    }


def page_link(path, output_index):
    if not output_index:
        return path
    return path.removeprefix('outputs/') if path.startswith('outputs/') else '../' + path


def render_page(project, native_renders, photographs, hero, output_index=False):
    def link(path):
        return page_link(path, output_index)

    def image(caption, path):
        return f'![{caption}]({link(path)})\n\n'

    title = project['name'] + (' — current outputs' if output_index else '')
    parts = [f'# {title}\n\n', image(hero['caption'], hero['path'])]
    parts.append('*AI photographic study of the reviewed native design; not a built-home photograph.*\n\n')
    parts.append(
        'Two primary suites, each with fitted walk-in dressing, double vanity, separate tub and shower, '
        'enclosed toilet room and linen storage. A separate office/guest room, complete kitchen, '
        'butler pantry and planted courtyard support everyday living. The service rooms include two '
        'laundry stacks and paired laundry/pantry sinks; full-height bookcases face the shared living space.\n\n'
    )
    courtyard_area = (COURT[2] - COURT[0]) * (COURT[3] - COURT[1])
    parts.append(
        f'**{AREA:,.0f} sq ft gross planning area · two dedicated bedrooms + office/guest · three baths · '
        f'one occupied level.** Main-house area includes wall allowances; excludes the {courtyard_area:,.0f} sq ft '
        'courtyard, parking, terraces and roof overhangs. A separate unoccupied utility enclosure adds '
        '16 sq ft gross, for 2,936 sq ft combined enclosed concept area. The main house is 120 sq ft '
        'above the 2,800 sq ft target to retain the five-foot clear galleries and equipment/cabinet circulation.\n\n'
    )
    parts.append(
        'The private street facade gives way to tall vaulted living spaces and a glazed rear garden '
        'elevation. Steel framing is a concept assumption; visible beams use nonstructural wood-look '
        'covers. Clear ceiling heights, equipment and door operation are recorded in the design review.\n\n'
    )
    documents = [('Current compact design', 'compact-design.md'), ('Brief', 'brief.md'),
                 ('Design intent', 'design-intent.md'), ('Program', 'program.md'),
                 ('Design review', 'design-review.md'), ('Shared asset schedule', 'assets/README.md')]
    parts.append(' · '.join(f'[{label}]({link(path)})' for label, path in documents) + '\n\n')
    parts.append('## Photographic tour\n\n')
    for study in photographs:
        if study is hero:
            continue
        parts.extend([f'### {study["caption"]}\n\n', image(study['caption'], study['path'])])
        if study['role'] == 'interior':
            parts.extend(['*Matching native view:*\n\n',
                          image(f'Native source for {study["caption"]}', study['source_render'])])
    parts.append('## Native model views\n\n')
    for record in native_renders:
        parts.extend([f'### {record["caption"]}\n\n', image(record['caption'], record['path'])])
    parts.extend(['## Plans\n\n', image('Furnished ground floor', 'outputs/plans/floor-plan.png'),
                  f'[Plan PDF]({link("outputs/plans/floor-plan.pdf")}) · '
                  f'[Editable SVG]({link("outputs/plans/floor-plan.svg")})\n\n'])
    if (HOME / 'outputs/plans/interior-details.png').is_file():
        parts.extend([
            image('Enlarged suite, door and service-room details', 'outputs/plans/interior-details.png'),
            f'[Editable interior details]({link("outputs/plans/interior-details.svg")}) · '
            f'[Detail PDF]({link("outputs/plans/interior-details.pdf")})\n\n',
        ])
    if (HOME / 'outputs/plans/roof-and-section.png').is_file():
        parts.extend([image('Roof and clear-height concept section', 'outputs/plans/roof-and-section.png'),
                      f'[Roof/section PDF]({link("outputs/plans/roof-and-section.pdf")})\n\n'])
    if (HOME / 'outputs/plans/enclosure-and-crawlspace.png').is_file():
        parts.extend([
            image('Full-height room enclosure, gable shades and raised-floor access',
                  'outputs/plans/enclosure-and-crawlspace.png'),
            f'[Enclosure/crawlspace PDF]({link("outputs/plans/enclosure-and-crawlspace.pdf")}) · '
            f'[Editable SVG]({link("outputs/plans/enclosure-and-crawlspace.svg")})\n\n',
        ])
    if (HOME / 'outputs/plans/concept-plan-set.pdf').is_file():
        parts.append(f'[Download the complete four-sheet concept plan set]({link("outputs/plans/concept-plan-set.pdf")})\n\n')
    parts.append('## Editable sources and evidence\n\n')
    sources = [('Blender visualization', 'model/eichler-twin-gables.blend'),
               ('Classified IFC concept geometry', 'model/eichler-twin-gables.ifc'),
               ('Photographic source hashes and prompts', 'outputs/photo-provenance.json'),
               ('Original accepted concepts', 'references/README.md'),
               ('Rebuild and review instructions', 'AUTHORING.md')]
    for label, path in sources:
        home_file(path)
        parts.append(f'- [{label}]({link(path)})\n')
    parts.append(
        '\nThis is a coordinated architectural concept, not construction documentation. Site, climate, '
        'structure, fire/thermal enclosure, roof/glazing products, services sizing and local approvals '
        'remain unverified. AI studies interpret fine material, lighting and planting detail; the native '
        'model and drawings govern the modeled design.\n'
    )
    return ''.join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review-note', required=True,
                        help='Actual completed native/photo review, not a promised check')
    arguments = parser.parse_args()
    if not arguments.review_note.strip():
        parser.error('--review-note must describe the actual completed review')
    project = json.loads(home_file('project.json').read_text())
    if abs(project['gross_enclosed_area_sqft'] - AREA) > 0.1:
        raise ValueError('Project area differs from the dimensional source; update delivery records first')
    native_renders = native_records()
    photographs, hero = reviewed_photos(native_renders)
    gallery = build_gallery(project, native_renders, photographs, hero, arguments.review_note)
    home_page = render_page(project, native_renders, photographs, hero)
    output_page = render_page(project, native_renders, photographs, hero, output_index=True)
    # Compose every record before replacing any current landing page.
    (HOME / 'gallery.json').write_text(json.dumps(gallery, indent=2) + '\n')
    (HOME / 'README.md').write_text(home_page)
    (HOME / 'outputs/README.md').write_text(output_page)
    print(f'TWIN_GALLERY_PAGES_WRITTEN {len(native_renders)} native {len(photographs)} photographic')


if __name__ == '__main__':
    main()
