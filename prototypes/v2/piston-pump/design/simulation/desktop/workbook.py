"""Local, values-only PEAR workbook. The solver never consumes calculated cells.

Inputs and Derived share a five-row header. E is the stable key and D is the
value. Only Inputs!D6:D... is editable. Physical checks belong to parameters.resolve.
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
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.worksheet.datavalidation import DataValidation

from .parameters import DERIVED, FIELDS

VERSION = "PEAR-inputs-1"
SHEETS = {"Inputs": FIELDS, "Derived": DERIVED}
SOURCES = ("example", "trial")
HEADINGS = ("Group", "Parameter", "Unit", "Value", "Field key", "Definition")
LIMIT = 2 * 1024 * 1024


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


def _format(sheet, fields, source):
    inputs = sheet.title == "Inputs"
    navy, teal, white = "112F42", "00786E", "FFFFFF"
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.sheet_properties.tabColor = teal if inputs else navy
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A3
    sheet.print_options.horizontalCentered = True
    sheet.page_setup.fitToWidth = sheet.page_setup.fitToHeight = 1
    sheet.freeze_panes = "C6"
    sheet.protection.sheet = True
    for column, width in zip("ABCDEF", (16, 28, 12, 24, 34, 61)):
        sheet.column_dimensions[column].width = width

    def cell(row, col, text, bg, ink, bold=False, size=11, align="left"):
        c = sheet.cell(row, col, text)
        c.font = Font(name="Calibri", size=size, bold=bold, color=ink)
        c.fill = PatternFill("solid", fgColor=bg)
        c.alignment = Alignment(horizontal=align, vertical="center", indent=1, wrap_text=col == 6)
        return c

    for row, height in enumerate((37, 26, 25, 9, 26), 1):
        sheet.row_dimensions[row].height = height
    sheet.merge_cells("A1:F1")
    sheet.merge_cells("A2:F2")
    sheet.merge_cells("B3:C3")
    sheet.merge_cells("E3:F3")
    name = "Raw inputs" if inputs else "Calculated dimensions"
    cell(1, 1, "PEAR V2    /    " + name, navy, white, True, 17)
    hint = ("Edit only the blue values in column D. Save your changes before syncing in PEAR."
            if inputs else "Read-only estimates. PEAR refreshes these at sync. Changes to these cells are never imported.")
    cell(2, 1, hint, "DEF4EF", "005951", True)
    for i, label in ((1, "Format"), (2, VERSION), (4, "Case source"), (5, source)):
        cell(3, i, label, "EEF4F7", navy, i in (1, 4))
    for col, heading in enumerate(HEADINGS, 1):
        cell(5, col, heading, teal if inputs and col == 4 else navy, white, True)
    for row, field in enumerate(fields, 6):
        sheet.row_dimensions[row].height = 36
        fill = "F1F6F8" if row % 2 else white
        cell(row, 1, field["group"], fill, teal, True)
        cell(row, 2, field["label"], fill, navy, True)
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
    if sheet.max_column != 6 or sheet.max_row != len(fields) + 5:
        raise ValueError(f"Unexpected rows or columns in {sheet.title}.")
    if sheet["B3"].value != VERSION or tuple(c.value for c in sheet[5]) != HEADINGS:
        raise ValueError("Choose a PEAR V2 input workbook created by this version.")
    for row in range(6, len(fields)+6):
        field = expected.pop(sheet.cell(row, 5).value, None)
        if not field or any((sheet.cell(row, i).value or "") != field[k]
                            for i, k in enumerate(("group", "label", "unit"), 1)):
            raise ValueError(f"Check field name, label and unit at {sheet.title} row {row}.")
        yield field, sheet.cell(row, 4)


def _encode(book, raw, derived):
    for name, values in (("Inputs", raw), ("Derived", derived)):
        fields = SHEETS[name]
        if set(values) != {field["key"] for field in fields}:
            raise ValueError(f"Unexpected or missing parameters for {name}.")
        for field, cell in _rows(book[name], fields):
            value = _value(field, values[field["key"]])
            # Excel and Calc can round numeric cells to 15 significant digits.
            # Preserve longer inputs as decimal text while ordinary cells stay numeric.
            if name == "Inputs" and isinstance(value, float) and float(f"{value:.15g}") != value:
                value = repr(value)
            cell.value = value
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
    # The template has two small sheets. Exclude external content and active workbooks.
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
    if {s.title for s in book.worksheets} != set(SHEETS) or len(book.sheetnames) != len(SHEETS):
        raise ValueError("Use a PEAR workbook with only Inputs and Derived sheets.")
    source = book["Inputs"]["E3"].value
    if source not in SOURCES or book["Derived"]["E3"].value != source:
        raise ValueError("Workbook case source is missing or inconsistent.")
    raw = {}
    for name, fields in SHEETS.items():
        sheet = book[name]
        rows = list(_rows(sheet, fields))
        if any(c.data_type == "f" for row in sheet for c in row):
            raise ValueError("Remove formulas from the workbook. PEAR accepts values only.")
        if name == "Inputs":
            raw = {f["key"]: _value(f, c.value) for f, c in rows}
    return book, raw, source


def create(path: Path, raw: dict, derived: dict, source: str) -> str:
    """Create a new link without replacing an existing spreadsheet."""
    path = _target(path)
    if source not in SOURCES:
        raise ValueError("Unknown PEAR case source.")
    book = Workbook()
    book.remove(book.active)
    for name, fields in SHEETS.items():
        _format(book.create_sheet(name), fields, source)
    data = _encode(book, raw, derived)
    with path.open("xb") as stream:
        stream.write(data)
    return sha256(data).hexdigest()


def read(path: Path) -> tuple[dict, str, str]:
    """Read the exact bytes represented by the returned digest."""
    data = _bytes(_target(path))
    _, raw, source = _decode(data)
    return raw, source, sha256(data).hexdigest()


def write(path: Path, raw: dict, derived: dict, source: str, expected_digest: str) -> str:
    """Update an unchanged workbook by replacing it with a complete sibling file."""
    path = _target(path)

    def unchanged():
        data = _bytes(path)
        if sha256(data).hexdigest() != expected_digest:
            raise ValueError("The workbook changed on disk. Reload its inputs before saving.")
        return data

    book, _, original_source = _decode(unchanged())
    if original_source != source:
        raise ValueError("The workbook belongs to a different case source.")
    data = _encode(book, raw, derived)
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
