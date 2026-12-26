"""Save a self-contained STEP machining review. No CAD or browser needed to print."""
import csv
from pathlib import Path
import shutil
import tempfile

from PySide6.QtCore import QFile, QIODevice, QMarginsF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QGuiApplication, QPageSize,
                           QPainter, QPdfWriter, QTextOption)

from . import step_job, workshops


_ROUTES = {"mill": "Milling", "turn": "Turning", "turn_mill": "Turning + milling"}
_INK, _MUTED, _BLUE = "#132e45", "#445e71", "#006876"
_STATUS = {"blocked": "#ad3020", "review": "#8d4a00", "screened": _BLUE}
_BODY_TOP, _BODY_BOTTOM = 109, 744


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
            if i == 1:
                writer.writerow(row)
            writer.writerow(map(_cell, row.values()))


def _num(n, unit=""):
    return f"{n:.6g}{unit}" if n is not None else "unset"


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
    yield "Blank and material", [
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
    checks.extend(("Blocked", s) for s in result["blockers"])
    checks.extend(("Review", s) for s in result["notes"])
    yield "Setup checks", checks
    if result["holes"]:
        yield "Bore candidates", [(f"Bore {i}", h["detail"]) for i, h in enumerate(result["holes"], 1)]
    yield "Proposed sequence", [(f"Operation {i}", op) for i, op in enumerate(result["operations"], 1)]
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
        self._line(36, 755, 523, "Screening only. See cut-list.csv for unrounded values and PEAR-plan.json for sources.",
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
        return height, cells, _STATUS.get(key.lower(), _INK)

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
        _workshop(folder/"workshop.pdf", record)
        return folder
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
