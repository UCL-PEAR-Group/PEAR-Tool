"""Known straight entry paths in actual STEP solids."""
from copy import deepcopy
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import step_access
from .step_geometry import read_step


@unittest.skipUnless(find_spec("cadquery"), "Requires pear.py setup --cad")
class StepAccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import cadquery as cq
        cls.cq = cq

    def setUp(self):
        tmp = TemporaryDirectory(prefix="PEAR entry tests ")
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"fixture.step"

    def inspect(self, shape):
        self.cq.exporters.export(shape, str(self.path), exportType="STEP")
        (self.part, self.solid), = read_step(self.path)
        before = deepcopy(self.part)
        result = step_access.measure(self.solid, self.part)
        self.assertEqual(self.part, before)
        self.assertFalse(result["truncated"])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual(len(result["bores"]), len(self.part["bores"]))
        return result["bores"]

    def block(self):
        return self.cq.Workplane("XY").box(60, 40, 20).faces(">Z").workplane()

    def check(self, row, entry, expected, distance):
        self.assertEqual(row[entry]["state"], expected, row[entry])
        self.assertAlmostEqual(row[entry]["setback_mm"], distance)
        self.assertTrue(row[entry]["detail"])

    def test_through_and_blind_in_placed_parts(self):
        through, = self.inspect(self.block().hole(6).translate((5, 30, -3)))
        for direction in ("+Z", "-Z"):
            self.check(through, direction, "open", 0)
        for axis, angle, front in (((0, 1, 0), 90, "+X"), ((1, 0, 0), 90, "-Y"),
                                   ((1, 0, 0), 180, "-Z")):
            with self.subTest(front=front):
                shape = self.block().hole(6, 7).rotate((0, 0, 0), axis, angle)
                row, = self.inspect(shape.translate((120, -13, 570)))
                self.check(row, front, "open", 0)
                opposite = ("+" if front[0] == "-" else "-")+front[1]
                self.check(row, opposite, "obstructed", 13)

    def test_counterbore_requires_larger_entry(self):
        rows = self.inspect(self.block().cboreHole(6, 12, 4))
        by_diameter = {round(b["diameter_mm"]): r for b, r in zip(self.part["bores"], rows)}
        self.check(by_diameter[6], "+Z", "open", 4)
        self.check(by_diameter[6], "-Z", "open", 0)
        self.check(by_diameter[12], "+Z", "open", 0)
        self.check(by_diameter[12], "-Z", "obstructed", 16)
        self.assertEqual(step_access.measure(self.solid, self.part)["bores"], rows)

    def test_cone_and_isolated_cavity(self):
        row, = self.inspect(self.block().cskHole(5, 11, 90))
        self.check(row, "+Z", "open", 3)
        self.check(row, "-Z", "open", 0)
        box = self.cq.Solid.makeBox(30, 30, 20, (-15, -15, 0))
        row, = self.inspect(box.cut(self.cq.Solid.makeCylinder(3, 7, (0, 0, 4))))
        self.check(row, "+Z", "obstructed", 9)
        self.check(row, "-Z", "obstructed", 4)

    def test_rib_overhang_off_centre_and_clear_ledge(self):
        # Top lip stops 2.5 mm from the bore axis, so a centre ray misses it.
        box = self.cq.Solid.makeBox
        base = box(40, 30, 8, (-20, -15, 0)).cut(self.cq.Solid.makeCylinder(3, 8))
        ledge = base.fuse(box(5, 30, 12, (15, -15, 8)))
        row, = self.inspect(ledge)
        self.check(row, "+Z", "open", 12)
        roof = ledge.fuse(box(12.5, 30, 3, (2.5, -15, 17)))
        row, = self.inspect(roof)
        self.check(row, "+Z", "obstructed", 12)
        self.check(row, "-Z", "open", 0)

    def test_unremoved_boss_inside_annular_pocket(self):
        ring = self.block().circle(6).circle(3).cutBlind(-5)
        row, = self.inspect(ring)
        self.check(row, "+Z", "obstructed", 0)
        self.check(row, "-Z", "obstructed", 15)

    def test_common_volume_excludes_contact(self):
        box = self.cq.Solid.makeBox(10, 10, 10)
        a, b = box.translate((10, 0, 0)), box.translate((8, 2, 5))
        self.assertEqual(step_access.common_volume(box, a), 0)
        self.assertAlmostEqual(step_access.common_volume(box, b), 2*8*5)

    def test_tilt_budget_and_kernel_errors(self):
        row, = self.inspect(self.block().hole(6).rotate((0, 0, 0), (1, 0, 0), 25))
        self.assertEqual(row, {})
        self.inspect(self.block().hole(6))
        with patch.object(step_access, "MAX_SWEEPS", 1):
            result = step_access.measure(self.solid, self.part)
            self.assertTrue(result["truncated"])
            self.check(result["bores"][0], "+Z", "open", 0)
            self.check(result["bores"][0], "-Z", "unknown", 0)
        with patch.object(step_access, "common_volume", side_effect=[ValueError("warning"), RuntimeError("kernel")]):
            row, = step_access.measure(self.solid, self.part)["bores"]
            self.check(row, "+Z", "unknown", 0)
            self.check(row, "-Z", "unknown", 0)
