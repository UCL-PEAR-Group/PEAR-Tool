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
from .worker import advisory, process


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
        expected = np.column_stack((data["time_s"], 1000*data["z_m"],
                                    60000*data["Qout_m3_s"], data["v_m_s"]))
        for location in (job, review):
            self.assertEqual((location/"input.json").read_bytes(), self.original)
            self.assertTrue((location/"chart.png").is_file())
            np.testing.assert_array_equal(np.load(location/"trace.npy"), expected)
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
