# Bob BIM for Homes

Use [Bob](https://github.com/Bndrwe/bob/) for modeling and rendering and `bob bim` for IFC exchange, property edits, quantities, clash checks and plan cuts. The command extension uses standalone IfcOpenShell, NumPy and Shapely. Everything runs on the CPU.

## Install in a checkout

Start in the repository root. Use x86-64 Linux (including WSL) or macOS on Apple Silicon or Intel. You need Bash, curl and Python 3.11–3.14 with venv and pip. To select a Python version for the first install, run `PYTHON=python3.12 bash tools/bob-bim/setup.sh`.

```bash
bash tools/bob-bim/setup.sh
export PATH="$PWD/tools/bob-bim/commands:$PATH"
bob version
bob bim --help
```

Repeat the `export` from the repository root in each new shell, or call `tools/bob-bim/commands/bob` directly. The launcher routes `bob bim` to this checkout's `bob-bim` command and forwards ordinary commands to Bob. Run `bob spec` for modeling syntax.

Setup downloads the [official Bob v1.3.1 binary](https://github.com/Bndrwe/bob/releases/tag/v1.3.1), checks its SHA-256, installs the [Python dependencies](requirements.txt) in a private virtual environment and evaluates a sample scene. Re-run setup after dependency changes. The binary and environment stay in the ignored `tools/bob-bim/bin/` and `tools/bob-bim/.venv/` directories.

## Make and exchange a model

Start with the [pavilion script](examples/pavilion.pipe) and its [BIM metadata](examples/pavilion.json). Put a literal `units("m")` at the start of new scripts. Bob uses Z up. This example works without any home downloads.

```bash
work=$(mktemp -d)
bob eval --scene --out "$work/pavilion.glb" --render "$work/pavilion.png" tools/bob-bim/examples/pavilion.pipe
bob bim export tools/bob-bim/examples/pavilion.pipe -o "$work/pavilion.ifc"
bob bim validate "$work/pavilion.ifc"
bob bim inspect "$work/pavilion.ifc" --class IfcWall --elements
```

Export uses an adjacent JSON file with the script's stem. Use `--manifest PATH` to override it. Keys under `parts` must match the evaluated Bob names. The following metadata describes a script with a part called `south_wall`.

```json
{
  "project": "Study",
  "building": "Guest house",
  "storeys": {"Ground": 0, "Upper": 3.2},
  "parts": {
    "south_wall": {
      "class": "IfcWall",
      "name": "South wall",
      "storey": "Ground",
      "color": [0.72, 0.65, 0.50],
      "psets": {"Design": {"Finish": "Limestone"}}
    }
  }
}
```

An omitted class becomes `IfcBuildingElementProxy`. Storeys use metre elevations. A missing storey selection uses the first listed storey. Preserve existing `guid` fields with the same elements. New parts get new IDs when exported. Keep the output IFC or import it before another editing cycle to retain newly assigned IDs.

## Open an existing home

Install Git LFS and run `git lfs pull` to retrieve the models. This example uses Atrium 01 and writes to a new review directory.

```bash
src=homes/atrium-01/model/atrium-01.ifc
work=$(mktemp -d)
bob bim inspect "$src" --class IfcSlab --elements
bob bim import "$src" -o "$work/house" --fast
bob bim plan "$work/house/scene.pipe" --z 1.2 -o "$work/ground.svg"
bob bim takeoff "$src" --class IfcSlab --csv "$work/slabs.csv"
bob bim clash "$src" --left IfcWall --right IfcWindow --tolerance 0.002
```

Look in `$work/house` for the Bob scene, a JSON manifest, linked meshes, GLB, and the preview PNG. The import reopens the GLB through Bob and compares every part's name and bounds with the IFC tessellation in world metres. Read `report.json` for counts and `diagnostics.json` for warnings and open or non-manifold parts. Preserve relative paths when moving the scene. Run Bob from the folder containing the script for relative mesh paths.

```bash
(cd "$work/house" && bob eval --scene --render study.png --spp 16 --size 1200x750 scene.pipe)
```

`--fast` uses Bob's rasterizer. `--render` on import uses path tracing. The direct `bob eval` command can overwrite outputs, so choose new filenames. BIM operations refuse to replace existing files and directories.

## Edit an IFC object directly

Use the original IFC for a property-only revision. This path preserves its existing geometry and other relationships. For example, in the Homes checkout the first enclosed floor of Atrium 01 can be inspected and given a review property on a scratch copy.

```bash
src=homes/atrium-01/model/atrium-01.ifc
work=$(mktemp -d)
id='2ewFWqTfbCP82SEVh5rEIX'
bob bim inspect "$src" --guid "$id"
bob bim edit "$src" --guid "$id" --properties '{"Review":{"Status":"Checked"}}' -o "$work/edited.ifc"
bob bim validate "$work/edited.ifc"
```

Use `--name` to rename an element or `--storey` to reassign containment without moving the element. Storeys accept exact names or IDs. Use single quotes around GlobalIds that contain dollar signs.

## What to verify

- Import works with the represented physical elements of a single site and building. It converts axis-aligned cuboids into editable Bob boxes and other elements into linked OBJ surfaces. Existing `.blend` files and Python scene generators are outside this workflow. A home's IFC can omit furniture or landscaping present in its presentation images.
- Export rebuilds an IFC4 mesh model. It carries element classes, IDs, names, storeys, direct scalar properties and a representative colour and transparency per part. Advanced constraints, parametric history, mapped instances, type inheritance, complex property values, material layers, void relationships, georeferencing and full authoring history can be lost. Keep the original IFC.
- Validation checks parser and schema errors. Geometry, visual quality, design intent and building regulations require separate review.
- Plans show geometry intersecting an absolute horizontal plane at a specified elevation in metres, on an A3 sheet. The arrow marks model axes. There are no inferred door swings, survey bearings or permit annotations.
- Takeoffs sum per-element XY projections and include overlaps. They show volume only for closed convex meshes within the 1,024-face check. Missing coverage yields a null total volume. Read the CSV for more than 50 rows.
- Clash detection flags mesh intersections for review. Intentional joints can intersect. Check coverage and skipped objects before interpreting an empty result.

## Run the checks

The first command tests the extension against the pavilion and temporary IFC fixtures. The second imports each home's IFC, compares element counts with the recorded validation and checks the reopened GLB bounds. It requires the full IFC files from Git LFS.

```bash
tools/bob-bim/.venv/bin/python -m unittest discover -s tools/bob-bim/tests -v
tools/bob-bim/.venv/bin/python tools/bob-bim/tests/collection.py
```

See [licensing and attribution](../../LICENSE.md) for the code and home designs.
