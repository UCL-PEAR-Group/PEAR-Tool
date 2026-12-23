"""Synthetic unit tests only. No solver output."""
import csv
import tempfile
import unittest
from pathlib import Path
import fea18
from fea18_review import checks

class Review(unittest.TestCase):
    def test_guards(self):
        with tempfile.TemporaryDirectory() as root:
            f = Path(root)/"reference"
            fea18.generate(f)
            blank = checks(f,f/'observed.csv')
            self.assertEqual(len(blank),49)
            self.assertTrue(all(j[-1]=='MISSING' for j in blank))
            with self.assertRaises(ValueError):
                checks(f,f/'expected.csv')
            with (f/'expected.csv').open() as source:
                rows=list(csv.reader(source))
            target=Path(root)/'unit_test_only.csv'
            def run():
                with target.open('w',newline='') as stream:
                    csv.writer(stream).writerows(rows)
                return checks(f,target)
            self.assertTrue(all(j[-1]=='WITHIN' for j in run()))
            rows[3][-1]='0.1'
            self.assertEqual(sum(j[-1]=='REVIEW' for j in run()),2)
            rows[3][-1]=''
            self.assertEqual(sum(j[-1]=='MISSING' for j in run()),2)
            rows[3][-1]='nan'
            with self.assertRaises(ValueError):
                run()
            rows[3][-1]='0'
            # Nonconvergent sequence with exact fine value.
            rows[2][-2]='0'
            self.assertTrue(any(j[-1]=='REVIEW' for j in run()))
            rows[2][2]='4'
            with self.assertRaises(ValueError):
                run()
            rows[2][2]='8'
            damaged=f/(rows[1][0]+'.inp')
            damaged.write_text('bad input')
            with self.assertRaises(ValueError):
                run()

if __name__=='__main__':
    unittest.main()
