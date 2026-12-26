"""Measurement, declared intent and local tooling must stay independent."""
from copy import deepcopy
import json
import unittest

from . import feature_plan as fp, manufacturing, workshops
from .test_manufacturing import bore, geometry
from .test_tube_stock import barrel


class FeaturePlan(unittest.TestCase):
    def setUp(self):
        self.part = geometry()
        self.part["bores"] = [bore(d=12)]
        self.settings = dict(manufacturing.defaults(), process="turn", material="Test", grip="2",
                             limit_diameter="60", limit_length="50", limit_reach="60", limit_tool_diameter="20")
        self.book = workshops.new(self.settings)
        self.raw = fp.defaults()
        self.call = self.raw["bores"]["1"] = fp.CALL.copy()
        self.tools = self.raw["tools"]["manual/turn/Z"] = dict.fromkeys(fp.TOOLS, "")

    def plan(self):
        return workshops.assess(self.part, self.settings, self.book, features=self.raw)

    def first(self):
        return self.plan()["features"][0]

    def test_no_guess_or_mutation(self):
        before = deepcopy((self.part, self.raw, self.book))
        p = self.plan()
        f = p["features"][0]
        self.assertEqual((f["role"], f["status"], f["ratio"]), ("plain", "measured", 2.5))
        self.assertNotIn("tap_drill_mm", f)
        self.assertEqual((self.part, self.raw, self.book), before)
        json.dumps(p, allow_nan=False)
        self.call["role"] = "port"
        self.assertIn("sealing face", self.first()["operation"])
        self.assertTrue(any("revision" in n for n in self.plan()["notes"]))

    def test_callout_does_not_change_geometry(self):
        self.call.update(role="thread", tap="M12 × 1.5", engagement="6")
        f = self.first()
        self.assertEqual((f["diameter_mm"], f["pitch_mm"], f["tap_drill_mm"]), (12, 1.5, 10.5))
        self.assertIn("major", f["detail"])
        self.assertEqual(f["status"], "review")
        self.assertNotIn("tip_mm", f)
        self.call["tap"] = "M12 × 1.75"
        self.assertEqual(self.first()["tap_drill_mm"], 10.2)
        self.call["tap"] = "M6 × 1"
        self.assertEqual(self.plan()["status"], "blocked")

    def test_blind_tip_budget(self):
        self.part["bores"] = [bore("blind", d=5, length=10)]
        self.call.update(role="thread", tap="M6 × 1", engagement="6", chamfer="2", point="1.5")
        self.assertNotIn("tip_mm", self.first())
        self.call["clearance"] = "0.5"
        self.assertEqual((self.first()["tip_mm"], self.first()["status"]), (10, "review"))
        self.call["clearance"] = ".51"
        self.assertEqual(self.plan()["status"], "blocked")
        self.assertIn("floor", self.first()["detail"])
        self.call["engagement"] = "11"
        self.assertIn("longer", self.first()["detail"])

    def test_worst_case_diametral_fit(self):
        self.call.update(role="seat", seat_min="12", seat_max="12.018", od_min="11.990", od_max="12")
        f = self.first()
        self.assertEqual((f["clearance_min_mm"], f["clearance_max_mm"]), (0, .028))
        self.call["fit"] = "clearance"
        self.assertEqual(self.first()["status"], "blocked")
        self.call["od_max"] = "11.999"
        self.tools["seat_band"] = ".018"
        self.assertEqual((self.first()["fit"], self.first()["status"]), ("clearance", "review"))
        self.call.update(fit="interference", od_min="12.019", od_max="12.02")
        self.assertEqual(self.first()["clearance_max_mm"], -.001)
        self.assertEqual(self.first()["status"], "review")
        self.tools["seat_band"] = ".019"
        self.assertEqual(self.first()["status"], "blocked")
        self.call.update(od_max="12")
        self.assertTrue(self.plan()["feature_errors"])

    def test_reach_warning_and_known_conflict(self):
        self.part["bores"] = [bore(d=3)]
        self.assertIn("chip removal", self.first()["detail"])
        self.assertEqual(self.first()["status"], "review")
        self.tools.update(ld="8")
        self.assertIn("entered 8", self.first()["detail"])
        self.book["records"]["manual"]["limit_reach"] = "12"
        self.assertEqual(self.first()["status"], "blocked")
        self.assertEqual(self.plan()["status"], "blocked")

    def test_tooling_is_site_specific(self):
        self.part["turning"]["Z"].update(outer_lands=[
            dict(diameter_mm=d, length_mm=w, centre_mm=[0,0,z])
            for d,w,z in ((20,8,4), (17,3,9.5), (20,19,20.5))], outer_diameters_mm=[17,20])
        self.tools.update(insert_width="2", insert_depth="1.5")
        f = self.plan()["features"][1]
        self.assertEqual((f["id"], f["width_mm"], f["depth_mm"]), ("G1", 3, 1.5))
        self.assertIn("multiple cuts", f["detail"])
        self.raw["tools"]["roberts/turn/Z"] = dict(self.tools, insert_width="4", insert_depth="1")
        left, right = workshops.compare(self.part, self.settings, self.book, self.raw)
        self.assertEqual((left["status"], right["status"]), ("review", "blocked"))
        self.assertIn("wider", str(right["blockers"]))
        self.assertIn("radial reach", str(right["blockers"]))
        self.assertNotIn("wider", str(self.plan()))
        fp.validate(self.part, self.raw)

    def test_recess_and_radius_screen(self):
        self.settings["process"] = "mill"
        self.raw["tools"]["manual/mill/Z"] = self.tools
        r = dict(kind="countersink", axis="Z", entry="-Z", diameter_mm=16, pilot_mm=12,
                 centre_mm=[0,0,2], mouth_mm=[0,0,0], depth_mm=2, angle_deg=90, bore=1, outer_bore=None)
        self.part["machining"] = dict(recesses=[r, dict(r, kind="counterbore", angle_deg=None)],
            corners=[dict(centre_mm=[5,5,3], radius_mm=2, axis="Z", length_mm=6, sweep_deg=90)], truncated=True)
        self.tools.update(sink_angle="82", counterbore="17", end_mill="5")
        p = self.plan()
        self.assertTrue(any("incomplete" in s for s in p["notes"]))
        self.assertEqual([f["status"] for f in p["features"][1:]], ["blocked"]*3)
        self.assertEqual(p["features"][1]["marker"], [1,0,0,1,2,16,2,12])
        self.tools.update(sink_angle="90", counterbore="16", end_mill="4")
        self.assertEqual([f["status"] for f in self.plan()["features"][1:]], ["review"]*3)

    def test_tube_excludes_solid_drilling(self):
        self.part = barrel()
        self.raw.update(stock_mode="tube", tube_id="10")
        self.book["records"]["manual"]["limit_tool_diameter"] = "5"
        self.assertFalse(any("drill limit" in n for n in self.plan()["notes"]))
        self.assertIn("tube", self.first()["operation"])
        self.raw.update(tube_id="11")
        self.assertIsNone(self.plan()["stock_mm3"])
        self.assertEqual(self.plan()["status"], "blocked")

    def test_pilot_changes_tube_limit_and_preserves_other_holes(self):
        self.part = barrel()
        self.raw.update(stock_mode="tube", tube_id="12", inside_allowance="0")
        self.call.update(role="thread", tap="M12 × 1.5")
        p = self.plan()
        self.assertEqual(p["status"], "blocked")
        self.assertEqual(p["tube"]["max_id_mm"], 10.5)
        self.assertIsNone(p["tube"]["saved_pct"])
        self.call.update(tap="")
        self.assertIsNone(self.plan()["tube"]["saved_pct"])
        self.raw.update(stock_mode="solid")
        self.part["bores"].append(bore(d=4))
        drills, = [t for t in self.plan()["tools"] if t["name"] == "Spotting and drilling tools"]
        self.assertIn("Ø4", drills["detail"])
        self.assertNotIn("Ø12", drills["detail"])

    def test_invalid_saved_inputs(self):
        fp.validate(self.part, self.raw)
        for change in (dict(bores={"0": self.call}), dict(bores={"1": dict(self.call, tap="unknown")}),
                       dict(tools={"manual/turn/Q": self.tools}), dict(tube_id="nan"),
                       dict(tools={"mechspace/mill/Z": dict(self.tools, sink_angle="180")})):
            with self.assertRaises(ValueError):
                fp.validate(self.part, self.raw | change)
