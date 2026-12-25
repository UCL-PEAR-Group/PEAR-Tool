"""Input contract tests with no GUI, CAD engine or hardware."""
import json
import math
import unittest

import cad
import run
from .parameters import FIELDS, DERIVED, resolve


class Parameters(unittest.TestCase):
    def setUp(self):
        self.base = json.loads((run.HERE/"example.json").read_bytes())
        self.features = json.loads((run.HERE/"features.json").read_bytes())
        self.raw = {**self.base, **self.features}
        for key in ("schema", "source", "length_mm", "stroke_mm"):
            del self.raw[key]

    def test_full_editable_set_and_noop(self):
        self.assertCountEqual([field["key"] for field in FIELDS], self.raw.keys())
        text = {k: str(v) for k, v in self.raw.items()}
        case, features, derived = resolve(self.base, text)
        self.assertEqual(case, self.base)
        self.assertEqual(features, self.features)
        self.assertCountEqual([field["key"] for field in DERIVED], derived.keys())
        self.assertFalse(self.raw.keys() & derived.keys())
        self.assertEqual(set(features), set(cad.FEATURE_KEYS))
        self.assertAlmostEqual(derived["plunger_od_mm"], 79.7)
        self.assertAlmostEqual(derived["barrel_od_mm"], 90)
        self.assertAlmostEqual(derived["bdc_mm"], 21.93531744423552)
        self.assertAlmostEqual(derived["tdc_mm"], 36.21698857595621)
        self.assertAlmostEqual(derived["rod_length_mm"], 53.04719071918214)

    def test_fixed_geometry_and_separate_dependencies(self):
        # Simulate an upstream floating-point representation one ULP away.
        parent = dict(self.base, source="trial", length_mm=math.nextafter(self.base["length_mm"], 0),
                      stroke_mm=math.nextafter(self.base["stroke_mm"], 0))
        for edit in (dict(move_fraction=".5"), dict(wall_mm="6", plate_mm="7")):
            changed, _, _ = resolve(parent, {**self.raw, **edit})
            self.assertEqual(changed["length_mm"], parent["length_mm"])
            self.assertEqual(changed["stroke_mm"], parent["stroke_mm"])
            self.assertEqual(changed["source"], "trial")
        changed, _, _ = resolve(parent, dict(self.raw, flow_L_min=4))
        self.assertEqual(changed["length_mm"], parent["length_mm"])
        self.assertAlmostEqual(changed["stroke_mm"], parent["stroke_mm"]*.8)
        self.assertEqual(self.raw["flow_L_min"], 5)
        single, _, _ = resolve(parent, dict(self.raw, mode="I"))
        single["stroke_mm"] = math.nextafter(single["stroke_mm"], 0)
        transfer, _, _ = resolve(single, dict(self.raw, mode="III", rod_mm=10))
        self.assertEqual(transfer["stroke_mm"], single["stroke_mm"])

    def test_sizing_and_delivery(self):
        # Both branches of F2.24, including unequal gaps. Units are mm.
        for utilisation, length in ((.95, 64), (.5, 72)):
            raw = dict(self.raw, plunger_mm=20, rod_gap_mm=12, cap_gap_mm=0, design_stroke_mm=20,
                       utilisation=utilisation, bore_mm=90, rod_mm=10, rate_bpm=60, flow_L_min=6)
            for mode in ("I", "II", "III"):
                with self.subTest(utilisation=utilisation, mode=mode):
                    case, features, d = resolve(self.base, dict(raw, mode=mode))
                    self.assertEqual(case["length_mm"], length)
                    self.assertEqual(d["centred_mm"], length-44)
                    self.assertEqual(d["available_mm"], length-32)
                    area = math.pi * (45**2 - (5**2/2 if mode == "II" else 0))
                    self.assertAlmostEqual(case["stroke_mm"], 100_000 / area)
                    self.assertAlmostEqual(d["bdc_mm"] + d["tdc_mm"], length)
                    self.assertAlmostEqual(d["plunger_od_mm"], 89.7)
                    self.assertEqual(cad.dimensions(case, features)["rod_length_mm"], d["rod_length_mm"])
                    run.validate(case)

    def test_edits_fail_atomically(self):
        original = self.base.copy()
        for edit in (dict(flow_L_min=""), dict(rod_mm=None), dict(stroke_mm=100),
                     dict(plunger_mm=math.nan), dict(plate_mm="1e999"), dict(design_stroke_mm=True),
                     dict(flow_L_min="=4+1"), dict(rod_mm=82), dict(design_stroke_mm=10),
                     dict(utilisation=1), dict(mode="XX"), dict(drive="disc"), dict(disc_ramp=.3),
                     dict(groove_pitch_mm=13.1), dict(groove_depth_mm=36), dict(port_offset_mm=7),
                     dict(wall_mm=0), dict(shaft_radial_clearance_mm=-1)):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                resolve(self.base, {**self.raw, **edit})
        raw = self.raw.copy()
        del raw["plate_mm"]
        with self.assertRaisesRegex(ValueError, "plate thickness"):
            resolve(self.base, raw)
        self.assertEqual(self.base, original)
