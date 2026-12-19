"""Numerical checks for Section 2.35, independent of any controller.

Run with Python 3. Synthetic integer pressures in Pa are arithmetic
fixtures only. Each sequence represents the conducting part of a refill.
The ripple may have a non-zero mean on this part of the full cycle.
"""

from random import Random
from typing import NamedTuple


class Sample(NamedTuple):
    ripple: int
    branch: int
    inlet_drop: int
    floor: int
    ceiling: int
    downstream: int
    crack: int


def direct(mean, trace):
    for x in trace:
        entrance = mean + x.ripple - x.branch
        chamber = entrance - x.inlet_drop
        if not x.floor <= chamber <= x.ceiling:
            return False
        if chamber - x.downstream >= x.crack:
            return False
    return True


def bounds(trace):
    shifts = [s.branch + s.inlet_drop - s.ripple for s in trace]
    return (
        max(b + s.floor for b, s in zip(shifts, trace)),
        min(b + s.ceiling for b, s in zip(shifts, trace)),
        min(b + s.downstream + s.crack for b, s in zip(shifts, trace)),
    )


def verify():
    # The inclusive mechanical ceiling may equal the lower limit.
    base = Sample(0, 0, 0, 3, 3, 3, 1)
    assert direct(3, [base])
    # At equality the opening criterion is reached, even if mechanics pass.
    assert not direct(3, [base._replace(crack=0)])
    # Each instant can pass alone while their intersection is empty.
    early = Sample(-1, 2, 1, 2, 8, 7, 2)
    late = Sample(1, 0, 1, 2, 8, 4, 2)
    assert direct(7, [early]) and direct(5, [late])
    assert bounds([early, late]) == (6, 8, 6)
    assert not direct(6, [early, late])
    # A fixed additive pressure offset shifts all three limits equally.
    assert bounds([early._replace(branch=5)]) == tuple(v + 3 for v in bounds([early]))

    rng = Random(235)
    count = 0
    for size in (1, 2, 5, 12):
        for _ in range(2500):
            trace = [Sample(rng.randint(-5, 5), rng.randint(-3, 3),
                            rng.randint(0, 7), rng.randint(-4, 6),
                            rng.randint(3, 14), rng.randint(0, 14),
                            rng.randint(0, 5)) for _ in range(size)]
            lo, high, opening = bounds(trace)
            found = False
            # All endpoints are integers in [-12,34]. If a feasible real
            # setting exists, its included lower endpoint is on this grid.
            for mean in range(-13, 36):
                ok = direct(mean, trace)
                assert ok == (lo <= mean <= high and mean < opening)
                found |= ok
                count += 1
            assert found == (lo <= high and lo < opening)
    print(f"{count:,} pressure settings across 10,000 synthetic traces passed.")


if __name__ == "__main__":
    verify()
