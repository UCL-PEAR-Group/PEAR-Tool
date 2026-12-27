"""Exercise the workshop hand-off with synthetic geometry and known pair results."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtGui import QGuiApplication

from . import access_plan, feature_plan, manufacturing, shop_report, workshops
from .test_feature_export import read_csv
from .test_manufacturing import bore, geometry
from .test_workshop_report import item as legacy


def trial(state="conflict", fixture="box", side="+Z"):
    part = geometry()
    part["bores"] = [bore("blind", length=8), bore(), bore(axis="inclined")]
    entry = dict(state="open", setback_mm=0, detail="Test opening")
    part["access"] = dict(bores=[
        {"+Z": dict(entry, setback_mm=4), "-Z": dict(state="obstructed", setback_mm=18, detail="Test wall")},
        {"+Z": entry, "-Z": entry}, {}], truncated=False)
    settings = dict(manufacturing.defaults(), process="mill", limit_reach="20")
    book = workshops.new(settings)
    drawing = dict(feature_plan.defaults(), drawing="Test Rev B")
    raw = dict(access_plan.DEFAULT, entry=side, checked=bool(state), reference="  =TEST(3)", diameter="5",
               flute="6", shank="8", projection="18", holder="16", holder_length="20", fixture=fixture,
               xmin="-15.5", ymin="-5", zmin="0", xmax="-10", ymax="5", zmax="26")
    inputs = {"manual/mill/Z": {"1": raw}}
    checks = [dict(component="shank", target="part", state=state,
                   volume_mm3={"clear": 0., "unknown": None, "conflict": 42.5}.get(state))]
    if fixture == "box":
        checks.extend([dict(component="holder", target="fixture", state="clear", volume_mm3=0.),
                       dict(component="fixture", target="part", state="clear", volume_mm3=0.)])
    sweep = dict(state=state, detail="Recorded result for B1", checks=checks)
    result = workshops.assess(part, settings, book, features=drawing, access=inputs,
                              sweeps={"manual/mill/Z": {"1": sweep}})
    return dict(name="Trial part", geometry_sha256="a"*64, part=part, access_inputs=inputs,
                feature_inputs=drawing, density_source=dict(label="Unspecified"), assessment=result)


class AccessExports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(["report", "-platform", "offscreen"])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="PEAR access ")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        payload = b"synthetic STEP data"
        (self.folder/"source.step").write_bytes(payload)
        self.record = dict(filename="Test.step", source_sha256=sha256(payload).hexdigest(),
                           revision="d"*40, saved_utc="2026-12-27T11:00:00Z")

    def rows(self, part):
        path = self.folder/"access.csv"
        shop_report._access_schedule(path, [part])
        return read_csv(path)

    def test_group_side_and_pair_traceability(self):
        item = trial()
        folder = shop_report.export_plan(self.folder, dict(self.record, items=[legacy("mill"), item]))
        chosen, other, pos, neg, tilted = read_csv(folder/"access.csv")
        self.assertEqual(chosen["solid"], "2")
        self.assertEqual(chosen["feature_id"], "B1")
        self.assertEqual(chosen["geometry_sha256"], item["geometry_sha256"])
        self.assertEqual((chosen["drawing"], chosen["workshop_id"]), ("Test Rev B", "manual"))
        self.assertEqual((chosen["direction"], chosen["sign"]), ("'+Z", "1"))
        self.assertEqual((chosen["selected"], chosen["group"], chosen["assigned"]), ("yes", "1", "yes"))
        self.assertEqual(float(chosen["depth_mm"]), 12)
        self.assertEqual(float(chosen["setback_mm"]), 4)
        self.assertEqual(chosen["reference"], "'  =TEST(3)")
        self.assertEqual(float(chosen["fixture_xmin_mm"]), -15.5)
        self.assertEqual(float(chosen["tool_projection_mm"]), 18)
        self.assertEqual(chosen["sweep_state"], "conflict")
        self.assertEqual(chosen["shank_part_state"], "conflict")
        self.assertEqual(float(chosen["shank_part_volume_mm3"]), 42.5)
        self.assertEqual(float(chosen["holder_fixture_volume_mm3"]), 0)
        self.assertEqual(chosen["fixture_part_state"], "clear")
        self.assertEqual((other["probe_state"], other["sign"]), ("obstructed", "-1"))
        for k in ("group", "reference", "sweep_detail", "tool_flute_mm", "fixture", "bore_review"):
            self.assertEqual(other[k], "")
        self.assertEqual((pos["group"], neg["group"]), ("1", "2"))
        for end in (pos, neg):
            self.assertEqual((end["label"], end["opposed"], end["selected"]), ("short reach", "yes", "no"))
            self.assertEqual(end["sweep_state"], "")
        self.assertEqual((tilted["direction"], tilted["sign"], tilted["assigned"]), ("", "", "no"))
        self.assertEqual(tilted["probe_state"], "unknown")
        self.assertEqual(json.loads((folder/"PEAR-plan.json").read_bytes())["items"][1], item)

    def test_pending_tool_has_no_stale_pairs_or_fixture_coordinates(self):
        selected = self.rows(trial(state=None, fixture="off"))[0]
        self.assertEqual(selected["fixture"], "off")
        self.assertEqual(selected["sweep_state"], "pending")
        for key in ("fixture_xmin_mm", "shank_part_state", "shank_part_volume_mm3"):
            self.assertEqual(selected[key], "")

    def test_clear_sweep_on_blocked_nominal_side_keeps_both_results(self):
        part = trial(state="clear", side="-Z")
        other, selected = self.rows(part)[:2]
        self.assertEqual((selected["probe_state"], selected["selected"]), ("obstructed", "yes"))
        self.assertEqual((selected["sweep_state"], selected["assigned"]), ("clear", "no"))
        self.assertEqual(other["sweep_state"], "")
        self.assertIn("Blocked", dict(shop_report._sections(part))["Bore access"][0][0])

    def test_unknown_never_becomes_zero_overlap(self):
        part = trial(state="unknown")
        row = self.rows(part)[0]
        self.assertEqual(row["shank_part_state"], "unknown")
        self.assertEqual(row["shank_part_volume_mm3"], "")
        self.assertIn("unresolved", dict(shop_report._sections(part))["Bore access"][0][1])

    def test_hand_off_groups_tool_and_fixture_and_pagination(self):
        item = trial()
        report = dict(shop_report._sections(item))
        summary = dict(report["Approach and workholding"])
        self.assertEqual(summary["Group 1    +Z"], "B1, B2")
        self.assertEqual(summary["Group 2    -Z"], "B2")
        self.assertIn("vice", summary["Workholding"])
        self.assertIn("must not be summed", summary["Sweep limits"])
        self.assertEqual(str(report).count("Recorded result for B1"), 1)
        view = report["Bore access"][0][1]
        for token in ("Cutter Ø5", "Holder length 20", "Min -15.5, -5, 0", "Shank / part", "42.5 mm³"):
            self.assertIn(token, view)
        access = item["assessment"]["access"]
        access["rows"] = [dict(access["rows"][0], id=f"B{i}") for i in range(1, 61)]
        access["groups"] = [dict(side="+Z", ids=[r["id"] for r in access["rows"]])]
        rendered = []
        draw = shop_report._Report._row

        def capture(report, heading, first, height, cells, ink):
            draw(report, heading, first, height, cells, ink)
            self.assertLessEqual(report.y, shop_report._BODY_BOTTOM)
            if heading == "Bore access":
                rendered.append((report.page, cells[0][2].split()[0]))

        with patch.object(shop_report._Report, "_row", capture):
            shop_report._workshop(self.folder/"test.pdf", dict(self.record, items=[item]))
        self.assertGreater(len(set(page for page, _ in rendered)), 1)
        self.assertEqual([label for _, label in rendered], access["groups"][0]["ids"])

    def test_legacy_and_failed_export(self):
        part = legacy("mill")
        self.assertEqual(self.rows(part), [])
        self.assertNotIn("Bore access", dict(shop_report._sections(part)))
        with patch.object(shop_report, "_access_schedule", side_effect=OSError("Access export failed")):
            with self.assertRaisesRegex(OSError, "Access export failed"):
                shop_report.export_plan(self.folder, dict(self.record, items=[part]))
        self.assertFalse(list(self.folder.glob("plan-*")))
