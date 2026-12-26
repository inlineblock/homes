"""Bob BIM command line. All commands except help return JSON."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def parser():
    cli = argparse.ArgumentParser(prog="bob bim", description="Model, inspect and exchange buildings with Bob and IFC4.")
    commands = cli.add_subparsers(dest="command", required=True)

    def sub(name, desc, *, scene=False, out=None, select=False):
        cmd = commands.add_parser(name, help=desc, description=desc)
        cmd.add_argument("file", metavar="scene.pipe" if scene else "model.ifc")
        if out:
            cmd.add_argument("-o", "--out", metavar=out, required=True, help="New destination, never overwrite")
        if select:
            cmd.add_argument("--class", dest="ifc_class", help="IFC entity class, including subtypes")
            cmd.add_argument("--storey", help="Exact name or GlobalId")
        return cmd

    get = sub("inspect", "Read project, storeys, classes and properties", select=True)
    get.add_argument("--guid", help="Report one object and its property sets")
    get.add_argument("--elements", action="store_true", help="List matching GlobalIds, names and storeys")
    sub("validate", "Check IFC schema and parser errors, exit 1 on invalid IFC")
    imp = sub("import", "Create a Bob scene, BIM manifest, GLB and verification report", out="NEW_DIR", select=True)
    imp.add_argument("--guid", help="Isolate one element")
    imp.add_argument("--render", action="store_true", help="Also generate preview.png")
    imp.add_argument("--fast", action="store_true", help="Render a quick rasterized preview")
    imp.add_argument("--size", default="960x600", help="Pixel dimensions, e.g. 960x600")
    imp.add_argument("--spp", default=8, type=int, help="Path tracing samples per pixel")
    emit = sub("export", "Evaluate all Bob parts and export a classified IFC4 model", scene=True, out="NEW.ifc")
    emit.add_argument("--manifest", help="Override the adjacent .json part metadata")
    edit = sub("edit", "Edit an IFC object by GlobalId in a new IFC file", out="NEW.ifc")
    edit.add_argument("--guid", required=True)
    edit.add_argument("--name", help="New element name")
    edit.add_argument("--storey", help="Reassign containment, keeping world position")
    edit.add_argument("--properties", type=json.loads, help='JSON, e.g. {"Finish":{"Code":"A1"}}')
    take = sub("takeoff", "Measure represented IFC elements, optionally write all rows", select=True)
    take.add_argument("--csv", dest="csv_out", metavar="NEW.csv")
    clash = sub("clash", "Report candidate IFC mesh intersections")
    clash.add_argument("--left", required=True, help="First IFC class")
    clash.add_argument("--right", required=True, help="Second IFC class")
    clash.add_argument("--storey")
    clash.add_argument("--tolerance", type=float, default=.002, help="Intersection tolerance in metres")
    clash.add_argument("--limit", type=int, default=100, help="Maximum pairs to list, 1–1000")
    plan = sub("plan", "Cut Bob geometry into a scaled A3 SVG drawing", scene=True, out="NEW.svg")
    plan.add_argument("--z", type=float, default=1.2, help="Absolute cut elevation in metres")
    return cli


def main():
    args = vars(parser().parse_args())
    command, path = args.pop("command"), args.pop("file")
    from bob_bim.model import inspect_model, validate_model, edit_model
    from bob_bim.importer import import_ifc
    from bob_bim.exporter import export_ifc
    from bob_bim.quantities import takeoff, clashes
    from bob_bim.plan import draw_plan
    action = {"inspect":inspect_model, "validate":validate_model, "edit":edit_model,
              "import":import_ifc, "export":export_ifc, "takeoff":takeoff,
              "clash":clashes, "plan":draw_plan}[command]
    if args.get("fast"):
        args["render"] = True
    try:
        result = action(path, **args)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, IndexError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(json.dumps({"error":str(error)}), file=sys.stderr)
        return 2
    return int(result.get("valid") is False)


if __name__ == "__main__":
    raise SystemExit(main())
