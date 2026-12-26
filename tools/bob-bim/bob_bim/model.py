"""Read, validate and selectively edit IFC without rebuilding its geometry."""
from collections import Counter
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import ifcopenshell
import ifcopenshell.validate
from ifcopenshell.api import pset, spatial
from ifcopenshell.util import element, unit


def _open(path):
    path = Path(path)
    with path.open("rb") as source:
        if source.read(64).startswith(b"version https://git-lfs.github.com/spec/"):
            raise ValueError(f"{path} is a Git LFS pointer. Run git lfs pull first.")
    return ifcopenshell.open(path)


def _object(model, guid):
    try:
        obj = model.by_guid(guid)
    except RuntimeError as exc:
        raise ValueError(f"Unknown IFC GlobalId {guid!r}") from exc
    if not obj.is_a("IfcObjectDefinition"):
        raise ValueError(f"{guid!r} does not identify an IFC object")
    return obj


def _storey(model, key):
    matches = [s for s in model.by_type("IfcBuildingStorey") if key in (s.GlobalId, s.Name)]
    if len(matches) != 1:
        raise ValueError(f"Expected one storey matching {key!r}, found {len(matches)}. Use a storey GlobalId.")
    return matches[0]


def _describe(obj, properties=False):
    container = element.get_container(obj)
    level = element.get_container(obj, ifc_class="IfcBuildingStorey")
    result = {"guid": obj.GlobalId, "class": obj.is_a(), "name": obj.Name,
              "container": container.Name if container else None,
              "storey": level.Name if level else None,
              "storey_guid": level.GlobalId if level else None}
    if properties:
        # Reference-valued properties may contain IfcOpenShell instances.
        result["properties"] = json.loads(json.dumps(element.get_psets(obj), default=str))
    return result


def inspect_model(path, *, guid=None, ifc_class=None, storey=None, elements=False):
    """Summarize products, including spatial products, in the model's own units."""
    model = _open(path)
    projects = model.by_type("IfcProject")
    units = {}
    for kind in ("length", "area", "volume"):
        assigned = unit.get_project_unit(model, kind.upper() + "UNIT")
        units[kind] = unit.get_unit_symbol(assigned) if assigned else None
    levels = model.by_type("IfcBuildingStorey")
    selected = [_object(model, guid)] if guid is not None else model.by_type("IfcProduct")
    if ifc_class:
        try:
            model.by_type(ifc_class, include_subtypes=False)
        except RuntimeError as exc:
            raise ValueError(f"Unknown IFC class {ifc_class!r}") from exc
        selected = [obj for obj in selected if obj.is_a(ifc_class)]
    if storey is not None:
        level = _storey(model, storey)
        selected = [obj for obj in selected if element.get_container(obj, ifc_class="IfcBuildingStorey") == level]
    result = {
        "schema": model.schema_identifier,
        "project": projects[0].Name if projects else None,
        "units": units,
        "product_count": len(selected),
        "class_counts": dict(sorted(Counter(obj.is_a() for obj in selected).items())),
        "storeys": [{"name": s.Name, "guid": s.GlobalId, "elevation": s.Elevation} for s in levels],
    }
    if elements or guid is not None:
        result["elements"] = [_describe(obj, properties=guid is not None) for obj in selected]
    return result


def validate_model(path):
    """Report parser and IFC schema diagnostics, including a bounded sample."""
    logger = ifcopenshell.validate.json_logger()
    model = _open(path)
    schema = model.schema_identifier
    has_project = bool(model.by_type("IfcProject"))
    del model
    # Passing a path lets IfcOpenShell capture diagnostics from its STEP parser.
    ifcopenshell.validate.validate(str(path), logger)
    if not has_project:
        logger.error("No IfcProject found")
    counts = Counter(row["level"] for row in logger.statements)
    messages = [{"level": row["level"], "message": row["message"][:500]}
                for row in logger.statements[:10]]
    return {"schema": schema, "valid": counts["error"] == 0, "errors": counts["error"],
            "warnings": counts["warning"], "messages": messages}


def _edit_properties(model, obj, properties):
    if not isinstance(properties, dict):
        raise ValueError("Provide a JSON object mapping property sets to named scalar values")
    for group, values in properties.items():
        if not group.strip() or not isinstance(values, dict) or not values:
            raise ValueError("Each property set needs a name and at least one property")
        for key, value in values.items():
            if not key.strip() or key == "id" or not isinstance(value, (str, int, float, bool)):
                raise ValueError("Use named scalar properties (id is reserved)")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("IFC numeric properties must be finite")
        # An existing set can be shared by many products. Override this occurrence only.
        target = pset.add_pset(model, product=obj, name=group)
        if not target.is_a("IfcPropertySet"):
            raise ValueError(f"{group!r} is not an editable property set")
        if len(element.get_elements_by_pset(target)) > 1:
            target, = pset.unshare_pset(model, products=[obj], pset=target)
        # The API consumes the changes dict.
        pset.edit_pset(model, pset=target, properties=values.copy())


def edit_model(path, out, guid, *, name=None, properties=None, storey=None):
    """Write a verified new IFC. Reassigning containment preserves world coordinates."""
    out = Path(out)
    if out.suffix.lower() != ".ifc":
        raise ValueError("The output must be a new .ifc file")
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Refusing to replace {out}")
    if name is None and not properties and storey is None:
        raise ValueError("Specify a name, properties or storey to edit")
    model = _open(path)
    obj = _object(model, guid)
    if name is not None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("The new name must be a nonempty string")
        obj.Name = name
    if properties is not None:
        _edit_properties(model, obj, properties)
    if storey is not None:
        level = _storey(model, storey)
        if not obj.is_a("IfcElement") or obj.Decomposes or getattr(obj, "Nests", None):
            raise ValueError("Only independent building elements can be assigned to a storey")
        spatial.assign_container(model, products=[obj], relating_structure=level)

    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        staged = Path(temp) / "edited.ifc"
        model.write(staged)
        reopened = _open(staged)
        saved = _describe(_object(reopened, guid), properties=True)
        if saved["name"] != obj.Name or saved["class"] != obj.is_a():
            raise ValueError("IFC name or class did not survive reopening")
        if storey is not None and saved["storey_guid"] != level.GlobalId:
            raise ValueError("IFC storey assignment did not survive reopening")
        for group, changes in (properties or {}).items():
            for key, value in changes.items():
                actual = saved["properties"].get(group, {}).get(key)
                if actual != value or isinstance(actual, bool) != isinstance(value, bool):
                    raise ValueError(f"IFC property {group}.{key} could not preserve the requested value")
        # Same filesystem, exclusive creation even if another process raced us.
        os.link(staged, out)
    return {"output": str(out), "element": saved}
