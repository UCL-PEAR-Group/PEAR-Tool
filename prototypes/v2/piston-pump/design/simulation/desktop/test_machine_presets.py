"""Usable machine limits are local user entries and never carry approvals."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from . import machine_presets as presets


class MachinePresets(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="PEAR setups ")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.folder = self.root/"machine-setups"
        self.scope = ("mechspace", "turn_mill", "Z")
        self.values = dict(machine="Example lathe + mill", evidence="Test №3 · 2026-12-26",
                           limit_u="160", limit_v="140", limit_diameter="80.0", limit_length="180",
                           limit_tool_diameter="", limit_reach="1e1")

    def test_versions_exclude_job_checks_and_filter_by_scope(self):
        self.assertEqual(presets.options(self.root, *self.scope), [])
        self.assertFalse(self.folder.exists())
        extra = dict(self.values, access="yes", tools="no", stock_check="yes", source="https://example.org")
        first = presets.save(self.root, *self.scope, extra)
        path = self.folder/(first+".json")
        original = path.read_bytes()
        self.assertNotIn(b"example.org", original)
        self.assertEqual(json.loads(original)["values"], self.values)
        second = presets.save(self.root, *self.scope, dict(extra, limit_diameter="78"))
        self.assertEqual(path.read_bytes(), original)
        rows = presets.options(self.root, *self.scope)
        self.assertEqual([r["id"] for r in rows], [second, first])
        self.assertEqual(len({r["label"] for r in rows}), 2)
        self.assertIn(self.values["machine"], rows[0]["label"])
        self.assertEqual(rows[1]["values"], self.values)
        self.assertEqual(rows[0]["values"]["limit_diameter"], "78")
        for scope in (("roberts", "turn_mill", "Z"), ("mechspace", "turn", "Z"),
                      ("mechspace", "turn_mill", "X"), ("manual", "turn_mill", "Z")):
            self.assertEqual(presets.options(self.root, *scope), [])

    def test_required_and_optional_measurements(self):
        blank = dict(machine="Training", evidence="Test 3", limit_length="20")
        for route, limits in (("turn", {"limit_diameter": "16"}), ("mill", {"limit_u": "9", "limit_v": "25"})):
            scope = ("roberts", route, "Y")
            presets.save(self.root, *scope, {**blank, **limits})
            values = presets.options(self.root, *scope)[0]["values"]
            self.assertEqual(values.keys(), self.values.keys())
            self.assertEqual(values["limit_reach"], "")
            for missing in (*limits, "limit_length"):
                with self.assertRaises(ValueError):
                    presets.save(self.root, *scope, {**values, missing: ""})

    def test_invalid_inputs_create_no_presets(self):
        for field, bad in (("limit_reach", "-1"), ("limit_diameter", ""), ("limit_v", ""),
                           ("limit_length", "0"), ("limit_u", "NaN"), ("limit_tool_diameter", "1e999"),
                           ("limit_u", 10), ("machine", "  "), ("machine", "X"*81), ("evidence", ""),
                           ("machine", "line\nfeed"), ("evidence", "https://example.org")):
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                presets.save(self.root, *self.scope, {**self.values, field: bad})
        for scope in (("manual", "mill", "X"), ("roberts", "print", "Z"), ("mechspace", "turn", "../")):
            with self.assertRaises(ValueError):
                presets.save(self.root, *scope, self.values)
        self.assertFalse(self.folder.exists())

    def test_malformed_or_modified_files_are_skipped(self):
        key = presets.save(self.root, *self.scope, self.values)
        original = self.folder/(key+".json")
        data = json.loads(original.read_bytes())
        for bad in (b"{", b" "*9000, b"null", b"["*2000, json.dumps(dict(data, saved_utc=1)).encode(),
                    json.dumps(dict(data, values=dict(self.values, access="yes"))).encode(),
                    json.dumps(dict(data, values=dict(self.values, limit_u="-3"))).encode()):
            (self.folder/(sha256(bad).hexdigest()+".json")).write_bytes(bad)
        self.assertEqual([r["id"] for r in presets.options(self.root, *self.scope)], [key])
        original.write_text(json.dumps(dict(data, values=dict(self.values, limit_length="200"))))
        self.assertFalse(presets.options(self.root, *self.scope))

    def test_linked_file_or_directory_is_ignored(self):
        key = presets.save(self.root, *self.scope, self.values)
        path = self.folder/(key+".json")
        target = path.rename(self.root/"elsewhere.json")
        try:
            path.symlink_to(target)
        except OSError as exc:
            self.skipTest(str(exc))
        self.assertEqual(presets.options(self.root, *self.scope), [])
        path.unlink()
        self.folder.rmdir()
        self.folder.symlink_to(self.root, target_is_directory=True)
        self.assertFalse(presets.options(self.root, *self.scope))
        with self.assertRaises(ValueError):
            presets.save(self.root, *self.scope, self.values)
