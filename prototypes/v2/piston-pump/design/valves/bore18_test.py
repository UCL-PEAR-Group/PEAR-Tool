"""Analytical fixtures only. No FE results."""
import unittest
import math
from bore18 import reduce_rays,RESULTS


def data(lobe=2,amp=.010,ecc=.015):
    result=[]
    for ring,z,e in [('1',40,0),('2',56,ecc)]:
        for deg in range(0,360,5):
            a=math.radians(deg)
            r=38.+amp*math.cos(lobe*a)
            d=r-e*math.cos(a)
            result.append(['trial',ring,z,deg,r,d,35.,37.95,3.53,1000*e,0])
    return result


class Check(unittest.TestCase):
    def test_shape(self):
        a,b=[dict(zip(RESULTS,r)) for r in reduce_rays(data())]
        self.assertAlmostEqual(a['diameter_spread_um'],40)
        self.assertAlmostEqual(b['axis_slope_mrad'],.9375)
        self.assertAlmostEqual(a['mean_ID_mm'],76)
        a=reduce_rays(data(3))[0]
        self.assertAlmostEqual(a[6],0)
        self.assertAlmostEqual(a[7],20)
    def test_offset(self):
        b=reduce_rays(data(amp=0))[1]
        self.assertAlmostEqual(b[8],35)
        self.assertAlmostEqual(b[9],65)
        self.assertAlmostEqual(b[10],100*(1-3.015/3.53))
        self.assertEqual(reduce_rays(data(amp=0,ecc=.06))[1][-1],'LAND CONTACT')
    def test_incomplete(self):
        for a in [[],data()[:72],data()[:-1],data()+data()[:2]]:
            with self.assertRaises(ValueError):
                reduce_rays(a)


if __name__=='__main__':
    unittest.main()
