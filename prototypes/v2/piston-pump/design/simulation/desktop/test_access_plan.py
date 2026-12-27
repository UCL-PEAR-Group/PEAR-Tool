"""Signed STEP access and local tool proposals without Qt or a CAD kernel."""
from copy import deepcopy
import json
import unittest

from . import access_plan as ap, feature_plan, manufacturing, workshops
from .test_manufacturing import bore, geometry


def tool(**changes):
    return dict(ap.DEFAULT, diameter="5", flute="14", shank="6", projection="25",
                holder="22", holder_length="40", entry="+Z") | changes


class AccessPlan(unittest.TestCase):
    def setUp(self):
        self.part = geometry()
        self.part["access"] = dict(bores=[], truncated=False)
        self.settings = dict(manufacturing.defaults(), process="mill", material="Test", grip="2",
                             limit_diameter="60", limit_length="50", limit_u="50", limit_v="50",
                             limit_reach="40", limit_tool_diameter="20")
        self.book = workshops.new(self.settings)
        self.features = feature_plan.defaults()
        self.records, self.sweeps = {}, {}

    def land(self, axis="Z", kind="through", plus="open", minus="open", top=0, bottom=0):
        """Place a land between the respective setback planes of the test blank."""
        i = "XYZ".index(axis) if axis != "inclined" else 2
        centre = [0, 0, 15]
        centre[i] += (bottom-top)/2
        hole = bore(kind, axis, length=self.part["size_mm"][i]-top-bottom)
        hole["centre_mm"] = centre
        self.part["bores"].append(hole)
        entry = {}
        if axis != "inclined":
            for side, state, setback in (("+", plus, top), ("-", minus, bottom)):
                entry[side+axis] = dict(state=state, setback_mm=setback, detail="Test evidence")
        self.part["access"]["bores"].append(entry)
        return hole

    def plan(self, site=None):
        return workshops.assess(self.part, self.settings, self.book, site,
                                self.features, self.records, self.sweeps)

    def test_opposed_reach_requires_both_sides_and_no_single_pass_request(self):
        self.land()
        limits = self.book["records"]["manual"]
        limits["limit_reach"] = "15"
        result = self.plan()
        row, = result["access"]["rows"]
        self.assertEqual(result["status"], "review")
        self.assertTrue(row["opposed"])
        self.assertEqual(row["assigned"], ["+Z", "-Z"])
        self.assertEqual(result["access"]["count"], 2)
        self.records["manual/mill/Z"] = {"1": dict(ap.DEFAULT, entry="-Z")}
        result = self.plan()
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["access"]["rows"][0]["opposed"])
        self.assertEqual(result["access"]["unresolved"], 1)
        self.records.clear()
        limits["limit_reach"] = "14.99"
        result = self.plan()
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["access"]["rows"][0]["assigned"])
        limits["limit_reach"] = "30"
        self.assertEqual(self.plan()["access"]["count"], 1)

    def test_blind_and_recessed_land_reach(self):
        self.land(kind="blind", minus="obstructed", bottom=18)
        self.assertEqual(self.plan()["access"]["rows"][0]["assigned"], ["+Z"])
        self.records["manual/mill/Z"] = {"1": dict(ap.DEFAULT, entry="-Z")}
        result = self.plan()
        self.assertEqual(result["status"], "blocked")
        self.assertIn("-Z", result["access"]["rows"][0]["detail"])
        self.records.clear()
        self.land(kind="unknown", minus="obstructed", top=4, bottom=16)
        self.book["records"]["manual"]["limit_reach"] = "13"
        row = self.plan()["access"]["rows"][1]
        self.assertEqual(row["length_mm"], 10)
        self.assertEqual(row["directions"][0]["depth_mm"], 14)
        self.assertFalse(row["assigned"])
        self.assertFalse(row["opposed"])
        self.book["records"]["manual"]["limit_reach"] = "14"
        self.assertEqual(self.plan()["access"]["rows"][1]["assigned"], ["+Z"])

    def test_direction_cover_shares_one_side_and_prioritises_selected_axis(self):
        self.land()
        self.land(kind="blind", plus="obstructed", top=21)
        self.land(axis="X", kind="blind", minus="obstructed", bottom=13)
        self.land(axis="X")
        before = deepcopy((self.part, self.book, self.records))
        plan = self.plan()["access"]
        self.assertEqual(plan["groups"], [dict(side="-Z", ids=["B1", "B2"]),
                                          dict(side="+X", ids=["B3", "B4"])])
        self.assertEqual(plan["count"], 2)
        self.assertEqual(plan["unresolved"], 0)
        self.assertIn("re-clamping", plan["holding"])
        self.assertIn("indexing", plan["holding"])
        self.assertEqual((self.part, self.book, self.records), before)
        self.assertEqual(json.loads(json.dumps(plan, allow_nan=False)), plan)
        self.settings["axis"] = "X"
        self.assertEqual(self.plan()["access"]["groups"][0]["side"], "+X")

    def test_external_mouth_constrains_direction_but_internal_step_does_not(self):
        self.land(kind="unknown", bottom=3)
        recess = dict(kind="countersink", bore=1, outer_bore=None, axis="Z", entry="-Z",
                      centre_mm=[0, 0, 3], mouth_mm=[0, 0, 0], diameter_mm=11,
                      pilot_mm=5, depth_mm=3, angle_deg=90)
        self.part["machining"] = dict(recesses=[recess])
        self.assertEqual(self.plan()["access"]["groups"], [dict(side="-Z", ids=["B1", "R1"])])
        self.records["manual/mill/Z"] = {"1": dict(ap.DEFAULT, entry="+Z")}
        self.assertEqual(self.plan()["access"]["groups"], [dict(side="+Z", ids=["B1"]),
                                                          dict(side="-Z", ids=["R1"])])
        recess.update(kind="step", angle_deg=None)
        self.assertEqual(self.plan()["access"]["groups"], [dict(side="+Z", ids=["B1"])])

    def test_geometric_entry_retains_spindle_and_workholding_restrictions(self):
        self.land()["centre_mm"][0] = 4
        self.settings["process"] = "turn"
        self.records["manual/turn/Z"] = {"1": dict(ap.DEFAULT, entry="-Z")}
        result = self.plan()
        self.assertEqual(result["status"], "blocked")
        self.assertIn("spindle", " ".join(result["blockers"]))
        self.assertIn("chuck", result["access"]["holding"])
        self.assertIn("re-clamping", result["access"]["holding"])
        self.settings["process"] = "turn_mill"
        result = self.plan()
        self.assertEqual(result["status"], "review")
        self.assertIn("mill fixture", result["access"]["holding"])
        self.assertFalse(result["access"]["rows"][0]["selected"])

    def test_missing_geometry_and_limits_are_not_clearance(self):
        self.land(kind="unknown", plus="unknown", minus="unknown")
        self.land(axis="inclined", kind="unknown")
        self.land(kind="unknown", plus="obstructed", minus="obstructed")
        self.part["access"]["truncated"] = True
        self.book["records"]["manual"]["limit_reach"] = ""
        result = self.plan()
        access = result["access"]
        self.assertEqual(access["unresolved"], 3)
        self.assertFalse(access["groups"])
        self.assertFalse(access["rows"][1]["directions"])
        self.assertTrue(any("complexity" in n for n in result["notes"]))
        self.assertNotEqual(result["status"], "screened")
        self.assertTrue(all(not row["opposed"] for row in access["rows"]))

    def test_check_is_scoped_by_site_route_and_axis(self):
        self.land()
        key = "roberts/mill/Z"
        self.records[key] = {"1": tool(checked=True)}
        self.sweeps[key] = {"1": dict(state="conflict", detail="Holder hits example clamp.", checks=[])}
        self.assertEqual(ap.validate(self.part, self.records), 1)
        comparisons = workshops.compare(self.part, self.settings, self.book,
                                        self.features, self.records, self.sweeps)
        self.assertEqual([r["status"] for r in comparisons], ["review", "blocked"])
        self.assertIn("example clamp", str(comparisons[1]["blockers"]))
        workshops.switch(self.book, self.settings, "roberts")
        result = self.plan()
        self.assertEqual(result["status"], "blocked")
        # Direction groups describe nominal geometry only. The actual fixture
        # conflict blocks this setup regardless of the geometric assignment.
        self.assertEqual(result["access"]["groups"], [dict(side="+Z", ids=["B1"])])
        self.assertIn("example clamp", str(result["access"]["rows"][0]["blockers"]))
        for field, changed in (("axis", "X"), ("process", "turn_mill")):
            original = self.settings[field]
            workshops.change(self.book, self.settings, field, changed)
            self.assertIsNone(self.plan()["access"]["rows"][0]["sweep"])
            workshops.change(self.book, self.settings, field, original)
            self.assertEqual(self.plan()["status"], "blocked")

    def test_no_stale_sweep_or_silent_replay(self):
        self.land()
        key = "manual/mill/Z"
        proposed = tool(diameter="4")
        self.records[key] = {"1": proposed}
        self.sweeps[key] = {"1": dict(state="conflict", detail="Old collision.", checks=[])}
        result = self.plan()
        row, = result["access"]["rows"]
        self.assertTrue(row["ready"])
        self.assertIsNone(row["sweep"])
        self.assertNotIn("Old collision", str(result))
        self.assertIn("centreline", row["detail"])
        self.assertIn("pending", row["detail"])
        proposed["checked"] = True
        self.sweeps.clear()
        result = self.plan()
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(result["feature_errors"])
        self.sweeps[key] = {"1": dict(state="unknown", detail="Unresolved contact.", checks=[])}
        result = self.plan()
        self.assertEqual(result["status"], "review")
        self.assertIn("Unresolved contact", result["access"]["rows"][0]["detail"])

    def test_overlay_uses_far_plane_and_signed_world_box(self):
        raw = tool(fixture="box", xmin="-8", ymin="-6.25", zmin="4", xmax="-4", ymax="9", zmax="17")
        for i, axis in enumerate("XYZ"):
            hole = dict(bore(axis=axis, length=12), centre_mm=[15, -17, 27])
            for prefix, sign in (("+", 1), ("-", -1)):
                raw["entry"] = prefix+axis
                data = ap.dimensions(hole, raw)
                tip = list(hole["centre_mm"])
                tip[i] -= 6*sign
                frame = ap.overlay(hole, data)
                self.assertEqual(frame[:6], [1, *tip, i, sign])
                self.assertEqual(frame[6:12], [5, 14, 6, 25, 22, 40])
                self.assertEqual(frame[12:], [-8, -6.25, 4, -4, 9, 17])
        self.assertEqual(hole["centre_mm"], [15, -17, 27])
        self.assertEqual(ap.overlay(hole, None), [0])
        raw["xmin"] = ""
        self.assertIsNone(ap.dimensions(hole, raw))
        raw["fixture"] = "off"
        self.assertEqual(len(ap.overlay(hole, ap.dimensions(hole, raw))), 12)

    def test_illustrative_fixture_stays_outside_signed_face(self):
        for i, axis in enumerate("XYZ"):
            hole = self.land(axis=axis)
            for prefix in ("+", "-"):
                side = prefix+axis
                raw = ap.DEFAULT | ap.trial(hole, side, 4.2, 17) | ap.trial_box(self.part, hole, side)
                self.assertFalse(raw["checked"])
                self.assertIn("Illustrative", raw["reference"])
                data = ap.dimensions(hole, raw)
                self.assertEqual(data["tool"]["diameter"], 4.2)
                self.assertGreater(data["tool"]["projection"], 17)
                box = data["fixture"]
                if prefix == "+":
                    self.assertEqual(box["min_mm"][i], self.part["max_mm"][i])
                else:
                    self.assertEqual(box["max_mm"][i], self.part["min_mm"][i])

    def test_incomplete_invalid_and_alternative_saved_inputs(self):
        self.land()
        key = "mechspace/mill/Z"
        self.assertEqual(ap.validate(self.part, {key: {"1": tool(flute="")}}), 0)
        for row in (tool(entry="+X"), tool(flute="26"), tool(diameter="0"), tool(shank="NaN"),
                    tool(reference="a\nb"), tool(checked=1), tool(holder="", checked=True),
                    tool(fixture="box", xmin="inf"), tool(fixture="box", checked=True),
                    tool(fixture="box", xmin="0", ymin="0", zmin="0", xmax="0", ymax="2", zmax="2")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                ap.validate(self.part, {key: {"1": row}})
        for scope, number in (("unknown/mill/Z", "1"), (key, "0"), (key, "01"), (key, "2")):
            with self.subTest(scope=scope, number=number), self.assertRaises(ValueError):
                ap.validate(self.part, {scope: {number: tool()}})
        self.records["manual/mill/Z"] = {"1": tool(flute="26")}
        result = self.plan()
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(result["feature_errors"])
        self.assertFalse(result["access"]["rows"][0]["ready"])
