"""Measured IFC takeoffs and geometric interference checks in SI units."""
from collections import Counter
import csv
import math
from pathlib import Path

import ifcopenshell.geom as geom
from ifcopenshell.util import element, shape
import numpy as np
import shapely

from .model import _describe, _open, _storey


def _select(model, cls, storey):
    try:
        objects = model.by_type(cls)
    except RuntimeError as exc:
        raise ValueError(f"Unknown IFC class {cls!r}") from exc
    if any(not obj.is_a("IfcProduct") for obj in objects):
        raise ValueError(f"Expected a product class, got {cls!r}")
    if storey is not None:
        level = _storey(model, storey)
        objects = [o for o in objects if element.get_container(o, ifc_class="IfcBuildingStorey") == level]
    return {o.id(): o for o in sorted(objects, key=lambda o: o.id())}


def _meshes(objects, skipped):
    settings = geom.settings()
    settings.set("use-world-coords", True)
    for obj in objects.values():
        try:
            mesh = geom.create_shape(settings, obj) if obj.Representation else None
            if not mesh or not len(shape.get_faces(mesh.geometry)):
                raise ValueError("No triangulated geometry")
            if not np.isfinite(shape.get_vertices(mesh.geometry)).all():
                raise ValueError("Nonfinite coordinates")
        except (RuntimeError, ValueError) as exc:
            skipped.append({"guid": obj.GlobalId, "reason": str(exc)[:200]})
            continue
        yield obj, mesh


def _volume(vertices, faces, normals):
    """Only accept a single closed convex shell. Bound the supporting-plane test."""
    if len(faces) > 1024 or len(vertices) * 2 != len(faces) + 4:
        return None
    edges = {(a, b) for tri in faces.tolist() for a, b in zip(tri, tri[1:] + tri[:1])}
    if len(edges) != 3 * len(faces) or any((b, a) not in edges for a, b in edges):
        return None
    lengths = np.linalg.norm(normals, axis=1)
    if np.any(lengths == 0) or len(np.unique(vertices, axis=0)) != len(vertices):
        return None
    # Every face must support all vertices on the same side. Shift to a
    # local origin so map coordinates don't dominate the signed tetrahedra.
    v = vertices - vertices.mean(axis=0)
    offsets = np.einsum("ij,ij->i", normals, v[faces[:, 0]])
    sign = np.sign(offsets.sum())
    if np.any(sign * offsets <= 0):
        return None
    projections = np.einsum("ij,kj->ik", normals, v)
    if np.any(sign * (projections - offsets[:, None]) > lengths[:, None] * 1e-8):
        return None
    return abs(float(offsets.sum())) / 6


def _measure(mesh):
    vertices, faces = shape.get_vertices(mesh.geometry), shape.get_faces(mesh.geometry)
    triangles = vertices[faces]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    projection = triangles[normals[:, 2] != 0, :, :2]
    area = shapely.union_all(shapely.polygons(projection)).area if len(projection) else 0.0
    x, y, z = np.ptp(vertices, axis=0).tolist()
    return {"extent_x_m": x, "extent_y_m": y, "extent_z_m": z,
            "surface_area_m2": float(np.linalg.norm(normals, axis=1).sum()) / 2,
            "footprint_m2": area, "volume_m3": _volume(vertices, faces, normals)}


def _csv_cell(value):
    # IFC names are untrusted text. Keep formula-like strings inert in spreadsheets.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def takeoff(path, *, ifc_class=None, storey=None, csv_out=None):
    """Measure each represented product and optionally export every measured row."""
    model = _open(path)
    objects = _select(model, ifc_class or "IfcElement", storey)
    if ifc_class is None:
        objects = {i: o for i, o in objects.items() if not o.is_a("IfcFeatureElementSubtraction")}
    skipped = []
    rows = [{**_describe(obj), **_measure(mesh)} for obj, mesh in _meshes(objects, skipped)]
    volumes = [r["volume_m3"] for r in rows if r["volume_m3"] is not None]
    if csv_out is not None:
        out = Path(csv_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("x", encoding="utf-8", newline="") as stream:
            fields = ("guid", "class", "name", "container", "storey", "storey_guid",
                      "extent_x_m", "extent_y_m", "extent_z_m", "surface_area_m2",
                      "footprint_m2", "volume_m3")
            writer = csv.writer(stream)
            writer.writerow(fields)
            writer.writerows([_csv_cell(row[k]) for k in fields] for row in rows)
    return {
        "count": len(objects), "class_counts": dict(Counter(x.is_a() for x in objects.values())),
        "measured": len(rows), "skipped": len(skipped), "skipped_examples": skipped[:10],
        "surface_area_m2": math.fsum(r["surface_area_m2"] for r in rows),
        "footprint_m2": math.fsum(r["footprint_m2"] for r in rows),
        "volume_count": len(volumes),
        "volume_m3": math.fsum(volumes) if volumes and len(volumes) == len(objects) else None,
        "rows": rows[:50], "truncated": len(rows) > 50,
        "csv": str(csv_out) if csv_out is not None else None,
        "basis": "Triangulated surfaces and XY projection per element. Totals sum measured rows "
                 "and include overlaps. Volume requires a closed convex mesh of up to 1024 faces "
                 "per element. The total requires complete volume coverage.",
    }


def clashes(path, *, left, right, tolerance=0.002, storey=None, limit=100):
    """Find geometric intersections between two sets, including same-class checks."""
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Tolerance must be finite and nonnegative in metres")
    if not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise ValueError("Limit must be between 1 and 1000")
    model = _open(path)
    a, b = _select(model, left, storey), _select(model, right, storey)
    tree, measured, skipped = geom.tree(), set(), []
    for obj, mesh in _meshes(a | b, skipped):
        tree.add_element(mesh)
        measured.add(obj.id())
    group_a = [o for i, o in a.items() if i in measured]
    group_b = [o for i, o in b.items() if i in measured]
    hits = tree.clash_intersection_many(group_a, group_b, tolerance) if group_a and group_b else ()
    pairs, seen = [], set()
    for hit in sorted(hits, key=lambda h: (-h.distance, h.a.id(), h.b.id())):
        i, j = hit.a.id(), hit.b.id()
        key = min(i, j), max(i, j)
        if i == j or key in seen:
            continue
        seen.add(key)
        if len(pairs) >= limit:
            continue
        p, q = list(hit.p1), list(hit.p2)
        if i not in a or j not in b:
            i, j, p, q = j, i, q, p
        pairs.append({"left": _describe(a[i]), "right": _describe(b[j]),
                      "type": tree.get_clash_type(hit.clash_type), "distance_m": hit.distance,
                      "left_point_m": p, "right_point_m": q})
    return {
        "left": left, "right": right, "left_measured": len(group_a), "right_measured": len(group_b),
        "measured": len(measured), "skipped": len(skipped), "skipped_examples": skipped[:10],
        "count": len(seen), "pairs": pairs, "truncated": len(seen) > len(pairs),
        "tolerance_m": tolerance, "complete": bool(group_a and group_b and not skipped),
        "basis": "IfcOpenShell triangle intersections at model coordinates. Review flagged pairs "
                 "for intended connections. Missing geometry, open surfaces or tessellation can "
                 "hide conflicts. This checks neither required clearance nor code compliance.",
    }
