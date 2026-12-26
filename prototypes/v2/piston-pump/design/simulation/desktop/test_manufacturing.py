"""Stock, tool and machine checks without requiring the CAD installation."""
from copy import deepcopy
import json
import math
import unittest

from .manufacturing import defaults, plan


def geometry():
    # Synthetic Ø20 × 30 mm round bar, with useful envelopes for all three axes.
    return dict(
        size_mm=[20, 20, 30], volume_mm3=3000*math.pi, min_mm=[-10,-10,0], max_mm=[10,10,30],
        diameters_mm=[math.hypot(20, 30), math.hypot(20, 30), 20],
        bores=[], complex_faces=0, partial_cylinders=0,
        turning={a: dict(coaxial=a == "Z", outer_diameters_mm=[20] if a == "Z" else [],
                         extra_faces=0 if a == "Z" else 3, centre_mm=[0,0,15],
                         non_axial_faces=0 if a == "Z" else 3, box_fallback=a != "Z", outer_lands=[]) for a in "XYZ"})


def bore(kind="through", axis="Z", d=5, length=30):
    return dict(axis=axis, diameter_mm=d, length_mm=length, kind=kind,
                centre_mm=[0, 0, 0], direction=[0, 0, 1])


class Manufacturing(unittest.TestCase):
    def setUp(self):
        self.part = geometry()
        self.inputs = dict(defaults(), process="turn", material="Test grade", allowance=1,
                           end=2, grip=6, limit_diameter=30, limit_length=40)

    def test_unset_limits_and_density_are_unknown(self):
        output = plan(self.part, defaults())
        self.assertEqual(output["status"], "review")
        self.assertTrue(any("machine" in n for n in output["notes"]))
        self.assertTrue(any("grade" in n for n in output["notes"]))
        for key in ("mass_kg", "part_kg", "cost_gbp"):
            self.assertIsNone(output[key])
        self.assertEqual(output["required"], dict(u=22, v=22, diameter=None, length=32))
        json.dumps(output, allow_nan=False)

    def test_round_minimum_and_purchased_material(self):
        inputs = dict(self.inputs, stock_diameter=" 24 ", density="1e3", price="5.0")
        before = deepcopy((self.part, inputs))
        result = plan(self.part, inputs)
        self.assertEqual((self.part, inputs), before)
        self.assertEqual(result["status"], "screened")
        self.assertEqual(result["required"], dict(u=None, v=None, diameter=22, length=40))
        self.assertEqual(result["minimum"], "Ø22 × 40 mm")
        self.assertEqual(result["centre_mm"], [0, 0, 12])
        self.assertEqual(result["stock"], "Ø24 × 40 mm")
        volume = math.pi*12**2*40
        self.assertAlmostEqual(result["stock_mm3"], volume)
        self.assertAlmostEqual(result["removed_mm3"], volume-3000*math.pi)
        self.assertAlmostEqual(result["utilisation_pct"], 100*3000*math.pi/volume)
        self.assertAlmostEqual(result["mass_kg"], volume*1e-6)
        self.assertAlmostEqual(result["part_kg"], 3000*math.pi*1e-6)
        self.assertAlmostEqual(result["cost_gbp"], volume*5e-6)
        self.assertTrue(any("OD" in t["name"] for t in result["tools"]))

    def test_principal_axis_reorders_milling_setup(self):
        for axis, expected in [("X", ("YZX", 22, 32, 30)),
                               ("Y", ("XZY", 22, 32, 30)),
                               ("Z", ("XYZ", 22, 22, 40))]:
            with self.subTest(axis=axis):
                names, u, v, length = expected
                inputs = dict(self.inputs, process="mill", axis=axis, limit_u=40, limit_v=40,
                              stock_diameter="unused", limit_diameter=1)
                result = plan(self.part, inputs)
                self.assertEqual(result["axes"], list(names))
                self.assertEqual(result["stock_mm3"], u*v*length)
                self.assertIsNone(result["dimensions"]["diameter"])
                self.assertEqual(result["status"], "screened")
                self.assertEqual(plan(self.part, dict(inputs, stock_v=41))["status"], "blocked")

    def test_too_small_and_too_large_are_separate(self):
        small = plan(self.part, dict(self.inputs, stock_length=39, stock_diameter=21))
        self.assertEqual(small["status"], "blocked")
        self.assertEqual(len(small["blockers"]), 2)
        self.assertIsNone(small["removed_mm3"])
        self.assertIsNone(small["utilisation_pct"])
        large = plan(self.part, dict(self.inputs, stock_length=41, stock_diameter=31))
        self.assertEqual(len(large["blockers"]), 2)
        self.assertGreater(large["removed_mm3"], 0)
        self.assertIn("limit", large["blockers"][0])

    def test_wrong_axis_and_combined_envelopes(self):
        off_axis = plan(self.part, dict(self.inputs, axis="X", limit_diameter=60))
        self.assertEqual(off_axis["status"], "blocked")
        self.assertIn("axis Z", off_axis["blockers"][0])
        inputs = dict(self.inputs, process="turn_mill", limit_u=22, limit_v=22)
        self.assertEqual(plan(self.part, inputs)["status"], "screened")
        for limit in ("limit_u", "limit_v", "limit_diameter"):
            self.assertEqual(plan(self.part, {**inputs, limit: 21})["status"], "blocked")
        self.part["turning"]["Z"].update(coaxial=False, extra_faces=1)
        self.part["bores"] = [bore(axis="Y", length=20)]
        result = plan(self.part, inputs)
        self.assertEqual(result["status"], "review")
        self.assertTrue(any("orientation" in n for n in result["notes"]))
        self.assertEqual(plan(self.part, self.inputs)["status"], "blocked")

    def test_bore_travel_diameter_and_unresolved_features(self):
        self.part["bores"] = [bore()]
        inputs = dict(self.inputs, limit_reach=30, limit_tool_diameter=5)
        full = plan(self.part, inputs)
        self.assertEqual(full["status"], "screened")
        self.assertIn("Ø5", full["holes"][0]["detail"])
        self.assertTrue(any("drill" in t["name"] for t in full["tools"]))
        narrow = plan(self.part, dict(inputs, limit_tool_diameter=4))
        self.assertEqual(narrow["status"], "review")
        self.assertIn("boring", narrow["holes"][0]["detail"])
        opposed = plan(self.part, dict(inputs, limit_reach=15))
        self.assertEqual(opposed["status"], "review")
        self.assertIn("both ends", opposed["holes"][0]["detail"])
        short = plan(self.part, dict(inputs, limit_reach=14))
        self.assertEqual(short["status"], "blocked")
        self.part["bores"] = [bore("blind", length=20)]
        self.assertEqual(plan(self.part, dict(inputs, limit_reach=15))["status"], "blocked")
        self.part["bores"] = [bore("unknown", length=20)]
        self.assertEqual(plan(self.part, dict(inputs, limit_reach=15))["status"], "review")
        self.part.update(bores=[], complex_faces=1)
        self.assertEqual(plan(self.part, inputs)["status"], "review")

    def test_reject_malformed_inputs_and_unrepresentable_results(self):
        for key, value in [("allowance", -1), ("end", ""), ("grip", True), ("price", "1e-999"),
                           ("density", 0), ("price", -1), ("limit_diameter", float("nan")),
                           ("stock_length", "1_000"), ("stock_diameter", "1e250"),
                           ("price", "1e999"), ("limit_reach", float("inf")),
                           ("process", "other"), ("axis", "xz"), ("material", "bad\nname"),
                           ("unknown", 1)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                plan(self.part, {**self.inputs, key: value})
        zero = plan(self.part, dict(self.inputs, price=0, density=1000, allowance=0, grip=0, end=0))
        self.assertEqual(zero["cost_gbp"], 0)
        self.assertAlmostEqual(zero["utilisation_pct"], 100)
        self.assertEqual(zero["removed_mm3"], 0)

    def test_uncertain_surfaces_and_box_fallback(self):
        self.part["turning"]["Z"].update(coaxial=False, non_axial_faces=0, extra_faces=1, box_fallback=True)
        self.part.update(complex_faces=1, diameters_mm=[40, 40, math.hypot(20, 20)])
        # A tight Ø25 blank or machine envelope may be suitable for this part.
        # Falling short of a box corner alone never establishes a collision.
        check = plan(self.part, dict(self.inputs, stock_diameter=25))
        self.assertEqual(check["status"], "review")
        self.assertIsNone(check["utilisation_pct"])
        for diameter, status in ((25, "review"), (21, "blocked")):
            check = plan(self.part, dict(self.inputs, limit_diameter=diameter))
            self.assertEqual(check["status"], status)
        self.assertEqual(plan(self.part, dict(self.inputs, stock_diameter=21))["status"], "blocked")

    def test_eccentric_and_cross_ports_block_plain_turning(self):
        complete = dict(self.inputs, limit_reach=50, limit_tool_diameter=10)
        for hole in (dict(bore(), centre_mm=[6, 0, 15]), bore(axis="X", length=20)):
            self.part["bores"] = [hole]
            output = plan(self.part, complete)
            self.assertEqual(output["status"], "blocked")
            self.assertTrue(any("spindle" in reason for reason in output["blockers"]))
            milled = plan(self.part, dict(complete, process="mill", limit_u=50, limit_v=50))
            self.assertFalse(milled["blockers"])
            self.assertTrue(any("Contour" in t["name"] for t in milled["tools"]))

    def test_grip_and_spindle_on_placed_part(self):
        self.part.update(min_mm=[20, 40, 90], max_mm=[40, 60, 120], diameters_mm=[40, 40, 26])
        self.part["turning"]["Z"]["centre_mm"] = [29, 51, 105]
        for process, centre in (("turn", [29, 51, 102]), ("mill", [30, 50, 102])):
            result = plan(self.part, dict(self.inputs, process=process))
            self.assertEqual(result["centre_mm"], centre)

    def test_groove_candidates_require_adjoining_shoulders(self):
        profile = self.part["turning"]["Z"]
        lands = [dict(diameter_mm=d, length_mm=width, centre_mm=[0, 0, z]) for d, width, z in
                 [(20, 8, 4), (17, 3, 9.5), (20, 19, 20.5)]]
        profile.update(outer_lands=lands, outer_diameters_mm=[17, 20])
        result = plan(self.part, self.inputs)
        self.assertEqual(len(result["grooves"]), 1)
        self.assertEqual(result["grooves"][0]["width_mm"], 3)
        self.assertEqual(result["grooves"][0]["depth_mm"], 1.5)
        self.assertTrue(any(t["name"] == "Grooving tool" for t in result["tools"]))
        lands[1]["length_mm"] = 2
        self.assertFalse(plan(self.part, self.inputs)["grooves"])
