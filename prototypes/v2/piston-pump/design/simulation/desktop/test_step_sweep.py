"""Axial sweep regressions using placed STEP solids, including contact cases."""
from copy import deepcopy
from importlib.util import find_spec
import json
from math import pi
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import step_sweep
from .step_geometry import read_step


def box(lo, hi):
    return dict(min_mm=lo, max_mm=hi)


@unittest.skipUnless(find_spec("cadquery"), "Requires pear.py setup --cad")
class StepSweep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import cadquery as cq
        cls.cq = cq
        cls.tool = dict(diameter=6, flute=12, shank=5, projection=24, holder=25, holder_length=18)
        cls.block = cq.Solid.makeBox(30, 30, 20, (-15, -15, 0))
        cls.through = cls.block.cut(cq.Solid.makeCylinder(3, 20))
        cls.part, cls.bore = cls.roundtrip(cls.through)

    @classmethod
    def roundtrip(cls, shape):
        with TemporaryDirectory(prefix="PEAR sweep ") as folder:
            path = Path(folder)/"test.step"
            cls.cq.exporters.export(shape, str(path), exportType="STEP")
            (part, solid), = read_step(path)
            bore, = part["bores"]
            return solid, bore

    def sweep(self, entry="+Z", fixture=None, body=None, **changes):
        solid, bore = body or (self.part, self.bore)
        tool = self.tool | changes
        before = deepcopy((bore, tool, fixture))
        result = step_sweep.check(solid, bore, entry, tool, fixture)
        self.assertEqual((bore, tool, fixture), before)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        return result

    def pair(self, result, component, target="part"):
        pair, = [c for c in result["checks"] if c["component"] == component and c["target"] == target]
        return pair

    def test_full_land_and_annular_overlap(self):
        for entry in ("+Z", "-Z"):
            self.assertEqual(self.sweep(entry)["state"], "clear")
            result = self.sweep(entry, diameter=7, shank=8, projection=18)
            self.assertEqual(result["state"], "conflict")
            for name, radius, length in (("cutter", 3.5, 20), ("shank", 4, 8), ("holder", 12.5, 2)):
                pair = self.pair(result, name)
                self.assertEqual(pair["state"], "conflict")
                self.assertAlmostEqual(pair["volume_mm3"], pi * (radius**2 - 3**2) * length)
            flush = self.sweep(entry, flute=24)
            self.assertEqual([c["component"] for c in flush["checks"]], ["cutter", "holder"])

    def test_placed_blind_floor_and_wrong_side(self):
        shape = self.block.cut(self.cq.Solid.makeCylinder(3, 8, (0, 0, 12)))
        for rotation, side, opposite in ((0, "+Z", "-Z"), (90, "-Y", "+Y"), (-90, "+Y", "-Y")):
            body = self.roundtrip(shape.rotate((0,0,0), (1,0,0), rotation).translate((20, -10, 7)))
            self.assertEqual(self.sweep(side, body=body)["state"], "clear")
            clash = self.sweep(opposite, body=body)
            self.assertEqual(clash["state"], "conflict")
            self.assertAlmostEqual(self.pair(clash, "cutter")["volume_mm3"], pi*3**2 * 12)

    def test_holder_catches_raised_ledge(self):
        # Flute reaches the face. The holder would be clear on a flat plate
        # but reaches the ledge, which sits outside the cutting diameter.
        ledge = self.cq.Solid.makeBox(5, 10, 10, (8, -5, 20))
        shape = self.through.fuse(ledge)
        body = self.roundtrip(shape.rotate((0, 0, 0), (0, 1, 0), 90))
        result = self.sweep("+X", body=body)
        self.assertEqual(result["state"], "conflict")
        self.assertEqual(self.pair(result, "holder")["state"], "conflict")
        self.assertEqual(self.pair(result, "cutter")["state"], "clear")
        self.assertEqual(self.sweep("+X", body=body, projection=31)["state"], "clear")
        self.assertEqual(self.sweep("+X", body=body, holder=15)["state"], "clear")
        self.assertEqual(self.sweep("-X", body=body)["state"], "clear")

    def test_entire_traverse_fixture_above_final_holder_position(self):
        clamp = box([7, -1, 95], [8, 1, 100])
        result = self.sweep(fixture=clamp)
        self.assertEqual(result["state"], "conflict")
        self.assertEqual(len(result["checks"]), 7)
        self.assertAlmostEqual(self.pair(result, "holder", "fixture")["volume_mm3"], 10)
        self.assertEqual(self.pair(result, "cutter", "fixture")["state"], "clear")
        self.assertEqual(self.sweep("-Z", fixture=clamp)["state"], "clear")

    def test_contact_policy(self):
        # Touching the finished part with the cutter is permitted. A
        # coincident shank, holder or clamp touching the tool needs review.
        self.assertEqual(self.sweep()["state"], "clear")
        self.assertEqual(self.sweep(shank=6)["state"], "unknown")
        self.assertEqual(self.sweep(projection=20)["state"], "unknown")
        self.assertEqual(self.sweep(projection=20.0000005)["state"], "unknown")
        self.assertEqual(self.sweep(projection=20.001)["state"], "clear")
        clamp = box([3, -1, 21], [4, 1, 22])
        result = self.sweep(fixture=clamp)
        self.assertEqual(self.pair(result, "cutter", "fixture")["state"], "unknown")
        self.assertEqual(result["state"], "unknown")

    def test_static_jaw_touch_or_overlap(self):
        contact = self.sweep(fixture=box([15, -5, 6], [19, 5, 10]))
        self.assertEqual(contact["state"], "clear")
        self.assertEqual(self.pair(contact, "fixture")["volume_mm3"], 0)
        overlap = self.sweep(fixture=box([14, -5, 6], [19, 5, 10]))
        self.assertEqual(overlap["state"], "conflict")
        self.assertEqual(self.pair(overlap, "fixture")["state"], "conflict")
        self.assertAlmostEqual(self.pair(overlap, "fixture")["volume_mm3"], 40)

    def test_bad_inputs_and_kernel_failure(self):
        for values in (dict(entry="Z"), dict(entry="-X"), dict(projection=10), dict(flute=0),
                       dict(shank=float("inf")), dict(holder_length=-2), dict(holder=True),
                       dict(fixture=box([1, 5, 0], [1, 9, 1])), dict(fixture={}),
                       dict(body=(self.part, self.bore | dict(centre_mm=[19, 0, 10]))),
                       dict(body=(self.part, self.bore | dict(axis="inclined")))):
            with self.subTest(inputs=values):
                result = self.sweep(**values)
                self.assertEqual(result["state"], "unknown")
                self.assertEqual(result["checks"], [])
        with patch.object(step_sweep, "common_volume", side_effect=RuntimeError("kernel error")):
            result = self.sweep()
            self.assertEqual(result["state"], "unknown")
            self.assertIsNone(self.pair(result, "cutter")["volume_mm3"])
        with patch.object(step_sweep, "_separated", side_effect=RuntimeError("distance error")):
            result = self.sweep(diameter=7)
            self.assertEqual(self.pair(result, "shank")["state"], "unknown")
            self.assertEqual(result["state"], "conflict")
