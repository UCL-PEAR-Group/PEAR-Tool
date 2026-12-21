"""Study 14, a fourth synthetic stock probe at 37 °C, in millimetres.

Run python3 common_fit.py /path/to/extracted/PEAR_Bore_Screen
with Python 3.10+ and NumPy. The directory must contain the original fit.py
and pear_gland.py. No archive data are changed. This is an interval check for
one ring and bore. It gives no pressure rating, tolerance recommendation,
valve performance, machining capability or assembly qualification.
"""
import argparse
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys

HASHES = {
    "fit.py": "3c3c4b2264c59ffcd3a35021195212278b10a884f83a56e82db846514b9a66f2",
    "pear_gland.py": "0656b7ea9d247f626c189cb9b9560dea667a01686d62a235917f0a56aa815e29",
}
BORE = 77.850
RING = "ORAR00232"
STEP = 0.0001  # Numerical resolution in mm, independent of shop tolerances.


def load_source(folder):
    # Load only the two checked sources, without searching the extracted folder
    # for dependencies or using any bytecode caches it may contain.
    from types import ModuleType
    sources = {}
    for name, expected in HASHES.items():
        path = folder / name
        source = path.read_bytes()
        if sha256(source).hexdigest() != expected:
            raise SystemExit(f"Unexpected source for {path}. Use the original archive.")
        sources[name] = source
    sys.dont_write_bytecode = True
    modules = {}
    for name in ("pear_gland.py", "fit.py"):
        stem = Path(name).stem
        module = ModuleType(stem)
        module.__file__ = str(folder / name)
        sys.modules[stem] = modules[stem] = module
        exec(compile(sources[name], module.__file__, "exec"), module.__dict__)
    return modules["fit"]


def runs(grid):
    """Never bridge missing ticks. Return each run as two inclusive indices."""
    result = []
    for tick in sorted(grid):
        if not result or tick != result[-1][1] + 1:
            result.append([tick, tick])
        else:
            result[-1][1] = tick
    return result


def show_grid(grid):
    return ", ".join(f"{a*STEP:.4f} to {b*STEP:.4f}" for a, b in runs(grid)) or "none"


def inspect(fit, cases, cap, L, G, title):
    ring = fit.R[RING]
    lower, upper = [], []
    joint = None
    print(f"\n{title}   gap cap {1000*cap:.0f} µm   trial L = {L:.3f}, G = {G:.3f} mm")
    checked = []
    for name, original in cases.items():
        # Apply the clearance change once. The archived checker already deducts reserve.
        case = replace(original, reserve=ring.limit - cap)
        a, b = fit.land(BORE, ring, case)
        lower.append(a)
        upper.append(b)
        g, lo, hi = fit.root_bands(ring, case, STEP)
        valid = g[(lo <= BORE) & (BORE <= hi)]
        ticks = {round(float(v) / STEP) for v in valid}
        if any(abs(float(v) - round(float(v) / STEP)*STEP) > 1e-9 for v in valid):
            raise ArithmeticError("Unexpected source root grid")
        joint = ticks if joint is None else joint & ticks
        # Root_bands already clips against the land constraints. A failed land
        # interval alone will therefore also remove every eligible root.
        result = fit.check(BORE, L, G, ring, case)
        checked.append(result)
        label = "inside trial limits" if result["passed"] else "outside trial limits"
        roots = show_grid(ticks) if a < b else "blocked by land"
        print(f"  {name:<10} ±{1000*case.tD:.0f} µm diameters, offset {1000*case.e:.0f} µm"
              f"   L [{a:.9f}, {b:.9f})   G {roots}")
        print(f"    {label}   gap {result['gap_min_um']:.4f}–{result['gap_max_um']:.4f} µm"
              f"   squeeze {result['squeeze_min_pct']:.4f}–{result['squeeze_max_pct']:.4f}%"
              f"   stretch {result['stretch_min_pct']:.4f}–{result['stretch_max_pct']:.4f}%"
              f"   maximum fill {result['fill_max_pct']:.4f}%")
    a, b = max(lower), min(upper)
    print(f"  Combined L [{a:.9f}, {b:.9f}) mm, signed span {1000*(b-a):.4f} µm")
    if a >= b:
        print("  Empty land interval. No common drawing can meet this clearance test.")
    else:
        print(f"  Combined G grid in mm   {show_grid(joint)}   ({len(joint)} ticks)")
    passed = all(row["passed"] for row in checked)
    if passed and not (a <= L < b and round(G / STEP) in joint):
        raise ArithmeticError("The direct and inverse checks disagree at the trial drawing.")
    print("  Same rounded L and G inside all listed limits" if passed
          else "  The specified rounded L and G do not meet every listed limit.")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    fit = load_source(parser.parse_args().folder.resolve())
    # As defined by compare.py in the original archive. The fourth case uses
    # tighter diameter and offset controls in combination with volume change.
    cases = {
        "warm": fit.warm,
        "cold": fit.cold,
        "aligned": fit.aligned,
        "swell": replace(fit.aligned, tD=.015, tL=.015, tG=.015, vols=(0., .02)),
    }
    print(f"{RING} at D = {BORE:.3f} mm. L is the land OD, G the groove-root OD.")
    print("The upper land limit is strict. G is a discrete grid at 0.0001 mm.")
    print("The four cases have different tolerances. Only nominal L and G are shared.")
    tests = [
        (cases, .100, 77.769, 72.125, "Four source cases", True),
        (cases, .090, 77.769, 72.125, "Four source cases under a smaller gap cap", False),
        ({k: replace(f, e=.010) for k, f in cases.items()}, .090, 77.779, 72.125,
         "Sensitivity with every offset limited to 10 µm and a revised land", True),
        ({k: replace(f, e=.015) for k, f in cases.items()}, .100, 77.769, 72.125,
         "Sensitivity with 15 µm offset also during swell", False),
        ({"combined": replace(fit.cold, vols=(0., .02))}, .100, 77.769, 72.125,
         "Additional combined sensitivity with the looser tolerances and swell", False),
    ]
    for case_set, cap, land, root, label, expected in tests:
        if inspect(fit, case_set, cap, land, root, label) != expected:
            raise ArithmeticError("Unexpected result for " + label)
    print("\nAll five deterministic reference checks reproduced. No physical validation.")


if __name__ == "__main__":
    main()
