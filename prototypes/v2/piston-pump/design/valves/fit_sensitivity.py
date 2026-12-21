"""Study 14, one drawing at a time. Run after extracting PEAR_Bore_Screen.zip.
python3 valves/fit_sensitivity.py /path/to/extracted/archive
The input folder is read only. Output is JSON, in mm except where labelled.
Trelleborg O-Ring, June 2024, Tables 34, 36 and 37. The tighter ID tolerance is a
sensitivity only. The listed Class A materials do not establish EPDM availability.
"""
import argparse
import json
from dataclasses import replace
from pathlib import Path
from common_fit import BORE, RING, load_source, runs


def evaluate(m):
    rows = []
    # Each scenario includes the loose 23, 36, 37 and 38 °C conditions with
    # both free volumes. No pressure or motion simulation is performed.
    for title, tol, e, t, expected in [
        ("Combined", .62, .015, .020, False),
        ("Lower offset", .62, .010, .020, True),
        ("Tighter diameters", .62, .015, .015, True),
        ("Tighter ring ID only", .51, .015, .020, True),
    ]:
        setting = replace(m.cold, tD=t, tL=t, tG=t, e=e, vols=(0., .02))
        ring = replace(m.R[RING], tol=tol)
        row = dict(label=title, dID=tol, offset=e, t=t)
        for step in [.0001, .00005, .000025]:
            g, lo, hi = m.root_bands(ring, setting, step)
            good = g[(lo <= BORE) & (hi >= BORE)]
            intervals = runs({round(float(v)/step) for v in good})
            if bool(intervals) != expected or len(intervals)>1:
                raise ArithmeticError((title, step, intervals))
            row[f"roots_{step*1000:g}um"] = [round(n*step, 7) for n in intervals[0]] if intervals else None
        # Always verify the same drawing by direct corner checks at the stated limits.
        for root in [72.125,72.115]:
            z = m.check(BORE,77.769,root,ring,setting)
            if bool(z["passed"]) != (root==72.115 and expected):
                raise ArithmeticError((title,root,z))
            row[str(root)] = z
        rows.append(row)
    return rows


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(evaluate(load_source(parser.parse_args().folder.resolve())),indent=2,
                     default=lambda v:v.item()))

