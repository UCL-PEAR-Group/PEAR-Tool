"""Save a self-contained STEP machining review. No CAD or browser needed to print."""
import csv
from pathlib import Path
import shutil
import tempfile

from PySide6.QtCore import QFile, QIODevice, QMarginsF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QGuiApplication, QPageSize,
                           QPainter, QPdfWriter, QTextOption)

from . import access_plan, step_job, tube_stock, workshops


_ROUTES = {"mill": "Milling", "turn": "Turning", "turn_mill": "Turning + milling"}
_INK, _MUTED, _BLUE = "#132e45", "#445e71", "#006876"
_STATUS = {"blocked": "#ad3020", "review": "#8d4a00", "screened": _BLUE}
_BODY_TOP, _BODY_BOTTOM = 109, 744
_FEATURE_VALUES = ("role", "axis", "entry", "bore", "outer_bore", "diameter_mm", "length_mm", "depth_mm",
                   "width_mm", "radius_mm", "pilot_mm", "angle_deg", "sweep_deg", "ratio",
                   "nominal_mm", "pitch_mm", "tap_drill_mm", "thread_length_mm", "tip_mm",
                   "clearance_min_mm", "clearance_max_mm", "fit")
_TOOLS = {
    "insert_width": ("Insert width", "mm"), "insert_depth": ("Radial reach", "mm"),
    "end_mill": ("End mill Ø", "mm"), "ld": ("Drill L/D", ""),
    "sink_angle": ("Countersink", "deg"), "counterbore": ("Counterbore Ø", "mm"),
    "seat_band": ("Seat band", "mm"),
}


def _cell(value):
    # Spreadsheet applications can interpret even a quoted text field as a formula.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def _cut_list(path, items):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, quoting=csv.QUOTE_NONNUMERIC)
        for i, item in enumerate(items, 1):
            part, result = item["part"], item["assessment"]
            inputs = result["inputs"]
            row = dict(solid=i, name=item["name"], status=result["status"], process=inputs["process"],
                       material=inputs["material"], density_kg_m3=inputs["density"], price_gbp_kg=inputs["price"])
            row.update(zip(("axis_u", "axis_v", "axis_length"), result["axes"], strict=True))
            row.update(zip(("part_x_mm", "part_y_mm", "part_z_mm"), part["size_mm"], strict=True))
            for key in ("allowance", "end", "grip"):
                row[key+"_mm"] = inputs[key]
            for label, spec in (("minimum", result["required"]), ("stock", result["dimensions"])):
                for key in ("u", "v", "diameter", "length"):
                    row[f"{label}_{key}_mm"] = spec[key]
            row.update(part_mm3=part["volume_mm3"], stock_mm3=result["stock_mm3"],
                       removed_mm3=result["removed_mm3"], utilisation_pct=result["utilisation_pct"],
                       part_kg=result["part_kg"], stock_kg=result["mass_kg"], cost_gbp=result["cost_gbp"],
                       geometry_sha256=item["geometry_sha256"])
            # Append the same columns for manual setups and both UCL sites. Use
            # planner inputs so a limit from an inactive process stays empty.
            site = result.get("workshop", {})
            row.update(workshop_id=site.get("id", "manual"), workshop_name=site.get("name"),
                       workshop_location=site.get("location"), machine=site.get("machine"),
                       evidence=site.get("evidence"), access=site.get("access"), tools=site.get("tools"),
                       stock_check=site.get("stock_check"), workshop_guidance=site.get("guidance"),
                       workshop_source=site.get("source"), workshop_reviewed=site.get("reviewed"))
            for key in workshops.LIMITS:
                row[f"{key}_mm"] = inputs[key]
            tube = result.get("tube", {})
            row.update(drawing=item.get("feature_inputs", {}).get("drawing"),
                       stock_mode="tube" if tube.get("selected") else "solid",
                       tube_id_mm=tube.get("id_mm"), max_tube_id_mm=tube.get("max_id_mm"),
                       inside_allowance_mm=tube.get("inside_allowance_mm"), tube_wall_mm=tube.get("wall_mm"))
            for key in ("solid_mm3", "solid_mass_kg", "solid_cost_gbp", "saved_mm3",
                        "saved_pct", "saved_kg", "saved_gbp"):
                row[key] = tube.get(key)
            for key, (_, unit) in _TOOLS.items():
                column = "tool_" + key + ("_" + unit if unit else "")
                row[column] = result.get("tool_inputs", {}).get(key)
            if i == 1:
                writer.writerow(row)
            writer.writerow(map(_cell, row.values()))


def _feature_schedule(path, items):
    """One occurrence per row. The solid number joins repeated parts to the cut list."""
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, quoting=csv.QUOTE_NONNUMERIC)
        writer.writerow(("solid", "name", "drawing", "geometry_sha256", "workshop_id", "process",
                         "feature_id", "kind", "feature_name", "quantity", "status",
                         "centre_x_mm", "centre_y_mm", "centre_z_mm", *_FEATURE_VALUES,
                         "cutting_tap", "tap_chamfer_mm", "bottom_clearance_mm", "point_height_mm",
                         "seat_min_mm", "seat_max_mm", "bearing_od_min_mm", "bearing_od_max_mm", "required_fit",
                         "summary", "detail", "operation", "source"))
        for i, item in enumerate(items, 1):
            result = item["assessment"]
            raw = item.get("feature_inputs", {})
            common = (i, item["name"], raw.get("drawing"),
                      item["geometry_sha256"], result.get("workshop", {}).get("id", "manual"),
                      result["inputs"]["process"])
            for feature in result.get("features", ()):
                # The editor retains inactive fields when switching roles.
                # Only the current drawing callout belongs on the workshop sheet.
                call = raw.get("bores", {}).get(feature["id"].removeprefix("B"), {})
                tap = call if feature.get("role") == "thread" else {}
                seat = call if feature.get("role") == "seat" else {}
                row = (*common, feature["id"], feature["kind"], feature["name"], 1, feature["status"],
                       *feature["centre_mm"], *(feature.get(k) for k in _FEATURE_VALUES),
                       *(tap.get(k) for k in ("tap", "chamfer", "clearance", "point")),
                       *(seat.get(k) for k in ("seat_min", "seat_max", "od_min", "od_max", "fit")),
                       feature["summary"], feature["detail"], feature["operation"], feature["source"])
                writer.writerow(map(_cell, row))


# Pairwise swept volumes can overlap. Keep each separate, including the
# static check between the fixture box and the finished part.
_PAIRS = ("fixture_part", *(component+"_"+target
           for component in ("cutter", "shank", "holder") for target in ("part", "fixture")))


def _access_schedule(path, items):
    """One row per signed approach. Keep an unresolved row for inclined axes."""
    fields = ("solid", "name", "drawing", "geometry_sha256", "workshop_id", "machine",
              "process", "setup_axis", "feature_id", "bore_axis", "diameter_mm", "length_mm",
              "limit_reach_mm", "direction", "sign", "probe_state", "probe_detail", "label",
              "setback_mm", "depth_mm", "assigned", "group", "opposed", "selected", "reference",
              *("tool_"+k+"_mm" for k in access_plan.TOOL), "fixture",
              *("fixture_"+k+"_mm" for k in access_plan.BOX), "sweep_state", "sweep_detail",
              *(pair+suffix for pair in _PAIRS for suffix in ("_state", "_volume_mm3")),
              "bore_review")
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fields, quoting=csv.QUOTE_NONNUMERIC)
        writer.writeheader()
        for i, item in enumerate(items, 1):
            result = item["assessment"]
            site, opts = result.get("workshop", {}), result["inputs"]
            access = result.get("access", {})
            groups = {g["side"]: n for n, g in enumerate(access.get("groups", ()), 1)}
            for row in access.get("rows", ()):
                common = dict(solid=i, name=item["name"], drawing=item.get("feature_inputs", {}).get("drawing"),
                              geometry_sha256=item["geometry_sha256"], workshop_id=site.get("id", "manual"),
                              machine=site.get("machine"), process=opts["process"], setup_axis=opts["axis"],
                              feature_id=row["id"], bore_axis=row["axis"], diameter_mm=row["diameter_mm"],
                              length_mm=row["length_mm"], limit_reach_mm=opts["limit_reach"],
                              opposed="yes" if row["opposed"] else "no")
                for direction in row["directions"] or [{}]:
                    side = direction.get("side", "")
                    selected = bool(side and side == row["selected"])
                    assigned = side in row["assigned"]
                    values = dict(common, direction=side, sign=(1 if side[0] == "+" else -1) if side else None,
                                  probe_state=direction.get("state", "unknown"), probe_detail=direction.get("detail"),
                                  label=direction.get("label"), setback_mm=direction.get("setback_mm"),
                                  depth_mm=direction.get("depth_mm"), assigned="yes" if assigned else "no",
                                  group=groups[side] if assigned else None, selected="yes" if selected else "no")
                    if selected or not row["selected"]:
                        values["bore_review"] = row["detail"]
                    # A direction proposal is not a tool choice. Never attach the
                    # selected tool or its result to an untested alternative.
                    if selected:
                        raw, sweep = row["raw"], row["sweep"] or {}
                        values.update(reference=raw["reference"], fixture=raw["fixture"],
                                      sweep_state=sweep.get("state", "pending"), sweep_detail=sweep.get("detail"))
                        for key in access_plan.TOOL:
                            if raw[key].strip():
                                values["tool_"+key+"_mm"] = float(raw[key])
                        if raw["fixture"] == "box":
                            for key in access_plan.BOX:
                                if raw[key].strip():
                                    values["fixture_"+key+"_mm"] = float(raw[key])
                        for check in sweep.get("checks", ()):
                            pair = check["component"]+"_"+check["target"]
                            values[pair+"_state"] = check["state"]
                            values[pair+"_volume_mm3"] = check["volume_mm3"]
                    writer.writerow({k: _cell(v) for k, v in values.items()})


def _num(n, unit=""):
    return f"{n:.6g}{unit}" if n is not None else "unset"


def _stock_totals(volume, mass, cost):
    quantities = ((volume, " mm³"), (mass, " kg"), (cost, " GBP"))
    return "    ·    ".join(_num(n, unit) for n, unit in quantities if n is not None)


def _tube_rows(result):
    tube = result["tube"]
    maximum = tube["max_id_mm"]
    limit = tube_stock._maximum(maximum) + " mm" if maximum is not None else "unset"
    yield "Tube dimensions", (f"ID {_num(tube['id_mm'], ' mm')}    Maximum ID {limit}    "
                              f"Radial allowance {_num(tube['inside_allowance_mm'], ' mm')}    "
                              f"Wall {_num(tube['wall_mm'], ' mm')}")
    yield "Solid reference", _stock_totals(tube["solid_mm3"], tube["solid_mass_kg"], tube["solid_cost_gbp"])
    if tube["saved_mm3"] is None:
        yield "Comparison pending", tube["summary"]
    else:
        yield "Tube blank", _stock_totals(result["stock_mm3"], result["mass_kg"], result["cost_gbp"])
        saving = _stock_totals(tube["saved_mm3"], tube["saved_kg"], tube["saved_gbp"])
        yield "Saving vs solid", f"{_num(tube['saved_pct'], '%')} by volume    ·    {saving}"


def _approach_rows(access):
    yield "Direction groups", (f"{access['count']} proposed    ·    Unassigned bores {access['unresolved']}\n"
                               "Groups describe entry sides for bores and recesses. Confirm the actual setups.")
    for n, group in enumerate(access["groups"], 1):
        ids = group["ids"]
        # Bound each PDF row even for a plate with hundreds of repeated holes.
        for start in range(0, len(ids), 24):
            yield f"Group {n}    {group['side']}", ", ".join(ids[start:start+24])
    yield "Workholding", access["holding"]
    yield "Scope", ("Entry names the exterior side. Depth runs from the outer plane to the far end of the land. "
                    "Check stock, machine motion, breakout and clearance to other parts separately.")
    if any(row["sweep"] for row in access["rows"]):
        yield "Sweep limits", ("Cylindrical tools traverse the bore axis against the finished part and any entered "
                               "fixture box. Review contacts and unresolved checks. Overlap volumes are per pair "
                               "and must not be summed.")


def _entry_rows(access):
    for row in access["rows"]:
        lines = []
        for d in row["directions"]:
            text = (f"{d['side']}    {d['label']}    ·    Setback {_num(d['setback_mm'], ' mm')}    "
                    f"Depth {_num(d['depth_mm'], ' mm')}")
            if d["state"] == "unknown":
                text += "    "+d["detail"]
            lines.append(text)
        sweep, raw = row["sweep"], row["raw"]
        if row["selected"]:
            if raw["reference"].strip():
                lines.append("Reference    "+raw["reference"])
            if any(raw[k] for k in access_plan.TOOL):
                dims = [raw[k].strip() or "unset" for k in access_plan.TOOL]
                lines.append(("Tool in mm    Cutter Ø{}   Flute {}   Shank Ø{}\n"
                              "Projection {}   Holder Ø{}   Holder length {}").format(*dims))
            if raw["fixture"] == "box":
                coords = [raw[k].strip() or "unset" for k in access_plan.BOX]
                lines.append("Fixture XYZ in mm    Min "+", ".join(coords[:3])+"    Max "+", ".join(coords[3:]))
            if sweep:
                lines.append("Sweep    "+sweep["state"]+"    ·    "+sweep["detail"])
                for check in sweep["checks"]:
                    volume = _num(check["volume_mm3"], " mm³") if check["volume_mm3"] is not None else "unresolved"
                    lines.append(f"{check['component'].capitalize()} / {check['target']}    {check['state']}    ·    {volume}")
            else:
                lines.append("No completed sweep.")
        lines.extend(msg for msg in row["blockers"]+row["notes"] if not sweep or msg != sweep["detail"])
        side = row["selected"] or " / ".join(row["assigned"]) or "Unassigned"
        choice = "Selected" if row["selected"] else "Proposed" if row["assigned"] else "Review"
        label = f"{row['id']}    {side}\n" + ("Blocked" if row["blockers"] else choice)
        yield label, "\n".join(lines)


def _sections(item):
    part, result = item["part"], item["assessment"]
    opts = result["inputs"]
    u, v, axis = result["axes"]
    mill = opts["process"] == "mill"
    material = [opts["material"] or "Grade unspecified"]
    if opts["density"] is not None:
        material.append(_num(opts["density"], " kg/m³"))
    material.append(item["density_source"]["label"])
    cost = result["cost_gbp"]
    amount = "unset"
    if cost is not None:
        amount = "<0.01 GBP" if 0 < cost < 0.01 else f"{cost:.2f} GBP"
    blank = [
        ("STEP size X × Y × Z", " × ".join(map(_num, part["size_mm"])) + " mm"),
        ("Allowance per face", f"Side {_num(opts['allowance'])} mm    End {_num(opts['end'])} mm    "
                               f"Extra grip {_num(opts['grip'])} mm"),
        ("Minimum cut blank", result["minimum"]),
        ("Selected blank", result["stock"] + (f"    U = {u}    V = {v}    Length = {axis}" if mill
                                               else f"    Diameter × length along {axis}")),
        ("Material", "    ·    ".join(material)),
        ("Mass and utilisation", f"Blank {_num(result['mass_kg'], ' kg')}    Part {_num(result['part_kg'], ' kg')}"
                                 f"    Utilisation {_num(result['utilisation_pct'], '%')}"),
        ("Gross stock cost", f"{amount}    ·    Price {_num(opts['price'], ' GBP/kg')}"),
    ]
    drawing = item.get("feature_inputs", {}).get("drawing", "").strip()
    if drawing:
        blank.insert(0, ("Drawing reference", drawing))
    yield "Blank and material", blank
    if result.get("tube", {}).get("selected"):
        yield "Tube comparison    /    equal outside diameter and cut length", list(_tube_rows(result))
    site = result.get("workshop", {})
    if site.get("id", "manual") != "manual":
        checks = f"Access {site['access']}     Tooling {site['tools']}     Grade and stock {site['stock_check']}"
        yield f"Workshop    /    {site['name']}    ·    {site['location']}", [
            ("Machine or setup", site["machine"].strip() or "Selection pending"),
            ("Basis for limits", site["evidence"].strip() or "No supporting reference recorded"),
            ("User record", checks),
            ("Next step", site["guidance"]),
        ]
    limits = []
    if opts["process"] != "turn":
        limits += [(f"U ({u})", "u"), (f"V ({v})", "v")]
    if not mill:
        limits += [("Diameter", "diameter")]
    limits += [(f"Length ({axis})", "length"), ("Bore reach", "reach"), ("Max drill", "tool_diameter")]
    checks = [("Usable limits in mm", "  ".join(f"{label} {_num(opts['limit_'+key])}" for label, key in limits))]
    limits = result.get("tool_inputs", {})
    entered = [f"{label} {limits[k]} {unit}".rstrip() for k, (label, unit) in _TOOLS.items()
               if limits.get(k)]
    if entered:
        checks.append(("Selected tools", "    ·    ".join(entered)))
    # Feature-specific checks and operations also feed the overall assessment.
    # Print their complete content once, alongside the corresponding dimensions.
    features = result.get("features", ())
    covered = {f["name"]+" · "+f[k] for f in features for k in ("detail", "operation")}
    access = result.get("access", {})
    for row in access.get("rows", ()):
        covered.update(row["id"]+" · "+msg for msg in row["blockers"])
        covered.add(row["id"]+" · "+" ".join(row["notes"]))
    checks.extend(("Blocked", s) for s in result["blockers"] if s not in covered)
    checks.extend(("Review", s) for s in result["notes"] if s not in covered)
    yield "Setup checks", checks
    if features:
        rows = []
        for feature in features:
            label = feature["id"] + "  " + feature["name"] + "\n" + feature["status"].capitalize()
            location = "Junction" if feature["kind"] in ("step", "counterbore", "countersink") else "Centre"
            xyz = ", ".join(_num(v) for v in feature["centre_mm"])
            values = (feature["summary"], f"{location} XYZ in mm    {xyz}", feature["detail"], feature["operation"])
            rows.append((label, "\n".join(v for v in values if v)))
        yield "Feature review", rows
    elif result["holes"]:
        yield "Bore candidates", [(f"Bore {i}", h["detail"]) for i, h in enumerate(result["holes"], 1)]
    if access:
        yield "Approach and workholding", list(_approach_rows(access))
        yield "Bore access", list(_entry_rows(access))
    sequence = []
    referenced = False
    for op in result["operations"]:
        if op not in covered:
            sequence.append(op)
        elif not referenced:
            sequence.append("Check the operations listed in Feature review before finishing.")
            referenced = True
    yield "Proposed sequence", [(f"Operation {i}", op) for i, op in enumerate(sequence, 1)]
    yield "Tooling and workholding", [(t["name"], t["detail"]) for t in result["tools"]]
    yield "Basis and limitations", [("", " ".join(result["assumptions"]))]


class _Report:
    """Draw plain text in A4 points. Keep every label and value together across page breaks."""
    def __init__(self, pdf, painter, record):
        self.pdf, self.p, self.record = pdf, painter, record
        self.page = 0
        self.wrap = QTextOption()
        self.wrap.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)

    def _font(self, size, bold=False):
        font = QFontDatabase.systemFont(QFontDatabase.FixedFont) if size == 8 else QFont()
        font.setPixelSize(size)
        font.setBold(bold)
        self.p.setFont(font)

    def _line(self, x, y, width, text, size=9, colour=_INK, bold=False, right=False):
        self._font(size, bold)
        self.p.setPen(QColor(colour))
        text = self.p.fontMetrics().elidedText(text, Qt.ElideRight, width)
        align = Qt.AlignRight if right else Qt.AlignLeft
        self.p.drawText(QRectF(x, y, width, size*2), Qt.AlignVCenter | align, text)

    def _new_page(self):
        if self.page and not self.pdf.newPage():
            raise OSError("Could not add a page to the workshop PDF.")
        self.page += 1
        r, item = self.record, self.item
        self._line(36, 22, 310, "PEAR V2    /    MANUFACTURING REVIEW", 10, _BLUE, True)
        count = len(r["items"])
        self._line(346, 22, 213, f"SOLID  {self.index:02} / {count:02}       PAGE  {self.page:02}", 10, _MUTED, True, True)
        self.p.fillRect(QRectF(36, 46, 523, 1.5), QColor(_BLUE))
        self._line(36, 51, 523, item["name"], 17, _INK, True)
        result = item["assessment"]
        opts = result["inputs"]
        self._line(36, 84, 263, f"{_ROUTES[opts['process']]}    /    Axis {opts['axis']}", 11, _MUTED)
        self._line(299, 84, 260, result["title"], 11, _STATUS[result["status"]], True, True)
        self.p.fillRect(QRectF(36, 751, 523, 1), QColor("#b3c9d0"))
        self._line(36, 755, 523, "Screening only. See cut-list.csv, features.csv and access.csv. Sources in PEAR-plan.json.",
                   9, _INK, True)
        self._line(36, 773, 213, r["filename"], 8, _MUTED)
        rev = (r["revision"] or "unknown")[:12]
        self._line(249, 773, 310, f"{r['saved_utc'][:19]} UTC    /    Revision {rev}", 8, _MUTED, right=True)
        self._line(36, 787, 523, "STEP SHA-256      " + r["source_sha256"], 8, _MUTED)
        self._line(36, 800, 523, "Solid SHA-256      " + item["geometry_sha256"], 8, _MUTED)
        self.y = _BODY_TOP

    def _measure(self, key, value):
        cells = ([(40, 128, key, True), (177, 378, value, False)] if key
                 else [(40, 515, value, False)])
        height = 0
        for x, width, text, bold in cells:
            self._font(9, bold)
            box = self.p.boundingRect(QRectF(x, 0, width, 600), text, self.wrap)
            height = max(height, box.height())
        return height, cells, _STATUS.get(key.rsplit("\n", 1)[-1].lower(), _INK)

    def _row(self, heading, first, height, cells, ink):
        if self.y + (self.band if first else 0) + height + self.gap > _BODY_BOTTOM:
            self._new_page()
            if not first:
                heading += "    /    continued"
            first = True
        if first:
            top = self.y + (self.band-18)/2
            self.p.fillRect(QRectF(36, top, 523, 18), QColor("#e6f1f2"))
            self._line(40, top-1, 515, heading, 10, _BLUE, True)
            self.y += self.band
        self.p.setPen(QColor(ink))
        for x, width, text, bold in cells:
            self._font(9, bold)
            self.p.drawText(QRectF(x, self.y, width, height+2), text, self.wrap)
        self.y += height + self.gap

    def render(self):
        for self.index, self.item in enumerate(self.record["items"], 1):
            self._new_page()
            sections = [(heading, [self._measure(k, v) for k, v in rows])
                        for heading, rows in _sections(self.item) if rows]
            # Preserve the text size. Narrow the vertical gaps only when a
            # small adjustment keeps the complete review on a single page.
            nrows = sum(len(rows) for _, rows in sections)
            used = sum(h for _, rows in sections for h, _, _ in rows) + 19*len(sections)
            gap = (_BODY_BOTTOM-self.y-used-1)/(nrows + 1.5*len(sections))
            self.gap = min(4., gap) if gap >= 1.25 else 4.
            self.band = 19 + 1.5*self.gap
            for i, (heading, rows) in enumerate(sections):
                # Keep the final tooling list and limitations together on a
                # continuation page rather than orphaning the last paragraph.
                if i == len(sections)-2:
                    tail = 2*self.band + sum(h+self.gap for _, group in sections[i:] for h, _, _ in group)
                    if tail <= _BODY_BOTTOM-_BODY_TOP and self.y + tail > _BODY_BOTTOM:
                        self._new_page()
                for index, row in enumerate(rows):
                    self._row(heading, index == 0, *row)


def _workshop(path, record):
    if not isinstance(QGuiApplication.instance(), QGuiApplication):
        raise RuntimeError("Open the desktop application to print the workshop PDF.")
    stream = QFile(str(path))
    if not stream.open(QIODevice.WriteOnly | QIODevice.NewOnly):
        raise OSError(stream.errorString())
    try:
        pdf = QPdfWriter(stream)
        pdf.setPageSize(QPageSize(QPageSize.A4))
        pdf.setPageMargins(QMarginsF())
        pdf.setResolution(144)
        pdf.setTitle("PEAR V2 | Manufacturing review")
        painter = QPainter()
        if not painter.begin(pdf):
            raise OSError("Could not start the workshop PDF.")
        try:
            painter.scale(2, 2)
            _Report(pdf, painter, record).render()
        finally:
            painter.end()
        if not stream.flush() or stream.error() != QFile.NoError:
            raise OSError(stream.errorString())
    finally:
        stream.close()


def export_plan(parent: Path, record: dict) -> Path:
    """Write a new bundle or remove the incomplete output. Never overwrite prior plans."""
    folder = Path(tempfile.mkdtemp(prefix="plan-", dir=parent))
    try:
        source = parent/"source.step"
        if source.is_symlink() or step_job.snapshot(source, folder/"source.step") != record["source_sha256"]:
            raise ValueError("The STEP snapshot has changed. Import it again.")
        plan = folder/"PEAR-plan.json"
        step_job.write_json(plan, record)
        if plan.stat().st_size > step_job.MAX_PLAN_BYTES:
            raise ValueError("Plan exceeds the JSON import limit. Export fewer solids in the STEP file.")
        _cut_list(folder/"cut-list.csv", record["items"])
        _feature_schedule(folder/"features.csv", record["items"])
        _access_schedule(folder/"access.csv", record["items"])
        _workshop(folder/"workshop.pdf", record)
        return folder
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
