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

import run
from .duty import propose
from .series import plot_samples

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

    @Slot(str, int, result="QVariantMap")
    def series(self, channel, width):
        return plot_samples(self.trace, channel, width) if self.trace is not None else {}

    @Slot(str, float, float, float, result="QVariantMap")
    def previewDuty(self, mode, flow, bpm, fraction):
        _, preview = propose(self.state.get("case"), mode, flow, bpm, fraction)
        return preview

    @Slot(str, float, float, float, result=bool)
    def applyDuty(self, mode, flow, bpm, fraction):
        if self.state["busy"] or "case" not in self.state:
            return False
        # Derive the command only from the bytes whose digest was checked on open.
        parent = self.job / "input.json"
        try:
            if parent.is_symlink() or not parent.is_file():
                return False
            raw = parent.read_bytes()
            if hashlib.sha256(raw).hexdigest() != self.state["case_hash"]:
                return False
        except OSError:
            return False
        case, _ = propose(run.read_json(raw), mode, flow, bpm, fraction)
        if case is None:
            return False
        return self.start("open", parent, duty_case=case)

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

    def start(self, action, path, repeat=False, *, duty_case=None):
        if self.state["busy"]:
            return False
        same_case = action == "run" or repeat
        expected = self.state.get("case_hash") if same_case else None
        name = self.state.get("name") if same_case else path.name
        if duty_case is not None:
            parent = dict(path=str(path), sha256=self.state["case_hash"])
            name = "duty.json"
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
            if duty_case is not None:
                # The worker snapshots this new command beside its parent link in job.json.
                path = self.job / name
                raw = (json.dumps(duty_case, indent=2, allow_nan=False) + "\n").encode()
                with path.open("xb") as output:
                    output.write(raw)
                expected = hashlib.sha256(raw).hexdigest()
            args = ["-B", "-m", "desktop.worker", action, str(path.absolute()), str(self.job)]
            if expected:
                args.extend(["--expected-hash", expected])
            info = dict(action=action, utc=now.isoformat(), source=str(path.absolute()),
                        python=sys.version, qt=qVersion(), pyside=PySide6.__version__,
                        desktop_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                        for p in sorted(HERE.iterdir())
                                        if p.suffix in (".py", ".qml")})
            if duty_case is not None:
                info["parent_snapshot"] = parent
            (self.job/"job.json").write_text(json.dumps(info, indent=2)+"\n")
            self.process.setStandardOutputFile(str(self.job/"worker.log"))
            self.process.start(sys.executable, args)
            return True
        except (OSError, ValueError) as error:
            self._fail(str(error))
            return False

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
                data["runUrl"] = Path(data["run_dir"]).as_uri()
            self.state.update(data, busy=False)
            if self.trace is not None:
                self.select(0)
            self.changed.emit()
        except (OSError, ValueError, KeyError, TypeError) as error:
            self._fail(str(error))

    @Slot(int)
    def select(self, index):
        if self.trace is None:
            return
        i = max(0, min(index, len(self.trace)-1))
        t, z, q, v = map(float, self.trace[i])
        phases = self.state["chart"]["phases"]
        phase = next((p["name"] for p in phases if i < p["end"]), phases[-1]["name"])
        self.sample = dict(index=i, t=t, z=z, q=q, speed=1000*v, phase=phase)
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
