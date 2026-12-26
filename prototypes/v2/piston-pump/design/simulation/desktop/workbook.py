"""Local, values-only PEAR workbook. The solver never consumes calculated cells.

PEAR-inputs-1 has Inputs and Derived. PEAR-inputs-2 also records materials
and signed drawing deviations in Components. PEAR owns all nominal dimensions.
"""
from hashlib import sha256
from io import BytesIO
from math import isfinite
import os
from pathlib import Path
import tempfile
import zipfile

from defusedxml import ElementTree
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.worksheet.datavalidation import DataValidation

from . import parts
from .parameters import DERIVED, FIELDS

VERSION = "PEAR-inputs-1"
COMPONENT_VERSION = "PEAR-inputs-2"
SHEETS = {"Inputs": FIELDS, "Derived": DERIVED}
SOURCES = ("example", "trial")
HEADINGS = ("Group", "Parameter", "Unit", "Value", "Field key", "Definition")
COMPONENT_HEADINGS = ("Component", "Material / grade", "Dimension", "Nominal (mm)",
                      "Lower dev. (mm)", "Upper dev. (mm)", "Field key")
LIMIT = 2 * 1024 * 1024
NAVY, TEAL, WHITE = "112F42", "00786E", "FFFFFF"


def _value(field, value):
    if field["key"] in ("drive", "mode"):
        if value not in field["options"]:
            raise ValueError(f'Choose {field["label"]} from the list in Inputs.')
        return value
    if type(value) in (float, int, str):
        try:
            number = float(value)
            if isfinite(number):
                return number
        except (OverflowError, ValueError):
            pass
    raise ValueError(f'Enter a finite number for {field["label"]}.')


def _header(sheet, source, title, hint, headings, widths, editable):
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.sheet_properties.tabColor = TEAL if editable else NAVY
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A3
    sheet.print_options.horizontalCentered = True
    sheet.page_setup.fitToWidth = sheet.page_setup.fitToHeight = 1
    sheet.freeze_panes = "C6"
    sheet.protection.sheet = True
    last = "ABCDEFG"[len(headings)-1]
    for column, width in zip("ABCDEFG", widths):
        sheet.column_dimensions[column].width = width

    def cell(row, col, text, bg, ink, bold=False, size=11, align="left"):
        c = sheet.cell(row, col, text)
        c.font = Font(name="Calibri", size=size, bold=bold, color=ink)
        c.fill = PatternFill("solid", fgColor=bg)
        c.alignment = Alignment(horizontal=align, vertical="center", indent=1,
                                wrap_text=col == (2 if sheet.title == "Components" else 6))
        return c

    for row, height in enumerate((37, 26, 25, 9, 26), 1):
        sheet.row_dimensions[row].height = height
    sheet.merge_cells(f"A1:{last}1")
    sheet.merge_cells(f"A2:{last}2")
    sheet.merge_cells("B3:C3")
    sheet.merge_cells(f"E3:{last}3")
    cell(1, 1, "PEAR V2    /    " + title, NAVY, WHITE, True, 17)
    cell(2, 1, hint, "DEF4EF", "005951", True)
    for i, label in ((1, "Format"), (2, VERSION), (4, "Case source"), (5, source)):
        cell(3, i, label, "EEF4F7", NAVY, i in (1, 4))
    for col, heading in enumerate(headings, 1):
        cell(5, col, heading, TEAL if col in editable else NAVY, WHITE, True)
    return cell


def _format(sheet, fields, source):
    inputs = sheet.title == "Inputs"
    title = "Raw inputs" if inputs else "Calculated dimensions"
    hint = ("Edit only the blue values in column D. Save your changes before syncing in PEAR."
            if inputs else "Read-only estimates. PEAR refreshes these at sync. Changes to these cells are never imported.")
    cell = _header(sheet, source, title, hint, HEADINGS, (16, 28, 12, 24, 34, 61), (4,) if inputs else ())
    for row, field in enumerate(fields, 6):
        sheet.row_dimensions[row].height = 36
        fill = "F1F6F8" if row % 2 else WHITE
        cell(row, 1, field["group"], fill, TEAL, True)
        cell(row, 2, field["label"], fill, NAVY, True)
        cell(row, 3, field["unit"], fill, "455F71")
        c = cell(row, 4, None, "DDEEFF" if inputs else "E2F4EF",
                 "164FA5" if inputs else "005951", True, align="right")
        c.protection = Protection(locked=not inputs)
        if not inputs:
            c.number_format = "0.000000"
        cell(row, 5, field["key"], fill, "455F71", size=10)
        cell(row, 6, field["note"], fill, "364F62", size=10)
        if inputs and field["options"]:
            rule = DataValidation(type="list", formula1='"' + ",".join(field["options"]) + '"',
                                  showErrorMessage=True, error="Select a value from the list.")
            sheet.add_data_validation(rule)
            rule.add(c)


def _rows(sheet, fields):
    """Reject duplicate, missing or relabelled keys instead of trusting row order."""
    expected = {f["key"]: f for f in fields}
    if (sheet.max_column != 6 or sheet.max_row != len(fields) + 5
            or any(span.max_row > 5 for span in sheet.merged_cells.ranges)):
        raise ValueError(f"Unexpected rows or columns in {sheet.title}.")
    if tuple(c.value for c in sheet[5]) != HEADINGS:
        raise ValueError("Choose a PEAR V2 input workbook created by this version.")
    for row in range(6, len(fields)+6):
        field = expected.pop(sheet.cell(row, 5).value, None)
        if not field or any((sheet.cell(row, i).value or "") != field[k]
                            for i, k in enumerate(("group", "label", "unit"), 1)):
            raise ValueError(f"Check field name, label and unit at {sheet.title} row {row}.")
        yield field, sheet.cell(row, 4)


def _groups():
    row = 6
    for part in parts.PARTS:
        end = row + len(part["dimensions"]) - 1
        yield part, row, end
        row = end + 1


def _format_components(sheet, source):
    hint = ("Select or type a material. Enter both signed deviations from nominal in mm, "
            "or leave both blank. PEAR updates nominal sizes on sync.")
    cell = _header(sheet, source, "Component materials and tolerances", hint,
                   COMPONENT_HEADINGS, (19, 35, 26, 22, 24, 24, 38), (2, 5, 6))
    suggestions = DataValidation(type="list", formula1='"' + ",".join(parts.MATERIALS) + '"',
                                 allow_blank=True, showErrorMessage=False)
    sheet.add_data_validation(suggestions)
    divider = Side(style="thin", color=WHITE)
    for part, first, last in _groups():
        label = cell(first, 1, part["label"], "E2F4EF", TEAL, True)
        material = cell(first, 2, None, "DDEEFF", "164FA5", True)
        label.border = material.border = Border(bottom=divider)
        material.number_format = "@"
        material.protection = Protection(locked=False)
        suggestions.add(material)
        sheet.merge_cells(f"A{first}:A{last}")
        sheet.merge_cells(f"B{first}:B{last}")
        for row, dim in enumerate(part["dimensions"], first):
            sheet.row_dimensions[row].height = 31
            fill = "F1F6F8" if row % 2 else WHITE
            cell(row, 3, dim["label"], fill, NAVY, True)
            cell(row, 4, None, fill, "005951", True, align="right").number_format = "0.000000"
            for col in (5, 6):
                c = cell(row, col, None, "DDEEFF", "164FA5", True, align="right")
                c.protection = Protection(locked=False)
                c.border = Border(bottom=divider, right=divider)
            cell(row, 7, f"{part['key']}_{dim['key']}", fill, "455F71", size=10)


def _read_components(sheet):
    count = sum(len(p["dimensions"]) for p in parts.PARTS)
    groups = {f"{col}{first}:{col}{last}" for _, first, last in _groups() for col in "AB"}
    if (sheet.max_column != 7 or sheet.max_row != count+5
            or {span.coord for span in sheet.merged_cells.ranges if span.max_row > 5} != groups
            or tuple(c.value for c in sheet[5]) != COMPONENT_HEADINGS):
        raise ValueError("Check the Components worksheet structure and units.")
    spec = {}
    for part, first, _ in _groups():
        name = part["key"]
        if sheet.cell(first, 1).value != part["label"]:
            raise ValueError(f"Check the Components group for {part['label']}.")
        material = sheet.cell(first, 2).value
        spec[name+"_material"] = "" if material is None else material
        for row, dim in enumerate(part["dimensions"], first):
            key = f"{name}_{dim['key']}"
            if sheet.cell(row, 7).value != key or sheet.cell(row, 3).value != dim["label"]:
                raise ValueError(f"Check the field key and dimension at Components row {row}.")
            for col, suffix in ((5, "_lo"), (6, "_hi")):
                value = sheet.cell(row, col).value
                spec[key+suffix] = "" if value is None else value
    return parts.validate(spec)


def _precise(value):
    # Excel and Calc can round numeric cells to 15 significant digits.
    if isinstance(value, float) and float(f"{value:.15g}") != value:
        return repr(value)
    return value


def _encode(book, raw, derived, spec=None):
    sizes = {}
    for name, values in (("Inputs", raw), ("Derived", derived)):
        fields = SHEETS[name]
        if set(values) != {field["key"] for field in fields}:
            raise ValueError(f"Unexpected or missing parameters for {name}.")
        for field, cell in _rows(book[name], fields):
            value = _value(field, values[field["key"]])
            sizes[field["key"]] = value
            cell.value = _precise(value) if name == "Inputs" else value
    if spec is not None:
        spec = parts.validate(spec)
        dimensions, _ = parts.evaluate(spec, sizes, {}, {})
        if "Components" not in book:
            _format_components(book.create_sheet("Components"), book["Inputs"]["E3"].value)
            for sheet in book:
                sheet["B3"] = COMPONENT_VERSION
        sheet = book["Components"]
        for part, first, _ in _groups():
            name = part["key"]
            material = sheet.cell(first, 2)
            material.value = spec[name+"_material"] or None
            if material.value is not None:
                material.data_type = "s"
            for row, dim in enumerate(dimensions[name], first):
                sheet.cell(row, 4).value = dim["nominal"]
                key = f"{name}_{dim['key']}"
                for col, suffix in ((5, "_lo"), (6, "_hi")):
                    value = spec[key+suffix]
                    sheet.cell(row, col).value = _precise(float(value)) if value else None
    output = BytesIO()
    book.save(output)
    return output.getvalue()


def _target(path):
    path = Path(path)
    if path.suffix.lower() != ".xlsx" or path.is_symlink():
        raise ValueError("Choose a local .xlsx file, not a symbolic link.")
    path = path.resolve()
    if any((folder/"manifest.json").exists() for folder in path.parents):
        raise ValueError("Keep the workbook outside completed runs.")
    return path


def _bytes(path):
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("PEAR workbooks must be smaller than 2 MiB.")
    return data


def _decode(data):
    # Exclude external content and active workbooks.
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 100 or sum(e.file_size for e in entries) > 8 * LIMIT:
                raise ValueError("Workbook exceeds the PEAR template size.")
            for entry in entries:
                name = entry.filename.lower()
                if name.endswith(".bin") or name.startswith(("xl/externallinks/", "xl/embeddings/", "xl/macrosheets/")):
                    raise ValueError("Use a workbook without macros, objects or external links.")
                if name.endswith(".rels"):
                    rels = ElementTree.fromstring(archive.read(entry))
                    if any(r.get("TargetMode", "").lower() == "external" for r in rels):
                        raise ValueError("Remove external links from the PEAR workbook.")
        book = load_workbook(BytesIO(data), data_only=False, keep_links=False)
    except Exception as exc:
        raise ValueError("Cannot read the workbook. Use a local, values-only PEAR .xlsx file.") from exc
    names = {s.title for s in book.worksheets}
    components = "Components" in names
    expected = set(SHEETS) | ({"Components"} if components else set())
    if names != expected or len(book.sheetnames) != len(expected):
        raise ValueError("Use Inputs and Derived with the optional PEAR Components sheet.")
    version = COMPONENT_VERSION if components else VERSION
    if any(s["B3"].value != version for s in book):
        raise ValueError("Check the PEAR workbook version and required sheets.")
    source = book["Inputs"]["E3"].value
    if source not in SOURCES or any(s["E3"].value != source for s in book):
        raise ValueError("Workbook case source is missing or inconsistent.")
    raw = {}
    for name, fields in SHEETS.items():
        sheet = book[name]
        rows = list(_rows(sheet, fields))
        if name == "Inputs":
            raw = {f["key"]: _value(f, c.value) for f, c in rows}
    spec = _read_components(book["Components"]) if components else None
    if any(c.data_type == "f" for sheet in book for row in sheet for c in row):
        raise ValueError("Remove formulas from the workbook. PEAR accepts values only.")
    return book, raw, source, spec


def create(path: Path, raw: dict, derived: dict, source: str, spec=None) -> str:
    """Create a new link without replacing an existing spreadsheet."""
    path = _target(path)
    if source not in SOURCES:
        raise ValueError("Unknown PEAR case source.")
    book = Workbook()
    book.remove(book.active)
    for name, fields in SHEETS.items():
        _format(book.create_sheet(name), fields, source)
    data = _encode(book, raw, derived, spec)
    with path.open("xb") as stream:
        stream.write(data)
    return sha256(data).hexdigest()


def read(path: Path, include_parts=False) -> tuple[dict, str, str] | tuple[dict, str, str, dict | None]:
    """Return inputs, source and digest. Optionally append the spec or None for v1."""
    data = _bytes(_target(path))
    _, raw, source, spec = _decode(data)
    result = raw, source, sha256(data).hexdigest()
    return (*result, spec) if include_parts else result


def write(path: Path, raw: dict, derived: dict, source: str, expected_digest: str, spec=None) -> str:
    """Update an unchanged workbook by replacing it with a complete sibling file."""
    path = _target(path)

    def unchanged():
        data = _bytes(path)
        if sha256(data).hexdigest() != expected_digest:
            raise ValueError("The workbook changed on disk. Reload its inputs before saving.")
        return data

    book, _, original_source, previous = _decode(unchanged())
    if original_source != source:
        raise ValueError("The workbook belongs to a different case source.")
    data = _encode(book, raw, derived, previous if spec is None else spec)
    tmp = tempfile.NamedTemporaryFile(prefix=".pear-", dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        unchanged()
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return sha256(data).hexdigest()
