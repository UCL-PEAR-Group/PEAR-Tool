"""Per-solid machining plans. STEP imports and estimates never mutate motion runs."""
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path
import sys
import tempfile

from PySide6.QtCore import QObject, Property, QProcess, QTimer, QUrl, Signal, Slot

import run
from . import access_plan, feature_plan, machine_presets, manufacturing, mesh, step_job, workshops

# Supplier examples for gross mass only. No strength, compatibility or stock
# availability is implied. Values in kg/m³ = supplier g/cm³ × 1000.
GRADES = {
    "Aluminium 6082": (2710, "Hydro · EN AW-6082 extrusions",
        "https://www.hydro.com/Document/Index?id=7824&name=Hydro+EN+AW+6082.PDF"),
    "Stainless 316/316L": (8000, "Alleima · Sanmac 316/316L bar",
        "https://www.alleima.com/technical-center/material-datasheets/bar-and-hollow-bar/bar/sanmac-316316l/"),
    "Acetal (POM-C)": (1410, "Ensinger · TECAFORM AH natural",
        "https://www.ensingerplastics.com/en-gb/shapes/acetal-tecaform-ah-natural"),
    "PEEK": (1310, "Ensinger · TECAPEEK natural",
        "https://www.ensingerplastics.com/en/shapes/tecapeek-natural"),
    "Cast acrylic (PMMA)": (1190, "Perspex · cast acrylic sheet",
        "https://www.perspex.co.uk/Perspex/media/General/technical-library/Typical%20Physical%20Properties/Perspex-Acrylic-Typical-Physical-Properties.pdf"),
}


def reference(settings):
    found = GRADES.get(settings["material"])
    if found and settings["density"] == str(found[0]):
        return dict(label=found[1], url=found[2])
    return dict(label="User density" if settings["density"] else "Density not specified", url="")


def stock_frame(part, result):
    """SolidView uses the same global STEP frame as the measured geometry."""
    options = result["inputs"]
    axis = options["axis"]
    i = "XYZ".index(axis)
    centre = result["centre_mm"]
    dims = result["dimensions"]
    if options["process"] == "mill":
        sizes = dict(zip(result["axes"], (dims["u"], dims["v"], dims["length"])))
        return [1, *centre, *(sizes[letter] for letter in "XYZ")]
    frame = [2, *centre, i, dims["diameter"], dims["length"]]
    tube = result.get("tube", {})
    if tube.get("selected") and tube.get("wall_mm"):
        frame.append(tube["id_mm"])
    return frame


def initial(part, grade=""):
    """Choose a starting setup, never silently change it as the user edits."""
    values = manufacturing.defaults()
    if grade:
        values["material"] = grade
        if grade in GRADES:
            values["density"] = str(GRADES[grade][0])
    turning = part["turning"]
    for axis in ("Z", "X", "Y"):
        if turning[axis]["coaxial"] and turning[axis]["outer_diameters_mm"]:
            return dict(values, process="turn", axis=axis)
    for axis in ("Z", "X", "Y"):
        if turning[axis]["outer_diameters_mm"] and turning[axis]["non_axial_faces"]:
            return dict(values, process="turn_mill", axis=axis)
    return values


def validate_settings(info):
    grades = info.get("drawing_grades", {})
    groups = info.get("restored", [initial(p, grades.get(p["name"], "")) for p in info["parts"]])
    for settings, part in zip(groups, info["parts"], strict=True):
        if (not isinstance(settings, dict) or settings.keys() != manufacturing.defaults().keys()
                or not all(isinstance(v, str) and len(v) <= 80 and v.isprintable() for v in settings.values())
                or not isinstance(part["name"], str) or len(part["name"]) > 256 or not part["name"].isprintable()):
            raise ValueError("Unexpected manufacturing fields or part name.")
        manufacturing.plan(part, settings)
    return groups


class Shop(QObject):
    changed = Signal()

    def __init__(self, root, parent=None):
        super().__init__(parent)
        self.root = root / "manufacturing"
        self.meshes = mesh.MeshProvider()
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(run.HERE))
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.finished.connect(self._finish)
        self.process.errorOccurred.connect(self._failed_start)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._timeout)
        self.info, self.settings, self.tokens = {}, [], []
        self.index = 0
        self.books, self.presets, self.scope = [], [], None
        self.feature_inputs, self.access_inputs, self.sweeps = [], [], []
        self.snapshot = dict(busy=False, checking=0, dirty=False, error="", message="", loaded=False,
                             parts=[], selected=0, part={}, values={}, result={}, stock=[0],
                             token="", invalid="", folder="", report="", ref={},
                             site="manual", setup={}, comparison=[], presets=[], featureInputs={},
                             featureError="")

    @Property("QVariantMap", notify=changed)
    def state(self):
        return self.snapshot

    @Property(bool, constant=True)
    def available(self):
        return find_spec("cadquery") is not None and find_spec("OCP") is not None

    @Property("QVariantList", constant=True)
    def grades(self):
        return list(GRADES)

    @Property("QVariantList", constant=True)
    def taps(self):
        return list(feature_plan.TAPS)

    @Slot(QUrl, float, float, result="QVariantMap")
    def inspectFrame(self, frame, u, v):
        return self.meshes.inspectFrame(frame, u, v)

    def _update(self, **values):
        self.snapshot.update(values)
        self.changed.emit()

    @Slot(QUrl)
    def openFile(self, url):
        if not url.isLocalFile():
            self._update(error="Select a local STEP file or saved plan.")
            return
        self._start(source=Path(url.toLocalFile()).absolute())

    @Slot()
    def usePump(self):
        draft = self.parent().design.state
        if not draft.get("key") or draft["error"]:
            self._update(error="Resolve the pump inputs before generating its STEP model.")
            return
        self._start(pump=dict(case=draft["case"], features=draft["features"], spec=draft["spec"],
                              draft=draft["dirty"]))

    def _start(self, source=None, pump=None):
        if self.snapshot["busy"]:
            return
        if not self.available:
            self._update(error="STEP import requires the optional CAD packages. Run pear.py setup --cad.")
            return
        try:
            if any((d/"manifest.json").exists() for d in (self.root, *self.root.parents)):
                raise ValueError("Use a results location outside completed runs.")
            self.root.mkdir(parents=True, exist_ok=True)
            prefix = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")
            self.pending = Path(tempfile.mkdtemp(dir=self.root, prefix=prefix))
            args = ["-B", "-m", "desktop.step_job", str(self.pending)]
            if pump is not None:
                step_job.write_json(self.pending/"pump.json", pump)
            else:
                args.append(str(source))
            self.process.setStandardOutputFile(str(self.pending/"import.log"))
            self.interrupted = ""
            self._update(busy=True, error="", message="")
            self.timer.start(180_000)
            self.process.start(sys.executable, args)
        except (OSError, ValueError) as exc:
            self._update(error=str(exc), busy=False)

    def _failed_start(self, error):
        if error == QProcess.FailedToStart:
            self.timer.stop()
            self._update(error=self.process.errorString(), busy=False, checking=0)

    def _timeout(self):
        task = "Tool test" if self.snapshot["checking"] else "STEP import"
        self.interrupted = task + " exceeded three minutes. Try exporting a single part."
        self.process.kill()

    @Slot()
    def cancel(self):
        if self.snapshot["busy"]:
            self.interrupted = "Tool test cancelled." if self.snapshot["checking"] else "STEP import cancelled."
            self.process.kill()

    def _finish(self, code, status):
        self.timer.stop()
        try:
            if self.interrupted:
                raise ValueError(self.interrupted)
            if code or status != QProcess.NormalExit:
                path = self.pending/"error.json"
                reason = run.read_json(path.read_bytes())["error"] if path.exists() else "CAD reader stopped."
                label = "Tool test" if self.snapshot["checking"] else "Import"
                raise ValueError(f"{label} failed. {reason}")
            if self.snapshot["checking"]:
                self._finish_access()
                return
            info = run.read_json((self.pending/"geometry.json").read_bytes())
            settings = validate_settings(info)
            books = info.get("books", [workshops.new(v) for v in settings])
            if not isinstance(books, list):
                raise ValueError("Invalid workshop inputs.")
            for book, values in zip(books, settings, strict=True):
                workshops.validate(book, values)
            features = info.get("feature_inputs", [feature_plan.defaults() for _ in settings])
            if not isinstance(features, list):
                raise ValueError("Invalid feature input records.")
            access = info.get("access_inputs", [{} for _ in settings])
            sweeps = info.get("sweeps", [{} for _ in settings])
            for part, raw, book, values, a, checks in zip(info["parts"], features, books, settings,
                                                          access, sweeps, strict=True):
                access_plan.validate(part, a)
                feature_plan.validate(part, raw)
                if "feature_inputs" in info:
                    self._checked(part, values, book, raw, a, checks)
            index = info.get("selected", 0)
            if type(index) is not int or not 0 <= index < len(settings):
                raise ValueError("Invalid saved selection.")
            self.meshes.clear()
            self.tokens = [self.meshes.register(self.pending/f"part-{i}.npy", p["mesh_sha256"])
                           for i, p in enumerate(info["parts"])]
            self.books, self.scope, self.feature_inputs = books, None, features
            self.access_inputs, self.sweeps = access, sweeps
            self.info, self.settings, self.index, self.folder = info, settings, index, self.pending
            self._refresh(busy=False, loaded=True, dirty=False, error="", report="",
                          parts=[p["name"] for p in info["parts"]], filename=info["filename"],
                          source=info["source_sha256"], folder=self.folder.as_uri(),
                          message="Plan recalculated from STEP." if "restored" in info else "")
        except (ValueError, KeyError, IndexError, TypeError, OSError, OverflowError) as exc:
            self._update(busy=False, checking=0, error=str(exc), message="")

    def _refresh(self, **status):
        part, values = self.info["parts"][self.index], self.settings[self.index]
        book = self.books[self.index]
        scope = (book["site"], values["process"], values["axis"])
        if scope != self.scope:
            self.scope = scope
            try:
                self.presets = machine_presets.options(self.root, *scope)
            except OSError:
                self.presets = []
                status["error"] = "Cannot read local machine setups. Check the results directory."
        try:
            result = workshops.assess(part, values, book, features=self.feature_inputs[self.index],
                                      access=self.access_inputs[self.index], sweeps=self.sweeps[self.index])
            stock = stock_frame(part, result)
            invalid = ""
        except (ValueError, OverflowError) as exc:
            result, stock, invalid = {}, [0], str(exc)
        self._update(selected=self.index, part=part, token=self.tokens[self.index],
                     values=values.copy(), result=result, stock=stock, invalid=invalid,
                     featureInputs=self.feature_inputs[self.index],
                     featureError=next(iter(result.get("feature_errors", [])), ""),
                     ref=reference(values), site=book["site"],
                     setup=workshops.details(book["site"], workshops.current(book, values), values["process"]),
                     comparison=workshops.compare(part, values, book, self.feature_inputs[self.index],
                                                  self.access_inputs[self.index], self.sweeps[self.index]),
                     presets=[p["label"] for p in self.presets],
                     **status)

    @Slot(int)
    def select(self, index):
        if not self.snapshot["busy"] and 0 <= index < len(self.settings):
            self.index = index
            self._refresh(error="")

    def _edited(self, message=""):
        self._refresh(dirty=True, error="", message=message, report="", folder=self.folder.as_uri())

    @Slot(str)
    def setWorkshop(self, site):
        if self.snapshot["busy"] or not self.settings or site not in workshops.SITES:
            return
        book = self.books[self.index]
        if site == book["site"]:
            return
        if not self._can_leave_limits():
            return
        workshops.switch(book, self.settings[self.index], site)
        self._edited()

    def _can_leave_limits(self):
        if not self._can_leave_features():
            return False
        # A typo must stay visible in its originating setup until corrected.
        try:
            for k in workshops.LIMITS:
                manufacturing._number(self.settings[self.index][k], k.replace("_", " "))
        except ValueError as exc:
            self._update(error=f"{exc} Correct the Limits tab first.")
            return False
        return True

    @Slot(str, str)
    def edit(self, key, text):
        if self.snapshot["busy"] or not self.settings:
            return
        values = self.settings[self.index]
        if key not in values or values[key] == text:
            return
        if key in ("axis", "process"):
            if not self._can_leave_limits():
                return
            if ((key == "axis" and text not in ("X", "Y", "Z")) or
                    (key == "process" and text not in ("mill", "turn", "turn_mill"))):
                return
        if key == "material":
            values["density"] = str(GRADES[text][0]) if text in GRADES else ""
            values["price"] = ""
        workshops.change(self.books[self.index], values, key, text)
        self._edited()

    @staticmethod
    def _checked(part, settings, book, raw, access, checks):
        result = workshops.assess(part, settings, book, features=raw, access=access, sweeps=checks)
        if result["feature_errors"]:
            raise ValueError(result["feature_errors"][0])
        return result

    def _can_leave_features(self):
        try:
            feature_plan.validate(self.snapshot["part"], self.feature_inputs[self.index])
            access_plan.validate(self.snapshot["part"], self.access_inputs[self.index])
        except ValueError as exc:
            self._update(error=f"{exc} Correct the feature or blank entry before switching.")
            return False
        return True

    def _current_access(self, number):
        rows = self.snapshot["result"].get("access", {}).get("rows", [])
        if self.snapshot["busy"] or not 1 <= number <= len(rows):
            return None
        row = rows[number-1]
        if not row["directions"]:
            return None
        return row

    @Slot(int, str, str)
    def accessEdit(self, number, field, text):
        row = self._current_access(number)
        if not row or len(text) > 80 or not text.isprintable():
            return
        raw = row["raw"].copy()
        part = self.snapshot["part"]
        bore = part["bores"][number-1]
        entry = row["suggested"]
        if field == "reset":
            raw = access_plan.DEFAULT.copy()
        elif field == "trial":
            feature = self.snapshot["result"]["features"][number-1]
            diameter = feature.get("tap_drill_mm", bore["diameter_mm"])
            probe = next(d for d in row["directions"] if d["side"] == entry)
            raw.update(access_plan.trial(bore, entry, diameter, probe["depth_mm"] or bore["length_mm"]))
        elif field == "fixture" and text in ("off", "box"):
            raw["entry"] = entry
            if text == "box" and not any(raw[k] for k in access_plan.BOX):
                raw.update(access_plan.trial_box(part, bore, entry))
            else:
                raw["fixture"] = text
        elif field == "entry" and text in ("", *access_plan.sides(bore["axis"])):
            raw["entry"] = text
        elif field in (*access_plan.TOOL, *access_plan.BOX, "reference"):
            raw["entry"] = entry
            raw[field] = text
        else:
            return
        if raw == row["raw"]:
            return
        raw["checked"] = False
        site = self.books[self.index]["site"]
        scope = feature_plan.scope(site, self.settings[self.index])
        self.access_inputs[self.index].setdefault(scope, {})[str(number)] = raw
        self.sweeps[self.index].get(scope, {}).pop(str(number), None)
        record = self.books[self.index]["records"].get(scope)
        if record is not None:
            record.update(dict.fromkeys(workshops.CHECKS, "unknown"))
        self._edited()

    @Slot(int)
    def checkAccess(self, number):
        row = self._current_access(number)
        if not row or not row["ready"]:
            return
        try:
            count = sum(int(r["checked"]) for p in self.access_inputs for g in p.values() for r in g.values())
            if not row["raw"]["checked"] and count >= access_plan.MAX_CHECKS:
                raise ValueError("Maximum saved sweeps reached. Reset another trial or split the job.")
            part = self.snapshot["part"]
            self.pending = Path(tempfile.mkdtemp(dir=self.folder, prefix="sweep-"))
            request = dict(index=self.index, name=part["name"], source=self.info["source_sha256"],
                           geometry=part["geometry_sha256"], number=number, inputs=row["raw"])
            step_job.write_json(self.pending/"request.json", request)
            self.process.setStandardOutputFile(str(self.pending/"sweep.log"))
            self.interrupted = ""
            self._update(busy=True, checking=number, error="", message="")
            self.timer.start(180_000)
            self.process.start(sys.executable, ["-B", "-m", "desktop.sweep_job", str(self.pending)])
        except (OSError, ValueError) as exc:
            self._update(error=str(exc), busy=False, checking=0)

    def _finish_access(self):
        number = str(self.snapshot["checking"])
        scope = feature_plan.scope(self.books[self.index]["site"], self.settings[self.index])
        tested = run.read_json((self.pending/"sweep.json").read_bytes())
        if tested["state"] not in ("conflict", "unknown", "clear"):
            raise ValueError("Unexpected tool test response.")
        self.access_inputs[self.index][scope][number]["checked"] = True
        self.sweeps[self.index].setdefault(scope, {})[number] = tested
        self._refresh(busy=False, checking=0, dirty=True, message=f"Approach checked for B{number}.",
                      error="", report="", folder=self.folder.as_uri())

    @Slot(int, str, str)
    def featureEdit(self, number, field, text):
        """Number is one-based for drawing callouts and zero for stock or setup."""
        if self.snapshot["busy"] or not self.feature_inputs:
            return
        if not text.isprintable() or len(text)>80:
            self._update(error="Use up to 80 plain characters.")
            return
        profile, book, values = self.feature_inputs[self.index], self.books[self.index], self.settings[self.index]
        tool = field in feature_plan.TOOLS
        if number:
            if number < 1 or number > len(self.snapshot["part"]["bores"]) or field not in feature_plan.CALL:
                return
            if ((field == "role" and text not in feature_plan.ROLES)
                    or (field == "tap" and text and text not in feature_plan.TAPS)
                    or (field == "fit" and text not in ("check", "clearance", "interference"))):
                return
            target = profile["bores"].setdefault(str(number), feature_plan.CALL.copy())
        elif tool:
            name = feature_plan.scope(book["site"], values)
            target = profile["tools"].setdefault(name, dict.fromkeys(feature_plan.TOOLS, ""))
        elif field in ("stock_mode", "drawing", "tube_id", "inside_allowance"):
            if field == "stock_mode" and text not in ("solid", "tube"):
                return
            target = profile
        else:
            return
        if target[field] == text:
            return
        if field in ("role", "stock_mode") and not self._can_leave_features():
            return
        target[field] = text
        # A new function or pitch may change the pilot used for a trial.
        # Keep entered dimensions, but a previous pass no longer verifies the callout.
        if number and field in ("role", "tap"):
            for scope, group in self.access_inputs[self.index].items():
                if str(number) in group:
                    group[str(number)]["checked"] = False
                    self.sweeps[self.index].get(scope, {}).pop(str(number), None)
        # A shared part change affects both workshops. A proposed cutter only
        # affects its own site, orientation and process.
        for key, record in book["records"].items():
            if key != "manual" and (not tool or key == workshops.key(book["site"], values)):
                record.update(dict.fromkeys(workshops.CHECKS, "unknown"))
        self._edited()

    @Slot(str, str)
    def editWorkshop(self, key, text):
        if (self.snapshot["busy"] or not self.settings or self.snapshot["site"] == "manual"
                or key not in (*workshops.CHECKS, "machine", "evidence")):
            return
        if len(text) > 80 or not text.isprintable():
            self._update(error="Use up to 80 plain characters.")
            return
        try:
            if workshops.change(self.books[self.index], self.settings[self.index], key, text):
                self._edited()
        except ValueError as exc:
            self._update(error=str(exc))

    @Slot()
    def saveMachine(self):
        if self.snapshot["busy"] or not self.settings or self.snapshot["site"] == "manual":
            return
        try:
            setup = workshops.current(self.books[self.index], self.settings[self.index])
            machine_presets.save(self.root, *self.scope, setup)
            self.scope = None
            self._refresh(message="Machine limits saved locally. Job checks stay with this part.", error="")
        except (OSError, ValueError) as exc:
            self._update(error=str(exc))

    @Slot(int)
    def loadMachine(self, index):
        if self.snapshot["busy"] or not 0 <= index < len(self.presets):
            return
        book, values = self.books[self.index], self.settings[self.index]
        name = workshops.key(book["site"], values)
        book["records"][name] = workshops.blank() | self.presets[index]["values"]
        workshops.switch(book, values, book["site"])
        self.feature_inputs[self.index]["tools"].pop(name, None)
        self.access_inputs[self.index].pop(name, None)
        self.sweeps[self.index].pop(name, None)
        self._edited("Loaded limits. Re-enter feature tools and confirm job checks for this machine.")

    @Slot()
    def save(self):
        if self.snapshot["busy"] or not self.info:
            return
        from .shop_report import export_plan
        try:
            items = []
            for i, (part, settings) in enumerate(zip(self.info["parts"], self.settings, strict=True)):
                try:
                    book = self.books[i]
                    workshops.validate(book, settings)
                    raw = self.feature_inputs[i]
                    feature_plan.validate(part, raw)
                    access = self.access_inputs[i]
                    access_plan.validate(part, access)
                    assessment = self._checked(part, settings, book, raw, access, self.sweeps[i])
                except ValueError:
                    self.select(i)
                    raise
                items.append(dict(name=part["name"], geometry_sha256=part["geometry_sha256"],
                                  settings=settings, workshop_inputs=book, feature_inputs=raw, access_inputs=access,
                                  density_source=reference(settings),
                                  part=part, assessment=assessment))
            parent = self.folder
            if (parent/"source.step").is_symlink() or run.digest(parent/"source.step") != self.info["source_sha256"]:
                raise ValueError("The STEP snapshot changed. Import the original again.")
            metadata = {k:self.info[k] for k in ("filename", "source_sha256", "revision", "packages", "sources", "units")}
            record = dict(metadata, schema=step_job.PLAN_SCHEMA, selected=self.index, items=items,
                          saved_utc=datetime.now(timezone.utc).isoformat())
            directory = export_plan(parent, record)
            self._update(dirty=False, error="", message="Saved PDF, cut list, features, access checks, STEP and plan.",
                         report=(directory/"workshop.pdf").as_uri(), folder=directory.as_uri())
        except (OSError, ValueError, OverflowError, RuntimeError) as exc:
            self._update(error=str(exc), message="")

    @Slot()
    def abandon(self):
        # Used only when the window is closing after explicit discard.
        self._update(dirty=False)
