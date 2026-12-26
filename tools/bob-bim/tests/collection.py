"""Check every Homes IFC against Bob. Print JSON only after successful verification."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
HOMES = ROOT.parents[1] / 'homes'


def edges(file):
    """Count boundaries independently in the IFC tessellation supplied to Bob."""
    counts = Counter()
    signatures = Counter()
    for line in file.read_text().splitlines():
        if line.startswith("f "):
            tri = tuple(map(int, line.split()[1:]))
            signatures[tuple(sorted(tri))] += 1
            counts.update(tuple(sorted((tri[i-1],tri[i]))) for i in range(3))
    return {"boundary": sum(n == 1 for n in counts.values()),
            "nonmanifold": sum(n > 2 for n in counts.values()),
            "duplicate_triangles": sum(n-1 for n in signatures.values())}


def verify(f):
    with TemporaryDirectory() as tmp:
        out = Path(tmp)/"bundle"
        proc = subprocess.run([ROOT/"commands/bob", "bim", "import", f, "-o", out],
                              check=True, stdout=subprocess.PIPE, text=True)
        report = json.loads(proc.stdout)
        data = json.loads((out/"scene.json").read_text())
        expected = json.loads((f.parent/"ifc-validation.json").read_text())
        if report["class_counts"] != expected["counts"] or report["elements"] != report["bounds_checked"]:
            raise ValueError(f"{f.stem}: incomplete import")
        report.pop("directory")
        report.pop("warning_sample")
        diag = json.loads((out/"diagnostics.json").read_text())
        issues = []
        for name in diag["open_or_nonmanifold"]:
            info = data["parts"][name]
            issues.append({"part": name, "name": info["name"], "guid": info["guid"],
                           "class": info["class"], "input_edges": edges(out/"meshes"/(name+".obj"))})
        report.update(source_sha256=data["source_sha256"], topology=issues, messages=diag["warnings"])
        return report


if __name__ == "__main__":
    result = {}
    for manifest in sorted(HOMES.glob("*/project.json")):
        outputs = json.loads(manifest.read_text())["deliverables"]
        files = [manifest.parent / v for v in outputs.values()
                 if isinstance(v, str) and v.lower().endswith(".ifc")]
        if len(files) != 1 or not files[0].is_file():
            raise SystemExit(f"Expected one available IFC deliverable for {manifest.parent.name}")
        file = files[0]
        print("Checking",file.stem,file=sys.stderr,flush=True)
        result[manifest.parent.name] = verify(file)
    if not result:
        raise SystemExit("No models found")
    print(json.dumps(result,indent=2))
