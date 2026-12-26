"""Geometry and material checks for hollow blanks, independent of CAD and Qt."""
from copy import deepcopy
import json
import math
import unittest

from . import manufacturing, tube_stock
from .test_manufacturing import bore, geometry


def barrel():
    part = geometry()
    profile = part["turning"]["Z"]
    profile["outer_lands"] = [dict(axis="Z", diameter_mm=20, length_mm=30, centre_mm=[0, 0, 15])]
    part["bores"] = [dict(bore(d=12), centre_mm=[0, 0, 15])]
    part["volume_mm3"] = math.pi * (10**2 - 6**2) * 30
    return part


class TubeStock(unittest.TestCase):
    def setUp(self):
        self.part = barrel()
        self.setup = dict(process="turn", grip="2", material="Test", density="1000", price="4",
                          limit_diameter="25", limit_length="45", limit_reach="35", limit_tool_diameter="13")
        self.solid = manufacturing.plan(self.part, self.setup)
        self.options = dict(stock_mode="tube", tube_id="10", inside_allowance="1")

    def test_solid_unchanged_and_annular_balance(self):
        preserved = deepcopy((self.part, self.solid, self.options))
        first = tube_stock.assess(self.part, self.solid, tube_stock.defaults())
        self.assertFalse(first.pop("tube")["selected"])
        self.assertEqual(first, self.solid)
        out = tube_stock.assess(self.part, self.solid, self.options)
        self.assertEqual((self.part, self.solid, self.options), preserved)
        self.assertEqual(self.solid["status"], "screened")
        self.assertEqual(out["status"], "review")
        self.assertIn("ID 10 mm", out["stock"])
        self.assertTrue(out["tube"]["eligible"])
        self.assertEqual(out["tube"]["max_id_mm"], 10)
        self.assertEqual(out["tube"]["wall_mm"], 6)
        volume = math.pi * (11**2 - 5**2) * 34
        self.assertAlmostEqual(out["stock_mm3"], volume)
        self.assertAlmostEqual(out["removed_mm3"]+self.part["volume_mm3"], volume)
        self.assertAlmostEqual(out["utilisation_pct"], self.part["volume_mm3"]/volume*100)
        self.assertAlmostEqual(out["mass_kg"], volume*1e-6)
        self.assertAlmostEqual(out["cost_gbp"], 4*volume*1e-6)
        self.assertEqual(out["part_kg"], self.solid["part_kg"])
        self.assertAlmostEqual(out["tube"]["saved_pct"], 5**2/11**2*100)
        for field, delta in (("stock_mm3","saved_mm3"), ("mass_kg","saved_kg"), ("cost_gbp","saved_gbp")):
            self.assertAlmostEqual(out[field] + out["tube"][delta], self.solid[field])
        self.assertFalse(any("Spotting" in tool["name"] for tool in out["tools"]))
        self.assertNotIn("One solid blank", str(out["assumptions"]))
        json.dumps(out, allow_nan=False)

    def test_actual_dimensions_and_unpriced_stock(self):
        solid = manufacturing.plan(self.part, dict(self.setup, stock_diameter=24, stock_length=40,
                                                   process="turn_mill", density="", price=""))
        out = tube_stock.assess(self.part, solid, self.options)
        self.assertEqual(out["tube"]["wall_mm"], 7)
        self.assertAlmostEqual(out["stock_mm3"], math.pi * (12**2-5**2) * 40)
        self.assertIsNone(out["mass_kg"])
        self.assertIsNone(out["tube"]["saved_kg"])
        self.assertIsNone(out["tube"]["saved_gbp"])
        self.assertIsNone(out["cost_gbp"])
        self.assertTrue(set(solid["notes"]).issubset(out["notes"]))

    def test_pending_id_and_impossible_tubes(self):
        out = tube_stock.assess(self.part, self.solid, dict(stock_mode="tube"))
        self.assertEqual(out["status"], "review")
        self.assertEqual(out["tube"]["max_id_mm"], 10)
        self.assertIsNone(out["tube"]["id_mm"])
        self.assertIsNone(out["mass_kg"])
        for changes in (dict(tube_id="10.001"), dict(tube_id="13"), dict(tube_id="22"),
                        dict(inside_allowance="6"), dict(inside_allowance="1e308")):
            with self.subTest(inputs=changes):
                out = tube_stock.assess(self.part, self.solid, self.options | changes)
                self.assertEqual(out["status"], "blocked")
                self.assertIsNone(out["tube"]["saved_pct"])
                for field in ("stock_mm3", "mass_kg", "cost_gbp", "utilisation_pct", "removed_mm3"):
                    self.assertIsNone(out[field])
                json.dumps(out, allow_nan=False)

    def test_zero_allowance_exact_nominal_stock(self):
        solid = manufacturing.plan(self.part, dict(self.setup, grip=0, allowance=0, end=0))
        out = tube_stock.assess(self.part, solid, dict(stock_mode="tube", tube_id="12", inside_allowance="0"))
        self.assertAlmostEqual(out["utilisation_pct"], 100)
        self.assertAlmostEqual(out["removed_mm3"], 0)
        self.assertEqual(out["status"], "review")

    def test_machine_and_stock_conflicts_persist(self):
        for overrides, outside in ((dict(limit_diameter=21), False), (dict(limit_reach=14), False),
                                   (dict(stock_diameter=21), True), (dict(stock_length=33), True)):
            solid = manufacturing.plan(self.part, self.setup | overrides)
            out = tube_stock.assess(self.part, solid, self.options)
            self.assertEqual(out["status"], "blocked")
            self.assertTrue(set(solid["blockers"]).issubset(out["blockers"]))
            self.assertEqual(out["tube"]["saved_pct"] is None, outside)

    def test_complex_eccentric_and_nonround_setups_are_unsupported(self):
        for part in (geometry(), dict(self.part, bores=[bore("blind")]),
                     dict(self.part, bores=[bore(), bore()]), dict(self.part, partial_cylinders=1),
                     dict(self.part, complex_faces=1), dict(self.part, volume_mm3=10),
                     dict(self.part, bores=[dict(self.part["bores"][0], centre_mm=[.02,0,15])]),
                     dict(self.part, bores=[dict(self.part["bores"][0], length_mm=29)])):
            self.assertFalse(tube_stock.eligible(part, self.solid))
            out = tube_stock.assess(part, self.solid, self.options)
            self.assertEqual(out["status"], "blocked")
            self.assertIsNone(out["tube"]["saved_mm3"])
        for settings in (dict(axis="X"), dict(process="mill")):
            solid = manufacturing.plan(self.part, self.setup | settings)
            self.assertFalse(tube_stock.eligible(self.part, solid))

    def test_numeric_validation(self):
        for change in (dict(tube_id="NaN"), dict(tube_id="0"), dict(tube_id="-4"),
                       dict(inside_allowance="-1"), dict(inside_allowance=""), dict(stock_mode="unknown")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                tube_stock.assess(self.part, self.solid, self.options | change)
