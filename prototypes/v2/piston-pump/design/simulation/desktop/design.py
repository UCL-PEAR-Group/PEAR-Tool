"""One draft for the quick editors, input grid, assembly and local workbook."""
from importlib.util import find_spec
from math import pi
from pathlib import Path

from PySide6.QtCore import QObject, Property, QTimer, QUrl, Signal, Slot

from . import parts, rendering, workbook
from .parameters import DERIVED, FIELDS, resolve
from .rendering import dimensions_key


def values(case, features):
    data = {**case, **features}
    return {field["key"]: data[field["key"]] for field in FIELDS}


def display(raw):
    # Keep every significant digit during a grid → form → grid round trip.
    return {k: str(int(v)) if type(v) is float and v.is_integer() else str(v)
            for k, v in raw.items()}


class Design(QObject):
    changed = Signal()
    selectionChanged = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.path = self.stamp = self.digest = None
        self.message = ""
        self.retry = self.problem = self.local = self.incoming = False
        self.parent_case = self.raw = self.base = {}
        self._selection = 0
        self.spec_base = parts.blank()
        self.spec = self.spec_base.copy()
        self.snapshot = dict(dirty=False, error="", linked=False, raw={}, derived={}, key="")
        self.watch = QTimer(self)
        self.watch.setInterval(1200)
        self.watch.timeout.connect(self.poll)

    @Property("QVariantList", constant=True)
    def components(self):
        return parts.PARTS

    @Property("QVariantList", constant=True)
    def materials(self):
        return parts.MATERIALS

    @Property(int, notify=selectionChanged)
    def selection(self):
        return self._selection

    @Slot(int)
    def selectPart(self, part_id):
        if 0 <= part_id <= len(parts.PARTS) and part_id != self._selection:
            self._selection = part_id
            self.selectionChanged.emit()

    @Slot(QUrl, float, float, result="QVariantMap")
    def inspectFrame(self, frame, u, v):
        """Only query a frame that belongs to the current nominal assembly."""
        if frame.scheme() != "image" or frame.host() != "assembly" or not (0 <= u < 1 and 0 <= v < 1):
            return {}
        try:
            args, _, camera = rendering.decode(frame.path().lstrip("/"))
            if args[0] != self.snapshot["key"]:
                return {}
            return rendering.inspect(*args, int(args[1]*u), int(args[2]*v), camera)
        except (ValueError, OSError, AttributeError):
            return {}

    @Property("QVariantList", constant=True)
    def fields(self):
        return FIELDS

    @Property("QVariantList", constant=True)
    def calculated(self):
        return DERIVED

    @Property(bool, constant=True)
    def cadAvailable(self):
        return find_spec("cadquery") is not None

    @Property("QVariantMap", notify=changed)
    def state(self):
        return self.snapshot

    def _reset_inputs(self, raw):
        self.raw = raw.copy()
        # Study 28, actuator28.js: match the quintic screw's peak piston speed.
        # This fallback belongs to this draft only. Imported inputs stay verbatim.
        self._disc_ramp = str(1 - 4 * pi / 15)

    def load(self, case, features, keep_link=False, spec=None):
        if not keep_link:
            self.disconnect_file()
            self.selectPart(0)
        self.spec_base = parts.blank() if spec is None else parts.validate(spec)
        self.spec = self.spec_base.copy()
        self.parent_case = case
        self.base = display(values(case, features))
        self._reset_inputs(self.base)
        self.local = self.incoming = False
        self.recompute()

    def modified(self):
        return self.raw != self.base or self.spec != self.spec_base

    def recompute(self):
        error, key, derived, case, features = "", "", {}, {}, {}
        try:
            case, features, derived = resolve(self.parent_case, self.raw)
            key = dimensions_key(case, features)
        except ValueError as exc:
            error = str(exc)
        # Incomplete deviations block Apply but do not hide valid nominal geometry.
        geometry_error = error
        rows, fits = {}, []
        if not geometry_error:
            try:
                rows, fits = parts.evaluate(self.spec, case, features, derived)
            except ValueError as exc:
                error = str(exc)
                rows, _ = parts.evaluate(parts.blank(), case, features, derived)
        self.snapshot = dict(spec=self.spec.copy(), originalSpec=self.spec_base,
                             geometryError=geometry_error, dimensions=rows, fits=fits,
                             raw=self.raw.copy(), original=self.base, case=case, features=features,
                             key=key, derived=derived, error=error, dirty=self.modified() or self.incoming,
                             linked=bool(self.path), filename=self.path.name if self.path else "",
                             url=self.path.as_uri() if self.path else "", issue=self.problem, retry=self.retry,
                             message=self.message, incoming=self.incoming)
        self.changed.emit()

    @Slot(str, str)
    def edit(self, key, text):
        fields = self.spec if key in self.spec else self.raw
        if key in fields and fields[key] != text:
            # Change both fields in one update. Preserve explicit ramp edits,
            # including zero for a uniform disc and incomplete text for review.
            if key == "drive" and text == "screw":
                self._disc_ramp = fields["disc_ramp"]
                fields["disc_ramp"] = "0"
            elif key == "drive" and text == "disc" and fields["disc_ramp"] == "0":
                fields["disc_ramp"] = self._disc_ramp
            fields[key] = text
            self.local = self.modified() or self.incoming
            self.recompute()

    @Slot()
    def discard(self):
        # Discarding an imported draft must not later overwrite that workbook.
        if self.incoming:
            self.disconnect_file()
        self._reset_inputs(self.base)
        self.spec = self.spec_base.copy()
        self.local = False
        if not self.problem:
            self.message = ""
        self.recompute()

    def disconnect_file(self):
        self.watch.stop()
        self.path = self.stamp = self.digest = None
        self.incoming = self.retry = self.problem = False
        self.message = ""

    @Slot()
    def unlink(self):
        self.disconnect_file()
        self.recompute()

    def _stamp(self):
        info = self.path.stat()
        return (info.st_mtime_ns, info.st_size, info.st_ino)

    def _status(self, message, issue=False, retry=False):
        self.message, self.problem, self.retry = message, issue, retry
        self.recompute()
        return not issue

    @Slot(QUrl, result=bool)
    def create(self, url):
        if not url.isLocalFile() or self.snapshot["error"] or self.snapshot["dirty"] or self.path:
            return False
        path = Path(url.toLocalFile())
        try:
            s = self.snapshot
            digest = workbook.create(path, values(s["case"], s["features"]), s["derived"],
                                     self.parent_case["source"], spec=self.spec)
            self.path, self.digest = path, digest
            self.stamp = self._stamp()
            self.watch.start()
            return self._status("Workbook linked. Save external edits to preview them here.")
        except (ValueError, OSError) as exc:
            return self._status(str(exc), True)

    @Slot(QUrl, result=bool)
    def link(self, url):
        if self.path or self.snapshot["dirty"] or not url.isLocalFile():
            return False
        return self._receive(Path(url.toLocalFile()))

    def _receive(self, path):
        try:
            data, source, digest, spec = workbook.read(path, include_parts=True)
            if source != self.parent_case["source"]:
                raise ValueError("Open a case with the same example or trial source first.")
            self.path, self.digest = path, digest
            self.stamp = self._stamp()
            self._reset_inputs(display(data))
            # A legacy sheet has no component fields. Preserve the applied specifications.
            self.spec = self.spec_base.copy() if spec is None else spec
            self.local = False
            self.incoming = self.modified()
            self.watch.start()
            if spec is None:
                return self._status("Legacy workbook. Apply and sync will add the Components sheet.")
            return self._status("Workbook edits loaded. Review and apply the draft."
                                if self.incoming else "Workbook linked. Inputs match the case.")
        except (OSError, ValueError) as exc:
            return self._status(str(exc), True)

    @Slot(result=bool)
    def reload(self):
        return bool(self.path) and self._receive(self.path)

    @Slot()
    def poll(self):
        if self.path is None or self.parent().record["busy"]:
            return
        try:
            if self.stamp == self._stamp():
                return
            if self.local:
                self.watch.stop()
                self._status("Both copies changed. Reload to use the file, or unlink to keep the draft.", True)
                return
            self._receive(self.path)
        except OSError:
            self._status("Workbook unavailable. Reconnect the file or unlink to continue.", True)

    def publish(self, case, features):
        """Write only on explicit Apply. A changed file always wins over a stale digest."""
        if self.path is None:
            return True
        try:
            raw = values(case, features)
            _, _, derived = resolve(case, raw)
            self.digest = workbook.write(self.path, raw, derived, case["source"], self.digest,
                                         spec=parts.validate(self.spec))
            self.stamp = self._stamp()
            self.local = self.incoming = self.retry = self.problem = False
            self.message = "Workbook updated."
            self.watch.start()
            return True
        except PermissionError:
            return self._status("Close the workbook, check write access and try Apply again.", True, retry=True)
        except (ValueError, OSError) as exc:
            return self._status(str(exc), True)
