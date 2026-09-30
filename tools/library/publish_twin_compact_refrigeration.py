"""Original shallow integrated refrigeration and matching full-depth overcabinet.

Run in Blender with --publish or --verify --render. Published versions are immutable.
These are generic visualization assemblies, not selected manufacturer equipment.
"""
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from common import geometry as geometry
from common.timber_materials import grain_uv

GENERATOR = "tools/library/publish_twin_compact_refrigeration.py"
WIDTH = 1.2192
DEPTH = 0.635
FRIDGE_HEIGHT = 2.1336
UPPER_HEIGHT = 0.9144
SPECS = {
    "smoked-oak-integrated-fridge-pair-48in-25in": ("appliances", FRIDGE_HEIGHT, "fridge"),
    "smoked-oak-fridge-overcabinet-48in-25in": ("cabinetry", UPPER_HEIGHT, "upper"),
}


def asset_folder(slug):
    return ROOT / "library" / SPECS[slug][0] / slug / "v001"


def collection_name(slug, state):
    return slug + " | " + state + " | v001"


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def box(name, location, size, material, bevel=0.001):
    obj = geometry.box(name, [value / geometry.F for value in location],
                       [value / geometry.F for value in size], material, bevel / geometry.F)
    if material.library:
        grain_uv(obj)
    return obj


def rod(name, start, end, radius, material):
    return geometry.rod(name, Vector(start) / geometry.F, Vector(end) / geometry.F,
                        radius / geometry.F, material)


def palette():
    oak_path = ROOT / "library/materials/smoked-oak/v001/smoked-oak.blend"
    with bpy.data.libraries.load(str(oak_path), link=True) as (source, target):
        target.materials = source.materials[:1]
    return {
        "oak": target.materials[0],
        "liner": geometry.material("Integrated refrigerator warm pale liner", (.66, .67, .64), .4),
        "steel": geometry.material("Integrated refrigerator satin stainless", (.23, .25, .26), .3, .75),
        "bronze": geometry.material("Integrated refrigerator restrained bronze pull", (.10, .073, .046), .3, .8),
        "dark": geometry.material("Integrated refrigerator ventilation shadow", (.018, .020, .018), .6),
        "glass": geometry.material("Integrated refrigerator glass shelf", (.63, .71, .68), .18),
    }


def rotate_door(objects, hinge_x, angle_degrees):
    hinge = Vector((hinge_x, -DEPTH / 2 + .0254, 0))
    transform = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(angle_degrees), 4, "Z") @ Matrix.Translation(-hinge)
    for obj in objects:
        obj.matrix_world = transform @ obj.matrix_world
        obj["door_hinge_x_m"] = hinge_x
        obj["door_hinge_y_m"] = hinge.y
        obj["open_angle_degrees"] = abs(angle_degrees)


def build_fridge(state, materials):
    height = FRIDGE_HEIGHT
    # Two separate 24in bodies, each with a real open liner and its own services.
    body_depth = .6096
    body_center_y = DEPTH / 2 - body_depth / 2
    for column, center_x in enumerate((-WIDTH / 4, WIDTH / 4)):
        label = "Refrigerator" if column == 0 else "Freezer"
        column_width = WIDTH / 2
        for sign in (-1, 1):
            box(label + " insulated side", (center_x + sign * (column_width / 2 - .029), body_center_y, height / 2),
                (.058, body_depth, height), materials["liner"], .004)
        box(label + " rear insulation", (center_x, DEPTH / 2 - .029, height / 2),
            (column_width - .116, .058, height), materials["liner"], .004)
        for z in (.061, height - .029):
            box(label + " floor or top insulation", (center_x, body_center_y, z),
                (column_width - .116, body_depth - .058, .058), materials["liner"], .004)
        # Shelves and real open-sided bins visibly establish useful cavity space.
        for z in (.48, .82, 1.16, 1.50, 1.82):
            box(label + " shelf", (center_x, .014, z), (.469, .450, .009), materials["glass"], .002)
            for sign in (-1, 1):
                box(label + " shelf support", (center_x + sign * .225, .016, z - .009),
                    (.013, .415, .018), materials["steel"])
        for z in (.16, .31):
            box(label + " open bin base", (center_x, .016, z), (.452, .427, .012), materials["liner"], .003)
            for sign in (-1, 1):
                box(label + " open bin side", (center_x + sign * .22, .016, z + .056),
                    (.012, .427, .105), materials["liner"], .002)
            for y in (-.190, .224):
                box(label + " open bin end", (center_x, y, z + .056),
                    (.440, .012, .105), materials["liner"], .002)
        doors = []
        panel_width = column_width - .012
        doors.append(box(label + " actual oak panel", (center_x, -DEPTH / 2 + .0127, 1.124),
                         (panel_width, .0254, 2.0192), materials["oak"], .002))
        # Door gasket/liner is behind the furniture face, rather than another deep body.
        doors.append(box(label + " interior door gasket", (center_x, -.278, 1.124),
                         (panel_width - .023, .024, 1.965), materials["dark"], .006))
        doors.append(box(label + " interior door liner", (center_x, -.260, 1.124),
                         (panel_width - .048, .012, 1.94), materials["liner"], .005))
        pull_x = center_x + (.24 if column == 0 else -.24)
        doors.append(rod(label + " bronze vertical pull", (pull_x, -.351, .79),
                         (pull_x, -.351, 1.40), .0065, materials["bronze"]))
        for z in (.84, 1.35):
            doors.append(rod(label + " pull mounting standoff", (pull_x, -.316, z),
                             (pull_x, -.351, z), .005, materials["bronze"]))
        hinge_x = center_x + (-column_width / 2 + .006 if column == 0 else column_width / 2 - .006)
        if state == "open":
            rotate_door(doors, hinge_x, -110 if column == 0 else 110)
    # Removable front grille: visible slots, not a claim about airflow capacity.
    box("Refrigeration recessed grille backing", (0, -.272, .047), (WIDTH - .045, .010, .080), materials["dark"])
    for z in (.020, .039, .058, .077):
        box("Refrigeration removable bronze grille blade", (0, -.299, z),
            (WIDTH - .047, .030, .005), materials["bronze"])


def build_upper(state, materials):
    thickness = .019
    height = UPPER_HEIGHT
    for x in (-WIDTH / 2 + thickness / 2, WIDTH / 2 - thickness / 2):
        box("Over-fridge full-depth oak side", (x, .0095, height / 2),
            (thickness, DEPTH - thickness, height), materials["oak"])
    box("Over-fridge full-depth oak back", (0, DEPTH / 2 - thickness / 2, height / 2),
        (WIDTH - .038, thickness, height), materials["oak"])
    for z in (.0095, height / 2, height - .0095):
        box("Over-fridge full-depth shelf or deck", (0, .0095, z),
            (WIDTH - .038, DEPTH - .057, thickness), materials["oak"])
    box("Over-fridge center division", (0, .0095, height / 2),
        (.019, DEPTH - .057, height - .038), materials["oak"])
    for column, center_x in enumerate((-WIDTH / 4, WIDTH / 4)):
        doors = [box("Over-fridge oak door", (center_x, -DEPTH / 2 + .0095, height / 2),
                     (WIDTH / 2 - .006, .019, height - .006), materials["oak"], .002)]
        pull_x = center_x + (.25 if column == 0 else -.25)
        doors.append(rod("Over-fridge bronze pull", (pull_x, -.345, .28),
                         (pull_x, -.345, .50), .006, materials["bronze"]))
        for z in (.30, .48):
            doors.append(rod("Over-fridge pull standoff", (pull_x, -.318, z),
                             (pull_x, -.345, z), .004, materials["bronze"]))
        if state == "open":
            # Upper leaf hinge datum is its rear face: same 25in furniture alignment.
            rotate_door(doors, -WIDTH / 2 + .006 if column == 0 else WIDTH / 2 - .006,
                        -100 if column == 0 else 100)


def measured_bounds(collection):
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(point) for obj in collection.all_objects
              if obj.type in ("MESH", "CURVE") for point in obj.bound_box]
    return {"min": [min(point[axis] for point in points) for axis in range(3)],
            "max": [max(point[axis] for point in points) for axis in range(3)]}


def dimensions(bounds):
    return [bounds["max"][axis] - bounds["min"][axis] for axis in range(3)]


def publish(slug):
    folder = asset_folder(slug)
    native = folder / (slug + ".blend")
    if native.exists():
        print("PRESERVE_IMMUTABLE", slug, flush=True)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials = palette()
    collections = {}
    builder = build_fridge if SPECS[slug][2] == "fridge" else build_upper
    for state in ("closed", "open"):
        collection = geometry.collection(collection_name(slug, state))
        collection["asset_id"] = SPECS[slug][0] + "/" + slug
        collection["asset_version"] = "v001"
        collection["state"] = state
        builder(state, materials)
        collections[state] = collection
    bounds = {state: measured_bounds(collection) for state, collection in collections.items()}
    folder.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(native), set(collections.values()), fake_user=True, path_remap="RELATIVE_ALL")
    category, height, kind = SPECS[slug]
    metadata = {
        "schema_version": 1, "id": category + "/" + slug, "version": "v001", "name": slug.replace("-", " "),
        "units": "meters", "dimensions_m": dimensions(bounds["closed"]), "bounds_m": bounds["closed"],
        "nominal_size_m": [WIDTH, DEPTH, height], "state_bounds_m": bounds,
        "blender": {"collection": collection_name(slug, "closed"),
                    "states": {state: collection_name(slug, state) for state in collections}},
        "placement": {"origin": "Floor center XY; base Z0", "front_direction": "-Y; width X; Z up",
                      "allowed_scaling": "Rigid translation and rotation only; choose one declared state, no scaling"},
        "installation": {
            "panel_front_plane_y_m": -.3175, "rear_plane_y_m": .3175,
            "furniture_enclosure_depth_m": .635, "body_depth_m": .6096 if kind == "fridge" else None,
            "mounting": "Supported level base with host restraint and selected-product ventilation/service strategy. Upper requires independent structural support and fixing, not reliance on refrigerator top.",
            "operating_envelope": {"modeled_states": ["closed", "open"],
                "door_open_degrees": 110 if kind == "fridge" else 100,
                "state_bounds_m": bounds, "reserve_operator_beyond_open_geometry_m": .600,
                "side_hinge_relief_m_each": .23 if kind == "fridge" else .12,
                "basis": "Actual original concept leaf and handle transforms; conservative additional standing/hinge allowance, exact product unselected.",
                "host_open_state_checked": False},
            "service": ["Host supplies power, optional water/drain and accessible isolation.",
                        "Exact product, hinge kit, drawer/bin removal, ventilation paths and anti-tip fixing require coordination.",
                        "Keep front grille removable and upper access safe; upper must not block required heat-release or service paths."]},
        "dependencies": [{"id": "materials/smoked-oak", "version": "v001",
                          "path": "../../../materials/smoked-oak/v001/smoked-oak.blend"}],
        "derived_from": None,
        "source": {"kind": "original", "generator": GENERATOR,
                   "command": "blender -b --factory-startup --python " + GENERATOR + " -- --publish --asset " + slug},
        "license": "CC-BY-4.0", "rights": "Original Homes project contributors geometry; attribution Homes project contributors. No third-party CAD or product branding.",
        "software": {"blender": bpy.app.version_string},
        "files": {"blender": native.name, "preview": "preview.png", "open_preview": "preview-open.png", "validation": "validation.json"},
        "limitations": "Generic concept assembly, not selected commercial refrigerator or cabinet hardware. Aperture, performance, exact clearances and host integration remain to be verified. Shallow dimensions are authored at real size, never achieved by scaling a deeper refrigerator.",
    }
    (folder / "asset.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (folder / "README.md").write_text("# " + metadata["name"].capitalize() + "\n\n[Manifest](asset.json) · [Native](" + native.name + ") · [Validation](validation.json)\n\n| Closed | Open |\n| --- | --- |\n| ![Closed](preview.png) | ![Open](preview-open.png) |\n\nOriginal 48-inch-wide, 25-inch-deep furniture assembly. Panel front is Y=-317.5mm; rear is Y=+317.5mm. Pulls project beyond that face. No scaling. Choose exactly one state collection. The matching upper has the same depth and panel front; install its base at the refrigerator's 2133.6mm top to form a 3048mm composition. Host must independently support upper joinery, keep ventilation and service access, and resolve the selected refrigerator/hinges.\n\nActual hollow liners/shelves and moving leaf geometry are shown; previews do not establish safe host installation or manufacturer approval. Original CC BY 4.0, attribution Homes project contributors.\n")
    (folder / "AGENTS.md").write_text("# Shallow integrated joinery\n\n- Preserve this published version and full 25in furniture depth; do not scale deeper appliances to match.\n- Select one declared state; pulls and open leaves extend beyond the furniture depth.\n- Align full-depth upper fronts, preserve ventilation/service and independent upper support.\n- Product installation and host door/bin removal remain unresolved until reviewed.\n")
    print("PUBLISHED", slug, dimensions(bounds["closed"]), flush=True)


def preview(collection, folder, state, bounds, filename=None):
    geometry.collection("Neutral isolated preview studio")
    center = Vector([(bounds["min"][axis] + bounds["max"][axis]) / 2 for axis in range(3)])
    extent = max(dimensions(bounds))
    scene = bpy.context.scene
    scene.camera = geometry.camera("Measured joinery preview", (extent * .85 / geometry.F, -extent * 2.4 / geometry.F,
                                  (center.z + extent * .55) / geometry.F), center / geometry.F, 48)
    floor = geometry.material("Neutral joinery preview floor", (.25, .27, .25), .85)
    box("Preview floor", (0, 0, -.021), (8, 8, .04), floor)
    geometry.area("Large neutral key", (-extent / geometry.F, -extent * 1.5 / geometry.F, extent * 2 / geometry.F),
                  center / geometry.F, 500, extent / geometry.F, (1, 1, 1))
    geometry.area("Soft fill", (extent * 1.2 / geometry.F, -extent / geometry.F, extent / geometry.F),
                  center / geometry.F, 220, extent / geometry.F, (1, 1, 1))
    scene.world = bpy.data.worlds.new("Neutral joinery preview world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .3
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = 760
    scene.render.resolution_y = 760
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(folder / (filename or ("preview.png" if state == "closed" else "preview-open.png")))
    bpy.ops.render.render(write_still=True)


def operating_sweep_bounds(collection, kind):
    """Measure intermediate door states, including the greater front reach near 90°."""
    maximum_angle = 110 if kind == "fridge" else 100
    originals = {obj: obj.matrix_world.copy() for obj in collection.all_objects}
    moving = []
    for obj in collection.all_objects:
        name = obj.name.lower()
        if kind == "fridge":
            is_moving = any(part in name for part in ("actual oak panel", "interior door gasket", "interior door liner", "bronze vertical pull", "pull mounting standoff"))
            left_leaf = name.startswith("refrigerator")
        else:
            is_moving = any(part in name for part in ("oak door", "bronze pull", "pull standoff"))
            left_leaf = obj.location.x < 0
        if is_moving:
            moving.append((obj, left_leaf))
    assert moving, (kind, "No moving leaf geometry found")
    swept = []
    for angle in range(maximum_angle + 1):
        for obj, left_leaf in moving:
            hinge = Vector((-WIDTH / 2 + .006 if left_leaf else WIDTH / 2 - .006,
                            -DEPTH / 2 + .0254, 0))
            direction = -1 if left_leaf else 1
            transform = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(direction * angle), 4, "Z") @ Matrix.Translation(-hinge)
            obj.matrix_world = transform @ originals[obj]
        swept.append(measured_bounds(collection))
    for obj, transform in originals.items():
        obj.matrix_world = transform
    bpy.context.view_layer.update()
    return {"min": [min(bounds["min"][axis] for bounds in swept) for axis in range(3)],
            "max": [max(bounds["max"][axis] for bounds in swept) for axis in range(3)]}


def verify(slug, render):
    folder = asset_folder(slug)
    metadata = json.loads((folder / "asset.json").read_text())
    native = folder / metadata["files"]["blender"]
    # A native-file open and a linked installation are separate checks.
    bpy.ops.wm.open_mainfile(filepath=str(native))
    assert all(name in bpy.data.collections for name in metadata["blender"]["states"].values())
    opened_bounds = {state: measured_bounds(bpy.data.collections[name])
                     for state, name in metadata["blender"]["states"].items()}
    previous_receipt_path = folder / "validation.json"
    previous_receipt = json.loads(previous_receipt_path.read_text()) if previous_receipt_path.exists() else None
    states = {}
    swept_bounds = None
    furniture_bounds = None
    for state, name in metadata["blender"]["states"].items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(str(native), link=True) as (source, target):
            assert name in source.collections, name
            target.collections = [name]
        collection = target.collections[0]
        bpy.context.scene.collection.children.link(collection)
        bounds = measured_bounds(collection)
        assert all(abs(bounds[key][axis] - metadata["state_bounds_m"][state][key][axis]) < 0.0001
                   for key in ("min", "max") for axis in range(3)), (slug, state, bounds)
        missing = [library.filepath for library in bpy.data.libraries
                   if not Path(bpy.path.abspath(library.filepath, library=library)).exists()]
        assert not missing, missing
        states[state] = {"fresh_link_checked": True, "bounds_m": bounds, "missing_dependencies": missing}
        if state == "closed":
            swept_bounds = operating_sweep_bounds(collection, SPECS[slug][2])
            points = [obj.matrix_world @ Vector(point) for obj in collection.all_objects
                      if obj.type in ("MESH", "CURVE") and "pull" not in obj.name.lower()
                      for point in obj.bound_box]
            furniture_bounds = {"min": [min(point[axis] for point in points) for axis in range(3)],
                                "max": [max(point[axis] for point in points) for axis in range(3)]}
            assert abs(furniture_bounds["max"][1] - furniture_bounds["min"][1] - DEPTH) < .0001

        if render:
            preview(collection, folder, state, bounds)
    metadata["installation"]["operating_envelope"]["swept_bounds_m"] = swept_bounds
    metadata["installation"]["operating_envelope"]["sweep_sampling_degrees"] = 1
    metadata["installation"]["operating_envelope"]["side_hinge_relief_m_each"] = .27 if SPECS[slug][2] == "fridge" else .15
    metadata["installation"]["furniture_depth_excludes_handles"] = True
    metadata["installation"]["furniture_bounds_m"] = furniture_bounds
    metadata["installation"]["closed_handle_projection_m"] = max(0, -.3175 - metadata["bounds_m"]["min"][1])
    metadata["installation"]["overcabinet_alignment"] = {"base_z_on_fridge_m": FRIDGE_HEIGHT, "panel_face_y_m": -.3175, "rear_plane_y_m": .3175, "assembled_height_m": FRIDGE_HEIGHT + UPPER_HEIGHT}
    (folder / "asset.json").write_text(json.dumps(metadata, indent=2) + "\n")
    preview_hashes = {path.name: file_digest(path) for path in folder.glob("preview*.png")}
    reviewed_evidence_unchanged = (previous_receipt is not None
        and previous_receipt.get("native_sha256") == file_digest(native)
        and previous_receipt.get("preview_sha256") == preview_hashes)
    review = previous_receipt["visual_review"] if reviewed_evidence_unchanged else "Pending inspection of actual generated previews"
    receipt = {"native_sha256": file_digest(native), "native_file_open_checked": True,
               "native_file_open_bounds_m": opened_bounds, "states": states,
               "operating_sweep_bounds_m": swept_bounds, "sweep_sampling_degrees": 1,
               "visual_review": review, "preview_sha256": preview_hashes, "host_installation_checked": False}
    (folder / "validation.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("VERIFIED", slug, flush=True)


def assembly_preview():
    """Show the full-depth upper installed above the matching refrigerator."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assembly = geometry.collection("Isolated matched shallow refrigeration assembly")
    for slug, (_, _, kind) in SPECS.items():
        folder = asset_folder(slug)
        with bpy.data.libraries.load(str(folder / (slug + ".blend")), link=True) as (source, target):
            target.collections = [collection_name(slug, "closed")]
        linked = target.collections[0]
        instance = bpy.data.objects.new("Matching " + kind + " pinned collection", None)
        instance.instance_type = "COLLECTION"
        instance.instance_collection = linked
        assembly.objects.link(instance)
        instance.location.z = FRIDGE_HEIGHT if kind == "upper" else 0
    bounds = {"min": [-WIDTH / 2, -.3575, 0], "max": [WIDTH / 2, DEPTH / 2, FRIDGE_HEIGHT + UPPER_HEIGHT]}
    preview(assembly, asset_folder(next(iter(SPECS))), "closed", bounds, "preview-assembly.png")


if __name__ == "__main__":
    if "--assembly-preview" in sys.argv:
        assembly_preview()
        sys.exit(0)
    selected = sys.argv[sys.argv.index("--asset") + 1] if "--asset" in sys.argv else None
    for asset_slug in SPECS:
        if selected and selected != asset_slug:
            continue
        if "--verify" in sys.argv:
            verify(asset_slug, "--render" in sys.argv)
        else:
            publish(asset_slug)
