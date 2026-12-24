"""File exchange and algebra-only fixtures. No FE results or solver calls."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest
from fea22 import HERE, LEVELS, prepare, review

def read(path):
    with path.open(newline='',encoding='utf-8') as f:
        return list(csv.reader(f))

def write(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        csv.writer(f).writerows(rows)

class Comparison(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.folder=self.root/'prepared'
        self.out=self.root/'report'
        self.p=json.loads(subprocess.check_output(['node',str(HERE/'plan22.test.cjs'),'--fixture']))
        self.source=self.root/'test.json'
        self.source.write_text(json.dumps(self.p))

    def fill(self):
        # Construct the fields from an exact plane, with zero motion.
        # They are test oracles for the readers, never solver evidence.
        prepare(self.folder,[self.source])
        f=self.folder/'criteria.csv'
        arr=read(f)
        arr[1][2:]=[.01,.01,.01,.01,.01,'test']
        write(f,arr)
        for i,level in enumerate(LEVELS):
            d=self.folder/'variant_01'/level
            for name in ('sectors','faces','openings'):
                f=d/(name+'.csv')
                rows=read(f)
                for row in rows[1:]:
                    x=self.p['faces'][row[2]]
                    z=x['prediction']
                    if name=='sectors':
                        sec=z['sectors'][int(row[3])-1]
                        row[4:]=[500,sec['inner']['R'],sec['outer']['R'],sec['inner']['area'],sec['outer']['area']]
                    if name=='faces':
                        row[3:]=['Test '+level,1/(i+1),8*x['length'],z['totals']['X'],z['totals']['Y'],0,0,'Fixture']
                    if name=='openings':row[4]=0
                write(f,rows)
        return self.folder/'variant_01'/'fine'

    def test_exchange(self):
        self.fill()
        self.assertEqual(review(self.folder,self.out),0)
        entries=read(self.out/'sector_check.csv')
        self.assertEqual(len(entries),1+3*2*6*2)
        for row in entries[1:]:self.assertAlmostEqual(float(row[-2]),0)
        header,*rows=read(self.out/'comparison.csv')
        for row in rows:
            self.assertAlmostEqual(float(row[header.index('FE_open_reserve_um')]),64)
            self.assertEqual(row[-2:],['Open','Open'])
        with self.assertRaises(FileExistsError):review(self.folder,self.out)

    def test_material_link_and_legacy_plan(self):
        a=self.p['faces']['cap']['materials']
        a['local']['grade']='Trial grade'
        self.p['faces']['rear'].pop('materials')
        self.source.write_text(json.dumps(self.p))
        prepare(self.folder,[self.source])
        head,cap,rear=read(self.folder/'comparison.csv')
        self.assertEqual(cap[head.index('plate_grade')],'Trial grade')
        self.assertEqual(float(cap[head.index('D_Nmm')]),a['local']['D'])
        self.assertIn('Legacy plan',rear[head.index('material_review')])
        self.assertEqual(cap[head.index('S10_materials')],'Open')
        self.assertEqual(len(read(self.folder/'variant_01'/'material_limits.csv')),3)

    def test_mismatch(self):
        b=self.root/'b.json'
        self.p['design']='Test2'
        b.write_text(json.dumps(self.p))
        prepare(self.folder,[self.source,b])
        self.assertEqual(len(read(self.folder/'comparison.csv')),5)
        self.p['faces']['cap']['load']['p_kPa']=0
        b.write_text(json.dumps(self.p))
        with self.assertRaisesRegex(ValueError,'Different protocol'):
            prepare(self.root/'mismatch',[self.source,b])
        self.assertEqual(review(self.folder,self.out),2)
        (self.folder/'variant_02'/'plan.json').unlink()
        with self.assertRaisesRegex(ValueError,'changed design'):
            review(self.folder,self.root/'missing')

    def test_convergence_and_equilibrium(self):
        d=self.fill()
        f=d/'sectors.csv';rows=read(f)
        rows[1][5]=float(rows[1][5])+2
        rows[1][7]=float(rows[1][7])/2
        write(f,rows)
        self.assertEqual(review(self.folder,self.out),2)
        text=(self.out/'comparison.csv').read_text()
        for s in ['Mesh change','Face balance','partial contact']:self.assertIn(s,text)

    def test_identity(self):
        d=self.fill()
        f=d/'sectors.csv';rows=read(f);rows[1][4]=550
        write(f,rows)
        with self.assertRaisesRegex(ValueError,'common section'):review(self.folder,self.out)
        rows[1][4]=500
        write(f,rows+[rows[1]])
        with self.assertRaisesRegex(ValueError,'duplicate'):review(self.folder,self.out)

    def test_motion_and_mixed_data(self):
        d=self.fill()
        f=d/'openings.csv';rows=read(f)
        rows[1][4]=65
        write(f,rows)
        self.assertEqual(review(self.folder,self.out),2)
        text=(self.out/'comparison.csv').read_text()
        self.assertIn('motion reserve',text)
        self.assertIn('slope bound is inconsistent',text)
        rows[1][4]=''
        write(f,rows)
        self.assertEqual(review(self.folder,self.root/'open'),2)
        self.assertIn('Other face incomplete',(self.root/'open'/'comparison.csv').read_text())

if __name__=='__main__':
    unittest.main()
