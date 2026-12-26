"""From simulation after make, run python -B -m unittest desktop.test_worker."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

import run
from .chart import load_trace
from .series import plot_samples
from .worker import advisory, process


class DisplaySeries(unittest.TestCase):
    def test_units_time_and_axes(self):
        # Time, position, flow, velocity, shaft angle, rpm and angular acceleration.
        trace = np.array([[0, 21.9, 0, 0, 0, 0, 0], [.5, 31, 23.6, .078, 4, 390, 0],
                          [1.5, 36.2, 7, -.043, 7, -215, 3], [2, 21.9, 0, 0, 0, 0, 0]])
        for channel, values in (("z", [21.9, 31, 36.2, 21.9]), ("q", [0, 23.6, 7, 0]),
                                ("speed", [0, 78, -43, 0]), ("rpm", [0, 390, -215, 0])):
            with self.subTest(channel=channel):
                plot = plot_samples(trace, channel, 640)
                x, y = np.reshape(plot["xy"], (-1, 2)).T
                np.testing.assert_array_equal(x, [0, .25, .75, 1])
                np.testing.assert_allclose(y, values)
                self.assertLessEqual(plot["lo"], min(values))
                self.assertGreaterEqual(plot["hi"], max(values))
                self.assertEqual((plot["ticks"][0], plot["ticks"][-1]), (plot["lo"], plot["hi"]))
                self.assertGreater(plot["step"], 0)
                np.testing.assert_allclose(np.diff(plot["ticks"]), plot["step"])
                if channel == "q":
                    self.assertEqual(plot["lo"], 0)

    def test_large_trace_keeps_local_extrema_in_time_order(self):
        # Four columns. Adjacent extrema swap order, followed by a flat hold.
        trace = np.zeros((200_001, 4))
        trace[:, 0] = np.linspace(0, 2, len(trace))
        trace[:, 1] = 30
        trace[[101, 102, 51_000, 51_001, 199_999], 1] = [39, 21, 27, 32, 37]
        trace.flags.writeable = False
        plot = plot_samples(trace, "z", 4)
        expected = [0, 101, 102, 51_000, 51_001, 100_000, 150_000, 199_999, 200_000]
        x, y = np.reshape(plot["xy"], (-1, 2)).T
        np.testing.assert_array_equal(x, trace[expected, 0] / 2)
        np.testing.assert_array_equal(y, trace[expected, 1])


class DesktopJobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="PEAR desktop ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/"motion case.json"
        self.original = (run.HERE/"example.json").read_bytes()
        self.source.write_bytes(self.original)
        self.example = json.loads(self.original)

    def job(self, action, source, error=None):
        job = Path(tempfile.mkdtemp(dir=self.root))
        result = subprocess.run([sys.executable, "-B", "-m", "desktop.worker", action,
                                 source, job], cwd=run.HERE, capture_output=True, text=True)
        record = job/"result.json"
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertFalse(record.exists())
            self.assertFalse((job/"input.json").exists())
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return job, json.loads(record.read_bytes())

    def test_snapshot_run_and_reopen(self):
        opened, description = self.job("open", self.source)
        snapshot = opened/"input.json"
        self.assertEqual(snapshot.read_bytes(), self.original)
        self.assertEqual(description["case"], self.example)
        self.assertEqual(description["advisory"], "")
        geometry = description["geometry"]
        # Numerical regression tolerances for this fixture only, in mm, s and mL.
        self.assertAlmostEqual(geometry["available_mm"], 31.10230602019172, delta=1e-10)
        self.assertAlmostEqual(geometry["centred_mm"], 30.10230602019172, delta=1e-10)
        self.source.write_bytes(b"edited after opening")
        job, result = self.job("run", snapshot)
        folder = job/"run"
        self.assertTrue(Path(result["run_dir"]).samefile(folder))
        self.assertEqual(result["case_hash"], run.digest(snapshot))
        self.assertEqual((folder/"case.json").read_bytes(), self.original)
        fine = result["fine"]
        self.assertAlmostEqual(fine["bdc_mm"], 21.93531744423552, delta=1e-10)
        self.assertAlmostEqual(fine["tdc_mm"], 36.21698857595621, delta=1e-10)
        self.assertAlmostEqual(fine["cycle_s"], 120/70, delta=1e-10)
        for got, expected in zip(fine["beat_mL"], (71.78750897343862, 71.06963388370423),
                                 strict=True):
            self.assertAlmostEqual(got, expected, delta=1e-8)
        review, reopened = self.job("verify", folder)
        self.assertEqual(reopened["fine"], fine)
        data = np.genfromtxt(folder/"cycle.csv", names=True, delimiter=",")
        turns = 1000 * (data["z_m"] - data["z_m"][0]) / 12
        expected = np.column_stack((data["time_s"], 1000*data["z_m"],
                                    60000*data["Qout_m3_s"], data["v_m_s"],
                                    2*np.pi*turns, data["omega_rad_s"]*30/np.pi,
                                    data["alpha_rad_s2"]))
        for location, record in ((job, result), (review, reopened)):
            self.assertEqual((location/"input.json").read_bytes(), self.original)
            self.assertTrue((location/"chart.png").is_file())
            trace = load_trace(location/"trace.npy", record["chart"])
            self.assertFalse(trace.flags.writeable)
            np.testing.assert_array_equal(trace[:, :4], expected[:, :4])
            np.testing.assert_allclose(trace[:, 4:], expected[:, 4:], rtol=1e-14)
        (review/"trace.npy").write_bytes(b"edited after loading")
        np.testing.assert_array_equal(trace[:, :4], expected[:, :4])
        with self.assertRaisesRegex(ValueError, "Display trace changed"):
            load_trace(review/"trace.npy", reopened["chart"])
        with self.assertRaisesRegex(ValueError, "outside completed runs"):
            process("verify", folder, folder)
        copy = shutil.copytree(folder, self.root/"altered")
        with (copy/"cycle.csv").open("ab") as stream:
            stream.write(b"\n")
        self.job("verify", copy, "Changed, missing or additional")
        self.assertEqual(run.verify(folder)["motion"][-1], fine)

    def test_rejections(self):
        for change, reason in [({"rod_mm": 80}, "Check bore"),
                               ({"drive": "disc"}, "Uniform disc"),
                               ({"length_mm": 60}, "Length disagrees")]:
            with self.subTest(change=change):
                self.source.write_text(json.dumps(dict(self.example, **change)))
                self.job("open", self.source, reason)
        self.source.write_bytes(b'{"schema":')
        self.job("open", self.source, "Expecting value")
        self.job("verify", self.root, "manifest.json")

    def test_edited_snapshot(self):
        opened, _ = self.job("open", self.source)
        snapshot = opened/"input.json"
        snapshot.write_bytes(self.original + b" ")
        self.job("run", snapshot, "Snapshot changed")

    def test_replaced_symlink(self):
        opened, _ = self.job("open", self.source)
        snapshot = opened/"input.json"
        snapshot.unlink()
        try:
            snapshot.symlink_to(self.source)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows user lacks permission to create symbolic links")
            raise
        self.job("run", snapshot, "Snapshot changed")

    def test_advisories(self):
        self.assertIn("PDS", advisory(dict(self.example, rate_bpm=181)))
        self.assertIn("grid", advisory(dict(self.example, rate_bpm=70.5)))
        self.assertIn("Stress", advisory(dict(self.example, flow_L_min=7, rate_bpm=180)))
        self.assertIn("replenishment", advisory(dict(self.example, mode="III")))
