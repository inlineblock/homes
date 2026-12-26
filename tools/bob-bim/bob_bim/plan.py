"""Draw a horizontal cut of the evaluated Bob meshes as a scaled A3 SVG."""
from collections import Counter
from html import escape
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from shapely.geometry import MultiLineString
from shapely.ops import linemerge

from .exporter import _meshes


def _cut(vertices, faces, z):
    """Intersect planar OBJ faces, including concave polygons, with a Z plane."""
    segments = set()
    for face in faces:
        hits = []
        for i, index in enumerate(face):
            a, b = vertices[face[i - 1]], vertices[index]
            # Include the lower endpoint only so shared vertices count once.
            if (a[2] > z) != (b[2] > z):
                t = (z - a[2]) / (b[2] - a[2])
                hits.append(tuple(round(a[k] + t * (b[k] - a[k]), 7) for k in (0, 1)))
        if hits:
            axis = max((0, 1), key=lambda k: max(p[k] for p in hits) - min(p[k] for p in hits))
            hits.sort(key=lambda p: p[axis])
            for a, b in zip(hits[::2], hits[1::2]):
                if a != b:
                    segments.add(tuple(sorted((a, b))))
    if not segments:
        return []
    merged = linemerge(MultiLineString(sorted(segments)))
    return list(merged.geoms) if merged.geom_type == "MultiLineString" else [merged]


_PALETTE = {"Structure": "#263d42", "Windows": "#2786aa", "Doors": "#b95f2e", "Other": "#726e63"}


def _category(cls):
    if cls.startswith(("IfcWall", "IfcColumn", "IfcSlab", "IfcBeam", "IfcFooting")):
        return "Structure"
    if cls.startswith(("IfcWindow", "IfcCurtainWall")):
        return "Windows"
    return "Doors" if cls.startswith("IfcDoor") else "Other"


def draw_plan(scene, out, *, z=1.2):
    """Write one new A3 sheet at an absolute Z in metres. +Y is up, +X right."""
    scene, out = Path(scene).resolve(strict=True), Path(out)
    if out.suffix.lower() != ".svg" or not math.isfinite(z):
        raise ValueError("Provide a new .svg file and a finite cut height in metres")
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Refusing to replace {out}")
    sidecar = scene.with_suffix(".json")
    meta = json.loads(sidecar.read_text()) if sidecar.exists() else {}
    cuts, counts = [], Counter()
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent.resolve()) as temp:
        for name, vertices, faces in _meshes(scene, Path(temp) / "plan.obj"):
            lines = _cut(vertices, faces, z)
            if lines:
                cls = meta.get("parts", {}).get(name, {}).get("class", "")
                cuts.append((name, cls, lines))
                counts[_category(cls)] += 1
    if not cuts:
        raise ValueError(f"No Bob faces cross the cut at z={z:g} m")
    bounds = [line.bounds for _, _, lines in cuts for line in lines]
    x0, y0, x1, y1 = [fn(v) for fn, v in zip((min, min, max, max), zip(*bounds))]
    # Four SVG units per printed millimetre. Select a scale that fits the sheet.
    required = max((x1 - x0) / .354, (y1 - y0) / .191)
    base = 10 ** math.floor(math.log10(required))
    scale = next(base * n for n in (1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 7.5, 8, 10) if base * n >= required)
    px = 4000 / scale
    bar = 10 ** math.floor(math.log10(300 / px))
    bar *= max(n for n in (1, 2, 5) if n * bar * px <= 300.001)
    title = escape(str(meta.get("project") or scene.stem)[:43])
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 1680 1188"
 font-family="DejaVu Sans, sans-serif" fill="#263d42" font-size="22">
<title>{title} / Horizontal section at {z:g} m</title>
<rect width="1680" height="1188" fill="#fcfbf7"/>
<path d="M72 158H1608 M72 1019H1608" stroke="#adb7b2" stroke-width="2"/>
<text x="72" y="66" font-size="18" letter-spacing="3" fill="#88674b">BOB BIM  /  PLAN CUT</text>
<text x="72" y="122" font-size="35" font-weight="bold">{title}</text>
<text x="1360" y="68" text-anchor="end">Z = {z:+g} m</text>
<text x="1360" y="118" text-anchor="end">{x1-x0:.3f} × {y1-y0:.3f} m extent</text>
<path d="M1490 113V49m-9 14 9-14 9 14M1490 113H1563m-14-9 14 9-14 9" fill="none" stroke="#263d42" stroke-width="3"/>
<text x="1446" y="64">+Y</text><text x="1573" y="121">+X</text>''']
    for name, cls, lines in cuts:
        color = _PALETTE[_category(cls)]
        svg.append(f'<g stroke="{color}" stroke-width="1.7" stroke-linejoin="round"><title>{escape(name)} {escape(cls)}</title>')
        for closed in (True, False):
            # Even-odd fill preserves holes. Open chains are never closed artificially.
            paths = []
            for line in lines:
                if line.is_closed == closed:
                    pts = [f"{840+(x-(x0+x1)/2)*px:.3f},{588-(y-(y0+y1)/2)*px:.3f}" for x, y in line.coords]
                    paths.append("M" + " ".join(pts) + ("Z" if closed else ""))
            if paths:
                svg.append(f'<path fill="{color if closed else "none"}" fill-rule="evenodd" d="{" ".join(paths)}"/>')
        svg.append("</g>")
    svg.append(f'''<text x="72" y="1075">1:{scale:g} at A3</text>
<path d="M72 1106H{72+bar*px}v14H72Z" fill="#263d42"/>
<text x="{86+bar*px}" y="1120">{bar:g} m</text>
<text x="1608" y="1120" text-anchor="end" fill="#726e63">{escape(scene.name[:55])}  /  {len(cuts)} parts cut</text>''')
    x = 1608
    for label in reversed(_PALETTE):
        if counts[label]:
            svg.append(f'<rect x="{x-180}" y="1055" width="22" height="22" fill="{_PALETTE[label]}"/>'
                       f'<text x="{x-144}" y="1074">{label}</text>')
            x -= 202
    svg.append("</svg>")
    with out.open("x", encoding="utf-8") as stream:
        stream.write("\n".join(svg) + "\n")
    return {"output": str(out), "z_m": z, "scale": scale, "parts_cut": len(cuts),
            "bounds_m": [x0, y0, x1, y1], "categories": dict(counts)}
