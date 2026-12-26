"""Qt manufacturing state and persistence using synthetic STEP job metadata."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QProcess, QUrl
from PySide6.QtGui import QGuiApplication

import run
from . import manufacturing, shop, step_job
from .test_manufacturing import bore, geometry


class ShopState(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(["shop", "-platform", "offscreen"])

    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="PEAR shop ")
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.step = self.folder/"source.step"
        self.step.write_bytes(b"synthetic job input")
        parts = []
        for i, name in enumerate(("Plain", "Drilled"), 1):
            part = dict(geometry(), id=i, name=name, face_count=3, area_mm2=2500,
                        source_units=["mm"], triangles=40, mesh_sha256="a"*64,
                        geometry_sha256=str(i)*64)
            parts.append(part)
        parts[1]["turning"]["Z"].update(coaxial=False, non_axial_faces=1, extra_faces=1)
        parts[1]["bores"] = [dict(bore(), centre_mm=[4, 0, 15])]
        metadata = dict(filename="Two solids.step", source_sha256=run.digest(self.step),
                        revision="f"*40, parts=parts, units="mm",
                        packages={"cadquery": "test"}, sources={"manufacturing.py": "b"*64})
        step_job.write_json(self.folder/"geometry.json", metadata)
        # Simulate the worker boundary. No CAD library, mesh draw or GUI is needed.
        self.ui = shop.Shop(self.folder)
        self.ui.pending, self.ui.interrupted = self.folder, ""
        self.ui._finish(0, QProcess.NormalExit)
        self.assertTrue(self.ui.state["loaded"], self.ui.state["error"])

    def test_stock_frame_axes_and_grip(self):
        part = self.ui.state["part"]
        inputs = dict(manufacturing.defaults(), axis="X", grip=4, end=3)
        result = manufacturing.plan(part, inputs)
        # In world coordinates X is now the length and extra grip is at -X.
        self.assertEqual(shop.stock_frame(part, result), [1, -2, 0, 15, 30, 22, 32])
        result = manufacturing.plan(part, dict(inputs, axis="Z", process="turn", stock_diameter=29))
        self.assertEqual(shop.stock_frame(part, result), [2, 0, 0, 13, 2, 29, 40])

    def test_material_provenance_and_process_per_body(self):
        ui = self.ui
        self.assertFalse(ui.state["dirty"])
        self.assertEqual(ui.state["values"]["process"], "turn")
        grade = ui.grades[0]
        density, label, url = shop.GRADES[grade]
        ui.edit("material", grade)
        self.assertEqual(ui.state["ref"], dict(label=label, url=url))
        self.assertEqual(ui.state["values"]["density"], str(density))
        ui.edit("price", "5")
        ui.edit("density", "1234")
        self.assertEqual(ui.state["ref"]["url"], "")
        ui.edit("process", "mill")
        self.assertEqual(ui.state["stock"][0], 1)
        original = ui.state["values"]
        ui.select(1)
        self.assertEqual(ui.state["values"]["process"], "turn_mill")
        self.assertFalse(ui.state["values"]["density"])
        ui.edit("process", "turn")
        self.assertEqual(ui.state["result"]["status"], "blocked")
        ui.select(0)
        self.assertEqual(ui.state["values"], original)
        ui.edit("material", "Trial polymer")
        self.assertFalse(ui.state["values"]["price"])
        self.assertFalse(ui.state["values"]["density"])
        self.assertIsNone(ui.state["result"]["cost_gbp"])
        self.assertTrue(ui.state["dirty"])

    def test_missing_cad_and_invalid_restoration_leave_current_part_intact(self):
        ui = self.ui
        token = ui.state["token"]
        with patch.object(shop, "find_spec", return_value=None):
            ui.openFile(QUrl.fromLocalFile(str(self.step)))
            self.assertIn("--cad", ui.state["error"])
        self.assertEqual(ui.state["token"], token)
        bad = [ui.settings[:1], [dict(ui.settings[0], extra=""), ui.settings[1]],
               [dict(ui.settings[0], axis="Q"), ui.settings[1]]]
        for settings in bad:
            with self.assertRaises(ValueError):
                shop.validate_settings(dict(ui.info, restored=settings))

    def test_save_checks_other_parts_and_input_digest(self):
        ui = self.ui
        ui.edit("stock_length", "-2")
        self.assertTrue(ui.state["invalid"])
        ui.select(1)
        ui.save()
        self.assertEqual(ui.state["selected"], 0)
        self.assertTrue(ui.state["invalid"])
        ui.edit("stock_length", "40")
        self.step.write_bytes(b"altered source")
        ui.save()
        self.assertTrue(ui.state["error"])
        self.assertTrue(ui.state["dirty"])
        self.assertFalse(ui.state["report"])

    def test_export_plan_and_cut_list(self):
        ui = self.ui
        ui.edit("material", ui.grades[0])
        ui.edit("stock_length", "45")
        ui.select(1)
        ui.edit("process", "turn")
        ui.edit("material", "=Untrusted")
        ui.save()
        self.assertFalse(ui.state["error"], ui.state["error"])
        self.assertFalse(ui.state["dirty"])
        target = Path(QUrl(ui.state["folder"]).toLocalFile())
        self.assertEqual(run.digest(target/"source.step"), run.digest(self.step))
        self.assertTrue((target/"workshop.pdf").read_bytes().startswith(b"%PDF"))
        saved = json.loads((target/"PEAR-plan.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["source_sha256"], run.digest(self.step))
        self.assertEqual(saved["schema"], step_job.PLAN_SCHEMA)
        self.assertEqual([item["settings"] for item in saved["items"]], ui.settings)
        self.assertTrue(saved["items"][0]["density_source"]["url"])
        self.assertEqual(saved["items"][1]["assessment"]["status"], "blocked")
        with (target/"cut-list.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["name"] for row in rows], ["Plain", "Drilled"])
        self.assertEqual(float(rows[0]["stock_length_mm"]), 45)
        self.assertEqual(float(rows[0]["density_kg_m3"]), shop.GRADES[ui.grades[0]][0])
        self.assertEqual(rows[1]["status"], "blocked")
        self.assertEqual(rows[1]["material"], "'=Untrusted")
        self.assertEqual(rows[1]["geometry_sha256"], saved["items"][1]["geometry_sha256"])
        self.assertEqual(saved["items"][1]["settings"]["material"], "=Untrusted")
        ui.edit("process", "turn_mill")
        self.assertFalse(ui.state["report"])
        ui.save()
        self.assertFalse(ui.state["error"], ui.state["error"])
        self.assertNotEqual(target, Path(QUrl(ui.state["folder"]).toLocalFile()))
        self.assertEqual(saved, json.loads((target/"PEAR-plan.json").read_text(encoding="utf-8")))

    def test_oversize_plan_is_rejected_before_printing(self):
        self.ui.edit("material", "Trial material")
        with patch.object(step_job, "MAX_PLAN_BYTES", 1), patch("desktop.shop_report._workshop") as pdf:
            self.ui.save()
        pdf.assert_not_called()
        self.assertIn("JSON import limit", self.ui.state["error"])
        self.assertTrue(self.ui.state["dirty"])
        self.assertFalse(list(self.folder.glob("plan-*")))

    def test_incomplete_export_is_removed(self):
        ui = self.ui
        ui.edit("price", "5")
        with patch("desktop.shop_report._workshop", side_effect=OSError("PDF failed")):
            ui.save()
        self.assertIn("PDF failed", ui.state["error"])
        self.assertTrue(ui.state["dirty"])
        self.assertFalse(ui.state["report"])
        self.assertFalse(list(self.folder.glob("plan-*")))
