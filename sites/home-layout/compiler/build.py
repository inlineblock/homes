"""Compile reviewed plan files and optional room maps into a portable static page."""

from html import escape
import json
import math
from pathlib import Path
import re
import shutil
import struct
import sys
from urllib.parse import quote, urlsplit

from labels import inspect_svg

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
from sync import sync

HOMES = PACKAGE.parents[1] / 'homes'
TEMPLATE = Path(__file__).with_name('page.html')
RUNTIME = ('home-layout.js', 'plan-data.mjs', 'plan-gestures.mjs', 'plan-explorer.js', 'plan-explorer.css')


def asset(home, name):
    path = (home / name).resolve()
    if home not in path.parents:
        raise ValueError(f'Plan references a file outside the home: {name}')
    if not path.is_file():
        raise FileNotFoundError(f'Missing plan file {path}')
    with path.open('rb') as stream:
        if stream.read(42).startswith(b'version https://git-lfs.github.com'):
            raise ValueError(f'{path} needs its Git LFS contents. Run git lfs pull.')
    return path


def png_size(path):
    with path.open('rb') as source:
        header = source.read(24)
    if header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR':
        raise ValueError(f'Invalid PNG header in {path}')
    dimensions = struct.unpack('>II', header[16:24])
    if 0 in dimensions:
        raise ValueError(f'Empty PNG canvas in {path}')
    return dimensions


def validate_target(detail, level):
    problem = ValueError(f'Invalid room map on {level}: {detail!r}')
    if not isinstance(detail, dict) or not isinstance(detail.get('title'), str) or not detail['title'].strip():
        raise problem
    for key in ('description', 'dimensions', 'href', 'walk'):
        if key in detail and not isinstance(detail[key], str):
            raise problem
    for key in ('href', 'walk'):
        if key in detail and (not detail[key].strip() or urlsplit(detail[key]).scheme not in ('', 'http', 'https')):
            raise problem
    try:
        if 'polygon' in detail:
            points = detail['polygon']
            if not isinstance(points, list) or len(points) < 3 or not all(isinstance(p, list) for p in points):
                raise problem
            area = sum(x*b - y*a for (x, y), (a, b) in zip(points, points[1:] + points[:1]))
            if not area:
                raise problem
        else:
            x, y, w, h = (detail[k] for k in ('x', 'y', 'w', 'h'))
            if w <= 0 or h <= 0:
                raise problem
            points = [(x, y), (x+w, y+h)]
        if any(isinstance(v, bool) or not math.isfinite(v) or not 0 <= v <= 1 + 1e-8 for p in points for v in p):
            raise problem
    except (ValueError, KeyError, TypeError) as error:
        if error is problem:
            raise
        raise problem from error


def collect(home, sidecar=None):
    home = Path(home).resolve()
    project = json.loads((home / 'project.json').read_text())
    gallery = json.loads((home / 'gallery.json').read_text())
    maps = {}
    if sidecar is not None:
        maps = json.loads(Path(sidecar).read_text())
    elif (home / 'outputs/plans/hotspots.json').exists():
        maps = json.loads((home / 'outputs/plans/hotspots.json').read_text())
    if not isinstance(maps, dict):
        raise ValueError('Expected a room map keyed by gallery level.')
    sheets, files = [], {}

    def include(path):
        filename = path.name
        if filename in files and files[filename] != path:
            raise ValueError(f'Two plan sources have the same filename: {filename}')
        files[filename] = path
        return 'plans/' + quote(filename)

    book = next((v for k, v in project.get('deliverables', {}).items()
                 if k in ('concept_book', 'presentation_sheet', 'plans')
                 and isinstance(v, str) and v.lower().endswith('.pdf')), None)
    plans = gallery.get('plans', [])
    if not plans:
        raise ValueError(f'{home}/gallery.json contains no occupied-level plans')
    seen = set()
    for item in plans + gallery.get('supplemental_plans', []):
        level = item['level']
        if not isinstance(level, str) or not level.strip() or level in seen:
            raise ValueError(f'Expected unique level IDs, found {level!r}')
        seen.add(level)
        source = asset(home, item['path'])
        if source.suffix.lower() not in ('.png', '.svg'):
            raise ValueError(f'Provide an SVG or PNG preview for {source}')
        downloads, inferred = [], []
        svg = source.with_suffix('.svg')
        if svg.exists():
            svg = asset(home, svg)
            (width, height), inferred = inspect_svg(svg)
            downloads.append(dict(label='Vector drawing (SVG)', href=include(svg)))
        png = source.with_suffix('.png')
        if png.exists():
            png = asset(home, png)
            pixels = png_size(png)
            if svg.exists() and not math.isclose(width / height, pixels[0] / pixels[1], rel_tol=.002):
                raise ValueError(f'Different SVG and PNG sheet proportions: {source}')
            downloads.append(dict(label='Image (PNG)', href=include(png)))
            if not svg.exists():
                width, height = pixels
        pdf = source.with_suffix('.pdf')
        if pdf.exists():
            downloads.append(dict(label='Drawing (PDF)', href=include(asset(home, pdf))))
        if book and Path(book).name != pdf.name:
            downloads.append(dict(label='Plan set (PDF)', href=include(asset(home, book))))
        hotspots = maps.get(level, inferred if item in plans else [])
        if not isinstance(hotspots, list):
            raise ValueError(f'Expected an array of room targets for {level}')
        for detail in hotspots:
            validate_target(detail, level)
            index = detail.get('targetIndex')
            if 'targetIndex' in detail and (type(index) is not int or not 0 <= index < len(hotspots)):
                raise ValueError(f'Invalid targetIndex on {level}: {index}')
        title = item.get('title') or re.sub('[-_]+', ' ', level).capitalize()
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f'Expected a drawing title for {level}')
        sheets.append(dict(id=level, title=title, width=width, height=height,
                           src=include(svg if svg.exists() else png),
                           caption=item.get('caption', title), downloads=downloads, hotspots=hotspots))
    if maps.keys() - seen:
        raise ValueError(f'Unknown gallery levels in room map: {sorted(maps.keys() - seen)}')
    return project, sheets, files


def compile_home(home, destination, sidecar=None):
    project, sheets, files = collect(home, sidecar)
    runtime = PACKAGE / 'design-system'
    for name in RUNTIME:
        if not (runtime / name).is_file():
            raise FileNotFoundError(f'Missing layout runtime {runtime/name}')
    output = Path(destination).resolve()
    source_root = Path(home).resolve()
    if output == source_root or output in source_root.parents or source_root in output.parents:
        raise ValueError('Supply a dedicated site output directory outside the source files.')
    for folder in ('assets', 'plans'):
        (output / folder).mkdir(exist_ok=True, parents=True)
    sync(output / 'assets')
    for name, source in files.items():
        shutil.copyfile(source, output / 'plans' / name)
    layout = json.dumps(sheets, ensure_ascii=False, indent=2, allow_nan=False)
    (output / 'layout.json').write_text(layout + '\n')
    links = ''.join(f'<li><a href="{s["src"]}">{escape(s["title"])}</a></li>' for s in sheets)
    page = TEMPLATE.read_text().format(name=escape(project['name']), links=links,
                                       note=escape(project.get('area_basis', 'Architectural concept.')))
    (output / 'index.html').write_text(page)
    return sheets
