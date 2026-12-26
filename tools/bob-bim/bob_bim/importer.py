"""IFC to Bob solids and linked meshes in Z-up world metres."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import ifcopenshell.geom as geom
from ifcopenshell.util import element, unit
import numpy as np

from .model import _open, _storey

BOB = Path(__file__).resolve().parents[1] / "bin/bob"


def _fmt(values):
    return ",".join(f"{v:.9f}".rstrip("0").rstrip(".") for v in values)


def _is_box(v, f, low, high):
    """Promote only eight-corner cuboids with two triangles per side."""
    if v.shape != (8, 3) or f.shape != (12, 3) or np.any(high - low < 1e-6):
        return False
    corners = (v - low) / (high - low)
    if not np.all(np.abs(corners - corners.round()) < 1e-7):
        return False
    if len(set(map(tuple, corners.round()))) != 8:
        return False
    triangles = corners.round()[f]
    if not np.all(np.count_nonzero(np.ptp(triangles, axis=1) == 0, axis=1) == 1):
        return False
    edges = Counter(tuple(sorted((t[i], t[i-1]))) for t in f for i in range(3))
    if len(edges) != 18 or set(edges.values()) != {2}:
        return False
    return all(np.all(np.sum((triangles == pos).all(axis=1), axis=0) == 2) for pos in (0, 1))


def _style(mesh):
    # Use the most frequent face style as a single editable material per product.
    counts = Counter(i for i in mesh.material_ids if i >= 0)
    if not counts:
        return [0.65, 0.65, 0.63], 0.
    mat = mesh.materials[counts.most_common(1)[0][0]]
    rgb = mat.diffuse
    return [round(min(1., max(0., f())), 6) for f in (rgb.r, rgb.g, rgb.b)], min(1., max(0., mat.transparency))


def _metadata(product):
    data = {"guid": product.GlobalId}
    groups = {}
    for group, props in element.get_psets(product, psets_only=True, should_inherit=False).items():
        values = {k: x for k,x in props.items() if k != "id" and isinstance(x, (str, bool, int, float))}
        if values:
            groups[group] = values
    if groups:
        data["psets"] = groups
    return data


def _convert(folder, product, mesh):
    key = f"e{product.id()}"
    v = np.asarray(mesh.verts).reshape(-1, 3)
    f = np.asarray(mesh.faces, dtype=int).reshape(-1, 3)
    if not len(f) or not np.isfinite(v).all():
        raise ValueError(f"{product.GlobalId}: missing or non-finite surface geometry")
    low, high = v.min(axis=0), v.max(axis=0)
    box = _is_box(v, f, low, high)
    if box:
        expr = f"box({_fmt(high-low)},at=({_fmt((high+low)/2)}))"
    else:
        with (folder / "meshes" / f"{key}.obj").open("x") as target:
            np.savetxt(target, v, fmt="v %.12g %.12g %.12g")
            np.savetxt(target, f + 1, fmt="f %d %d %d")
        expr = f'load("meshes/{key}.obj")'
    rgb, transparency = _style(mesh)
    srgb = [12.92*x if x <= 0.0031308 else 1.055*x**(1/2.4)-0.055 for x in rgb]
    material = '"glass",' if transparency > .25 else ''
    code = f'{key} = {expr} | mat({material}color=({_fmt(srgb)}))'
    meta = {**_metadata(product), "class": product.is_a(), "name": product.Name or key, "color": rgb}
    if transparency:
        meta["transparency"] = transparency
    return code, meta, box, np.array([low, high])


def _run(folder, render, fast, size, spp):
    cmd = [str(BOB), "eval", "--scene", "--json", "--out", "scene.glb"]
    if render:
        cmd += ["--render", "preview.png", "--size", size, "--spp", str(spp)]
        if fast:
            cmd.append("--fast")
    run = subprocess.run(cmd + ["scene.pipe"], cwd=folder, capture_output=True, text=True)
    if run.returncode:
        raise ValueError(f"Bob failed: {(run.stdout or run.stderr)[-1200:]}")
    result = json.loads(run.stdout)
    if not result["ok"] or not (folder / "scene.glb").is_file():
        raise ValueError("Bob failed to export a scene")
    if render:
        from PIL import Image
        with Image.open(folder / "preview.png") as im:
            if im.size != tuple(map(int, size.split("x"))):
                raise ValueError("Unexpected preview dimensions")
            im.verify()
    return result

def import_ifc(path, out, *, ifc_class=None, storey=None, guid=None, render=False,
               fast=False, size="960x600", spp=8):
    path, out = Path(path), Path(out).absolute()
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Choose a new output folder: {out}")
    if not 1 <= spp <= 4096 or size.count('x') != 1 or not all(16 <= int(n) <= 8192 for n in size.split("x")):
        raise ValueError("Use e.g. --size 960x600 --spp 8")
    model = _open(path)
    scale = unit.calculate_unit_scale(model)
    selected_level = _storey(model, storey) if storey is not None else None
    levels = model.by_type("IfcBuildingStorey")
    labels = Counter(s.Name for s in levels)
    names = {s.id(): s.Name if s.Name and labels[s.Name] == 1 else f"{s.Name or 'Level'} ({s.id()})" for s in levels}
    heights = {names[s.id()]: (s.Elevation or 0.) * scale for s in levels}
    buildings = model.by_type("IfcBuilding")
    sites = model.by_type("IfcSite")
    project = model.by_type("IfcProject")[0]
    if len(buildings) > 1 or len(sites) > 1:
        raise ValueError("Import one building and site at a time to preserve the spatial hierarchy")
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    manifest = {"project": project.Name or path.stem,
                "site": (sites[0].Name if sites else None) or "Site",
                "building": (buildings[0].Name if buildings else None) or path.stem,
                "storeys": heights or {"Ground": 0.}, "parts": {}, "source_sha256": digest,
                "spatial": {"project": _metadata(project), "site": _metadata(sites[0]) if sites else {},
                            "building": _metadata(buildings[0]) if buildings else {},
                            "storeys": {names[s.id()]: _metadata(s) for s in levels}}}
    if ifc_class:
        model.by_type(ifc_class, include_subtypes=False)
    selected = {}
    unrepresented = 0
    for e in model.by_type("IfcElement"):
        if e.is_a("IfcFeatureElementSubtraction") or (guid and e.GlobalId != guid):
            continue
        if ifc_class and not e.is_a(ifc_class):
            continue
        level = element.get_container(e, ifc_class="IfcBuildingStorey")
        if selected_level and level != selected_level:
            continue
        if e.Representation:
            selected[e.id()] = (e, names.get(level.id()) if level else None)
        else:
            unrepresented += 1
    if not selected:
        raise ValueError("No represented physical elements match the selection")
    settings = geom.settings()
    settings.set("use-world-coords", True)
    iterator = geom.iterator(settings, model, 3, include=[e for e, _ in selected.values()])
    if not iterator.initialize():
        raise ValueError("No tessellated geometry found")
    out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "bundle"
        (stage / "meshes").mkdir(parents=True)
        lines, bounds = {}, {}
        boxes = 0
        while True:
            shape = iterator.get()
            e, label = selected.pop(shape.id)
            key = f"e{shape.id}"
            code, meta, box, bounds[key] = _convert(stage, e, shape.geometry)
            if label:
                meta["storey"] = label
            lines[shape.id] = code
            manifest["parts"][key] = meta
            boxes += int(box)
            if not iterator.next():
                break
        if selected:
            raise ValueError(f"IFC tessellation missed {len(selected)} product(s), including #{next(iter(selected))}")
        low, high = np.min(list(bounds.values()), axis=(0,1)), np.max(list(bounds.values()), axis=(0,1))
        look = (low + high) / 2
        at = look + np.array([0.57, -0.97, 0.59]) * np.linalg.norm(high-low)
        script = ['# Z-up, metres. See scene.json for names, classes and GlobalIds.', 'units("m")']
        script.extend(lines[k] for k in sorted(lines))
        script.extend(['world(top="#97b1c9", horizon="#fff8ec", strength=0.85)',
                       'light("sun", dir=(-0.45,0.7,-0.85), power=3.2, angle=4)',
                       f'camera(({_fmt(at)}),({_fmt(look)}),fov=38)',
                       'render(size=(960,600),spp=8,threads=4,round=0.002)'])
        (stage / "scene.pipe").write_text("\n".join(script)+"\n")
        (stage / "scene.json").write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False)+"\n")
        result = _run(stage, render, fast, size, spp)
        parts = result["parts"]
        if parts.keys() != bounds.keys():
            raise ValueError("Bob and IFC element IDs differ")
        check = subprocess.run([str(BOB), "inspect", "--json", "scene.glb"], cwd=stage,
                               text=True, capture_output=True, check=True)
        exported = json.loads(check.stdout)["parts"]
        if exported.keys() != bounds.keys():
            raise ValueError("GLB lost named elements")
        for name, dims in bounds.items():
            data = exported[name]
            if not np.allclose(dims, [data["bbox_min"], data["bbox_max"]], atol=0.0001, rtol=1e-6):
                raise ValueError(f"{name}: changed bounds in Bob GLB, expected {dims.tolist()}, got {[data['bbox_min'],data['bbox_max']]}")
        warnings = result.get("warnings", [])
        with (stage / "diagnostics.json").open("x") as log:
            json.dump({"warnings": warnings, "open_or_nonmanifold": [
                name for name, data in parts.items() if not data["watertight"]]}, log, indent=2)
        report = {"directory": str(out), "elements": len(parts), "native_boxes": boxes,
                  "mesh_parts": len(parts)-boxes, "unrepresented": unrepresented,
                  "bounds_checked": len(bounds), "watertight": sum(bool(p["watertight"]) for p in parts.values()),
                  "class_counts": dict(Counter(d["class"] for d in manifest["parts"].values())),
                  "render": ("fast" if fast else "path traced") if render else None,
                  "warnings": len(warnings), "warning_sample": warnings[:5]}
        (stage / "report.json").write_text(json.dumps(report, indent=2)+"\n")
        if out.exists() or out.is_symlink():
            raise FileExistsError(out)
        stage.rename(out)
    return report
