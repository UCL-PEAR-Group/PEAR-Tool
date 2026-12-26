"""Exercise linked design drafts, immutable inputs and real motion-only runs."""
import json
import math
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
from . import parts, workbook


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

    def test_component_specifications_survive_motion_run(self):
        ui, draft = self.ui, self.design
        parent, nominal = ui.job, draft.state
        self.assertEqual(nominal["spec"], parts.blank())
        draft.selectPart(4)
        self.assertFalse(draft.state["dirty"])
        draft.edit("plunger_material", "Acetal (POM)")
        draft.edit("plunger_plunger_od_mm_lo", "-0.05")
        self.assertTrue(draft.state["error"])
        self.assertFalse(ui.applyDesign())
        self.assertEqual(draft.state["key"], nominal["key"])
        draft.edit("plunger_plunger_od_mm_hi", "+0.02")
        draft.edit("barrel_bore_mm_lo", "0")
        draft.edit("barrel_bore_mm_hi", "+0.1")
        self.assertFalse(draft.state["error"])
        expected = parts.validate(draft.state["spec"])
        self.assertEqual(ui.record["components"], parts.blank())
        self.assertTrue(ui.applyDesign())
        self.settle()
        self.assertEqual(draft.selection, 4)
        self.assertEqual(ui.record["components"], expected)
        for key in ("case", "features", "derived", "key"):
            self.assertEqual(draft.state[key], nominal[key])
        metadata = json.loads((ui.job / "job.json").read_bytes())["parent_snapshot"]
        self.assertEqual(metadata["components_sha256"], run.digest(parent / "components.json"))
        self.assertNotEqual(metadata["components_sha256"], ui.record["components_hash"])
        ui.openCase(QUrl.fromLocalFile(str(ui.job / "input.json")))
        self.settle()
        self.assertEqual(draft.state["spec"], expected)
        ui.calculate()
        self.settle()
        folder = Path(ui.record["run_dir"])
        manifest = run.verify(folder)
        self.assertNotIn("cad", manifest)
        self.assertEqual(manifest["files_sha256"]["components.json"], ui.record["components_hash"])
        document = json.loads((folder / "components.json").read_bytes())
        self.assertEqual(document, dict(schema="PEAR-components-1", fields=expected))

        # A legacy CLI run has no drawing file. The same command must give an
        # identical motion history and must not inherit the previous material.
        legacy = self.root / "motion only"
        run.execute(parent / "input.json", legacy)
        self.assertEqual(run.digest(legacy / "cycle.csv"), run.digest(folder / "cycle.csv"))
        ui.openRun(QUrl.fromLocalFile(str(legacy)))
        self.settle()
        self.assertEqual(draft.state["spec"], parts.blank())
        self.assertFalse((legacy / "components.json").exists())
        ui.openRun(QUrl.fromLocalFile(str(folder)))
        self.settle()
        self.assertEqual(draft.state["spec"], expected)
        piston = draft.state["fits"][0]
        self.assertAlmostEqual(piston["low"], .28)
        self.assertAlmostEqual(piston["high"], .45)
        copy = shutil.copytree(folder, self.root / "changed material")
        (copy / "components.json").write_bytes(b"{}")
        ui.openRun(QUrl.fromLocalFile(str(copy)))
        self.settle("Changed, missing or additional")
        self.assertEqual(run.verify(folder), manifest)

    def test_modified_component_snapshot_blocks_apply_and_run(self):
        parent = self.ui.job
        self.design.edit("rod_material", "Stainless steel 316L")
        with (parent / "components.json").open("ab") as stream:
            stream.write(b" ")
        self.assertFalse(self.ui.applyDesign())
        self.assertEqual(self.ui.job, parent)
        self.design.discard()
        self.assertEqual(self.design.state["spec"], parts.blank())
        self.ui.calculate()
        self.settle("Component specifications changed")

    def test_drive_change_is_atomic_and_draft_local(self):
        ui, draft = self.ui, self.design
        screw = draft.state["case"]
        changes = QSignalSpy(draft.changed)
        draft.edit("drive", "disc")
        self.assertEqual(changes.count(), 1)
        self.assertFalse(draft.state["error"])
        matched = draft.state["case"]["disc_ramp"]
        self.assertAlmostEqual(math.pi / (2 * (1 - matched)), 1.875)
        self.assertEqual(draft.state["case"], dict(screw, drive="disc", disc_ramp=matched))
        self.assertEqual(ui.record["case"], screw)
        draft.edit("disc_ramp", "0.2100")
        draft.edit("drive", "screw")
        self.assertEqual(draft.state["case"], screw)
        self.assertFalse(draft.state["dirty"])
        draft.edit("drive", "disc")
        self.assertEqual(draft.state["raw"]["disc_ramp"], "0.2100")
        draft.discard()
        draft.edit("drive", "disc")
        self.assertEqual(draft.state["case"]["disc_ramp"], matched)
        draft.edit("disc_ramp", "0.31")
        draft.edit("drive", "screw")
        ui.example()
        self.settle()
        draft.edit("drive", "disc")
        self.assertEqual(draft.state["case"]["disc_ramp"], matched)

    def test_drive_changes_preserve_workbook_inputs(self):
        ui, draft = self.ui, self.design
        self.assertTrue(draft.create(QUrl.fromLocalFile(str(self.book))))
        draft.edit("drive", "disc")
        matched = draft.state["case"]["disc_ramp"]
        draft.edit("disc_ramp", ".2")
        draft.edit("drive", "screw")
        self.external_edit("bore_mm", 82)
        draft.edit("drive", "disc")
        self.assertEqual(draft.state["case"]["disc_ramp"], matched)
        self.assertTrue(draft.reload())
        # An external drive-only change retains the supplied zero, even
        # where the selected duty requires ramps. Apply must remain blocked.
        self.external_edit("drive", "disc")
        self.assertEqual(draft.state["raw"]["disc_ramp"], "0")
        self.assertIn("Uniform disc", draft.state["error"])
        self.assertFalse(ui.applyDesign())
        self.external_edit("mode", "I")
        self.external_edit("move_fraction", .5)
        self.assertFalse(draft.state["error"])
        draft.edit("drive", "screw")
        draft.edit("drive", "disc")
        self.assertEqual(draft.state["case"]["disc_ramp"], 0)
        draft.edit("disc_ramp", ".25")
        self.assertEqual(workbook.read(self.book)[0]["disc_ramp"], 0)
        self.assertTrue(ui.applyDesign())
        self.settle()
        self.assertEqual(workbook.read(self.book)[0]["disc_ramp"], .25)
        draft.edit("drive", "screw")
        draft.edit("drive", "disc")
        self.assertFalse(draft.state["dirty"])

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

    def test_linked_components_and_legacy_upgrade(self):
        ui, draft = self.ui, self.design
        self.assertTrue(draft.create(QUrl.fromLocalFile(str(self.book))))
        xlsx = load_workbook(self.book)
        sheet = xlsx["Components"]
        row = next(c.row for c in sheet["G"] if c.value == "barrel_bore_mm")
        sheet.cell(row, 2).value = "Acrylic (PMMA)"
        sheet.cell(row, 5).value = 0
        sheet.cell(row, 6).value = .1
        xlsx.save(self.book)
        xlsx.close()
        changed = self.book.stat().st_mtime + 4
        os.utime(self.book, (changed, changed))
        draft.poll()
        self.assertTrue(draft.state["incoming"])
        self.assertEqual(draft.state["raw"], draft.state["original"])
        self.assertEqual(draft.state["spec"]["barrel_material"], "Acrylic (PMMA)")
        self.assertEqual(ui.record["components"], parts.blank())
        draft.edit("plunger_material", "PEEK")
        self.assertTrue(ui.applyDesign())
        self.settle()
        raw, source, digest, spec = workbook.read(self.book, include_parts=True)
        self.assertEqual(spec, ui.record["components"])
        self.assertEqual(spec["barrel_bore_mm_hi"], "0.1")
        self.assertEqual(spec["plunger_material"], "PEEK")
        self.assertEqual(digest, draft.digest)

        # A two-sheet workbook must not clear previously specified components.
        draft.unlink()
        old = self.root / "Legacy.xlsx"
        workbook.create(old, raw, draft.state["derived"], source)
        self.assertIsNone(workbook.read(old, include_parts=True)[3])
        self.assertTrue(draft.link(QUrl.fromLocalFile(str(old))))
        self.assertEqual(draft.state["spec"], spec)
        draft.edit("wall_mm", "6")
        self.assertTrue(ui.applyDesign())
        self.settle()
        self.assertEqual(workbook.read(old, include_parts=True)[3], spec)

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
