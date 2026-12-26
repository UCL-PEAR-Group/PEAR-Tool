"""Feature evidence from real STEP solids, with no drawing assumptions."""
from copy import deepcopy
from importlib.util import find_spec
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import step_features
from .step_geometry import read_step


@unittest.skipUnless(find_spec("cadquery"), "Requires pear.py setup --cad")
class StepFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import cadquery as cq
        cls.cq = cq

    def setUp(self):
        tmp = TemporaryDirectory(prefix="PEAR feature tests ")
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"fixture.step"

    def measure(self, shape):
        self.cq.exporters.export(shape, str(self.path), exportType="STEP")
        (self.part, solid), = read_step(self.path)
        raw = deepcopy(self.part)
        result = step_features.measure(solid, self.part)
        self.assertEqual(raw, self.part)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        return result

    def block(self):
        return self.cq.Workplane("XY").box(60, 40, 20).faces(">Z").workplane()

    def test_counterbore_and_repeated_read(self):
        shape = self.block().pushPoints([(-12, 0), (12, 0)]).cboreHole(6, 12, 4)
        result = self.measure(shape)
        self.assertEqual(len(result["recesses"]), 2)
        self.assertFalse(result["truncated"])
        for seat in result["recesses"]:
            self.assertEqual((seat["kind"], seat["axis"], seat["entry"]), ("counterbore", "Z", "+Z"))
            self.assertIsNone(seat["angle_deg"])
            self.assertAlmostEqual(seat["pilot_mm"], 6)
            self.assertAlmostEqual(seat["diameter_mm"], 12)
            self.assertAlmostEqual(seat["depth_mm"], 4)
            self.assertAlmostEqual(seat["centre_mm"][2], 6)
            self.assertAlmostEqual(seat["mouth_mm"][2], 10)
            for key, d in (("bore", 6), ("outer_bore", 12)):
                bore = self.part["bores"][seat[key]-1]
                self.assertAlmostEqual(bore["diameter_mm"], d)
                self.assertAlmostEqual(bore["centre_mm"][0], seat["centre_mm"][0])
        (raw, solid), = read_step(self.path)
        self.assertEqual(step_features.measure(solid, raw), result)

    def test_included_angle_and_placed_mouth(self):
        # A chamfer and a countersink can have the same conical geometry.
        for angle, rotation, axis, entry in ((82, 0, "Z", "+Z"), (90, 90, "Y", "-Y"),
                                             (100, 35, "inclined", "inclined")):
            with self.subTest(angle=angle):
                shape = self.block().cskHole(5, 11, angle).rotate((0, 0, 0), (1, 0, 0), rotation)
                result = self.measure(shape.translate((20, 30, 40)))
                seat, = result["recesses"]
                self.assertEqual((seat["kind"], seat["axis"], seat["entry"]), ("countersink", axis, entry))
                self.assertIsNone(seat["outer_bore"])
                self.assertAlmostEqual(seat["angle_deg"], angle)
                self.assertAlmostEqual(seat["pilot_mm"], 5)
                self.assertAlmostEqual(seat["diameter_mm"], 11)
                self.assertAlmostEqual(seat["depth_mm"], 3/math.tan(math.radians(angle/2)))
                self.assertAlmostEqual(seat["mouth_mm"][1], 30-10*math.sin(math.radians(rotation)))
                self.assertAlmostEqual(seat["mouth_mm"][2], 40+10*math.cos(math.radians(rotation)))

    def test_intermediate_step_and_tilted_counterbore(self):
        cylinder = self.cq.Solid.makeCylinder
        block = self.cq.Solid.makeBox(50, 40, 20, (-25, -20, 0))
        shape = block.cut(cylinder(3, 20), cylinder(5, 8), cylinder(7, 3))
        result = self.measure(shape.rotate((0, 0, 0), (1, 0, 0), 37))
        sites = {f["kind"]: f for f in result["recesses"]}
        self.assertEqual(set(sites), {"step", "counterbore"})
        self.assertEqual(sites["step"]["outer_bore"], sites["counterbore"]["bore"])
        self.assertEqual(sites["counterbore"]["entry"], "inclined")
        for kind, size, depth in (("step", 10, 5), ("counterbore", 14, 3)):
            self.assertAlmostEqual(sites[kind]["diameter_mm"], size)
            self.assertAlmostEqual(sites[kind]["depth_mm"], depth)

    def test_split_walls_and_conical_halves_count_once(self):
        cq = self.cq

        def ring(radius, z):
            arcs = [cq.Edge.makeCircle(radius, (0, 0, z), (0, 0, 1), a, a+180) for a in (0, 180)]
            return cq.Wire.assembleEdges(arcs)

        lower = cq.Solid.extrudeLinear(ring(10, 0), [ring(3, 0)], (0, 0, 12))
        upper = cq.Solid.extrudeLinear(ring(10, 12), [ring(5, 12)], (0, 0, 4))
        recess, = self.measure(lower.fuse(upper))["recesses"]
        self.assertEqual(recess["kind"], "counterbore")
        self.assertAlmostEqual(recess["depth_mm"], 4)
        cone = cq.Solid.makeLoft([ring(3, 0), ring(5, 3)], ruled=True)
        pilot = cq.Solid.extrudeLinear(ring(3, -4), [], (0, 0, 4))
        block = cq.Solid.makeBox(24, 24, 7, (-12, -12, -4))
        recess, = self.measure(block.cut(pilot.fuse(cone)))["recesses"]
        self.assertEqual(self.part["complex_faces"], 2)
        self.assertEqual(recess["kind"], "countersink")
        self.assertAlmostEqual(recess["angle_deg"], 2*math.degrees(math.atan2(2, 3)))

    def test_internal_corner_and_bounded_output(self):
        pocket = self.block().sketch().rect(30, 18).vertices().fillet(2).finalize().cutBlind(-7)
        result = self.measure(pocket)
        self.assertFalse(result["recesses"])
        self.assertEqual(len(result["corners"]), 4)
        for corner in result["corners"]:
            self.assertEqual(corner["axis"], "Z")
            self.assertAlmostEqual(corner["radius_mm"], 2)
            self.assertAlmostEqual(corner["length_mm"], 7)
            self.assertAlmostEqual(corner["sweep_deg"], 90)
        with patch.object(step_features, "MAX_FEATURES", 2):
            for _ in range(2):
                (part, solid), = read_step(self.path)
                subset = step_features.measure(solid, part)
                self.assertTrue(subset["truncated"])
                self.assertEqual(subset["corners"], result["corners"][:2])

    def test_cross_holes_outer_rounds_and_blind_features(self):
        cylinder = self.cq.Solid.makeCylinder
        cone = self.cq.Solid.makeCone
        block = self.cq.Solid.makeBox(50, 40, 20, (-25, -20, 0))
        fixtures = {
            "separated": block.cut(cylinder(5, 4), cylinder(3, 7, (0, 0, 13))),
            "offset": block.cut(cylinder(6, 4), cylinder(3, 20, (1, 0, 0))),
            "drill point": block.cut(cylinder(4, 8), cone(4, 0, 3, (0, 0, 8))),
            "hidden taper": block.cut(cylinder(3, 20), cone(5, 3, 2, (0, 0, 8)), cylinder(5, 8)),
            "interrupted": cylinder(10, 20).cut(cylinder(4, 40, (-20, 0, 10), (1, 0, 0))),
            "external": self.cq.Workplane("XY").box(40, 25, 12).edges("|Z").fillet(3),
            "full hole": self.block().hole(6),
        }
        for name, shape in fixtures.items():
            with self.subTest(shape=name):
                result = self.measure(shape)
                self.assertEqual(result, dict(corners=[], recesses=[], truncated=False))
