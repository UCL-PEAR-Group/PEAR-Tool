"""Inspect an exported Study 30 motion command or an existing run directory."""
import argparse
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from .controller import Controller, HERE, SIM
from .rendering import AssemblyProvider


def window(controller):
    # Some desktop fonts lack the playback and external-link symbols. Use the
    # plotting dependency's font in this process without installing it system-wide.
    if not QFontDatabase.hasFamily("DejaVu Sans"):
        from matplotlib import get_data_path
        fonts = Path(get_data_path()) / "fonts" / "ttf"
        for face in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"):
            QFontDatabase.addApplicationFont(str(fonts / face))
    if QQuickStyle.name() != "Basic":
        QQuickStyle.setStyle("Basic")
    engine = QQmlApplicationEngine()
    engine.addImageProvider("assembly", AssemblyProvider())
    engine.setInitialProperties({"studio": controller})
    engine.load(QUrl.fromLocalFile(str(HERE/"Main.qml")))
    if not engine.rootObjects():
        raise SystemExit("Cannot load the PEAR desktop interface")
    return engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=SIM/"example.json")
    parser.add_argument("--results", type=Path, default=Path.home()/"PEAR-results"/"desktop")
    args = parser.parse_args()
    app = QGuiApplication(["PEAR"])
    controller = Controller(args.results)
    engine = window(controller)
    path = args.input.expanduser()
    controller.start("verify" if path.is_dir() else "open", path)
    status = app.exec()
    del engine
    return status


if __name__ == "__main__":
    raise SystemExit(main())
