"""Exercise the optional viewer offscreen with the real worker and QML controls."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from PySide6.QtCore import QObject, QPointF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QFont, QGuiApplication, QRawFont
from PySide6.QtTest import QTest, QSignalSpy

from .__main__ import window
from .controller import Controller, SIM


class DesktopWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
        cls.app = QGuiApplication.instance() or QGuiApplication(["test", "-platform", "offscreen"])

    def test_inspect_reverify_and_recover(self):
        # Canvas diagnostics bypass QQmlEngine.warnings, even during playback.
        canvas_warnings = set()

        def watch_canvas(kind, context, message):
            if "Context2D:" in message:
                canvas_warnings.add(message)
            if previous is not None:
                previous(kind, context, message)
            else:
                print(message, file=sys.stderr)

        previous = qInstallMessageHandler(watch_canvas)
        self.addCleanup(qInstallMessageHandler, previous)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            ui = Controller(out/"jobs")
            engine = window(ui)
            win = engine.rootObjects()[0]
            warnings = QSignalSpy(engine.warnings)

            def idle():
                self.assertTrue(QSignalSpy(ui.changed).wait(30_000))
                QTest.qWait(100)
                self.assertFalse(ui.record["busy"])

            def control(name):
                # Repeater delegates live under their visual parent.
                def visual(item):
                    if item.objectName() == name:
                        return item
                    for child in item.childItems():
                        match = visual(child)
                        if match:
                            return match
                obj = win.findChild(QObject, name) or visual(win.contentItem())
                self.assertIsNotNone(obj, name)
                return obj

            def click(name, fraction=.5):
                obj = control(name)
                location = obj.mapToScene(QPointF(obj.width()*fraction, obj.height()/2))
                QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, location.toPoint())

            ui.example()
            idle()
            self.assertFalse(control("verify").isEnabled())
            click("run")
            idle()
            self.assertTrue(control("verify").isEnabled())
            self.assertIn("fine", ui.record)
            symbols = QRawFont.fromFont(QFont("DejaVu Sans"))
            for glyph in "→↗":
                self.assertTrue(symbols.supportsCharacter(ord(glyph)), glyph)
            phases = ui.record["chart"]["phases"]
            self.assertEqual([p["start"] for p in phases], [0, 800, 2000, 2800])
            click("next")
            self.assertEqual(ui.cursor["index"], 800)
            self.assertEqual(ui.cursor["phase"], "TDC hold")
            click("previous")
            self.assertEqual(ui.cursor["index"], 0)

            def check_marker():
                area, plot = control("chart"), control("trace")
                x, y = control("timeCursor"), control("valueCursor")
                self.assertAlmostEqual((x.x()+x.width()/2)/area.width(),
                                       ui.cursor["t"]/ui.record["fine"]["cycle_s"], places=5)
                axis = plot.property("seriesData").toVariant()
                channel = plot.property("channel")
                self.assertAlmostEqual((y.y()+y.height()/2)/area.height(),
                                       (axis["hi"]-ui.cursor[channel])/(axis["hi"]-axis["lo"]), places=5)

            for width, height in ((1080, 720), (1600, 900)):
                win.resize(width, height)
                QTest.qWait(100)
                cycle_height = control("chart").height()
                self.assertGreater(cycle_height, 125)
                click("chart", .35)
                self.assertAlmostEqual(ui.cursor["t"], ui.record["fine"]["cycle_s"]*.35, delta=.002)
                self.assertEqual(ui.cursor["q"], 0.)
                click("chart", .60)
                index = ui.cursor["index"]
                for i, channel in enumerate(("q", "z", "speed")):
                    click("quantity"+str(i))
                    QTest.qWait(20)
                    self.assertEqual(control("trace").property("channel"), channel)
                    self.assertEqual(ui.cursor["index"], index)
                    check_marker()
                self.assertLess(ui.cursor["speed"], 0)
                click("view1")
                QTest.qWait(40)
                self.assertGreater(control("chart").height(), 1.6 * cycle_height)
                self.assertEqual(ui.cursor["index"], index)
                check_marker()
                click("view2")
                QTest.qWait(40)
                self.assertFalse(control("chart").isVisible())
                click("view0")
                QTest.qWait(40)
                self.assertTrue(control("chart").isVisible())
                check_marker()
            QTest.keyClick(win, Qt.Key_End)
            self.assertEqual(ui.cursor["index"], 4000)
            click("play")
            QTest.qWait(150)
            click("play")
            self.assertTrue(0 < ui.cursor["index"] < 4000)
            click("verify")
            idle()
            self.assertEqual(ui.cursor["index"], 0)
            self.assertEqual(ui.record["action"], "verify")
            win.resize(1080, 720)
            QTest.qWait(150)
            self.assertFalse(win.grabWindow().isNull())
            # A rejected edit must leave the verified run intact.
            previous_run = ui.record["run_dir"]
            click("editDuty")
            QTest.qWait(100)
            control("flowField").setProperty("text", "7")
            control("rateField").setProperty("text", "40")
            self.assertFalse(control("applyDuty").isEnabled())
            self.assertEqual(ui.record["run_dir"], previous_run)
            control("flowField").setProperty("text", "4.5")
            control("rateField").setProperty("text", "75")
            click("mode2")
            click("timing2")
            self.assertTrue(control("applyDuty").isEnabled())
            click("applyDuty")
            idle()
            self.assertNotIn("fine", ui.record)
            self.assertIsNone(win.findChild(QObject, "chart"))
            self.assertEqual(ui.record["case"]["mode"], "III")
            self.assertEqual(ui.record["case"]["move_fraction"], .6)
            self.assertEqual(len(ui.record["plan"]["phases"]), 2)
            self.assertTrue((Path(previous_run)/"manifest.json").is_file())
            bad = out/"uniform-disc.json"
            bad.write_text(json.dumps(dict(json.loads((SIM/"example.json").read_bytes()), drive="disc")))
            ui.openCase(QUrl.fromLocalFile(str(bad)))
            idle()
            self.assertIn("Uniform disc", ui.record["error"])
            self.assertFalse(control("run").isEnabled())
            self.assertIsNone(win.findChild(QObject, "chart"))
            ui.example()
            idle()
            self.assertTrue(control("run").isEnabled())
            self.assertEqual(warnings.count(), 0)
            win.close()
            del engine
            self.assertFalse(canvas_warnings)
