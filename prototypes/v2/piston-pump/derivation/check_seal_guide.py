"""Numerical verification for section 2.48. Run with Python 3.

All samples are dimensionless synthetic arithmetic checks, with consistent
units understood. No physical tolerances, forces or fitted data are supplied.
"""
from itertools import product
from math import cos, hypot, isclose, pi, sin
from random import Random


def check(n=5000):
    rng = Random(248)
    pick = rng.uniform
    passes = 0
    for _ in range(n):
        c = pick(0.2, 3)
        c_lo, c_hi = c * pick(0.91, 1), c * pick(1, 1.09)
        s_lo, s_hi = pick(0.02, 0.14), pick(0.15, 0.33)
        t, e = pick(0, 0.05) * c, pick(0, 0.08) * c
        h = c * pick(0.65, 1.02)
        # Direct evaluation of every size corner and both sides of the seal.
        def corners(mid):
            return [1 - (mid + dt + de) / sec for dt, de, sec in
                    product((-t, t), (-e, e), (c_lo, c_hi))]

        outer, inner = c_lo * (1 - s_lo), c_hi * (1 - s_hi)
        allowance = min(outer - h - t, h - t - inner)
        vals = corners(h)
        assert isclose(min(vals), 1 - (h + t + e) / c_lo, abs_tol=1e-14)
        assert isclose(max(vals), 1 - (h - t - e) / c_hi, abs_tol=1e-14)
        ok = min(vals) >= s_lo and max(vals) <= s_hi
        assert ok == (e <= allowance)
        passes += ok
        centred = corners((inner + outer) / 2)
        assert (min(centred) >= s_lo and max(centred) <= s_hi) == (
            t + e <= (outer - inner) / 2)

        # Independent two-dimensional endpoint offsets in the clearance discs.
        radius, span, overhang = pick(0.001, 0.1), pick(0.2, 2), pick(0, 10)
        def point(r):
            angle = pick(0, 2 * pi)
            return (r * cos(angle), r * sin(angle))

        def norm_at_seal(x0, x1):
            slope = [(b - a) / span for a, b in zip(x0, x1)]
            return hypot(*(x + (span + overhang) * k for x, k in zip(x0, slope)))

        cap = radius * (1 + 2 * overhang / span)
        assert norm_at_seal(point(pick(0, radius)), point(pick(0, radius))) <= cap
        edge = point(radius)
        assert isclose(norm_at_seal(edge, [-x for x in edge]), cap)
        # A change in the shared shaft diameter has opposite effects.
        d, delta = pick(2, 10), pick(-0.01, 0.01)
        bore, root = d + 2 * radius, d + 2 * h
        new_clearance = (bore - (d + delta)) / 2
        new_squeeze = 1 - (root - (d + delta)) / (2 * c)
        assert abs(new_clearance - radius + c * (new_squeeze - (1 - h / c))) < 1e-13

        # A pure moment gives equal opposing normal reactions and additive drag.
        moment, gap, mu = pick(0, 1), pick(0.01, 3), pick(0, 1)
        left = moment / gap
        right = -left
        assert isclose((-right + left) * gap / 2, moment)
        for v in (-1, 1):
            effort = v * mu * (abs(right) + abs(left))
            assert isclose(effort * v, 2 * mu * moment / gap)

        # Test the rate-sensitive bound against simultaneous signed histories.
        tau = pick(0, 1)
        a, b = [[(pick(-1, 1), pick(-5, 5)) for _ in range(12)] for _ in range(2)]
        def bound(signal):
            return max(max(abs(x), abs(x + tau * dx)) for x, dx in signal)

        total = [(x + y, dx + dy) for (x, dx), (y, dy) in zip(a, b)]
        assert bound(total) <= bound(a) + bound(b) + 1e-13
    assert 0 < passes < n
    print(f"PASS: {n} synthetic cases, {8*n} squeeze corners, {passes} feasible")
    print("Centred tolerance, guide offsets, shaft coupling, moments and loss bounds verified.")


if __name__ == "__main__":
    check()
