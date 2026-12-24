"""Synthetic API fixtures only. Run python3 -B fea22_extract_test.py."""
import csv
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest.mock import Mock

import fea22_extract as tool

CAP = ("A", "peak", "cap", "P1", "CAP", "1", "TUBE", "1")
REAR = ("A", "peak", "rear", "P1", "ROD", "1", "TUBE", "2")


def fixture():
    def instance(name, y, z):
        def node(label):
            return Obj(coordinates=(12., y, z[label-1]))
        return Obj(name=name, getNodeFromLabel=node)

    cap = instance("CAP", 5., [12.])
    rear = instance("ROD", 5., [-12.])
    tube = instance("TUBE", 5., [10., -10.])
    root = Obj(instances={i.name: i for i in [cap, rear, tube]})

    def value(node, label, z, double=False):
        v = Obj(instance=node, position="NODAL", nodeLabel=label)
        if double:
            v.precision, v.dataDouble = "DOUBLE_PRECISION", (4., z, 0.)
        else:
            v.precision, v.data = "SINGLE_PRECISION", (4., z, 0.)
        return v

    def step(number, name, cp, rp, t1, t2):
        # Shuffle the nodes and components deliberately, including repeated
        # node labels on different instances and different field precisions.
        values = [value(tube, 2, t2), value(cap, 1, cp), value(tube, 1, t1, True),
                  value(rear, 1, rp, True)]
        if number == 2:
            values.reverse()
        fields = {"U": Obj(componentLabels=("U1", "U3", "U2"), isComplex=False, values=values)}
        frame = Obj(incrementNumber=8, frameValue=2.5, fieldOutputs=fields)
        return Obj(number=number, name=name, frames=[frame], domain="TIME",
                   procedure="*STATIC", timePeriod=2.5, loadCases={})

    steps = {"SEATED": step(1, "SEATED", .3, -.3, .2, -.2),
             "LOAD": step(2, "LOAD", .713, .097, .6, .2)}
    return Obj(rootAssembly=root, steps=steps, close=Mock())


class TestExtract(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        self.job, self.mapping, self.out = d/"test.odb", d/"map.csv", d/"new.csv"
        self.job.touch()
        self.job.with_suffix(".sta").write_text(" THE ANALYSIS HAS COMPLETED SUCCESSFULLY\n")
        self.write_map(CAP, REAR)
        self.odb = fixture()
        self.opener = Mock(return_value=self.odb)

    def write_map(self, *rows):
        with self.mapping.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(tool.MAP)
            w.writerows(rows)

    def read_job(self, datum="SEATED", service="LOAD", tol=0.):
        return tool.extract(self.job, self.mapping, datum, service, self.out, tol, self.opener)

    def test_extract(self):
        self.assertEqual(self.read_job(), 2)
        self.opener.assert_called_once_with(path=str(self.job.resolve()), readOnly=True)
        self.odb.close.assert_called_once_with()
        with self.out.open(newline="") as f:
            header, cap, rear = csv.reader(f)
        self.assertEqual(tuple(header), tool.RESULTS)
        self.assertEqual(tuple(cap[:4]), CAP[:4])
        self.assertEqual(tuple(rear[:4]), REAR[:4])
        self.assertAlmostEqual(float(cap[4]), 13.)
        self.assertAlmostEqual(float(rear[4]), 3.)
        with self.assertRaises(ValueError):
            self.read_job()

    def test_zero_and_closure(self):
        fields = self.odb.steps["LOAD"].frames[-1].fieldOutputs["U"]
        fields.values[0].dataDouble = (4., .100, 0.)
        fields.values[2].data = (4., .694, 0.)
        self.read_job()
        with self.out.open(newline="") as f:
            _, cap, rear = csv.reader(f)
        self.assertAlmostEqual(float(cap[4]), -6.)
        self.assertAlmostEqual(float(rear[4]), 0.)

    def test_bad_map(self):
        for other in [CAP, ("B", *REAR[1:]), ("A", "dwell", *REAR[2:]),
                      (*REAR[:2], "rod", *REAR[3:]), (*REAR[:4], *CAP[4:]),
                      (*REAR[:3], " ", *REAR[4:]), (*REAR[:-1], "2.1"), REAR[1:]]:
            with self.subTest(other=other), self.assertRaises(ValueError):
                self.write_map(CAP, other)
                self.read_job()
        self.opener.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_invalid_source(self):
        lock = self.job.with_suffix(".lck")
        lock.touch()
        with self.assertRaises(ValueError):
            self.read_job()
        lock.unlink()
        self.job.with_suffix(".sta").write_text("ANALYSIS ABORTED")
        with self.assertRaises(ValueError):
            self.read_job()
        self.opener.assert_not_called()

    def test_pair_geometry(self):
        self.odb.rootAssembly.instances["ROD"].getNodeFromLabel = lambda i: Obj(coordinates=(12., 5.01, -12.))
        with self.assertRaisesRegex(ValueError, "XY"):
            self.read_job(tol=.005)
        self.assertFalse(self.out.exists())
        self.odb.close.assert_called_once()
        self.assertEqual(self.read_job(tol=.02), 2)

    def test_wrong_frames_and_fields(self):
        for args in [("LOAD", "SEATED"), ("LOAD", "LOAD"), ("SEATED", "MISSING")]:
            with self.assertRaises(ValueError):
                self.read_job(*args)
        for stage in ("LOAD", "SEATED"):
            for bad in ("time", "zero", "modal", "complex", "subcase", "field",
                        "missing", "duplicate", "U3", "position", "finite"):
                self.odb = fixture()
                self.opener.return_value = self.odb
                step = self.odb.steps[stage]
                frame = step.frames[-1]
                field = frame.fieldOutputs["U"]
                if bad == "time":
                    frame.frameValue = 1.
                elif bad == "zero":
                    frame.incrementNumber = 0
                elif bad == "modal":
                    step.domain = "FREQUENCY"
                elif bad == "complex":
                    field.isComplex = True
                elif bad == "subcase":
                    step.loadCases["A"] = 1
                elif bad == "field":
                    frame.fieldOutputs.clear()
                elif bad == "missing":
                    field.values.pop()
                elif bad == "duplicate":
                    field.values.append(field.values[0])
                elif bad == "U3":
                    field.componentLabels = ("U1", "U2", "UR3")
                elif bad == "position":
                    field.values[0].position = "ELEMENT_NODAL"
                elif bad == "finite":
                    field.values[0].data = field.values[0].dataDouble = (0., float("nan"), 0.)
                with self.subTest(stage=stage, bad=bad), self.assertRaises(ValueError):
                    self.read_job()
                self.assertFalse(self.out.exists())
                self.odb.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
