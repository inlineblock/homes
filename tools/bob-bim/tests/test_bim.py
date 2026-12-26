"""Black-box tests of Bob, IFC exchange, geometric queries and refusal to overwrite."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from xml.etree import ElementTree

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[1]
BOB = ROOT / "commands/bob"
SCRIPT = ROOT / "examples/pavilion.pipe"


def run(*args, fail=False):
    result = subprocess.run([BOB, "bim", *args], capture_output=True, text=True, timeout=120)
    if fail:
        if not result.returncode:
            raise AssertionError("Expected failure")
        return json.loads(result.stderr)["error"]
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


class TestBim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        cls.model = cls.work / "court.ifc"
        cls.report = run("export", SCRIPT, "-o", cls.model)

    def test_export(self):
        self.assertEqual(self.report["elements"], 18)
        self.assertEqual(self.report["classes"]["IfcWall"], 4)
        self.assertTrue(run("validate", self.model)["valid"])

    def test_roundtrip(self):
        scene = self.work / "bundle"
        info = run("import", self.model, "-o", scene, "--fast", "--size", "320x200")
        self.assertEqual(info["bounds_checked"], 18)
        self.assertTrue(info["native_boxes"] and info["mesh_parts"])
        self.assertEqual((scene/"scene.glb").read_bytes()[:4], b"glTF")
        with Image.open(scene/"preview.png") as im:
            self.assertEqual(im.size, (320,200))
            self.assertGreater(max(ImageStat.Stat(im.convert("RGB")).stddev), 10)
        copy = self.work / "copy.ifc"
        run("export", scene/"scene.pipe", "-o", copy)
        def elements(f):
            data = run("inspect", f, "--class", "IfcElement", "--elements")
            return {e["guid"]: (e["name"],e["class"],e["storey_guid"]) for e in data["elements"]}
        self.assertEqual(elements(self.model), elements(copy))
        self.assertTrue(run("validate", copy)["valid"])

    def test_edit(self):
        original = hashlib.sha256(self.model.read_bytes()).digest()
        slabs = run("inspect", self.model, "--class", "IfcSlab", "--storey", "Ground", "--elements")
        guid = next(e["guid"] for e in slabs["elements"] if e["name"] == "Raised terrace")
        edited = self.work / "edited.ifc"
        run("edit", self.model, "-o", edited, "--guid", guid, "--name", "Court floor",
            "--properties", '{"Pavilion_Design":{"Finish":"Limestone"}}')
        saved = run("inspect", edited, "--guid", guid)["elements"][0]
        self.assertEqual(saved["name"], "Court floor")
        props = saved["properties"]["Pavilion_Design"]
        self.assertEqual((props["Finish"],props["ThicknessMetres"]), ("Limestone",.3))
        self.assertEqual(hashlib.sha256(self.model.read_bytes()).digest(), original)

    def test_takeoff(self):
        path = self.work / "slabs.csv"
        data = run("takeoff", self.model, "--class", "IfcSlab", "--csv", path)
        self.assertAlmostEqual(data["volume_m3"], 12.072, places=4)
        self.assertAlmostEqual(data["footprint_m2"], 41.48, places=4)
        with path.open() as f:
            self.assertEqual(len(list(csv.DictReader(f))),2)

    def test_clash(self):
        scene = self.work / "solids.pipe"
        scene.write_text('units("m")\na=box(1)\nb=box(1,at=(0.62,0.2,0.1))\n')
        model = self.work / "overlap.ifc"
        run("export", scene, "-o", model)
        hits = run("clash", model, "--left", "IfcElement", "--right", "IfcElement")
        self.assertTrue(hits["complete"])
        self.assertEqual(hits["count"], 1)
        self.assertGreater(hits["pairs"][0]["distance_m"], 0)

    def test_plan(self):
        path = self.work / "plan.svg"
        data = run("plan", SCRIPT, "-o", path)
        self.assertEqual(data["parts_cut"],10)
        self.assertGreater(len(ElementTree.parse(path).findall(".//{*}path")), 10)

    def test_no_overwrite(self):
        before = self.model.read_bytes()
        self.assertIn("replace",run("export", SCRIPT, "-o", self.model, fail=True))
        self.assertEqual(self.model.read_bytes(),before)
        run("import", self.model, "-o", self.work, fail=True)

    def test_invalid_input(self):
        message = run("import", self.model, "--class", "IfcNotAClass", "-o", self.work/"bad", fail=True)
        self.assertTrue(message)
        self.assertFalse((self.work/"bad").exists())
        run("plan", SCRIPT, "--z", "40", "-o", self.work/"empty.svg", fail=True)
