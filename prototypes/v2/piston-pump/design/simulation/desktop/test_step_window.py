"""Exercise the optional STEP workflow with the real CAD process and Qt scene."""
import json
import math
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from PySide6.QtCore import QEventLoop, QTimer, QPointF, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest, QSignalSpy

from .__main__ import window
from .controller import Controller


class StepWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
        cls.app = QGuiApplication.instance() or QGuiApplication(["step", "-platform", "offscreen"])

    def test_import_plan_and_reopen(self):
        with tempfile.TemporaryDirectory(prefix="PEAR machining ") as root:
            ui = Controller(Path(root))
            engine = window(ui)
            win = engine.rootObjects()[0]
            win.resize(1080, 720)
            shop = win.property("shop")
            warnings = QSignalSpy(engine.warnings)

            def item(name, required=True):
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
                if required:
                    self.assertIsNotNone(result, name)
                return result

            def click(name):
                control = item(name)
                p = control.mapToScene(QPointF(control.width()/2, control.height()/2))
                QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, p.toPoint())
                QTest.qWait(45)

            def wait_for(condition, seconds):
                for _ in range(seconds*20):
                    loop = QEventLoop()
                    QTimer.singleShot(50, loop.quit)
                    loop.exec()
                    if condition():
                        return
                self.fail("Timed out waiting for STEP job or scene")

            def loaded():
                wait_for(lambda: not shop.state["busy"], 90)
                self.assertFalse(shop.state["error"], shop.state["error"])
                wait_for(lambda: item("solidImage", False) is not None, 5)
                frame = item("solidImage")
                wait_for(lambda: frame.property("displayed").toString() == frame.property("target")
                         and not frame.property("sourceSize").isEmpty(), 10)

            def enter(name, text):
                click("stock-"+name)
                QTest.keyClick(win, Qt.Key_A, Qt.ControlModifier)
                for ch in text:
                    QTest.keyClick(win, ord(ch))
                QTest.qWait(40)
                self.assertEqual(shop.state["values"][name], text)

            try:
                ui.example()
                wait_for(lambda: not ui.record["busy"], 30)
                self.assertNotIn("error", ui.record)
                original = json.dumps(ui.record, sort_keys=True)
                click("view6")
                ui.design.edit("rod_material", "Stainless steel 316L")
                click("usePump")
                loaded()
                self.assertEqual(len(shop.state["parts"]), 5)
                shop.select(shop.state["parts"].index("Rod"))
                self.assertEqual(item("stockGrade").property("displayText"), "Stainless steel 316L")
                self.assertEqual(shop.state["values"]["density"], "")
                ui.design.discard()
                shop.select(shop.state["parts"].index("Barrel"))
                loaded()
                click("stockForm1")
                shop.featureEdit(0, "tube_id", "76")
                self.assertAlmostEqual(shop.state["result"]["tube"]["max_id_mm"], 78)
                self.assertEqual(shop.state["stock"][-1], 76)
                rear = shop.state["parts"].index("Rear plate")
                shop.select(rear)
                loaded()
                self.assertEqual(item("solidPicker").property("currentIndex"), rear)
                self.assertEqual(len(shop.state["result"]["holes"]), 3)
                click("reviewPage2")
                item("boreRole").forceActiveFocus()
                QTest.keyClick(win, Qt.Key_Down)
                QTest.qWait(50)
                self.assertEqual(shop.state["result"]["features"][0]["role"], "port")
                marker = item("solidImage").property("target").split("/")[-1]
                self.assertTrue(marker.startswith("1,"), marker)
                click("nextFeature")
                self.assertNotEqual(item("solidImage").property("target").split("/")[-1], marker)
                click("reviewPage3")
                self.assertEqual(item("accessBore").property("currentIndex"), 1)
                click("prevBore")
                click("reviewPage2")
                self.assertEqual(item("featurePicker").property("currentIndex"), 0)
                click("reviewPage0")
                click("route1")
                self.assertEqual(shop.state["result"]["status"], "blocked")
                click("route0")
                click("setupAxis0")
                self.assertEqual(shop.state["values"]["axis"], "X")
                click("setupAxis2")
                click("route2")
                self.assertEqual(shop.state["result"]["status"], "review")
                enter("stock_diameter", "0")
                self.assertTrue(shop.state["invalid"])
                enter("stock_diameter", "85")
                self.assertEqual(shop.state["result"]["status"], "blocked")
                enter("stock_diameter", "100")
                enter("grip", "8")
                self.assertAlmostEqual(shop.state["result"]["required"]["length"], 18)
                item("stockGrade").forceActiveFocus()
                QTest.keyClick(win, Qt.Key_Down)
                QTest.qWait(45)
                self.assertEqual(shop.state["values"]["material"], "Aluminium 6082")
                self.assertGreater(shop.state["result"]["mass_kg"], 0)
                click("showBlank")
                self.assertFalse(item("showBlank").property("checked"))
                click("reviewPage1")
                shop.select((rear+1) % 5)
                self.assertEqual(item("stock-grip").property("text"), "0")
                shop.select(rear)
                self.assertEqual(item("stock-grip").property("text"), "8")
                click("compareSites")
                click("choose-roberts")
                self.assertEqual(shop.state["site"], "roberts")
                self.assertEqual(shop.state["setup"]["access"], "unknown")
                enter_field = item("site-machine")
                enter_field.forceActiveFocus()
                QTest.keyClick(win, Qt.Key_7)
                self.assertEqual(shop.state["setup"]["machine"], "7")
                shop.editWorkshop("evidence", "Synthetic test only")
                click("enterLimits")
                enter("limit_u", "95")
                self.assertEqual(shop.state["result"]["status"], "blocked")
                click("site1")
                self.assertEqual(shop.state["site"], "mechspace")
                self.assertEqual(shop.state["values"]["limit_u"], "")
                self.assertEqual(shop.state["result"]["status"], "review")
                self.assertEqual(shop.state["comparison"][1]["status"], "blocked")
                shop.editWorkshop("machine", "Example A")
                shop.editWorkshop("evidence", "Synthetic record")
                for k in ("limit_length", "limit_diameter", "limit_u", "limit_v"):
                    shop.edit(k, "125")
                click("saveSetup")
                self.assertTrue(shop.state["presets"])
                shop.editWorkshop("tools", "yes")
                shop.featureEdit(0, "ld", "5")
                self.assertEqual(shop.state["setup"]["tools"], "unknown")
                shop.editWorkshop("tools", "yes")
                shop.loadMachine(0)
                self.assertEqual(shop.state["result"]["tool_inputs"]["ld"], "")
                self.assertEqual(shop.state["setup"]["tools"], "unknown")
                # A working tool can pass the hole while its holder hits the clamp.
                def trial():
                    return shop.state["result"]["access"]["rows"][0]

                click("reviewPage3")
                self.assertEqual(trial()["assigned"], ["+Z"])
                click("approach-Z")
                self.assertEqual(trial()["selected"], "-Z")
                click("approach+Z")
                click("trialTool")
                self.assertEqual(item("access-diameter").property("text"), "12")
                click("accessPage2")
                click("fixtureMode1")
                self.assertEqual(trial()["raw"]["fixture"], "box")
                self.assertEqual(len(trial()["frame"]), 18)
                self.assertEqual(len(item("solidImage").property("target").split("/")[-1].split(",")), 18)
                shop.accessEdit(1, "projection", "1")
                self.assertTrue(shop.state["featureError"])
                self.assertFalse(item("runSweep").isEnabled())
                shop.accessEdit(1, "projection", "16")
                shop.accessEdit(1, "holder", "36")
                self.assertTrue(item("runSweep").isEnabled())
                click("runSweep")
                loaded()
                self.assertEqual(trial()["sweep"]["state"], "conflict")
                self.assertEqual(shop.state["result"]["status"], "blocked")
                self.assertIn("holder / fixture", trial()["detail"])
                # The clamp clips both ends of the circular segment at y = ±8 mm.
                r, d, h = 18, 15, 8
                area = h*math.sqrt(r*r-h*h) + r*r*math.asin(h/r) - 2*d*h
                self.assertAlmostEqual(trial()["sweep"]["checks"][-1]["volume_mm3"], 4*area, places=4)
                shop.editWorkshop("access", "no")
                self.assertEqual(shop.state["result"]["status"], "blocked")
                click("savePlan")
                self.assertFalse(shop.state["error"], shop.state["error"])
                folder = Path(QUrl(shop.state["folder"]).toLocalFile())
                for filename in ("workshop.pdf", "cut-list.csv", "source.step", "PEAR-plan.json", "features.csv", "access.csv"):
                    self.assertGreater((folder/filename).stat().st_size, 0)
                source_hash = shop.state["source"]
                other = Path(root)/"another part.StP"
                shutil.copyfile(folder/"source.step", other)
                shop.openFile(QUrl.fromLocalFile(str(other)))
                loaded()
                self.assertEqual(shop.state["source"], source_hash)
                self.assertEqual(shop.state["values"]["grip"], "0")
                plan = QUrl.fromLocalFile(str(folder/"PEAR-plan.json"))
                # A saved conclusion is not evidence. Replay the sweep against source.step.
                modified = json.loads((folder/"PEAR-plan.json").read_text(encoding="utf-8"))
                modified["items"][rear]["assessment"]["access"]["rows"][0]["sweep"]["state"] = "clear"
                replay = folder/"replay.json"
                replay.write_text(json.dumps(modified), encoding="utf-8")
                shop.openFile(QUrl.fromLocalFile(str(replay)))
                loaded()
                self.assertEqual(trial()["sweep"]["state"], "conflict")
                self.assertEqual(shop.state["selected"], rear)
                self.assertEqual(shop.state["site"], "mechspace")
                self.assertEqual(shop.state["setup"]["machine"], "Example A")
                self.assertEqual(shop.state["setup"]["access"], "no")
                self.assertEqual(shop.state["comparison"][1]["site"]["limit_u"], "95")
                self.assertEqual(shop.state["comparison"][1]["site"]["machine"], "7")
                self.assertEqual(shop.state["values"]["grip"], "8")
                self.assertEqual(item("stockGrade").property("currentText"), "Aluminium 6082")
                self.assertFalse(shop.state["dirty"])
                self.assertEqual(shop.state["featureInputs"]["bores"]["1"]["role"], "port")
                barrel_index = shop.state["parts"].index("Barrel")
                self.assertEqual(shop.feature_inputs[barrel_index]["tube_id"], "76")
                shop.featureEdit(1, "role", "thread")
                self.assertIsNone(trial()["sweep"])
                shop.featureEdit(1, "tap", "M12 × 1.5")
                self.assertIn("guide pilot", trial()["detail"])
                shop.accessEdit(1, "holder", "20")
                self.assertIsNone(trial()["sweep"])
                self.assertEqual(shop.state["setup"]["access"], "unknown")
                self.assertFalse(shop.state["report"])
                self.assertEqual(shop.state["result"]["status"], "review")
                # Version 3 restores drawing roles, with no assumed sweep or fixture.
                modified["schema"] = "PEAR-manufacture-3"
                for row in modified["items"]:
                    del row["access_inputs"]
                prior = folder/"prior.json"
                prior.write_text(json.dumps(modified), encoding="utf-8")
                shop.openFile(QUrl.fromLocalFile(str(prior)))
                loaded()
                self.assertEqual(shop.state["featureInputs"]["bores"]["1"]["role"], "port")
                self.assertIsNone(trial()["sweep"])
                self.assertEqual(trial()["raw"]["fixture"], "off")
                # Version 2 stores workshops without drawing callouts.
                previous = json.loads((folder/"PEAR-plan.json").read_text(encoding="utf-8"))
                previous["schema"] = "PEAR-manufacture-2"
                for row in previous["items"]:
                    del row["feature_inputs"]
                old = folder/"previous.json"
                old.write_text(json.dumps(previous), encoding="utf-8")
                shop.openFile(QUrl.fromLocalFile(str(old)))
                loaded()
                self.assertEqual(shop.state["site"], "mechspace")
                self.assertEqual(shop.state["featureInputs"]["bores"], {})
                # Version 1 stored unassigned limits. It must reopen as a custom setup.
                legacy = json.loads((folder/"PEAR-plan.json").read_text(encoding="utf-8"))
                legacy["schema"] = "PEAR-manufacture-1"
                for row in legacy["items"]:
                    del row["workshop_inputs"]
                    row["assessment"].pop("workshop")
                old = folder/"legacy.json"
                old.write_text(json.dumps(legacy), encoding="utf-8")
                shop.openFile(QUrl.fromLocalFile(str(old)))
                loaded()
                self.assertEqual(shop.state["site"], "manual")
                self.assertEqual(shop.state["values"]["limit_u"], "125")
                self.assertEqual(shop.state["comparison"][0]["site"]["limit_u"], "")
                with (folder/"source.step").open("ab") as stream:
                    stream.write(b" ")
                shop.openFile(plan)
                wait_for(lambda: not shop.state["busy"], 60)
                self.assertIn("does not match", shop.state["error"])
                self.assertEqual(shop.state["values"]["grip"], "8")
                self.assertEqual(json.dumps(ui.record, sort_keys=True), original)
                self.assertEqual(warnings.count(), 0)
            finally:
                ui.design.discard()
                shop.abandon()
                win.close()
                del win, engine
