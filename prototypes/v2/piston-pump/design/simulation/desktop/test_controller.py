"""Exercise the real Qt process boundary without a display or QML window."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QSignalSpy

import run
from .controller import Controller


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
