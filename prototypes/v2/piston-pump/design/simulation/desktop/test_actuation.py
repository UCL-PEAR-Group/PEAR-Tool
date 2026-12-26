"""Compare displayed shaft coordinates with the full C++ motion output."""
import json
import subprocess
import unittest

import numpy as np

import run
from .actuation import shaft_samples
from .duty import phase_ranges, propose


class OutputShaft(unittest.TestCase):
    def cycle(self, drive, mode, fraction, ramp=0):
        parent = json.loads((run.HERE/"example.json").read_bytes())
        case, preview = propose(dict(parent, drive=drive, disc_ramp=ramp),
                                mode, 5, 70, fraction)
        self.assertFalse(preview["error"])
        n = 2000
        rows = subprocess.check_output(run.command(case, n), text=True)
        data = np.genfromtxt(rows.splitlines(), delimiter=",", names=True)
        run.reduce_cycle(case, data, n)
        phases = phase_ranges(case, n)
        angle, rpm, alpha = shaft_samples(case, data, phases)
        self.assertTrue(np.isfinite([angle, rpm, alpha]).all())
        np.testing.assert_array_equal(rpm, data["omega_rad_s"] * 30 / np.pi)
        np.testing.assert_array_equal(alpha, data["alpha_rad_s2"])
        for start, end, name in phases:
            if name.endswith("hold"):
                np.testing.assert_array_equal(angle[start:end+1], angle[start])
                np.testing.assert_array_equal(rpm[start:end+1], 0)
                np.testing.assert_array_equal(alpha[start:end+1], 0)
        advance = round(fraction*n)
        back = n if mode == "II" else advance
        finish = n+advance if mode == "II" else n
        return case, data, angle, rpm, alpha, advance, back, finish

    def test_reversing_lead_screw(self):
        for mode, split in (("I", .6), ("II", .4), ("III", .5)):
            with self.subTest(mode=mode):
                case, data, angle, rpm, alpha, advance, back, finish = self.cycle("screw", mode, split)
                self.assertEqual(angle[0], 0)
                self.assertEqual(angle[-1], 0)
                self.assertAlmostEqual(angle[advance]/(2*np.pi), case["stroke_mm"]/12)
                np.testing.assert_allclose(data["z_m"], data["z_m"][0] + .012*angle/(2*np.pi))
                np.testing.assert_allclose(data["v_m_s"], .012*rpm/60)
                np.testing.assert_allclose(data["a_m_s2"], .012*alpha/(2*np.pi))
                self.assertTrue((rpm[1:advance] > 0).all())
                self.assertTrue((rpm[back+1:finish] < 0).all())
                if mode == "II":
                    self.assertAlmostEqual(rpm.max(), 390.514445, places=6)
                    self.assertAlmostEqual(rpm.min(), -rpm.max())

    def test_forward_disc_and_pin_on_both_half_turns(self):
        matched = 1 - 4*np.pi/15  # Study 28, same peak piston speed as the screw.
        for mode, split, ramp in (("I", .6, .5), ("II", .4, matched), ("III", .4, .1),
                                  ("I", .5, 0), ("III", .5, 0)):
            with self.subTest(mode=mode, ramp=ramp):
                case, data, angle, rpm, alpha, advance, back, finish = self.cycle("disc", mode, split, ramp)
                self.assertTrue((np.diff(angle) >= 0).all())
                self.assertTrue((rpm >= 0).all())
                np.testing.assert_array_equal(angle[[0, advance, back, finish, -1]],
                                              [0, np.pi, np.pi, 2*np.pi, 2*np.pi])
                np.testing.assert_allclose(angle[[advance//2, (back+finish)//2]],
                                           [.5*np.pi, 1.5*np.pi], atol=1e-14, rtol=0)
                radius = case["stroke_mm"]/2000
                np.testing.assert_allclose(data["z_m"], case["length_mm"]/2000 - radius*np.cos(angle),
                                           atol=1e-15, rtol=0)
                np.testing.assert_allclose(data["v_m_s"], radius*np.sin(angle)*rpm*np.pi/30,
                                           atol=1e-15, rtol=0)
                if ramp:
                    self.assertGreater(alpha[1], 0)
                    self.assertLess(alpha[advance-1], 0)
                    self.assertGreater(alpha[back+1], 0)
                    self.assertLess(alpha[finish-1], 0)
                    self.assertLess(angle[advance-1], np.pi)
                    self.assertGreater(angle[back+1], np.pi)
                else:
                    np.testing.assert_allclose(angle, np.linspace(0, 2*np.pi, len(data)), atol=1e-14, rtol=0)
                    np.testing.assert_allclose(rpm, 70)
                    np.testing.assert_array_equal(alpha, 0)
                if mode == "II":
                    self.assertAlmostEqual(rpm.max(), 30/((1-matched)*split*60/70))
