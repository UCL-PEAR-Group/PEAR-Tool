"""Independent drawing information and geometric limit checks, all sizes in mm."""
import json
import math
import unittest

import run
from . import parts
from .parameters import FIELDS, resolve


class ComponentSpecifications(unittest.TestCase):
    def setUp(self):
        case = json.loads((run.HERE / "example.json").read_bytes())
        features = json.loads((run.HERE / "features.json").read_bytes())
        inputs = {**case, **features}
        self.raw = {field["key"]: inputs[field["key"]] for field in FIELDS}
        self.geometry = resolve(case, self.raw)
        self.spec = parts.blank()

    def test_part_ids_and_nominals(self):
        self.assertEqual([(p["id"], p["key"]) for p in parts.PARTS],
                         [(1, "barrel"), (2, "rear"), (3, "cap"), (4, "plunger"), (5, "rod")])
        self.assertEqual({k for p in parts.PARTS for k in p["inputs"]},
                         {f["key"] for f in FIELDS if f["group"] != "Duty"})
        rows, fits = parts.evaluate(self.spec, *self.geometry)
        self.assertEqual(len(self.spec), 43)
        self.assertTrue(all(r["low"] is r["high"] is None for r in fits))
        self.assertTrue(all(r["low"] is r["high"] is None for rs in rows.values() for r in rs))
        sizes = {(name, row["key"]): row["nominal"] for name, rs in rows.items() for row in rs}
        self.assertEqual(len(sizes), 19)
        self.assertEqual(sizes["rear", "gland_mm"], 8.5)
        self.assertNotIn(("cap", "gland_mm"), sizes)
        self.assertEqual(sizes["plunger", "plunger_od_mm"], 79.7)
        self.assertEqual(sizes["barrel", "length_mm"], self.geometry[0]["length_mm"])
        self.assertEqual(sizes["rod", "rod_length_mm"], self.geometry[2]["rod_length_mm"])
        for name in ("barrel", "rear", "cap"):
            self.assertEqual(sizes[name, "barrel_od_mm"], 90)

    def test_independent_drawings_for_shared_geometry(self):
        self.spec.update(rear_material="  EN AW-6082 T6 ", cap_material="PVC-U",
                         rear_plate_mm_lo=-.1, rear_plate_mm_hi="+.02",
                         cap_plate_mm_lo="-0", cap_plate_mm_hi="3e-2")
        original = self.spec.copy()
        canonical = parts.validate(self.spec)
        self.assertEqual(canonical["rear_material"], "EN AW-6082 T6")
        self.assertEqual(canonical["cap_material"], "PVC-U")
        self.assertEqual(canonical["cap_plate_mm_lo"], "0")
        self.assertEqual(canonical["cap_plate_mm_hi"], "0.03")
        self.assertEqual(parts.validate(canonical), canonical)
        rows, _ = parts.evaluate(self.spec, *self.geometry)
        self.assertEqual(self.spec, original)
        for name, low, high in (("rear", 7.9, 8.02), ("cap", 8., 8.03)):
            row = next(r for r in rows[name] if r["key"] == "plate_mm")
            self.assertEqual((row["low"], row["nominal"], row["high"]), (low, 8., high))

    def test_diametral_gaps_include_contact_and_interference(self):
        # Bore 79.9–80.05, plunger 79.6–79.9. The tight pair is line to line.
        self.spec.update(barrel_bore_mm_lo="-.1", barrel_bore_mm_hi=".05",
                         plunger_plunger_od_mm_lo="-.1", plunger_plunger_od_mm_hi=".2",
                         rear_gland_mm_lo="-.4", rear_gland_mm_hi="0")
        _, (piston, shaft) = parts.evaluate(self.spec, *self.geometry)
        self.assertEqual((piston["outer"], piston["inner"]), ("barrel", "plunger"))
        self.assertEqual((piston["low"], piston["high"]), (0., .45))
        self.assertEqual((shaft["low"], shaft["high"]), (None, None))
        self.spec.update(rod_rod_mm_lo=0, rod_rod_mm_hi=.2)
        _, (_, shaft) = parts.evaluate(self.spec, *self.geometry)
        self.assertEqual((shaft["outer"], shaft["inner"]), ("rear", "rod"))
        self.assertEqual((shaft["low"], shaft["high"]), (-.1, .5))

        # 80.1 − 0.2 gives 79.89999999999999 in binary floating point.
        case = resolve(self.geometry[0], dict(self.raw, bore_mm=80.1, plunger_radial_clearance_mm=.1))
        self.spec.update(plunger_plunger_od_mm_hi=".1")
        self.assertEqual(parts.evaluate(self.spec, *case)[1][0]["low"], 0.)

    def test_reject_malformed_specs(self):
        missing = parts.blank()
        del missing["rear_material"]
        for raw in (missing, None, dict(self.spec, extra=""), dict(self.spec, rear_plate_mm_lo=0),
                    dict(self.spec, barrel_bore_mm_hi=.1, barrel_bore_mm_lo=.2)):
            with self.assertRaises(ValueError):
                parts.validate(raw)
        for material in (None, 1, "\tPVC", "  =A1", "+SUM(1)", "@cell", "-1", "#N/A", "A"*81):
            with self.subTest(material=material), self.assertRaises(ValueError):
                parts.validate(dict(self.spec, cap_material=material))
        for value in (None, True, "1_000", "±0.1", math.inf, math.nan, "1e-999", "1e9999"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parts.validate(dict(self.spec, rod_rod_mm_lo=0, rod_rod_mm_hi=value))

    def test_invalid_physical_sizes(self):
        with self.assertRaises(ValueError):
            parts.evaluate(dict(self.spec, rod_rod_mm_lo=-8, rod_rod_mm_hi=0), *self.geometry)
        case, features, derived = self.geometry
        for key in ("plunger_od_mm", "rod_length_mm"):
            with self.assertRaises(ValueError):
                parts.evaluate(self.spec, case, features, dict(derived, **{key: math.inf}))
