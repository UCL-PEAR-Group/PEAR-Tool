"""Cross-check Study 26 against the project sizing module and pump.pdf pp. 18–22."""
from itertools import product
from math import isclose
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from sizing import Geometry, Route, size


def main():
    rows = []
    for D, rod, duty, mode, ratios, gaps in product(
            [76, 80, 84, 87], [6, 8, 12], [(2, 180), (5, 70), (7, 50), (7, 40)],
            ['I', 'II', 'III'], [(1, 1), (.91, .98)], [(5, 6), (2, 2)]):
        q, h = duty
        c, r = ratios
        cc, cr = gaps
        rows.append(dict(D=D, rod=rod, q=q, h=h, mode=mode, etaC=c, etaR=r, cc=cc, cr=cr,
                         t=16.05, use=.9))
    code = """
    const B=require('./barrel26');
    const data=JSON.parse(require('fs').readFileSync(0,'utf8'));
    console.log(JSON.stringify(data.map(x => B.size(x,x.D,[x]))));
    """
    output = json.loads(subprocess.check_output(['node', '-e', code], cwd=HERE,
                                                input=json.dumps(rows), text=True))
    assert len(rows)==len(output)
    for x, result in zip(rows, output):
        parallel = x['mode']=='II'
        ref = size(Geometry(x['D'],x['rod']), Route.JOINED if parallel else Route.CAP,
                   cycles_min=x['h']/(2 if parallel else 1), flow_lpm=x['q'],
                   eta_cap=x['etaC'], eta_rod=x['etaR'] if parallel else None)
        geom = ref.internal_length_mm(x['t'],x['cc'],x['cr'])
        reserve = geom + ref.stroke_mm*(1/x['use']-1)
        centred = geom + abs(x['cc']-x['cr'])
        for key, target in [('S',ref.stroke_mm),('geom',geom),('reserve',reserve),
                            ('centred',centred),('L',max(reserve,centred))]:
            assert isclose(result[key], target, rel_tol=1e-12, abs_tol=1e-10), (x,key)
    print(f'{len(rows)} cases verified against sizing.py and the centred reserve inequality.')


if __name__ == '__main__':
    main()
