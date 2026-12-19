"""Arithmetic verification of Section 2.40. Run under Python 3 without -O.

The fixtures are dimensionless, apart from the stated Mode I flow target
in L/min. They test the derivation, not the performance of any hardware.
"""
from fractions import Fraction as F
from math import isclose, pi, sqrt
from random import Random


def pressure_and_area(rng):
    """Compare reconstructed chamber states to the squared-area tests.

    Test admission and ejection using exact rationals so equality at a
    physical limit passes while the opposite cracking threshold is excluded.
    """
    n = ties = inclusive = 0
    for _ in range(5000):
        xi, xo, low = [rng.randint(-8, 10) for _ in range(3)]
        high = low + rng.randint(-2, 12)  # include impossible states
        cr_i, cr_o = rng.randint(0, 5), rng.randint(0, 5)
        density, q = rng.randint(1, 10), rng.randint(1, 8)
        factor = F(density * q**2, 2)
        for filling in (True, False):
            if filling:
                lo, hi, sep = xi-high, xi-low, xi-xo-cr_o
            else:
                lo, hi, sep = low-xo, high-xo, xi-xo-cr_i
            feasible = hi >= lo and hi > max(0, sep)
            for drop in (F(1, 3), F(rng.randint(1, 20), 3),
                         max(1, lo), max(1, hi), max(1, sep)):
                a2 = factor/drop
                dp = F(density * q**2, 2*a2)
                cap = xi-dp if filling else xo+dp
                shut = cap-xo < cr_o if filling else xi-cap < cr_i
                direct = low <= cap <= high and shut
                area_ok = (feasible and a2 >= factor/hi
                           and (lo <= 0 or a2 <= factor/lo)
                           and (sep <= 0 or a2 < factor/sep))
                assert direct == area_ok
                if dp == sep and low <= cap <= high:
                    ties += 1
                    assert not direct
                if dp in (lo, hi) and direct:
                    inclusive += 1
                n += 1
    assert ties and inclusive
    return n, ties, inclusive


def quintic():
    """Check the duty table, gross volume, slope extrema and crossovers."""
    def profile(u):
        return 30*u**2*(1-u)**2

    extrema = [(3-sqrt(3))/6, (3+sqrt(3))/6]
    # Exact weights for the five-point Boole rule on one normalised move.
    weights = (7, 32, 12, 32, 7)
    integral = sum(w*profile(F(i, 4)) for i, w in enumerate(weights))/90
    assert integral == 1
    for fraction, expected in zip((F(2, 5), F(1, 2), F(3, 5)),
                                  (F(525, 16), F(105, 4), F(175, 8))):
        peak = 7*profile(F(1, 2))/fraction
        assert peak == expected
        assert peak/(integral*7/fraction) == F(15, 8)
        for u in extrema:
            assert abs(60*(1-6*u+6*u**2)) < 1e-12
            ratio = (7*profile(u)/fraction)/peak
            assert isclose(ratio, 4/9)
            assert isclose(ratio**2, 16/81)
            for step in (0.99, 1, 1.01):
                pressure_ratio = step*16/81
                area_ratio = ratio/sqrt(pressure_ratio)
                bore_ratio = sqrt(ratio/(step*4/9))  # equal pressure allowance
                for x in (area_ratio, bore_ratio):
                    if step == 1:
                        assert isclose(x, 1)
                    else:
                        assert (x > 1) == (step < 1)
        print(f"Move {float(fraction):.0%}, peak {float(peak):.4f}, "
              f"slope extrema {float(peak*F(4, 9)):.4f} L/min")


def hardware_and_paths(rng):
    """Check bore and lift inversion and both shared-load ceilings."""
    for _ in range(5000):
        rho, q1, q2, ceiling, ae, af = [rng.randint(1, 30) for _ in range(6)]
        k = rng.uniform(0.2, 25)
        req = q1*sqrt(rho/(2*ceiling))
        phi = 1/sqrt(k)
        bore = sqrt(4*req/(pi*phi))
        assert isclose(k*rho*(q1/(pi*bore**2/4))**2/2, ceiling)
        cd = rng.uniform(0.1, 1)
        seat = sqrt(4*req/(pi*cd))
        assert isclose(req/(pi*cd*seat), seat/4)
        for size, gap in ((0.9, 2), (1.2, 0.9), (1.2, 1.1)):
            d = size*seat
            h = gap*req/(pi*cd*d)
            effective = cd*min(pi*d*h, pi*d**2/4)
            assert (effective >= req) == (size >= 1 and gap >= 1)
        # Weight the drops by piston areas for force, by unity for pressure.
        for w1, w2 in ((ae, af), (1, 1)):
            limit = sqrt(rho*(w1*q1**2+w2*q2**2)/(2*ceiling))
            for scale in (0.99, 1, 1.01):
                drops = [rho*(q/(limit*scale))**2/2 for q in (q1, q2)]
                load = w1*drops[0] + w2*drops[1]
                if scale == 1:
                    assert isclose(load, ceiling)
                else:
                    assert (load > ceiling) == (scale < 1)


def volume(rng):
    """Integrate four variable-duration segments with arbitrary allowances."""
    for _ in range(1000):
        density = rng.uniform(1, 10)
        capacity = [rng.uniform(1, 10) for _ in range(4)]
        times = [rng.uniform(0.1, 1) for _ in capacity]
        budgets = [rng.uniform(0.1, 10) for _ in capacity]
        weights = [dt*sqrt(2*b/density) for dt, b in zip(times, budgets)]
        for areas in (capacity, [max(capacity)]*4):
            gross = sum(a*w for a, w in zip(areas, weights))
            bound = gross/sum(weights)
            if min(areas) == max(areas):
                assert isclose(bound, max(areas))
            else:
                assert bound < max(areas)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions. Run without -O.")
    rng = Random(240)
    n, ties, inclusive = pressure_and_area(rng)
    print(f"{n} port comparisons, {ties} excluded threshold ties, "
          f"{inclusive} accepted physical boundaries")
    quintic()
    hardware_and_paths(rng)
    volume(rng)
    print("Passed 5,000 bore, lift and paired-path cases and 1,000 volume cases.")
