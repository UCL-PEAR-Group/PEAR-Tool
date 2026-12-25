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
                obj = win.findChild(QObject, name)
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
            for glyph in "▶Ⅱ↗":
                self.assertTrue(symbols.supportsCharacter(ord(glyph)), glyph)
            click("chart", .085+.35*(.974-.085))
            self.assertAlmostEqual(ui.cursor["t"], ui.record["fine"]["cycle_s"]*.35, delta=.002)
            self.assertEqual(ui.cursor["q"], 0.)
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
