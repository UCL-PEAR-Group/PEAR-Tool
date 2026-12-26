"""The same part, separate sites. Numbers below are synthetic test fixtures."""
from copy import deepcopy
import unittest

from . import manufacturing, workshops
from .test_manufacturing import geometry


class WorkshopChecks(unittest.TestCase):
    def setUp(self):
        self.part = geometry()
        self.raw = dict(manufacturing.defaults(), material="Example", process="turn", grip="3",
                        limit_length="40", limit_diameter="25")
        self.book = workshops.new(self.raw)

    def set_site(self, site):
        workshops.switch(self.book, self.raw, site)

    def edit(self, key, value):
        workshops.change(self.book, self.raw, key, value)

    def status(self):
        workshops.validate(self.book, self.raw)
        return workshops.assess(self.part, self.raw, self.book)["status"]

    def setup_site(self, site):
        self.set_site(site)
        for k in ("limit_length", "limit_diameter"):
            self.edit(k, "50")
        self.edit("machine", "Test lathe")
        self.edit("evidence", "Test record")
        for k in workshops.CHECKS:
            self.edit(k, "yes")

    def test_legacy_limits_are_never_ucl_capacity(self):
        self.assertEqual(self.status(), "screened")
        for site in workshops.UCL:
            self.set_site(site)
            self.assertEqual(self.status(), "review")
            self.assertTrue(all(self.raw[k] == "" for k in workshops.LIMITS))
        self.set_site("manual")
        self.assertEqual(self.raw["limit_diameter"], "25")
        self.assertEqual(self.status(), "screened")

    def test_machine_references_match_route_and_never_fill_limits(self):
        self.set_site("mechspace")
        for route, count in (("turn", 2), ("mill", 1), ("turn_mill", 3)):
            self.edit("process", route)
            pair = workshops.compare(self.part, self.raw, self.book)
            self.assertEqual(len(pair[0]["site"]["references"]), count)
            self.assertNotIn("references", pair[1]["site"])
            for row in pair:
                self.assertEqual(row["status"], "review")
                self.assertEqual(row["site"]["limit_diameter"], "")

    def test_site_response_machine_and_source_required_for_clear_result(self):
        self.setup_site("roberts")
        self.assertEqual(self.status(), "screened")
        for k in workshops.CHECKS:
            self.edit(k, "no")
            self.assertEqual(self.status(), "blocked")
            self.edit(k, "unknown")
            self.assertEqual(self.status(), "review")
            self.edit(k, "yes")
        for field in ("machine", "evidence"):
            self.setup_site("roberts")
            self.edit(field, " ")
            for k in workshops.CHECKS:
                self.edit(k, "yes")
            self.assertEqual(self.status(), "review")

    def test_comparison_recalculates_both_sites_without_switching(self):
        self.setup_site("mechspace")
        self.setup_site("roberts")
        self.edit("limit_diameter", "21")
        before = deepcopy((self.book, self.raw))
        rows = workshops.compare(self.part, self.raw, self.book)
        self.assertEqual([r["status"] for r in rows], ["screened", "blocked"])
        self.assertIn("22 mm", rows[1]["blockers"][0])
        self.assertEqual(before, (self.book, self.raw))
        self.edit("stock_diameter", "55")
        self.assertEqual([r["status"] for r in workshops.compare(self.part, self.raw, self.book)],
                         ["blocked", "blocked"])

    def test_separate_scopes_and_reset_on_job_change(self):
        self.setup_site("mechspace")
        self.edit("axis", "Y")
        self.assertEqual(self.raw["limit_length"], "")
        self.edit("axis", "Z")
        self.edit("process", "turn_mill")
        self.assertEqual(self.raw["limit_length"], "")
        self.edit("process", "turn")
        self.assertEqual(self.status(), "screened")
        self.setup_site("roberts")
        self.edit("density", "1200")
        self.edit("price", "1.4")
        self.assertEqual(self.status(), "screened")
        self.edit("material", "New example")
        for site in workshops.UCL:
            self.set_site(site)
            self.assertEqual(self.status(), "review")
            self.assertEqual(self.raw["limit_length"], "50")
            self.assertTrue(all(workshops.current(self.book, self.raw)[k] == "unknown" for k in workshops.CHECKS))

    def test_invalid_inactive_record_and_conflicting_snapshot(self):
        self.setup_site("mechspace")
        self.set_site("roberts")
        for k, text in (("access", "ignored"), ("machine", "bad\nrow"), ("limit_diameter", "NaN")):
            bad = deepcopy(self.book)
            bad["records"]["mechspace/turn/Z"][k] = text
            with self.assertRaises(ValueError):
                workshops.validate(bad, self.raw)
        with self.assertRaises(ValueError):
            workshops.validate(self.book, self.raw | {"limit_length": "100"})
        with self.assertRaises(ValueError):
            workshops.validate(self.book | {"site": "other"}, self.raw)
