"""Use temporary directories. No local CAD, external executables or display required beyond C++."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
import run


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = run.HERE / "example.json"
        self.case = run.read_json(self.path.read_bytes())
        self.folder = Path(tmp.name)/"trial"

    def test_round_trip(self):
        m = run.execute(self.path, self.folder)
        self.assertEqual(run.verify(self.folder), m)
        fine = m["motion"][-1]
        self.assertAlmostEqual(fine["ideal_mean_L_min"],5,places=8)
        self.assertEqual(len(fine["beat_mL"]), 2)
        self.assertGreater(fine["beat_mL"][0], fine["beat_mL"][1])
        for name in ("pipe","elastic"):
            x = np.genfromtxt(self.folder/(name+".csv"), delimiter=",", names=True)
            np.testing.assert_array_equal(x["cells"], [4,8,16,32,64])
            self.assertTrue(np.all(np.diff(x["relative_error"]) < 0))
        with self.assertRaises(FileExistsError):
            run.execute(self.path, self.folder)
        (self.folder/"cycle.csv").write_text("bad")
        with self.assertRaises(ValueError):
            run.verify(self.folder)

    def test_routes_and_signs(self):
        for mode in ("I","II","III"):
            for drive in ("screw","disc"):
                c = dict(self.case, mode=mode, drive=drive, disc_ramp=.15 if drive=="disc" else 0)
                if mode != "II":
                    c["stroke_mm"] *= .995
                run.validate(c)
                a = run.capture(run.command(c,1000), self.folder.with_name(mode+drive))
                m = run.reduce_cycle(c,a,1000)
                self.assertAlmostEqual(m["ideal_mean_L_min"],5,places=5)
                if mode=="III":
                    self.assertAlmostEqual(m["makeup_mL_cycle"],5/70*10,places=5)
                if mode != "I":
                    a["Qrod_m3_s"] *= -1
                    with self.assertRaises(ValueError):
                        run.reduce_cycle(c,a,1000)

    def test_inconsistent_inputs(self):
        for k,v in (("length_mm",57), ("stroke_mm",15), ("bore_mm",.08),
                    ("rod_mm",True), ("flow_L_min",float("nan")), ("disc_ramp",.3),
                    ("source","bench"), ("mode","IV"), ("unknown",1)):
            with self.subTest(field=k), self.assertRaises(ValueError):
                run.validate(dict(self.case,**{k:v}))
        with self.assertRaises(ValueError):
            run.read_json('{"x":1,"x":2}')


if __name__=='__main__':
    unittest.main()
