"""Workshop assignments and machine limits in machining plan exports."""
import csv
from pathlib import Path
import tempfile
import unittest

from PySide6.QtGui import QGuiApplication

from . import manufacturing, shop_report, workshops
from .test_manufacturing import geometry


def item(route, site=None):
    part = geometry()
    inputs = dict(process=route, limit_u=70, limit_v=90, limit_diameter=80,
                  limit_length=60, limit_reach=41.25, limit_tool_diameter=11)
    assessment = manufacturing.plan(part, inputs)
    if site is not None:
        assessment["workshop"] = site
    return dict(name="Fixture", geometry_sha256="a"*64, part=part,
                density_source=dict(label="Unspecified"), assessment=assessment)


class WorkshopExports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(["report", "-platform", "offscreen"])

    def setUp(self):
        trial = dict(workshops.blank(), machine="Trial mill", evidence="Setup sheet 4",
                     access="yes", tools="unknown", stock_check="no")
        self.mech = workshops.details("mechspace", trial, "mill")
        self.roberts = workshops.details("roberts", workshops.blank(), "turn")

    def read_csv(self, items):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cut-list.csv"
            shop_report._cut_list(path, items)
            with path.open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream))

    def test_mixed_sites_routes_and_legacy_fields(self):
        legacy, mill, turn, both = self.read_csv([
            item("mill"), item("mill", self.mech), item("turn", self.roberts),
            item("turn_mill", self.roberts)])
        self.assertEqual(legacy["workshop_id"], "manual")
        self.assertEqual(legacy["machine"], "")
        self.assertEqual(mill["workshop_name"], self.mech["name"])
        self.assertEqual(mill["workshop_location"], self.mech["location"])
        self.assertEqual(mill["workshop_source"], self.mech["source"])
        self.assertEqual(mill["workshop_reviewed"], self.mech["reviewed"])
        for key in ("machine", "evidence", "access", "tools", "stock_check"):
            self.assertEqual(mill[key], self.mech[key])
        self.assertEqual(turn["workshop_id"], "roberts")
        self.assertEqual(turn["workshop_guidance"], self.roberts["guidance"])
        self.assertEqual(mill["limit_diameter_mm"], "")
        self.assertEqual(turn["limit_u_mm"], "")
        self.assertEqual(turn["limit_v_mm"], "")
        for key, value in (("u", 70), ("v", 90), ("diameter", 80), ("length", 60),
                           ("reach", 41.25), ("tool_diameter", 11)):
            self.assertEqual(float(both[f"limit_{key}_mm"]), value)

    def test_spreadsheet_protection_preserves_actual_input(self):
        for prefix in ("=", "+", "-", "@", "  ＠"):
            with self.subTest(prefix=prefix):
                raw = prefix + 'SUM(1,2)'
                site = dict(self.mech, machine=raw, evidence=raw)
                row, = self.read_csv([item("mill", site)])
                for key in ("machine", "evidence"):
                    self.assertEqual(row[key], "'" + raw)
                    self.assertEqual(site[key], raw)

    def test_pdf_workshop_sections_and_pagination(self):
        old = item("mill")
        manual = item("mill", workshops.details("manual", workshops.blank(), "mill"))
        self.assertEqual(list(shop_report._sections(old)), list(shop_report._sections(manual)))
        mill = item("mill", self.mech)
        turn = item("turn", self.roberts)
        sections = list(shop_report._sections(mill))
        heading, rows = next(s for s in sections if s[0].startswith("Workshop"))
        self.assertIn("MechSpace", heading)
        self.assertIn("44 Wicklow Street", heading)
        self.assertIn(("Machine or setup", "Trial mill"), rows)
        self.assertIn(("Basis for limits", "Setup sheet 4"), rows)
        checks = dict(rows)["User record"]
        for check in ("Access yes", "Tooling unknown", "Grade and stock no"):
            self.assertIn(check, checks)
        heading, rows = next(s for s in shop_report._sections(turn) if s[0].startswith("Workshop"))
        self.assertIn("Roberts G13", heading)
        self.assertIn(("Machine or setup", "Selection pending"), rows)
        self.assertIn(("Basis for limits", "No supporting reference recorded"), rows)
        self.assertIn(("Next step", self.roberts["guidance"]), rows)
        turn["assessment"]["holes"] = [dict(detail="Test bore")]*140
        record = dict(filename="Assembly.step", revision="c"*40, saved_utc="2026-12-26T13:00:00",
                      source_sha256="b"*64, items=[old, mill, turn])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"workshop.pdf"
            shop_report._workshop(path, record)
            self.assertTrue(path.read_bytes().startswith(b"%PDF"))
