"""Arithmetic checks for Section 2.36. Run with Python 3, without -O.

These synthetic pressures and slopes in SI units only exercise the algebra.
Extreme signs are independently admissible at a sample for the proposed
screen. This does not simulate a valve, controller or pressure history.
"""
from math import atan, cos, hypot, isclose, sin
from random import Random
from typing import NamedTuple


class Instant(NamedTuple):
    drop: int
    low: int
    high: int
    downstream: int
    crack: int
    drop_rate: int
    drive_min: int
    drive_max: int


def direct(trace, mean, dip, crest, rate, tau):
    """Test pressure and voltage at all corners, before the rearrangement."""
    for s in trace:
        for excursion in (-dip, crest):
            chamber = mean + excursion - s.drop
            if not s.low <= chamber <= s.high:
                return False
            if chamber - s.downstream >= s.crack:
                return False
            for derivative in (-rate, rate):
                load = chamber + tau * (derivative - s.drop_rate)
                if not s.drive_min <= load <= s.drive_max:
                    return False
    return True


def bounds(trace, rate, tau):
    shift = [s.drop + tau * s.drop_rate for s in trace]
    e_low = max(s.drive_min + b for s, b in zip(trace, shift))
    e_high = min(s.drive_max + b for s, b in zip(trace, shift))
    floor = max(s.drop + s.low for s in trace)
    high = min(s.drop + s.high for s in trace)
    outlet = min(s.drop + s.downstream + s.crack for s in trace)
    return max(floor, e_low + tau * rate), min(high, e_high - tau * rate), outlet


def verify():
    assert __debug__, "Checks require assertions"
    base = Instant(0, 0, 10, 9, 2, 0, -20, 20)
    assert direct([base], 5, 5, 5, 0, 0)  # Mechanical equality.
    tied = base._replace(crack=1)
    assert not direct([tied], 5, 5, 5, 0, 0)  # Outlet tie.
    assert direct([tied], 5, 5, 4, 0, 0)  # Only crest reduced.
    point = base._replace(low=10)
    assert direct([point], 10, 0, 0, 0, 0)
    assert not direct([point], 10, 0.5, 0.5, 0, 0)
    assert not direct([tied._replace(low=10)], 10, 0, 0, 0, 0)
    # A slope constraint can reject a candidate with the same amplitude.
    drive = base._replace(drive_max=7)
    assert direct([drive], 5, 1, 1, 4, 0.25)
    assert not direct([drive], 5, 1, 1, 5, 0.25)

    rng = Random(236)
    comparisons = feasible = 0
    for _ in range(10000):
        trace = [Instant(rng.randint(-4, 4), rng.randint(-6, 2),
                         rng.randint(8, 19), rng.randint(5, 17),
                         rng.randint(0, 5), rng.randint(-5, 5),
                         rng.randint(-8, 1), rng.randint(8, 22))
                 for _ in range(rng.choice([1, 2, 4, 8]))]
        # Binary fractions allow exact arithmetic at equality.
        tau = rng.choice([0, 0.125, 0.25, 0.5])
        rate = rng.randint(0, 6)
        lo, hi, outlet = bounds(trace, rate, tau)
        midpoint = (lo + min(hi, outlet)) / 2
        radius = midpoint - lo
        if lo <= hi and lo < outlet:
            feasible += 1
            assert direct(trace, midpoint, radius, radius, rate, tau) == (hi < outlet)
            if radius > 0:
                assert direct(trace, midpoint, radius / 2, radius / 2, rate, tau)
        dip, crest = rng.randint(0, 4), rng.randint(0, 4)
        for mean in (lo, hi, outlet, midpoint, lo+dip, hi-crest, outlet-crest,
                     rng.randint(-12, 24)):
            for down, up in ((0, 0), (dip, crest), (dip, dip), (crest, crest)):
                actual = direct(trace, mean, down, up, rate, tau)
                assert actual == (down <= mean-lo and up <= hi-mean and up < outlet-mean)
                comparisons += 1
        # A free mean exists exactly when the least qualifying mean works.
        for a in (0, 1, 2, 3, 4):
            possible = 2*a <= hi-lo and 2*a < outlet-lo
            assert possible == direct(trace, lo+a, a, a, rate, tau)
            assert possible == direct(trace, midpoint, a, a, rate, tau)

    # At the stationary phase the sum reaches its analytic peak.
    for x in (0, 0.025, 0.25, 1, 8, 50):
        phase = atan(1/x) if x else atan(float("inf"))
        peak = sin(phase) + x*cos(phase)
        assert isclose(peak, hypot(1, x), rel_tol=1e-14)
        assert peak <= 1 + x
    assert 0 < feasible < 10000
    print(f"{comparisons:,} fixed-mean checks on 10,000 synthetic traces passed.")
    print(f"50,000 free-mean checks passed. {feasible:,} feasible zero-ripple cases.")
    print("Boundary, slope and harmonic checks passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so that assertions are enabled.")
    verify()
