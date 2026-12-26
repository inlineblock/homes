"""Build a classified IFC4 model from Bob's evaluated, Z-up scene."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import ifcopenshell
from ifcopenshell.api import aggregate, context, geometry, project, root, spatial, style, unit

from .model import _edit_properties

BOB = Path(__file__).resolve().parents[1] / "bin" / "bob"


def _scale(script):
    # Unlike GLB, Bob OBJ coordinates retain the numerical units of the script.
    text = script.read_text()
    calls = re.findall(r'(?m)(?:^|;)[ \t]*units\s*\(([^)]*)\)', text)
    if len(calls) > 1:
        raise ValueError("Use one units declaration in the Bob script")
    declared = calls[0].strip().strip("\"'") if calls else "m"
    scales = {"m": 1., "cm": .01, "mm": .001, "um": 1e-6, "in": .0254, "ft": .3048}
    if declared not in scales:
        raise ValueError(f"Unsupported Bob units {declared!r}")
    return scales[declared]


def _meshes(script, obj):
    scale = _scale(script)
    result = subprocess.run([BOB, "eval", "--scene", "--json", "--out", obj, script],
                            cwd=script.parent, text=True, capture_output=True)
    if result.returncode:
        raise ValueError((result.stderr or result.stdout).strip() or "Bob evaluation failed")
    report = json.loads(result.stdout)
    parts = report.get("parts", {})
    if not report.get("ok") or not parts:
        raise ValueError("Bob did not produce any parts")
    seen = set()
    offset = 0
    def checked_part():
        if not faces or len(faces) != parts[name]["faces"]:
            raise ValueError(f"Incomplete or empty Bob mesh for {name}")
        return name, vertices, faces

    with obj.open() as stream:
        for line in stream:
            fields = line.split()
            if not fields:
                continue
            key, *values = fields
            if key == "o":
                if seen:
                    yield checked_part()
                    offset += len(vertices)
                name = " ".join(values)
                if name in seen or name not in parts:
                    raise ValueError(f"Unexpected or repeated Bob part {name!r}")
                seen.add(name)
                vertices, faces = [], []
            elif key == "v":
                vertices.append(tuple(float(v) * scale for v in values))
            elif key == "f":
                face = [int(v.split("/")[0]) - 1 - offset for v in values]
                if len(face) < 3 or min(face) < 0 or max(face) >= len(vertices):
                    raise ValueError(f"Invalid face in {name}")
                faces.append(face)
    if seen != parts.keys():
        raise ValueError(f"Missing Bob meshes: {parts.keys() - seen}")
    yield checked_part()


def _placement(model, z, parent=None):
    point = model.createIfcCartesianPoint((0., 0., z))
    return model.createIfcLocalPlacement(parent, model.createIfcAxis2Placement3D(point))


def _identify(model, obj, data, ids):
    guid = data.get("guid", obj.GlobalId)
    if not isinstance(guid, str) or guid in ids or not re.fullmatch(r"[0-3][A-Za-z0-9_$]{21}", guid):
        raise ValueError(f"Invalid or repeated GlobalId for {obj.Name}")
    obj.GlobalId = guid
    ids.add(guid)
    if data.get("psets"):
        _edit_properties(model, obj, data["psets"])


def _scene(settings, title, ids):
    model = project.create_file(version="IFC4")
    parent = root.create_entity(model, ifc_class="IfcProject", name=settings.get("project", title))
    hierarchy = settings.get("spatial", {})
    _identify(model, parent, hierarchy.get("project", {}), ids)
    units = [unit.add_si_unit(model, unit_type=k + "UNIT") for k in ("LENGTH", "AREA", "VOLUME")]
    unit.assign_unit(model, units=units)
    main = context.add_context(model, context_type="Model")
    body = context.add_context(model, context_type="Model", context_identifier="Body",
                               target_view="MODEL_VIEW", parent=main)
    for cls, key, name in [("IfcSite", "site", "Site"), ("IfcBuilding", "building", title)]:
        name = settings.get(key, name)
        child = root.create_entity(model, ifc_class=cls, name=name)
        _identify(model, child, hierarchy.get(key, {}), ids)
        aggregate.assign_object(model, products=[child], relating_object=parent)
        parent = child
    levels = {}
    for name, z in settings.get("storeys", {"Ground": 0}).items():
        if not name or not math.isfinite(float(z)):
            raise ValueError("Storeys need names and finite elevations in metres")
        level = root.create_entity(model, ifc_class="IfcBuildingStorey", name=name)
        _identify(model, level, hierarchy.get("storeys", {}).get(name, {}), ids)
        aggregate.assign_object(model, products=[level], relating_object=parent)
        level.Elevation = float(z)
        level.ObjectPlacement = _placement(model, float(z))
        levels[name] = level
    if not levels:
        raise ValueError("Provide at least one storey")
    return model, body, levels


def _paint(model, rep, color, transparency, styles):
    rgb = tuple(float(c) for c in color)
    if len(rgb) != 3 or not all(0 <= c <= 1 for c in rgb):
        raise ValueError("Use RGB colors in the range 0 to 1")
    if not 0 <= transparency <= 1:
        raise ValueError("Transparency must be in the range 0 to 1")
    key = rgb, transparency
    if key not in styles:
        styles[key] = style.add_style(model)
        style.add_surface_style(model, style=styles[key], attributes={
            "SurfaceColour": dict(zip(("Red", "Green", "Blue"), rgb)), "Transparency":transparency})
    style.assign_representation_styles(model, shape_representation=rep, styles=[styles[key]])


def export_ifc(script, out, *, manifest=None):
    """Use a manifest dict, JSON path or an adjacent <script>.json sidecar."""
    script, out = Path(script).resolve(strict=True), Path(out).absolute()
    if out.suffix.lower() != ".ifc":
        raise ValueError("The output must be a new .ifc file")
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Refusing to replace {out}")
    if manifest is None:
        sidecar = script.with_suffix(".json")
        manifest = sidecar if sidecar.exists() else {}
    settings = manifest if isinstance(manifest, dict) else json.loads(Path(manifest).read_text())
    if not isinstance(settings, dict) or not isinstance(settings.get("parts", {}), dict):
        raise ValueError("Expected a JSON manifest with parts keyed by Bob name")
    if not isinstance(settings.get("storeys", {}), dict):
        raise ValueError("Expected storeys keyed by name with elevations in metres")
    metadata = settings.get("parts", {}).copy()
    ids = set()
    model, body, levels = _scene(settings, script.stem, ids)
    schema = ifcopenshell.schema_by_name("IFC4")
    styles, by_level, identities, counts = {}, defaultdict(list), set(), Counter()
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        obj = Path(temp) / "scene.obj"
        for name, vertices, faces in _meshes(script, obj):
            if not all(math.isfinite(v) for xyz in vertices for v in xyz):
                raise ValueError(f"Invalid or empty mesh for {name}")
            meta = metadata.pop(name, {})
            if not isinstance(meta, dict):
                raise ValueError(f"Expected a metadata object for {name}")
            cls = meta.get("class", "IfcBuildingElementProxy")
            try:
                declaration = schema.declaration_by_name(cls)
            except (RuntimeError, TypeError) as exc:
                raise ValueError(f"Unknown IFC4 class {cls!r} for {name}") from exc
            if not declaration._is("IfcElement") or declaration.is_abstract():
                raise ValueError(f"{name} requires a concrete IFC4 IfcElement class")
            key = meta.get("storey", next(iter(levels)))
            if key not in levels:
                raise ValueError(f"Undefined storey {key!r} for {name}")
            level = levels[key]
            element = root.create_entity(model, ifc_class=cls, name=meta.get("name", name))
            element.Tag = name
            _identify(model, element, meta, ids)
            identities.add(element.GlobalId)
            local = [(x, y, z - level.Elevation) for x, y, z in vertices]
            rep = geometry.add_mesh_representation(model, context=body, vertices=[local], faces=[faces])
            geometry.assign_representation(model, product=element, representation=rep)
            if meta.get("color") is not None:
                _paint(model, rep, meta["color"], meta.get("transparency", 0.), styles)
            by_level[key].append(element)
            counts[cls] += 1
        if metadata:
            raise ValueError(f"Unknown Bob parts in manifest: {sorted(metadata)}")
        for key, elements in by_level.items():
            spatial.assign_container(model, products=elements, relating_structure=levels[key])
            for element in elements:
                element.ObjectPlacement = _placement(model, 0., levels[key].ObjectPlacement)
        staged = Path(temp) / "model.ifc"
        model.write(staged)
        reopened = ifcopenshell.open(staged)
        if {e.GlobalId for e in reopened.by_type("IfcElement") if e.Representation} != identities:
            raise ValueError("Exported IFC lost one or more elements")
        os.link(staged, out)
    return {"output": str(out), "schema": "IFC4", "elements": len(identities),
            "classes": dict(counts), "storeys": list(levels)}
