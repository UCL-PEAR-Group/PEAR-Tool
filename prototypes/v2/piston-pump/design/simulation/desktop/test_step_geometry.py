"""Optional CAD regression. The reader processes actual STEP files, never mock meshes."""
from importlib.util import find_spec
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import cad
import run
from .step_geometry import read_step


@unittest.skipUnless(find_spec("cadquery"), "Requires pear.py setup --cad")
class StepGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import cadquery as cq
        cls.cq = cq

    def setUp(self):
        tmp = TemporaryDirectory(prefix="PEAR STEP ")
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"part.stp"

    def export(self, shape):
        self.cq.exporters.export(shape, str(self.path), exportType="STEP")
        (item, solid), = read_step(self.path)
        self.assertIsInstance(solid, self.cq.Solid)
        json.dumps(item, allow_nan=False)
        return item

    def test_native_pump_ports_grooves_and_blank(self):
        case = json.loads((run.HERE/"example.json").read_bytes())
        features = json.loads((run.HERE/"features.json").read_bytes())
        cad.build(case, features, self.path.parent)
        bodies = read_step(self.path.parent/"pump.step")
        self.assertEqual([part["id"] for part, _ in bodies], [1, 2, 3, 4, 5])
        parts = {p["name"].split()[-1]: p for p, _ in bodies}
        self.assertEqual(parts["barrel"]["bores"][0]["diameter_mm"], 80)
        self.assertTrue(parts["barrel"]["turning"]["Z"]["coaxial"])
        self.assertEqual(parts["rod"]["diameters_mm"][2], 8)
        self.assertEqual(parts["plunger"]["turning"]["Z"]["outer_diameters_mm"], [76.7, 79.7])
        lands = parts["plunger"]["turning"]["Z"]["outer_lands"]
        self.assertEqual([w["diameter_mm"] for w in lands], [79.7, 76.7, 79.7, 76.7, 79.7])
        for groove in lands[1::2]:
            self.assertAlmostEqual(groove["length_mm"], features["groove_width_mm"])
        cap = parts["cap"]
        self.assertEqual(cap["diameters_mm"][2], 90)
        self.assertFalse(cap["turning"]["Z"]["coaxial"])
        self.assertEqual(cap["turning"]["Z"]["non_axial_faces"], 2)
        self.assertEqual(sorted(b["centre_mm"][0] for b in cap["bores"]), [-20, 20])
        for b in cap["bores"]:
            self.assertEqual((b["axis"], b["kind"], b["diameter_mm"], b["length_mm"]),
                             ("Z", "through", 12, 8))
        self.assertEqual(sorted(b["diameter_mm"] for b in parts["rear"]["bores"]), [8.5, 12, 12])
        self.assertAlmostEqual(cap["volume_mm3"], math.pi*(45**2-2*6**2)*8, places=6)

    def test_placed_instances_and_part_limit(self):
        cq = self.cq
        pin = cq.Solid.makeCylinder(4, 25)
        assembly = cq.Assembly(name="fixture")
        assembly.add(pin, name="upright")
        assembly.add(pin, name="side", loc=cq.Location((70, 1, 5), (0, 1, 0), 90))
        assembly.export(str(self.path), exportType="STEP")
        (first, _), (second, _) = read_step(self.path, max_parts=2)
        self.assertTrue(first["turning"]["Z"]["coaxial"])
        self.assertTrue(second["turning"]["X"]["coaxial"])
        self.assertAlmostEqual(second["diameters_mm"][0], 8)
        self.assertAlmostEqual(second["turning"]["X"]["centre_mm"][0], 82.5)
        self.assertAlmostEqual(second["min_mm"][0], 70)
        self.assertAlmostEqual(second["area_mm2"], 2*math.pi*4*(25+4), places=6)
        with self.assertRaisesRegex(ValueError, "more than 1"):
            read_step(self.path, max_parts=1)

    def test_non_millimetre_source(self):
        self.export(self.cq.Solid.makeBox(1, 2, 3))
        raw = self.path.read_bytes()
        declared = b"SI_UNIT(.MILLI.,.METRE.)"
        self.assertIn(declared, raw)
        self.path.write_bytes(raw.replace(declared, b"SI_UNIT($,.METRE.)"))
        item, _ = read_step(self.path)[0]
        self.assertIn("metre", item["source_units"])
        for n, d in enumerate(item["size_mm"], 1):
            self.assertAlmostEqual(d, n*1000)
        self.assertAlmostEqual(item["volume_mm3"]/1e9, 6)

    def test_blind_side_bore_and_stepped_bore(self):
        cq = self.cq
        block = cq.Solid.makeBox(40, 30, 20)
        block = block.cut(cq.Solid.makeCylinder(3, 12, (10, 0, 10), (0, 1, 0)))
        block = block.cut(cq.Solid.makeCylinder(5, 20, (30, 15, 0)))
        block = block.cut(cq.Solid.makeCylinder(7, 3, (30, 15, 0)))
        part = self.export(block)
        holes = {h["diameter_mm"]: h for h in part["bores"]}
        self.assertEqual((holes[6]["kind"], holes[6]["axis"], holes[6]["length_mm"]), ("blind", "Y", 12))
        self.assertEqual((holes[10]["kind"], holes[14]["kind"]), ("unknown", "unknown"))
        self.assertEqual(part["diameters_mm"][2], 50)
        self.assertTrue(part["turning"]["Z"]["box_fallback"])

    def test_tilt_and_interrupted_walls_require_review(self):
        cylinder = self.cq.Solid.makeCylinder
        tube = cylinder(10, 20).cut(cylinder(6, 20))
        tilted = self.export(tube.rotate((0, 0, 0), (0, 1, 0), 37))
        self.assertEqual(tilted["bores"][0]["axis"], "inclined")
        self.assertEqual(tilted["bores"][0]["kind"], "unknown")
        self.assertFalse(any(t["coaxial"] for t in tilted["turning"].values()))
        cross = self.export(cylinder(10, 20).cut(cylinder(2, 40, (-20, 0, 10), (1, 0, 0))))
        self.assertGreater(cross["partial_cylinders"], 0)
        self.assertGreater(cross["turning"]["Z"]["non_axial_faces"], 0)
        self.assertFalse(cross["bores"])

    def test_concentric_chamfer_and_fillet(self):
        for finish in ("chamfer", "fillet"):
            with self.subTest(finish=finish):
                disc = self.cq.Workplane("XY").circle(20).extrude(16).edges()
                part = self.export(getattr(disc, finish)(1))
                self.assertAlmostEqual(part["diameters_mm"][2], 40)
                self.assertTrue(part["turning"]["Z"]["coaxial"])
                self.assertEqual(part["complex_faces"], 2)

    def test_split_cylindrical_faces_count_once(self):
        cq = self.cq

        def ring(radius):
            arcs = [cq.Edge.makeCircle(radius, (0, 0, 0), (0, 0, 1), a, a+180) for a in (0, 180)]
            return cq.Wire.assembleEdges(arcs)

        tube = cq.Solid.extrudeLinear(ring(10), [ring(5)], (0, 0, 20))
        part = self.export(tube)
        self.assertEqual(part["face_count"], 6)
        self.assertEqual([b["diameter_mm"] for b in part["bores"]], [10])
        self.assertEqual(part["partial_cylinders"], 0)
        self.assertTrue(part["turning"]["Z"]["coaxial"])

    def test_bad_inputs_and_loose_geometry(self):
        for data in (b"", b"not a CAD file"):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                read_step(self.path)
        box = self.cq.Solid.makeBox(4, 8, 12)
        loose = box.Faces()[0].translate((10, 0, 0))
        with self.assertRaisesRegex(ValueError, "closed solids"):
            self.export(self.cq.Compound.makeCompound([box, loose]))
