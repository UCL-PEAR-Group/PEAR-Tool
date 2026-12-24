"""Optional CAD, round-trip and pose checks with no window."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

import cad
import run
import view


class Geometry(unittest.TestCase):
    def test_assembly(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"completed"
            meta = run.execute(run.HERE/"example.json",out,run.HERE/"features.json")
            self.assertEqual(meta["cad"]["step_solids"],5)
            self.assertAlmostEqual(meta["cad"]["plunger_od_mm"],79.7)
            actors,pose,size = view.scene(out)
            pose(size-1)
            self.assertAlmostEqual(actors["rod"].GetPosition()[2],0)
            self.assertAlmostEqual(actors["cap"].GetPosition()[2],0)

    def test_bad_geometry(self):
        c = json.loads((run.HERE/"example.json").read_text())
        f = json.loads((run.HERE/"features.json").read_text())
        with TemporaryDirectory() as tmp:
            for k,v in (("port_offset_mm",5),("wall_mm",0),("groove_pitch_mm",20),
                        ("groove_depth_mm",36),("plunger_radial_clearance_mm",-1)):
                with self.subTest(k=k),self.assertRaises(ValueError):
                    cad.build(c,dict(f,**{k:v}),Path(tmp))
            with self.assertRaises(ValueError):
                cad.build(dict(c,rod_gap_mm=8),f,Path(tmp))


if __name__ == "__main__":
    unittest.main()
