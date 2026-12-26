"""Exercise the optional viewer offscreen with the real worker and QML controls."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from PySide6.QtCore import QEventLoop, QTimer, QObject, QPointF, Qt, QUrl, qInstallMessageHandler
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

            def replace_number(name, value):
                click(name)
                QTest.keyClick(win, Qt.Key_A, Qt.ControlModifier)
                for digit in value:
                    QTest.keyClick(win, digit)
                    QTest.qWait(30)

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

            # The 3D scene uses the very same sample and pose as the timeline.
            click("view3")
            QTest.qWait(100)
            orbit = control("orbit")
            self.assertTrue(orbit.isVisible())
            self.assertAlmostEqual(orbit.property("position"), ui.cursor["z"])
            # Let the asynchronous Python image provider acquire the GIL.
            frame = orbit.findChild(QObject, "solidImage")
            def await_frame():
                for _ in range(60):
                    loop = QEventLoop()
                    QTimer.singleShot(40, loop.quit)
                    loop.exec()
                    if frame.property("progress") == 1 and frame.property("source").toString() == frame.property("target"):
                        self.assertFalse(frame.property("sourceSize").isEmpty())
                        return frame.property("target")
                self.fail("Timed out waiting for the current assembly frame")
            first = await_frame()
            click("next")
            self.assertNotEqual(first, await_frame())
            self.assertEqual(ui.cursor["index"], 800)
            self.assertAlmostEqual(orbit.property("position"), ui.cursor["z"])
            for button, mode in enumerate((1, 0, 2, 3, 4)):
                click("cut"+str(button))
                self.assertEqual(orbit.property("mode"), mode)
                self.assertEqual(orbit.isVisible(), mode != 4)
            click("cut0")
            click("rear")
            self.assertEqual(orbit.property("yaw"), -90)
            click("zoomIn")
            self.assertGreater(orbit.property("zoom"), 1)
            click("home3d")
            self.assertEqual(orbit.property("zoom"), 1)
            # Pick the exposed plunger from the actual frame. Dragging rotates
            # the camera without changing the selection.
            await_frame()
            start = orbit.mapToScene(QPointF(orbit.width()*.5, orbit.height()*.38)).toPoint()
            QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, start)
            QTest.qWait(70)
            self.assertEqual(ui.design.selection, 4)
            self.assertEqual(orbit.property("highlighted"), 4)
            self.assertFalse(ui.design.state["dirty"])
            QTest.mousePress(win, Qt.LeftButton, Qt.NoModifier, start)
            QTest.mouseMove(win, start+QPointF(80,20).toPoint())
            QTest.mouseRelease(win, Qt.LeftButton, Qt.NoModifier, start+QPointF(80,20).toPoint())
            self.assertEqual(ui.design.selection, 4)
            self.assertNotEqual(orbit.property("yaw"), -30)
            click("home3d")
            await_frame()

            # The picked plunger point stays under the cursor through a pole
            # crossing and cursor-centred zoom. Pan translates it in pixels.
            marker = orbit.findChild(QObject, "pivotMark")

            def pivot():
                return marker.mapToScene(QPointF(marker.width()/2, marker.height()/2))

            def middle_drag(dx, dy, modifiers=Qt.NoModifier):
                end = start + QPointF(dx, dy).toPoint()
                QTest.mousePress(win, Qt.MiddleButton, modifiers, start)
                QTest.mouseMove(win, end)
                QTest.mouseRelease(win, Qt.MiddleButton, modifiers, end)

            QTest.mouseClick(win, Qt.MiddleButton, Qt.NoModifier, start)
            self.assertTrue(marker.isVisible())
            anchor = pivot()
            self.assertLess((anchor - start).manhattanLength(), 1.5)
            middle_drag(0, orbit.height()*.54)
            self.assertLess(orbit.property("vertical").x(), 0)
            self.assertLess((pivot() - anchor).manhattanLength(), .01)
            await_frame()
            # QTest's wheel helper takes native screen pixels.
            QTest.wheelEvent(win, QPointF(start)*win.devicePixelRatio(), QPointF(0, 120).toPoint())
            zoom = orbit.property("zoom")
            self.assertGreater(zoom, 1)
            middle_drag(0, -35, Qt.ShiftModifier)
            self.assertGreater(orbit.property("zoom"), zoom)
            self.assertLess((pivot() - start).manhattanLength(), 2)
            before = pivot()
            middle_drag(30, 18, Qt.ControlModifier)
            self.assertLess((pivot() - before - QPointF(30, 18)).manhattanLength(), .01)
            QTest.keyClick(win, Qt.Key_Escape)
            self.assertFalse(marker.isVisible())
            QTest.keyClick(win, Qt.Key_F)
            self.assertEqual(orbit.property("zoom"), 1)
            self.assertEqual(orbit.property("span"), 0)
            self.assertLess(orbit.property("vertical").x(), 0)
            self.assertEqual(ui.design.selection, 4)
            click("home3d")
            replace_number("component-groove_width_mm", "3.2")
            self.assertEqual(ui.design.state["features"]["groove_width_mm"], 3.2)
            click("chooseMaterial")
            QTest.qWait(120)
            click("materialOption4")
            QTest.qWait(120)
            self.assertEqual(ui.design.state["spec"]["plunger_material"], "Acetal (POM)")
            click("partTab1")
            QTest.qWait(50)
            replace_number("spec-plunger_plunger_od_mm_lo", "-0.05")
            self.assertFalse(control("applyDraft").isEnabled())
            self.assertTrue(ui.design.state["key"])
            replace_number("spec-plunger_plunger_od_mm_hi", "0.02")
            self.assertTrue(control("applyDraft").isEnabled())
            click("part1")
            QTest.qWait(50)
            self.assertEqual(ui.design.selection, 1)
            replace_number("spec-barrel_bore_mm_lo", "-0.02")
            replace_number("spec-barrel_bore_mm_hi", "0.05")
            self.assertIn("0.26 to 0.4 mm", control("fitRange").property("text"))
            QTest.keyClick(win, Qt.Key_3, Qt.ControlModifier)
            QTest.qWait(50)
            self.assertEqual(win.property("view"), 4)
            click("sheetTab2")
            QTest.qWait(50)
            self.assertEqual(control("sheetSpec-plunger_material").property("text"), "Acetal (POM)")
            replace_number("sheetSpec-barrel_bore_mm_lo", "-0.30")
            self.assertEqual(control("spec-barrel_bore_mm_lo").property("text"), "-0.30")
            self.assertIn("-0.02 to 0.4 mm", control("fitRange").property("text"))
            click("discardDraft")
            self.assertEqual(ui.design.state["spec"]["plunger_material"], "")
            self.assertEqual(ui.cursor["index"], 800)
            click("sheetTab0")
            QTest.qWait(60)

            replace_number("sheet-bore_mm", "7")
            self.assertTrue(ui.design.state["error"])
            self.assertFalse(control("applyDraft").isEnabled())
            replace_number("sheet-bore_mm", "76")
            self.assertEqual(control("form-bore_mm").property("text"), "76")
            replace_number("form-bore_mm", "78")
            self.assertEqual(control("sheet-bore_mm").property("text"), "78")
            self.assertTrue(control("applyDraft").isEnabled())
            self.assertFalse(control("run").isVisible())
            self.assertEqual(ui.record["case"]["bore_mm"], 80)
            click("discardDraft")
            self.assertEqual(control("sheet-bore_mm").property("text"), "80")
            self.assertEqual(ui.cursor["index"], 800)
            click("view0")
            click("previous")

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
                section = control("cycleSection")
                self.assertTrue(section.isVisible())
                self.assertTrue(control("cycleSolid").isVisible())
                width_pair = section.width()
                click("quick0")
                QTest.qWait(40)
                self.assertGreater(section.width(), width_pair)
                self.assertFalse(control("cycleSolid").isVisible())
                click("quick1")
                QTest.qWait(40)
                self.assertAlmostEqual(control("cycleSolid").property("position"), ui.cursor["z"])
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
