"""Asynchronous desktop jobs. The renderer only indexes a verified sample cache."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
import PySide6
from PySide6.QtCore import QObject, Property, QProcess, QUrl, Signal, Slot, qVersion

HERE = Path(__file__).resolve().parent
SIM = HERE.parent


class Controller(QObject):
    changed = Signal()
    moved = Signal()

    def __init__(self, root):
        super().__init__()
        self.root = root.expanduser().resolve()
        self.state = {"busy": False}
        self.sample = {}
        self.trace = None
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(SIM))
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.finished.connect(self._finish)
        self.process.errorOccurred.connect(self._error)

    @Property("QVariantMap", notify=changed)
    def record(self):
        return self.state

    @Property("QVariantMap", notify=moved)
    def cursor(self):
        return self.sample

    @Slot(QUrl)
    def openCase(self, url):
        self.start("open", Path(url.toLocalFile()))

    @Slot(QUrl)
    def openRun(self, url):
        self.start("verify", Path(url.toLocalFile()))

    @Slot()
    def example(self):
        self.start("open", SIM/"example.json")

    @Slot()
    def calculate(self):
        if self.state.get("case"):
            self.start("run", self.job/"input.json")

    @Slot()
    def verify(self):
        if self.state.get("run_dir"):
            self.start("verify", Path(self.state["run_dir"]), repeat=True)

    def start(self, action, path, repeat=False):
        if self.state["busy"]:
            return
        same_case = action == "run" or repeat
        expected = self.state.get("case_hash") if same_case else None
        name = self.state.get("name") if same_case else path.name
        self.state = dict(busy=True, action=action, name=name)
        self.trace, self.sample = None, {}
        self.changed.emit()
        self.moved.emit()
        try:
            if any((p/"manifest.json").exists() for p in (self.root, *self.root.parents)):
                raise ValueError("Choose a results location outside completed runs.")
            if action == "verify" and self.root.is_relative_to(path.resolve()):
                raise ValueError("Keep desktop jobs outside the selected run.")
            self.root.mkdir(parents=True, exist_ok=True)
            now = datetime.now(timezone.utc)
            self.job = Path(tempfile.mkdtemp(prefix=now.strftime("%Y%m%dT%H%M%SZ-"),
                                              dir=self.root))
            self.state["jobUrl"] = self.job.as_uri()
            args = ["-B", "-m", "desktop.worker", action, str(path.absolute()), str(self.job)]
            if expected:
                args.extend(["--expected-hash", expected])
            info = dict(action=action, utc=now.isoformat(), source=str(path.absolute()),
                        python=sys.version, qt=qVersion(), pyside=PySide6.__version__,
                        desktop_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                        for p in sorted(HERE.iterdir())
                                        if p.suffix in (".py", ".qml")})
            (self.job/"job.json").write_text(json.dumps(info, indent=2)+"\n")
            self.process.setStandardOutputFile(str(self.job/"worker.log"))
            self.process.start(sys.executable, args)
        except (OSError, ValueError) as error:
            self._fail(str(error))

    def _error(self, error):
        if error == QProcess.FailedToStart:
            self._fail(self.process.errorString())

    def _fail(self, message):
        self.state.update(busy=False, error=message)
        self.changed.emit()

    def _finish(self, code, status):
        try:
            if code or status != QProcess.NormalExit:
                log = (self.job/"worker.log").read_text(errors="replace").strip()
                self._fail(log.splitlines()[-1][:400] if log else f"Worker stopped (exit {code})")
                return
            data = json.loads((self.job/"result.json").read_bytes())
            if "run_dir" in data:
                trace = np.load(self.job/"trace.npy", mmap_mode="r", allow_pickle=False)
                if trace.shape != (data["chart"]["count"], 4):
                    raise ValueError("Unexpected display trace size")
                self.trace = trace
                data["image"] = (self.job/"chart.png").as_uri()
                data["runUrl"] = Path(data["run_dir"]).as_uri()
                self.select(0)
            self.state.update(data, busy=False)
            self.changed.emit()
        except (OSError, ValueError, KeyError, TypeError) as error:
            self._fail(str(error))

    @Slot(int)
    def select(self, index):
        if self.trace is None:
            return
        i = max(0, min(index, len(self.trace)-1))
        t, z, q, v = map(float, self.trace[i])
        phase = "Advance" if v > 0 else "Return" if v < 0 else "Stationary"
        self.sample = dict(index=i, t=t, z=z, q=q, phase=phase)
        self.moved.emit()

    @Slot(float)
    def seek(self, fraction):
        if self.trace is None:
            return
        times = self.trace[:, 0]
        target = fraction*times[-1]
        i = int(np.searchsorted(times, target))
        if 0 < i < len(times) and target-times[i-1] < times[i]-target:
            i -= 1
        self.select(i)
