"""Exercise the local XLSX handoff without needing an office application."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from openpyxl import load_workbook

import run
from . import parts, workbook
from .parameters import FIELDS, resolve


class WorkbookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "Pump inputs.xlsx"
        self.parent = json.loads((run.HERE / "example.json").read_bytes())
        params = {**self.parent, **json.loads((run.HERE / "features.json").read_bytes())}
        self.raw = {f["key"]: params[f["key"]] for f in FIELDS}
        self.derived = resolve(self.parent, self.raw)[2]
        self.digest = workbook.create(self.path, self.raw, self.derived, "example")

    def test_both_directions_and_calculated_values(self):
        self.assertEqual(workbook.read(self.path), (self.raw, "example", self.digest))
        self.assertEqual(self.digest, sha256(self.path.read_bytes()).hexdigest())
        book = load_workbook(self.path)
        self.assertTrue(book["Inputs"].protection.sheet)
        self.assertTrue(book["Derived"].protection.sheet)
        for row in range(6, 6 + len(FIELDS)):
            self.assertFalse(book["Inputs"].cell(row, 4).protection.locked)
            self.assertTrue(book["Inputs"].cell(row, 5).protection.locked)
        self.assertEqual(book["Inputs"]["E8"].value, "flow_L_min")
        book["Inputs"]["D8"] = 4.75
        book["Derived"]["D6"] = -123  # Ignored and recomputed on the next write.
        book.save(self.path)
        raw, source, digest = workbook.read(self.path)
        self.assertEqual(raw, dict(self.raw, flow_L_min=4.75))
        raw["bore_mm"] = 82
        dims = resolve(self.parent, raw)[2]
        updated = workbook.write(self.path, raw, dims, source, digest)
        self.assertEqual(workbook.read(self.path), (raw, source, updated))
        self.assertAlmostEqual(load_workbook(self.path)["Derived"]["D6"].value, dims["stroke_mm"])

    def test_completed_runs_and_conflicts(self):
        with self.assertRaises(FileExistsError):
            workbook.create(self.path, self.raw, self.derived, "example")
        saved = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "changed on disk"):
            workbook.write(self.path, self.raw, self.derived, "example", "old digest")
        with self.assertRaisesRegex(ValueError, "different case source"):
            workbook.write(self.path, self.raw, self.derived, "trial", self.digest)
        (self.path.parent / "manifest.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "completed runs"):
            workbook.write(self.path, self.raw, self.derived, "example", self.digest)
        self.assertEqual(self.path.read_bytes(), saved)

    def test_components_and_legacy_upgrade(self):
        self.assertIsNone(workbook.read(self.path, include_parts=True)[3])
        spec = dict(parts.blank(), rear_material="PVC-U", cap_material="Acrylic (PMMA)",
                    rear_plate_mm_lo="-0.12345678901234566", rear_plate_mm_hi="0")
        digest = workbook.write(self.path, self.raw, self.derived, "example", self.digest, spec=spec)
        self.assertEqual(workbook.read(self.path), (self.raw, "example", digest))
        self.assertEqual(workbook.read(self.path, include_parts=True)[3], parts.validate(spec))
        book = load_workbook(self.path)
        sheet = book["Components"]
        self.assertTrue(sheet.protection.sheet)
        for col in "ABCDEFG":
            self.assertEqual(sheet[col+"6"].protection.locked, col not in "BEF")
        self.assertEqual(sheet["G6"].value, "barrel_bore_mm")
        self.assertEqual(sheet["D6"].value, self.raw["bore_mm"])
        sheet["D6"] = -999  # Ignored nominal. Always recompute from Inputs.
        sheet["B6"], sheet["E6"], sheet["F6"] = "Custom grade 1", 0, 0.025
        book["Inputs"]["D12"] = 82
        book.save(self.path)
        raw, source, digest, imported = workbook.read(self.path, include_parts=True)
        self.assertEqual(raw["bore_mm"], 82)
        expected = dict(spec, barrel_material="Custom grade 1", barrel_bore_mm_lo="0",
                        barrel_bore_mm_hi="0.025")
        self.assertEqual(imported, parts.validate(expected))
        # Even a write by an old caller preserves component data.
        derived = resolve(self.parent, raw)[2]
        workbook.write(self.path, raw, derived, source, digest)
        self.assertEqual(workbook.read(self.path, include_parts=True)[3], imported)
        self.assertEqual(load_workbook(self.path)["Components"]["D6"].value, 82)

    def test_components_reject_inconsistent_workbooks(self):
        path = self.path.with_name("Assembly.xlsx")
        workbook.create(path, self.raw, self.derived, "example", spec=parts.blank())
        original = path.read_bytes()
        self.assertEqual(workbook.read(path, include_parts=True)[3], parts.blank())
        for address, value in (("B6", "=3+4"), ("B6", "@unsafe"), ("E6", 0), ("F6", True),
                               ("G6", "rear_plate_mm"), ("D6", "=A1"), ("C6", "Wrong field"),
                               ("E3", "trial"), ("E5", "Lower dev. (in)")):
            with self.subTest(cell=address):
                path.write_bytes(original)
                book = load_workbook(path)
                book["Components"][address] = value
                book.save(path)
                with self.assertRaises(ValueError):
                    workbook.read(path)
        path.write_bytes(original)
        book = load_workbook(path)
        del book["Components"]
        book.save(path)
        with self.assertRaisesRegex(ValueError, "version"):
            workbook.read(path)
        path.write_bytes(original)
        for change in (dict(rod_material="=1+2"), dict(rod_rod_mm_lo="0.4", rod_rod_mm_hi="0.1")):
            with self.assertRaises(ValueError):
                workbook.write(path, self.raw, self.derived, "example", sha256(original).hexdigest(),
                               spec=dict(parts.blank(), **change))
            self.assertEqual(path.read_bytes(), original)

    def test_concurrent_external_save(self):
        encode = workbook._encode

        def external_save(*args):
            self.path.write_bytes(b"external save in progress")
            return encode(*args)

        with patch.object(workbook, "_encode", external_save):
            with self.assertRaisesRegex(ValueError, "changed on disk"):
                workbook.write(self.path, self.raw, self.derived, "example", self.digest)
        self.assertEqual(self.path.read_bytes(), b"external save in progress")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_reject_malformed_data(self):
        original = self.path.read_bytes()
        for address, value in (("B3", "older"), ("E3", "trial"), ("C8", "mL/s"),
                               ("E8", "mode"), ("D8", None), ("D8", True), ("D8", "nan"),
                               ("D8", "=12/2"), ("D6", "unknown"), ("F8", "=SUM(D8)")):
            with self.subTest(cell=address, value=value):
                self.path.write_bytes(original)
                book = load_workbook(self.path)
                book["Inputs"][address] = value
                book.save(self.path)
                with self.assertRaises(ValueError):
                    workbook.read(self.path)
        self.path.write_bytes(original)
        with ZipFile(self.path, "a") as archive:
            archive.writestr("xl/vbaProject.bin", b"")
        with self.assertRaises(ValueError):
            workbook.read(self.path)
        self.path.write_bytes(original)
        book = load_workbook(self.path)
        book["Inputs"]["F8"].hyperlink = "https://example.org/"
        book.save(self.path)
        with self.assertRaises(ValueError):
            workbook.read(self.path)
        self.path.write_bytes(b"incomplete")
        with self.assertRaises(ValueError):
            workbook.read(self.path)
