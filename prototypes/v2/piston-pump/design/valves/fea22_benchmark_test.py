"""Synthetic formatting and analytic identity checks only. No Abaqus call."""
import csv
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fea22_benchmark import generate, review


def fixture(X=0., Y=0.):
    # Two circular lands, 1..2 and 3..4 mm. Unit mean pressure.
    p = math.pi
    forces = [10*p/4]*4
    a = dict(bore=2., od=8., gOD=6., width=1., n=4, pcd=10., phi=0., total=0.,
             mx=-Y/1000, my=X/1000, line=0., forces=forces, U=None)
    s = []
    I = 190*p/4
    for i, proj in enumerate([X, Y, -X, -Y], 1):
        coef = math.sqrt(2)/3*proj/I
        s.append(dict(i=i, inner={'R': 3*p/4+7*coef}, outer={'R': 7*p/4+37*coef}))
    z = dict(valid=True, totals=dict(R=10*p, X=X, Y=Y), sectors=s)
    return dict(schema='PEAR-22', design='synthetic', case='unit check',
                faces=dict(cap=dict(args=a, prediction=z)))


class Bench(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.plan, self.folder = root/'case.json', root/'decks'
        self.obs, self.result = root/'observation.csv', root/'result.csv'

    def build(self, plan, k=1000):
        self.plan.write_text(json.dumps(plan))
        generate(self.plan, self.folder, k)

    def test_decks(self):
        a = fixture(2., -1.)
        a['faces']['rear'] = fixture()['faces']['cap']
        self.build(a)
        decks = list(self.folder.glob('*.inp'))
        self.assertEqual(len(decks), 6)
        for file in decks:
            lines = file.read_text().splitlines()
            self.assertIn('*RIGID BODY, REF NODE=1, PIN NSET=PINS', lines)
            self.assertIn('1, 6, 6', lines)
            self.assertIn('1, 1, 2', lines)
            self.assertEqual(lines.count('3'), 2)
            self.assertEqual(lines[-1], '*END STEP')
            if 'cap' in file.name:
                self.assertIn('1, 4, 1', lines)
                self.assertIn('1, 5, 2', lines)
        with (self.folder/'ownership.csv').open() as table:
            rows = list(csv.DictReader(table))
            self.assertEqual(len(rows), 2*2*4*(8+32+128))
            for r in rows:
                self.assertEqual(int(r['element'])+1, int(r['node']))
                self.assertAlmostEqual(float(r['area_mm2'])*1000, float(r['spring_N_per_mm']))
        with self.assertRaises(FileExistsError):
            self.build(a)

    def test_review(self):
        self.build(fixture())
        with (self.folder/'observed.csv').open() as f:
            rows = list(csv.reader(f))
        with self.assertRaises(ValueError):
            review(self.folder, self.folder/'observed.csv', self.result)
        for r in rows[1:]:
            r[-1] = '-0.001'  # manufactured constant pressure of 1 N/mm²
        def check(data, dest):
            with self.obs.open('w', newline='') as f:
                csv.writer(f).writerows(data)
            review(self.folder, self.obs, dest)
        for bad in [rows[:-1], rows+[rows[1]], rows+[['other', '9', '1']]]:
            with self.assertRaises(ValueError):
                check(bad, self.result)
        check(rows, self.result)
        with self.result.open() as f:
            results = list(csv.DictReader(f))
        self.assertEqual(len(results), 3*(8+3))
        self.assertTrue(all(abs(float(r['residual'])) < 1e-10 and not r['check'] for r in results))
        rows[1][-1] = '0.01'
        dest = self.result.with_suffix('.other')
        check(rows, dest)
        self.assertIn('NON-COMPRESSIVE', dest.read_text())
        (self.folder/'ownership.csv').write_text('changed')
        with self.assertRaises(ValueError):
            check(rows, dest.with_suffix('.fail'))

    def test_reject(self):
        for k in [0, float('nan'), -1]:
            with self.assertRaises(ValueError):
                self.build(fixture(), k)
        for field, value in [('valid', False), ('sectors', []),
                             ('totals', {'R': 0, 'X': 0, 'Y': 0})]:
            a = fixture()
            a['faces']['cap']['prediction'][field] = value
            with self.assertRaises(ValueError):
                self.build(a)
        a = fixture()
        a['faces']['cap']['prediction'] = None
        with self.assertRaises(ValueError):
            self.build(a)
        with self.assertRaises(ValueError):
            self.build(fixture(500, 0))
        self.assertFalse(self.folder.exists())


if __name__ == '__main__':
    unittest.main()
