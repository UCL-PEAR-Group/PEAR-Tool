"""Exercise the real Qt process boundary without a display or QML window."""
import json
import math
from pathlib import Path
import shutil
import tempfile
import unittest

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QSignalSpy

import run
from .controller import Controller
from .duty import propose


class DesktopController(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(["test", "-platform", "offscreen"])

    def settle(self, controller, error=None):
        # A new job must clear the previous result before the event loop resumes.
        self.assertTrue(controller.record["busy"])
        self.assertFalse(controller.cursor)
        self.assertIsNone(controller.trace)
        self.assertFalse({"case", "fine", "image", "run_dir"} & controller.record.keys())
        self.assertTrue(QSignalSpy(controller.changed).wait(30_000), "Worker timed out")
        self.assertFalse(controller.record["busy"])
        if error:
            self.assertIn(error, controller.record["error"])
            self.assertFalse(controller.cursor)
            self.assertIsNone(controller.trace)
            self.assertFalse({"case", "fine", "image", "run_dir"} & controller.record.keys())
        else:
            self.assertNotIn("error", controller.record, controller.record.get("error"))

    def test_case_to_verified_run_and_back(self):
        with tempfile.TemporaryDirectory(prefix="PEAR Qt ") as tmp:
            source = Path(tmp)/"exported case.json"
            original = (run.HERE/"example.json").read_bytes()
            source.write_bytes(original)
            url = QUrl.fromLocalFile(str(source))
            ui = Controller(Path(tmp)/"desktop jobs")
            ui.openCase(url)
            self.settle(ui)
            digest = ui.record["case_hash"]
            self.assertEqual(digest, run.digest(source))
            source.write_text(json.dumps(dict(json.loads(original), drive="disc", disc_ramp=.15)))
            ui.calculate()
            first = ui.job
            ui.calculate()
            ui.openCase(url)
            self.assertEqual(ui.job, first)
            self.settle(ui)
            folder = Path(ui.record["run_dir"])
            self.assertEqual(ui.record["case_hash"], digest)
            self.assertEqual((folder/"case.json").read_bytes(), original)

            fine = ui.record["fine"]
            self.assertEqual(ui.cursor["index"], 0)
            self.assertAlmostEqual(ui.cursor["z"], fine["bdc_mm"])
            for row, phase in ((0, "Advance"), (799, "Advance"), (800, "TDC hold"),
                               (1999, "TDC hold"), (2000, "Return"), (2400, "Return"),
                               (2800, "BDC hold"), (4000, "BDC hold")):
                ui.select(row)
                self.assertEqual(ui.cursor["phase"], phase)
                self.assertEqual(ui.cursor["speed"], 1000 * ui.trace[row, 3])
            ui.select(int(ui.trace[:, 1].argmax()))
            self.assertAlmostEqual(ui.cursor["z"], fine["tdc_mm"])
            ui.seek(.35)  # Inside the first hold in the two-beat 40% example.
            self.assertAlmostEqual(ui.cursor["t"], .35*fine["cycle_s"])
            self.assertAlmostEqual(ui.cursor["z"], fine["tdc_mm"])
            self.assertEqual(ui.cursor["q"], 0)
            ui.seek(1.)
            self.assertEqual(ui.cursor["index"], len(ui.trace)-1)
            self.assertAlmostEqual(ui.cursor["z"], fine["bdc_mm"])

            ui.openCase(url)
            self.settle(ui)
            self.assertEqual(ui.record["case"]["drive"], "disc")
            self.assertNotIn("fine", ui.record)
            self.assertFalse(ui.cursor)

            copy = shutil.copytree(folder, Path(tmp)/"existing run")
            ui.openRun(QUrl.fromLocalFile(str(copy)))
            self.settle(ui)
            self.assertTrue(Path(ui.record["run_dir"]).samefile(copy))
            self.assertEqual(ui.record["case_hash"], digest)
            self.assertEqual((ui.job/"input.json").read_bytes(), original)
            self.assertEqual(run.verify(copy)["motion"][-1], fine)
            with (copy/"cycle.csv").open("ab") as stream:
                stream.write(b"\n")
            ui.verify()
            self.settle(ui, "Changed, missing or additional")
            self.assertIn("Changed", (ui.job/"worker.log").read_text())
            self.assertEqual(run.verify(folder)["motion"][-1], fine)

    def test_duty_preserves_snapshot_and_fixed_hardware(self):
        with tempfile.TemporaryDirectory(prefix="PEAR duty ") as tmp:
            ui = Controller(Path(tmp))
            ui.example()
            self.settle(ui)
            parent = ui.job/"input.json"
            original = parent.read_bytes()
            digest = ui.record["case_hash"]
            for draft in (("II", 7, 40, .4), ("I", 0, 80, .6), ("I", 5, math.nan, .6),
                          ("IV", 5, 70, .4), ("I", 4, 70, .3)):
                self.assertTrue(ui.previewDuty(*draft)["error"])
                self.assertFalse(ui.applyDuty(*draft))
                self.assertEqual(ui.job, parent.parent)
                self.assertEqual(ui.record["case_hash"], digest)
            self.assertAlmostEqual(ui.previewDuty("II", 5, 70, .4)["stroke_mm"],
                                   ui.record["case"]["stroke_mm"], places=10)
            draft = ("III", 4.5, 75, .6)
            preview = ui.previewDuty(*draft)
            self.assertEqual(preview["error"], "")
            self.assertAlmostEqual(preview["stroke_mm"], 60000 / (math.pi * 40**2))
            self.assertTrue(ui.applyDuty(*draft))
            self.assertFalse(ui.applyDuty(*draft))
            self.settle(ui)
            self.assertEqual(parent.read_bytes(), original)
            self.assertNotEqual(ui.record["case_hash"], digest)
            self.assertEqual(ui.record["case"], dict(json.loads(original), mode="III",
                             flow_L_min=4.5, rate_bpm=75, move_fraction=.6,
                             stroke_mm=preview["stroke_mm"]))
            self.assertIn("replenishment", ui.record["advisory"])
            job = json.loads((ui.job/"job.json").read_bytes())
            self.assertEqual(job["parent_snapshot"], dict(path=str(parent), sha256=digest,
                             features_sha256=run.digest(parent.parent/"features.json"),
                             components_sha256=run.digest(parent.parent/"components.json")))
            derived = (ui.job/"input.json").read_bytes()
            self.assertEqual((ui.job/"duty.json").read_bytes(), derived)
            ui.calculate()
            self.settle(ui)
            folder = Path(ui.record["run_dir"])
            self.assertEqual((folder/"case.json").read_bytes(), derived)
            self.assertAlmostEqual(ui.record["fine"]["ideal_mean_L_min"], 4.5)
            ui.seek(.6)
            self.assertEqual(ui.cursor["phase"], "Return")
            (ui.job/"input.json").write_bytes(derived + b"\n")
            self.assertFalse(ui.applyDuty("I", 4, 80, .5))
            self.assertEqual(ui.record["run_dir"], str(folder))
            self.assertEqual((folder/"case.json").read_bytes(), derived)

    def test_uniform_disc_duty(self):
        disc = dict(json.loads((run.HERE/"example.json").read_bytes()), drive="disc",
                    mode="I", move_fraction=.5, source="trial")
        disc["stroke_mm"] *= .995
        run.validate(disc)
        for mode, fraction in (("II", .5), ("I", .4), ("III", .6)):
            case, preview = propose(disc, mode, 4, 75, fraction)
            self.assertIsNone(case)
            self.assertIn("Uniform disc", preview["error"])
        self.assertEqual(propose(disc, "III", 4, 75, .5)[0]["source"], "trial")
