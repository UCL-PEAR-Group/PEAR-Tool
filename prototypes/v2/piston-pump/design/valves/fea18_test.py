"""Study 18 | generator verification with the Python standard library.

From the design folder run python3 -B valves/fea18_test.py.
This parses generated cards for regression tests. It is not an Abaqus parser.
"""
import csv
from collections import Counter
import hashlib
import json
from math import pi, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fea18 import Tube, CASES, RESULTS, KEYS, deck, generate, reference
from fea18_extract import collect, extract
from types import SimpleNamespace as NS


def cards(text):
    out = {}
    for line in text.splitlines():
        if line.startswith("**"):
            continue
        if line.startswith("*"):
            key = line
            if key in out:
                raise AssertionError("Unexpected duplicate keyword "+key)
            out[key] = []
        else:
            out[key].append([i.strip() for i in line.split(",")])
    return out


def expanded(row):
    start, end, step = map(int, row)
    return list(range(start, end+1, step))


class GeneratorTest(unittest.TestCase):
    def test_default_suite(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)/"job"
            self.assertEqual(generate(folder),12)
            with self.assertRaises(FileExistsError):
                generate(folder)
            manifest = json.loads((folder/"parameters.json").read_text())
            self.assertEqual(len(manifest["sha256"]),12)
            with (folder/"expected.csv").open(newline="") as f:
                target = list(csv.DictReader(f))
            with (folder/"observed.csv").open(newline="") as f:
                observed = list(csv.DictReader(f))
            self.assertEqual(len(target),12)
            self.assertEqual(len(observed),12)
            index = {}
            for t, o in zip(target, observed):
                data = (folder/(t["job"]+".inp")).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(),manifest["sha256"][t["job"]+".inp"])
                for col in t:
                    self.assertEqual(o[col], "" if col in RESULTS else t[col])
                n = int(t["nr"])
                self.assertEqual(int(t["nz"]),10*n)
                self.assertAlmostEqual(float(t["r_ip_mm"]),38+5*(1-1/sqrt(3))/n)
                self.assertAlmostEqual(float(t["z_ip_mm"]),50+5*(1-1/sqrt(3))/n)
                index[t["case"],n] = {k:float(t[k]) for k in RESULTS}
            for n in (4,8,16):
                for k in RESULTS:
                    self.assertAlmostEqual(index["X",n][k],sum(index[c,n][k] for c in "APT"),places=11)
                self.assertAlmostEqual(index["T",n]["U1_INNER_mm"],.04522)
                self.assertAlmostEqual(index["T",n]["U2_TOP_mm"],.119)
                self.assertAlmostEqual(index["A",n]["U2_TOP_mm"],-100/(860*pi))
                self.assertAlmostEqual(index["A",n]["U1_INNER_mm"],38*.35/(860*pi))
                self.assertAlmostEqual(index["P",n]["U1_INNER_mm"],
                                       38*.04/3000*((38**2+48**2)/860+.35))
                self.assertLess(index["P",n]["U2_TOP_mm"],0.)
                self.assertAlmostEqual(index["X",n]["RF2_BASE_N"],3000.)

    def check_mesh(self,t,case,nr,nz):
        text, _ = deck(t,case,nr,nz)
        self.assertLessEqual(max(map(len,text.splitlines())),256)
        c = cards(text)
        nodes = {int(i):(float(r),float(z)) for i,r,z in c['*NODE, NSET=ALLN']}
        elements = {int(i):list(map(int,row)) for i,*row in c['*ELEMENT, TYPE=CAX4, ELSET=WALL']}
        self.assertEqual(len(nodes),(nr+1)*(nz+1))
        self.assertEqual(len(elements),nr*nz)
        edges = Counter()
        area = 0.
        for ids in elements.values():
            a,b,d,e = [nodes[k] for k in ids]
            self.assertEqual(d,(b[0],e[1]))
            self.assertEqual(a,(e[0],b[1]))
            self.assertLess(a[0],d[0])
            self.assertLess(a[1],d[1])
            area += (d[1]-a[1])*(d[0]-a[0])
            for u,v in zip(ids,ids[1:]+ids[:1]):
                edges[tuple(sorted((u,v)))] += 1
        self.assertEqual(Counter(edges.values()),{1:2*(nr+nz),2:nr*(nz-1)+nz*(nr-1)})
        self.assertAlmostEqual(area,(t.b-t.a)*t.length)
        end = expanded(c['*ELSET, ELSET=ENDWALL, GENERATE'][0])
        bore = expanded(c['*ELSET, ELSET=BORE, GENERATE'][0])
        bottom = expanded(c['*NSET, NSET=BASE, GENERATE'][0])
        self.assertEqual(set(bottom),{k for k,(_,z) in nodes.items() if z==0})
        self.assertEqual(c['*BOUNDARY'],[['BASE','2','2','0.']])
        self.assertEqual(len(end),nr)
        self.assertEqual(len(bore),nz)
        ring_area = bore_area = 0.
        for i in end:
            (r3,z3),(r4,z4) = [nodes[k] for k in elements[i][2:]]
            self.assertEqual(z3,z4)
            self.assertAlmostEqual(z3,t.length)
            ring_area += pi*(r3*r3-r4*r4)
        for i in bore:
            (r4,z4),(r1,z1) = [nodes[elements[i][k]] for k in (3,0)]
            self.assertEqual(r4,r1)
            self.assertAlmostEqual(r4,t.a)
            bore_area += 2*pi*r4*(z4-z1)
        self.assertAlmostEqual(ring_area,t.area)
        self.assertAlmostEqual(bore_area,2*pi*t.a*t.length)
        loads = {(key,face):float(value) for key,face,value in c.get('*DLOAD',[])}
        self.assertAlmostEqual(loads.pop(('BORE','P4'),0.),t.pressure if case in 'PX' else 0.)
        self.assertAlmostEqual(ring_area*loads.pop(('ENDWALL','P3'),0.),t.force if case in 'AX' else 0.)
        self.assertFalse(loads)
        self.assertEqual(c['*INITIAL CONDITIONS, TYPE=TEMPERATURE'],[['ALLN','20.']])
        self.assertAlmostEqual(float(c.get('*TEMPERATURE',[['',20]])[0][1]),20+(t.delta if case in 'TX' else 0))
        for name,location in [('INNER_MID',(t.a,t.length/2)),('OUTER_MID',(t.b,t.length/2)),
                              ('TOP_MID',((t.a+t.b)/2,t.length))]:
            label = int(c['*NSET, NSET='+name][0][0])
            for actual,expected in zip(nodes[label],location):
                self.assertAlmostEqual(actual,expected)
        probe = int(c['*ELSET, ELSET=PROBE'][0][0])
        self.assertEqual(elements[probe][0],int(c['*NSET, NSET=INNER_MID'][0][0]))
        self.assertEqual(c['*NODE OUTPUT'],[['U','RF']])
        self.assertEqual(c['*ELEMENT OUTPUT, POSITION=INTEGRATION POINTS'],[['S','COORD']])

    def test_cards(self):
        for case in CASES:
            for n in (4,8,16):
                self.check_mesh(Tube(),case,n,10*n)
            self.check_mesh(Tube(13.5,20.,65.,17000.,.25,3.2e-5,2100.,.1,-2.),case,6,58)

    def test_boundaries_and_guards(self):
        t = Tube()
        self.assertAlmostEqual(reference(t,"P",t.a)[2],-t.pressure)
        self.assertAlmostEqual(reference(t,"P",t.b)[2],0.)
        self.assertAlmostEqual(reference(t,"P",t.a)[3],0.)
        self.assertAlmostEqual(reference(t,"A",t.a)[3]*t.area,-t.force)
        for change in (dict(a=0),dict(b=38),dict(length=-1),dict(E=0),dict(nu=.5),
                       dict(alpha=float('nan')),dict(force=0),dict(pressure=-.04)):
            with self.assertRaises(ValueError):
                Tube(**change)
        for args in [('A',3,4),('P',4,3),('Q',4,4),('X',0,6)]:
            with self.assertRaises(ValueError):
                deck(t,*args)
        with self.assertRaises(ValueError):
            reference(t,'T',t.b+1)



    @staticmethod
    def fake_odb(case,n):
        """Synthetic Python objects. No Abaqus session or files required."""
        _, data = deck(Tube(),case,n,n*10)
        meta = dict(zip(KEYS,data))
        def node(k,a,b):
            return NS(position="NODAL",nodeLabel=k,precision="DOUBLE_PRECISION",dataDouble=(a,b))
        def ip(k,*parts):
            return NS(position="INTEGRATION_POINT",elementLabel=1+5*n*n,
                      integrationPoint=k,precision="SINGLE_PRECISION",data=parts)
        def field(labels,stored):
            return NS(componentLabels=labels,getSubset=lambda region:NS(values=stored[region]))
        inner = 1+5*n*(n+1)
        u = field(["U2","U1"],{"INNER_MID":[node(inner,0,1)],"OUTER_MID":[node(inner+n,0,2)],
                              "TOP_MID":[node(1+10*n*(n+1)+n//2,3,0)]})
        base = [node(j,0,4/(n+1)) for j in range(1,n+2)]
        rf = field(["RF1","RF2"],{"BASE":base})
        a,b = float(meta["r_ip_mm"]),float(meta["z_ip_mm"])
        c = field(["COORD1","COORD2"],{"PROBE":[ip(4,a,b+1),ip(3,a+1,b+1),ip(2,a+1,b),ip(1,a,b)]})
        s = field(["S11","S22","S33"],{"PROBE":[ip(1,5,6,7)]+[ip(i,0,0,0) for i in (2,3,4)]})
        frame = NS(incrementNumber=1,frameValue=1,fieldOutputs={"S":s,"COORD":c,"RF":rf,"U":u})
        instance = NS(nodeSets={k:k for k in ["BASE","INNER_MID","OUTER_MID","TOP_MID"]},
                      elementSets={"PROBE":"PROBE"})
        root = NS(instances={"MODEL":instance},nodeSets={},elementSets={})
        return NS(rootAssembly=root,steps={"BENCHMARK":NS(frames=[frame])},close=lambda:None),meta

    def test_synthetic_extraction(self):
        odb, row = self.fake_odb("A",4)
        self.assertEqual(collect(odb,row),(1.,2.,3.,4.,5.,6.,7.))
        with self.assertRaises(ValueError):
            collect(odb,dict(row,z_ip_mm=0))
        odb.steps["BENCHMARK"].frames[-1].frameValue=.95
        with self.assertRaises(ValueError):
            collect(odb,row)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)/"cases"
            generate(folder)
            out=folder/"new.csv"
            def opener(path,readOnly):
                self.assertIs(readOnly,True)
                _,case,n=Path(path).stem.split("_")
                return self.fake_odb(case,int(n))[0]
            for file in folder.glob("*.inp"):
                file.with_suffix(".odb").touch()
                file.with_suffix(".sta").write_text(" THE ANALYSIS HAS COMPLETED SUCCESSFULLY\n")
            lock=folder/"PEAR18_P_04.lck"
            lock.touch()
            with self.assertRaises(ValueError):
                extract(folder,folder,out,opener)
            self.assertFalse(out.exists())
            lock.unlink()
            self.assertEqual(extract(folder,folder,out,opener),12)
            with out.open(newline="") as f:
                for r in csv.DictReader(f):
                    self.assertEqual([float(r[k]) for k in RESULTS],list(range(1,8)))
            with self.assertRaises(ValueError):
                extract(folder,folder,out,opener)
            self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()
