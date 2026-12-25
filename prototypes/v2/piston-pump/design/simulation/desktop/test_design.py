"""Exercise linked design drafts, immutable inputs and real motion-only runs."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from openpyxl import load_workbook
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QSignalSpy

import run
from .controller import Controller
from . import workbook


class DesignWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(["test", "-platform", "offscreen"])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="PEAR design ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ui = Controller(self.root / "jobs")
        self.design = self.ui.design
        self.book = self.root / "Raw inputs.xlsx"
        self.ui.example()
        self.settle()

    def tearDown(self):
        self.design.watch.stop()
        self.ui.trace = None  # Release the memory-mapped trace before Windows cleanup.

    def settle(self, error=None):
        self.assertTrue(self.ui.record["busy"])
        self.assertTrue(QSignalSpy(self.ui.changed).wait(30_000), "Worker timed out")
        self.assertFalse(self.ui.record["busy"])
        if error:
            self.assertIn(error, self.ui.record["error"])
            self.assertFalse(self.ui.cursor)
            self.assertIsNone(self.ui.trace)
        else:
            self.assertNotIn("error", self.ui.record, self.ui.record.get("error"))

    def external_edit(self, key, value):
        # Exercise a real XLSX round trip, including replacement saves on disk.
        other = self.root / "Saving.xlsx"
        sheet = load_workbook(self.book)
        row = next(c.row for c in sheet["Inputs"]["E"] if c.value == key)
        sheet["Inputs"].cell(row, 4).value = value
        sheet.save(other)
        sheet.close()
        # Coarse timestamp resolution must not make the poll test intermittent.
        previous = self.book.stat().st_mtime + 4
        os.utime(other, (previous, previous))
        other.replace(self.book)
        self.design.poll()

    def test_edited_geometry_survives_run_and_reopen(self):
        ui, draft = self.ui, self.design
        parent = ui.job
        original = {k: (parent / k).read_bytes() for k in ("input.json", "features.json")}
        old_key = draft.state["key"]
        draft.edit("groove_pitch_mm", "1")
        self.assertTrue(draft.state["error"])
        self.assertFalse(draft.state["key"])
        self.assertFalse(ui.applyDesign())
        self.assertFalse(ui.applyDuty("II", 5, 70, .4))
        ui.calculate()
        self.assertEqual(ui.job, parent)
        draft.discard()
        self.assertEqual(draft.state["key"], old_key)
        features = dict(wall_mm=4, plate_mm=7, port_diameter_mm=10, port_offset_mm=17,
                        shaft_radial_clearance_mm=.3, plunger_radial_clearance_mm=.2,
                        groove_pitch_mm=9, groove_depth_mm=1.6, groove_width_mm=2.25,
                        rod_overhang_mm=12)
        for key, value in dict(features, bore_mm=75, rod_mm=10, plunger_mm=18).items():
            draft.edit(key, str(value))
        self.assertFalse(draft.state["error"])
        self.assertNotEqual(draft.state["key"], old_key)
        self.assertEqual(draft.state["derived"]["plunger_od_mm"], 74.6)
        self.assertEqual(ui.record["case"]["bore_mm"], 80)
        self.assertTrue(ui.applyDesign())
        self.settle()
        self.assertFalse(draft.state["dirty"])
        self.assertEqual(ui.record["case"]["bore_mm"], 75)
        metadata = json.loads((ui.job / "job.json").read_bytes())["parent_snapshot"]
        self.assertEqual(metadata["sha256"], run.digest(parent / "input.json"))
        self.assertEqual(metadata["features_sha256"], run.digest(parent / "features.json"))
        for name, data in original.items():
            self.assertEqual((parent / name).read_bytes(), data)
        edited = ui.job
        for name in ("input.json", "duty.json"):
            ui.openCase(QUrl.fromLocalFile(str(edited / name)))
            self.settle()
            self.assertEqual(ui.record["features"], features)
            self.assertFalse(ui.record["default_features"])
        ui.calculate()
        self.settle()
        folder = Path(ui.record["run_dir"])
        expected = run.verify(folder)
        self.assertFalse(ui.record["has_cad"])
        self.assertNotIn("cad", expected)
        self.assertEqual(expected["files_sha256"]["features.json"], ui.record["features_hash"])
        self.assertEqual(json.loads((folder / "features.json").read_bytes()), features)
        ui.openRun(QUrl.fromLocalFile(str(folder)))
        self.settle()
        self.assertEqual(ui.record["features"], features)
        self.assertEqual(draft.state["features"], features)
        self.assertAlmostEqual(ui.cursor["z"], draft.state["derived"]["bdc_mm"])
        copy = shutil.copytree(folder, self.root / "edited copy")
        with (copy / "features.json").open("ab") as stream:
            stream.write(b" ")
        ui.openRun(QUrl.fromLocalFile(str(copy)))
        self.settle("Changed, missing or additional")
        self.assertEqual(run.verify(folder), expected)

    def test_disc_resolution(self):
        self.design.edit("drive", "disc")
        self.design.edit("disc_ramp", "0.0001")
        self.assertIn("50,000", self.design.state["error"])
        self.assertFalse(self.ui.applyDesign())
        self.design.edit("disc_ramp", "0.01")
        self.assertTrue(self.ui.applyDesign())
        self.settle()
        self.assertEqual(self.ui.record["planned_n"], 5000)
        self.ui.calculate()
        self.settle()
        self.assertEqual(self.ui.record["coarse_n"], 5000)
        self.assertEqual(self.ui.record["fine"]["intervals_per_beat"], 10000)

    def test_modified_feature_snapshot_blocks_publish_and_run(self):
        self.assertTrue(self.design.create(QUrl.fromLocalFile(str(self.book))))
        contents = self.book.read_bytes()
        parent = self.ui.job
        self.design.edit("wall_mm", "7")
        with (parent / "features.json").open("ab") as stream:
            stream.write(b"\n")
        self.assertFalse(self.ui.applyDesign())
        self.assertEqual(self.ui.job, parent)
        self.assertEqual(self.book.read_bytes(), contents)
        self.design.discard()
        self.ui.calculate()
        self.settle("Geometry changed")

    def test_workbook_sync_and_conflict(self):
        ui, draft = self.ui, self.design
        self.assertTrue(draft.create(QUrl.fromLocalFile(str(self.book))))
        self.external_edit("bore_mm", 82)
        self.assertTrue(draft.state["incoming"])
        self.assertEqual(draft.state["raw"]["bore_mm"], "82")
        self.assertEqual(ui.record["case"]["bore_mm"], 80)
        draft.edit("wall_mm", "6")
        self.assertEqual(draft.state["derived"]["barrel_od_mm"], 94)
        self.assertTrue(ui.applyDesign())
        self.settle()
        raw, source, digest = workbook.read(self.book)
        self.assertEqual((raw["bore_mm"], raw["wall_mm"], source), (82, 6, "example"))
        self.assertEqual(json.loads((ui.job / "job.json").read_bytes())["workbook_sha256"], digest)
        saved = load_workbook(self.book, data_only=True)
        derived_values = {r[4]: r[3] for r in saved["Derived"].values}
        saved.close()
        self.assertEqual(derived_values["barrel_od_mm"], 94)
        self.assertTrue(draft.state["linked"])
        self.assertFalse(draft.state["dirty"])
        draft.edit("rod_mm", "9")
        self.external_edit("rod_mm", 12)
        external = self.book.read_bytes()
        self.assertTrue(draft.state["issue"])
        self.assertEqual(draft.state["raw"]["rod_mm"], "9")
        self.assertFalse(ui.applyDesign())
        self.assertEqual(self.book.read_bytes(), external)
        self.assertTrue(draft.reload())
        self.assertEqual(draft.state["raw"]["rod_mm"], "12")
        self.assertTrue(ui.applyDesign())
        self.settle()
        self.assertEqual(ui.record["case"]["rod_mm"], 12)
        self.external_edit("port_offset_mm", 1)
        self.assertTrue(draft.state["error"])
        self.assertFalse(ui.applyDesign())
        draft.discard()
        self.assertFalse(draft.state["linked"])
        self.assertFalse(draft.state["dirty"])
        self.assertEqual(workbook.read(self.book)[0]["port_offset_mm"], 1)
