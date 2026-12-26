"""Per-occurrence feature schedule, hollow blanks and workshop report pagination."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtGui import QGuiApplication

from . import feature_plan, manufacturing, shop_report, tube_stock
from .test_manufacturing import bore
from .test_tube_stock import barrel
from .test_workshop_report import item as legacy


def example(inside="10"):
    part = barrel()
    raw = dict(stock_mode="tube", tube_id=inside, inside_allowance="1", drawing="Barrel Rev B")
    result = manufacturing.plan(part, dict(process="turn", density=1000, price=4, material="Test"))
    assessment = tube_stock.assess(part, result, raw)
    assessment["features"] = [
        dict(id="B1", name="Bore 1", kind="bore", status="review", centre_mm=[-3.5, 0, 15],
             diameter_mm=12, length_mm=30, ratio=2.5, clearance_min_mm=-.012, clearance_max_mm=.003,
             summary="Bearing seat · Ø12 × 30 mm", detail="Check the drawing limits.",
             operation="Finish the bore and inspect fit.", source="https://example.org/reference"),
    ]
    return dict(name="Barrel", geometry_sha256="b"*64, part=part, feature_inputs=raw,
                density_source=dict(label="Test"), assessment=assessment)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def callouts():
    trial = legacy("mill")
    part = trial["part"]
    part["bores"] = [bore("blind", d=10.5, length=16), bore("through", d=12, length=20)]
    raw = feature_plan.defaults()
    tap = "M12 × 1.5"
    raw.update(drawing="Example · Rev A", bores={
        "1": dict(feature_plan.CALL, role="thread", tap=tap, engagement="10",
                  chamfer="2", clearance="1", point="2", seat_min="7"),
        "2": dict(feature_plan.CALL, role="seat", tap=tap, seat_min="12", seat_max="12.01",
                  od_min="11.990", od_max="11.998", fit="clearance"),
    })
    raw["tools"]["manual/mill/Z"] = dict(dict.fromkeys(feature_plan.TOOLS, ""), seat_band=".02")
    result = manufacturing.plan(part, dict(process="mill", material="Example grade"))
    trial.update(feature_inputs=raw, assessment=feature_plan.apply(part, result, raw, "manual"))
    return trial


class FeatureExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(["report", "-platform", "offscreen"])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="PEAR features ")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        data = b"synthetic STEP data"
        (self.folder/"source.step").write_bytes(data)
        self.record = dict(filename="Test.step", source_sha256=sha256(data).hexdigest(),
                           revision="c"*40, saved_utc="2026-12-26T14:00:00Z")

    def test_save_joins_features_and_stock_by_occurrence(self):
        part = example()
        record = dict(self.record, items=[legacy("mill"), part, part])
        folder = shop_report.export_plan(self.folder, record)
        old, tube, other = read_csv(folder/"cut-list.csv")
        self.assertEqual(old["stock_mode"], "solid")
        self.assertEqual(old["tube_id_mm"], "")
        self.assertEqual(tube["stock_mode"], "tube")
        self.assertEqual(tube["drawing"], "Barrel Rev B")
        for key, value in (("tube_id_mm", 10), ("max_tube_id_mm", 10),
                           ("inside_allowance_mm", 1), ("tube_wall_mm", 6)):
            self.assertEqual(float(tube[key]), value)
        for key, ref, saved in (("stock_mm3", "solid_mm3", "saved_mm3"),
                                ("stock_kg", "solid_mass_kg", "saved_kg"),
                                ("cost_gbp", "solid_cost_gbp", "saved_gbp")):
            self.assertAlmostEqual(float(tube[ref]), float(tube[key]) + float(tube[saved]))
        first, second = read_csv(folder/"features.csv")
        self.assertEqual([first["solid"], second["solid"]], [tube["solid"], other["solid"]])
        self.assertEqual(first["geometry_sha256"], tube["geometry_sha256"])
        self.assertEqual(first["feature_id"], "B1")
        self.assertEqual(first["drawing"], tube["drawing"])
        self.assertEqual(first["source"], "https://example.org/reference")
        self.assertEqual(first["quantity"], "1")
        self.assertEqual(first["angle_deg"], "")
        self.assertEqual(float(first["clearance_min_mm"]), -.012)
        self.assertEqual(float(first["centre_x_mm"]), -3.5)
        self.assertEqual(float(first["ratio"]), 2.5)

    def test_thread_and_seat_only_export_relevant_drawing_inputs(self):
        trial = callouts()
        folder = shop_report.export_plan(self.folder, dict(self.record, items=[trial]))
        thread, seat = read_csv(folder/"features.csv")
        self.assertEqual(thread["role"], "thread")
        self.assertEqual(thread["cutting_tap"], "M12 × 1.5")
        self.assertEqual(thread["seat_min_mm"], "")
        for k, n in (("pitch_mm", 1.5), ("tap_drill_mm", 10.5), ("thread_length_mm", 10),
                     ("tap_chamfer_mm", 2), ("bottom_clearance_mm", 1), ("tip_mm", 15)):
            self.assertEqual(float(thread[k]), n)
        self.assertEqual(seat["role"], "seat")
        self.assertEqual(seat["cutting_tap"], "")
        self.assertEqual(seat["fit"], "clearance")
        self.assertEqual(float(seat["clearance_min_mm"]), .002)
        self.assertEqual(float(seat["clearance_max_mm"]), .02)
        self.assertEqual(seat["status"], "blocked")
        stock, = read_csv(folder/"cut-list.csv")
        self.assertEqual(float(stock["tool_seat_band_mm"]), .02)
        report = dict(shop_report._sections(trial))
        self.assertIn("Seat band", dict(report["Setup checks"])["Selected tools"])
        self.assertIn("exceeds", report["Feature review"][1][1])
        for feature in trial["assessment"]["features"]:
            self.assertEqual(str(report).count(feature["operation"]), 1)

    def test_escaped_csv_and_unchanged_raw_input(self):
        part = example()
        part["feature_inputs"]["drawing"] = "  =1+1"
        part["assessment"]["features"][0].update(name="@SUM(A1)", detail="＋1", source="-1")
        result = shop_report.export_plan(self.folder, dict(self.record, items=[part]))
        saved = json.loads((result/"PEAR-plan.json").read_bytes())
        self.assertEqual(saved["items"][0], part)
        row, = read_csv(result/"features.csv")
        self.assertEqual(row["drawing"], "'  =1+1")
        self.assertEqual(row["feature_name"], "'@SUM(A1)")
        self.assertEqual(row["detail"], "'＋1")
        self.assertEqual(row["source"], "'-1")
        cut, = read_csv(result/"cut-list.csv")
        self.assertEqual(cut["drawing"], row["drawing"])

    def test_pending_tube_and_legacy_bore_fallback(self):
        part = example("")
        sections = dict(shop_report._sections(part))
        self.assertIn(("Drawing reference", "Barrel Rev B"), sections["Blank and material"])
        self.assertNotIn("Bore candidates", sections)
        self.assertIn("Bearing seat", sections["Feature review"][0][1])
        rows = dict(next(s for k, s in sections.items() if k.startswith("Tube comparison")))
        self.assertIn("Maximum ID 10 mm", rows["Tube dimensions"])
        self.assertIn("Comparison pending", rows)
        self.assertNotIn("Saving vs solid", rows)
        del part["assessment"]["features"]
        self.assertIn("Bore candidates", dict(shop_report._sections(part)))
        path = self.folder/"empty.csv"
        shop_report._feature_schedule(path, [part])
        self.assertEqual(read_csv(path), [])
        self.assertIn("feature_id", path.read_text(encoding="utf-8-sig"))

    def test_feature_pagination_preserves_order_and_footer_clearance(self):
        part = example()
        result = part["assessment"]
        sample = result["features"][0]
        result["features"] = [dict(sample, id=f"B{i}", name=f"Bore {i}") for i in range(1, 121)]
        rendered = []
        draw = shop_report._Report._row

        def capture(report, heading, first, height, cells, ink):
            draw(report, heading, first, height, cells, ink)
            self.assertLessEqual(report.y, shop_report._BODY_BOTTOM)
            if heading == "Feature review":
                rendered.append((report.page, cells[0][2].splitlines()[0]))

        with patch.object(shop_report._Report, "_row", capture):
            shop_report._workshop(self.folder/"test.pdf", dict(self.record, items=[part]))
        self.assertGreater(len(set(page for page, _ in rendered)), 1)
        self.assertEqual([label for _, label in rendered], [f["id"]+"  "+f["name"] for f in result["features"]])

    def test_schedule_failure_removes_partial_bundle(self):
        with patch.object(shop_report, "_feature_schedule", side_effect=OSError("Cannot write schedule")):
            with self.assertRaisesRegex(OSError, "Cannot write schedule"):
                shop_report.export_plan(self.folder, dict(self.record, items=[example()]))
        self.assertFalse(list(self.folder.glob("plan-*")))
