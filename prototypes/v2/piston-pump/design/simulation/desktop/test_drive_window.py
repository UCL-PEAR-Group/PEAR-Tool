"""Drive view, applied snapshots and playback with the real Qt and C++ pipeline."""
import math
import os
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QEventLoop, QTimer, QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest, QSignalSpy

from .__main__ import window
from .controller import Controller


class DriveWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
        cls.app = QGuiApplication.instance() or QGuiApplication(["drive", "-platform", "offscreen"])

    def test_preview_change_run_and_seek(self):
        with tempfile.TemporaryDirectory() as root:
            ui = Controller(Path(root))
            engine = window(ui)
            win = engine.rootObjects()[0]
            win.resize(1080, 720)
            warnings = QSignalSpy(engine.warnings)

            def item(name):
                def find(node):
                    if not node.isVisible():
                        return None
                    if node.objectName() == name:
                        return node
                    for child in node.childItems():
                        match = find(child)
                        if match:
                            return match
                result = find(win.contentItem())
                self.assertIsNotNone(result, name)
                return result

            def click(name, fraction=.5):
                control = item(name)
                p = control.mapToScene(QPointF(control.width()*fraction, control.height()/2))
                QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, p.toPoint())
                QTest.qWait(35)

            def idle():
                if ui.record["busy"]:
                    self.assertTrue(QSignalSpy(ui.changed).wait(30_000))
                self.assertNotIn("error", ui.record)
                QTest.qWait(90)

            def check_frame(kind, angle):
                orbit = item("orbit")
                self.assertEqual(orbit.property("drive"), kind)
                self.assertAlmostEqual(orbit.property("shaftAngle"), angle)
                frame = item("solidImage")
                for _ in range(100):
                    loop = QEventLoop()
                    QTimer.singleShot(40, loop.quit)
                    loop.exec()
                    if frame.property("displayed").toString() == frame.property("target"):
                        self.assertFalse(frame.property("sourceSize").isEmpty())
                        return
                self.fail("Drive frame did not load")

            ui.example()
            idle()
            click("view5")
            click("pose0")
            check_frame(1, 0)
            # The orientation triad offers opposite orthographic views
            # without moving the assembly or changing the engineering inputs.
            click("axisX")
            self.assertAlmostEqual(item("orbit").property("vertical").y(), -1)
            click("axisX")
            self.assertAlmostEqual(item("orbit").property("vertical").y(), 1)
            click("axisZ")
            self.assertAlmostEqual(item("orbit").property("yaw"), 90)
            click("home3d")
            self.assertFalse(ui.design.state["dirty"])
            click("run")
            idle()
            self.assertEqual(win.property("view"), 5)
            click("pose3")
            self.assertLess(ui.cursor["rpm"], 0)
            self.assertEqual(ui.cursor["index"], 2400)
            check_frame(1, math.pi*ui.record["case"]["stroke_mm"]/12)
            click("driveKind1")
            self.assertTrue(ui.design.state["dirty"])
            self.assertEqual(item("driveRpm").property("text"), "—")
            self.assertEqual(ui.design.state["case"]["drive"], "disc")
            click("pose3")
            check_frame(2, 1.5*math.pi)
            click("pose2")
            check_frame(2, math.pi)
            self.assertAlmostEqual(item("orbit").property("position"), ui.record["fine"]["tdc_mm"])
            click("applyDraft")
            idle()
            self.assertNotIn("fine", ui.record)
            click("run")
            idle()
            self.assertEqual(ui.record["case"]["drive"], "disc")
            self.assertIn("drive.hpp", (ui.job/"job.json").read_text())
            for pose, index, angle in [(0, 0, 0), (1, 400, .5), (2, 800, 1), (3, 2400, 1.5)]:
                click(f"pose{pose}")
                self.assertEqual(ui.cursor["index"], index)
                self.assertAlmostEqual(ui.cursor["angleRad"], math.pi*angle)
                self.assertGreaterEqual(ui.cursor["rpm"], 0)
            check_frame(2, 1.5*math.pi)
            click("driveProfile", .1)
            self.assertAlmostEqual(ui.cursor["rpm"], 104.44543, places=4)
            click("view1")
            click("quantity3")
            self.assertEqual(item("trace").property("channel"), "rpm")
            self.assertAlmostEqual(item("trace").property("value"), ui.cursor["rpm"])
            self.assertEqual(warnings.count(), 0)
            win.close()
            del win, engine
