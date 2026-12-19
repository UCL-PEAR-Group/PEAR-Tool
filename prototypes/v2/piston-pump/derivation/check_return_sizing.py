"""Independent arithmetic checks for Section 2.39. Run under Python 3.

Dimensionless fixtures exercise the equations. No rig data or operating
conditions are assigned. Samples have equal duration in the mean tests.
"""
from fractions import Fraction as F
from math import expm1, isclose, log1p
from random import Random


def fixed_mean_checks(rng):
    """Test all possible volume levels against common bounds.

    Use rational arithmetic so exact ties follow the strict valve rule.
    """
    checked = 0
    for _ in range(3000):
        s = rng.randint(1, 12)
        levels = [0, s] + [rng.randint(0, s) for _ in range(4)]
        avg = F(sum(levels), len(levels))
        target = rng.randint(5, 20)
        feed_mean = rng.randint(-4, 6)
        ret_mean = target + feed_mean
        low = ret_mean - rng.randint(1, 8)
        high = ret_mean + rng.randint(1, 8)
        opening = ret_mean + rng.randint(1, 8)
        a = avg / (ret_mean-low)
        b = (s-avg) / (high-ret_mean)
        c = (s-avg) / (opening-ret_mean)
        limit = max(a, b, c)
        for comp in (limit, limit/2, 2*limit, F(rng.randint(1, 30), 5)):
            weight = F(rng.randint(2, 8))
            area = weight*comp
            h = ret_mean/weight - avg/area
            pressure = [weight*(h + level/area) for level in levels]
            assert sum(pressure)/len(levels) - feed_mean == target
            direct = all(low <= p <= high and p < opening for p in pressure)
            assert direct == (comp >= limit and (c < limit or comp > limit))
            assert max(pressure)-min(pressure) == s/comp
            checked += 1
    return checked


def timed_bounds(k, w, ylo, yhi, yop):
    if w > 0:
        return F(ylo, w) <= k <= F(yhi, w) and k < F(yop, w)
    if w < 0:
        return F(yhi, w) <= k <= F(ylo, w) and k > F(yop, w)
    return ylo <= 0 <= yhi and yop > 0


def trace_checks(rng):
    checked = 0
    for _ in range(2000):
        # Symmetric times about the mean include both signs and zero.
        x, y = rng.randint(1, 6), rng.randint(1, 6)
        volumes = [0, 2*x, x, x+y, x-y]
        volumes = [v-min(volumes) for v in volumes]
        centre = F(sum(volumes), len(volumes))
        drops = [rng.randint(-3, 5) for _ in volumes]
        davg = F(sum(drops), len(drops))
        p = rng.randint(3, 8)
        bounds = [(rng.randint(-2, 4), rng.randint(5, 13), rng.randint(4, 15))
                  for _ in volumes]
        for k in (F(1, 3), F(1), F(2), F(3)):
            inlet = []
            for v, d, (lo, hi, op) in zip(volumes, drops, bounds):
                pr = p + davg + k*(v-centre)
                pin = pr-d
                inlet.append(pin)
                direct = lo <= pin <= hi and pin < op
                assert direct == (lo+d <= pr <= hi+d and pr < op+d)
                args = [a-p+d-davg for a in (lo, hi, op)]
                assert direct == timed_bounds(k, v-centre, *args)
                checked += 1
            assert sum(inlet)/len(inlet) == p
    # Common interval empty, but feed and storage variations cancel.
    inlet = [r-d for r, d in zip((4, 6), (-1, 1))]
    assert inlet == [5, 5]
    assert max(5+d for d in (-1, 1)) > min(5+d for d in (-1, 1))
    assert not timed_bounds(1, 1, 0, 1, 1)
    assert not timed_bounds(1, -1, -2, 0, -1)
    assert not timed_bounds(1, 0, -1, 1, 0)
    assert timed_bounds(1, 1, 0, 1, 2)
    return checked


def gas_limit(s, budget, p0, n):
    if min(s, budget, p0, n) <= 0:
        raise ValueError("Require positive swing, gas budget, pressure and exponent")
    return s/expm1(log1p(budget/p0)/n)


def mean(data):
    return sum(data)/len(data)


def gas_checks(rng):
    for _ in range(5000):
        s = rng.uniform(0.1, 10)
        p0 = rng.uniform(2, 50)
        n = rng.uniform(0.85, 1.7)
        budget = rng.uniform(0.01, 5)
        weight, area = rng.uniform(1, 8), rng.uniform(1, 10)
        height, atm = rng.uniform(1, 5), 7
        remaining = gas_limit(s, budget, p0, n)
        assert isclose(gas_limit(s, budget, p0, 1), s*p0/budget)
        total = remaining + s
        levels = [0, s, s/4, 3*s/4, s/3]
        lam = [(total/(total-x))**n for x in levels]
        drops = [rng.uniform(-2, 3) for x in levels]
        # Evaluate pV**n independently on the liquid history.
        invariant = p0*total**n
        pressures = [invariant/(total-x)**n - atm + weight*(height + x/area)
                     for x in levels]
        span = max(pressures)-min(pressures)
        assert isclose(span, budget+weight*s/area, rel_tol=1e-10)
        for multiple in (0.99, 1.01):
            gap = remaining*multiple
            compressed = p0*(gap+s)**n / gap**n
            assert (compressed-p0 > budget) == (multiple < 1)
        p = mean([q-d for q, d in zip(pressures, drops)])
        recovered = (p + mean(drops) + atm - weight*(height+mean(levels)/area))/mean(lam)
        assert isclose(recovered, p0, rel_tol=1e-11)
    for bad in (-1, 0):
        try:
            gas_limit(1, bad, 2, 1)
        except ValueError:
            continue
        raise AssertionError("Nonpositive gas budget admitted")
    return 5000


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions.")
    rng = Random(239)
    print(f"{fixed_mean_checks(rng):,} fixed-mean compliance and area tests passed.")
    print(f"{trace_checks(rng):,} simultaneous pressure comparisons passed.")
    print(f"{gas_checks(rng):,} sealed headspace and charge cases passed.")
