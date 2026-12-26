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
from . import parts
from .design import Design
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
        self._design = Design(self)
        self.trace = None
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(SIM))
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.finished.connect(self._finish)
        self.process.errorOccurred.connect(self._error)

    @Property(QObject, constant=True)
    def design(self):
        return self._design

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
        if self.state["busy"] or "case" not in self.state or self.design.state["dirty"]:
            return False
        case, _ = propose(self.state["case"], mode, flow, bpm, fraction)
        return bool(case) and self._apply(case, self.state["features"])

    @Slot(result=bool)
    def applyDesign(self):
        draft = self.design.state
        if self.state["busy"] or not draft["dirty"] or draft["error"]:
            return False
        return self._apply(draft["case"], draft["features"])

    def _apply(self, case, features):
        parent = self.job / "input.json"
        try:
            for path, key in ((parent, "case_hash"), (self.job/"features.json", "features_hash"),
                              (self.job/"components.json", "components_hash")):
                if path.is_symlink() or not path.is_file() or run.digest(path) != self.state[key]:
                    return self.design._status("Snapshot changed. Reopen the original case.", True)
        except OSError as exc:
            return self.design._status(str(exc), True)
        spec = parts.validate(self.design.spec)
        if not self.design.publish(case, features):
            return False
        return self.start("open", parent, duty_case=case, dimensions=features, spec=spec)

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
        if self.state.get("case") and not self.design.state["dirty"]:
            self.start("run", self.job/"input.json")

    @Slot()
    def calculateCad(self):
        if (self.state.get("case") and not self.design.state["dirty"]
                and not self.design.state["error"] and self.design.cadAvailable):
            self.start("run", self.job/"input.json", export_cad=True)

    @Slot()
    def verify(self):
        if self.state.get("run_dir") and not self.design.state["dirty"]:
            self.start("verify", Path(self.state["run_dir"]), repeat=True)

    def start(self, action, path, repeat=False, *, duty_case=None, dimensions=None, spec=None, export_cad=False):
        if self.state["busy"]:
            return False
        same_case = action == "run" or repeat
        expected = self.state.get("case_hash") if same_case else None
        name = self.state.get("name") if same_case else path.name
        self.keep_link = same_case or duty_case is not None
        expected_features = self.state.get("features_hash") if same_case else None
        expected_components = self.state.get("components_hash") if same_case else None
        if duty_case is not None:
            parent = dict(path=str(path), sha256=self.state["case_hash"],
                          features_sha256=self.state["features_hash"],
                          components_sha256=self.state["components_hash"])
            name = "duty.json"
        self.state = dict(busy=True, action=action, name=name, exporting=export_cad)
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
            if dimensions is not None:
                features_file = self.job/"edited_features.json"
                encoded = (json.dumps(dimensions, indent=2, allow_nan=False)+"\n").encode()
                features_file.write_bytes(encoded)
                expected_features = hashlib.sha256(encoded).hexdigest()
                args.extend(["--features", str(features_file)])
            if spec is not None:
                spec_file = self.job/"edited_components.json"
                encoded = (json.dumps(dict(schema="PEAR-components-1", fields=spec), indent=2)+"\n").encode()
                spec_file.write_bytes(encoded)
                expected_components = hashlib.sha256(encoded).hexdigest()
                args.extend(["--components", str(spec_file)])
            if expected_components:
                args.extend(["--expected-components", expected_components])
            if expected_features:
                args.extend(["--expected-features", expected_features])
            if export_cad:
                args.append("--cad")
            if expected:
                args.extend(["--expected-hash", expected])
            info = dict(action=action, utc=now.isoformat(), source=str(path.absolute()),
                        python=sys.version, qt=qVersion(), pyside=PySide6.__version__,
                        desktop_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                        for p in sorted(HERE.iterdir())
                                        if p.suffix in (".py", ".qml", ".cpp")})
            if self.keep_link and self.design.digest:
                info["workbook_sha256"] = self.design.digest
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
            self.design.load(data["case"], data["features"], self.keep_link, data["components"])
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
