"""Algebra and file checks for the offline Study 29 MAPDL handoff."""
import csv
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fea29 import HEADER, prepare, verify


def case(drive='screw', back=0, mode='II'):
    # Independent, synthetic midpoint states at zero shaft acceleration.
    sign = 1-2*back
    screw = drive == 'screw'
    pc, pr = 13, 0 if mode == 'I' else 1
    k = 6/math.pi if screw else 5*sign
    omega = 30*sign if screw else 20
    hyd = math.pi*(1600*pc-1584*pr)/1000
    thrust = hyd+8*sign
    rot = .003*(sign if screw else 1)
    torque = thrust*k/1000+rot
    ratio = 1 if screw else 2
    values = [drive+str(back),'demo',drive,mode,80,8,5,70,.4,back,.5,pc,pr,10,5,
              omega*k,0,.5,8,hyd,thrust,k,omega,0,5.28,rot,torque,ratio,torque/ratio,'example']
    return dict(zip(HEADER, values))


class Handoff(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv = self.root/'input.csv'
        self.out = self.root/'pack'

    def write(self, *rows):
        with self.csv.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, HEADER)
            writer.writeheader()
            writer.writerows(rows)

    def test_round_trip(self):
        screw, disc = case(mode='I'), case('disc', 1)
        # Free-text data must never reach MAPDL or become a path.
        screw.update(case_id='../unsafe', criterion='arbitrary\ntext')
        self.write(screw, disc)
        self.assertEqual(prepare(self.csv, self.out), 2)
        self.assertEqual((self.out/'source.csv').read_bytes(), self.csv.read_bytes())
        rows = json.loads((self.out/'manifest.json').read_text())['cases']
        for i, row in enumerate(rows):
            self.assertAlmostEqual(row['translation_balance_residual_N'], 0)
            deck = (self.out/row['file']).read_text()
            items = {}
            for line in deck.splitlines():
                if not line.startswith('!'):
                    self.assertRegex(line, r'^P29[A-Z]+=-?[0-9]+\.[0-9]+E[+-][0-9]+$')
                    name, value = line.split('=')
                    items[name] = float(value)
            self.assertEqual(set(items), set(row['parameters']))
            self.assertEqual(items['P29PC'], .013)
            self.assertEqual(items['P29PR'], .001*i)
            self.assertEqual(items['P29DRAG'], -8 if not i else 8)
            self.assertEqual(items['P29MASS'], .0005)
            self.assertAlmostEqual(sum(items[k] for k in ('P29DRV','P29HYD','P29DRAG','P29INER')), 0)
        with self.assertRaises(FileExistsError):
            prepare(self.csv, self.out)
        deck = self.out/'case_0001.inp'
        deck.write_text(deck.read_text()+'! Changed\n')
        with self.assertRaises(ValueError):
            verify(self.out)

    def test_invalid_sources(self):
        for key, value in [('D_mm', 'inf'), ('d_mm', 85), ('criterion',''), ('u',1.1),
                           ('pr_kPa',1), ('Fh_N',0), ('Fdrive_N',0), ('Tout_Nm',0),
                           ('Tmotor_Nm',0), ('omega_rad_s',-1), ('v_mm_s',0),
                           ('k_mm',0), ('g',3), ('mass_kg',-1), ('a_mm_s2',21)]:
            with self.subTest(key=key):
                self.write(case('disc'), dict(case(mode='I'), **{key:value}))
                with self.assertRaises(ValueError):
                    prepare(self.csv, self.out)
                self.assertFalse(self.out.exists())
        for rows in [(), (case(),case())]:
            self.write(*rows)
            with self.assertRaises(ValueError):
                prepare(self.csv, self.out)

    def test_disc_dead_centre(self):
        # Zero arm does not imply zero reaction. Constant rotation gives r ω².
        row = case('disc', mode='I')
        row.update(u=0, z_mm=0, k_mm=0, v_mm_s=0, a_mm_s2=2000,
                   Fdrive_N=row['Fdrive_N']+1, Tout_Nm=.003, Tmotor_Nm=.0015)
        self.write(row)
        prepare(self.csv, self.out)
        model = json.loads((self.out/'manifest.json').read_text())['cases'][0]
        self.assertEqual(model['parameters']['P29INER'], -1)
        self.assertGreater(model['parameters']['P29DRV'], 1)


if __name__ == '__main__':
    unittest.main()
