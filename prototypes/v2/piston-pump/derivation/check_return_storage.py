"""Independent checks for Section 2.38. Run with Python 3, without -O.

All numbers are dimensionless normalisations or arithmetic fixtures.
These checks do not select a tank, prescribe return flow or predict PEAR.
"""
from math import isclose, sqrt
from random import Random


def demand(u):
    return 30 * u**2 * (1-u)**2


def analytic_swing(f):
    early = (1 - sqrt(1 - 4*sqrt(f/30))) / 2
    assert isclose(demand(early), f, rel_tol=1e-12)
    assert isclose(demand(1-early), f, rel_tol=1e-12)
    moved = 10*early**3 - 15*early**4 + 6*early**5
    return 1 - f + 2*(f*early - moved)


def integrate(f, steps):
    # Cycle duration and net volume both unity. Sample both phases
    # independently at midpoints, beginning with the filling stroke.
    ext, ret = [0.0], [0.0]
    correction = 0.0
    for filling, duration in [(True, f), (False, 1-f)]:
        dt = duration / steps
        for i in range(steps):
            pulse = demand((i+0.5)/steps) / duration
            out, feed = (0, pulse) if filling else (pulse, 0)
            ext.append(ext[-1] + (out-feed)*dt)
            # Compensate for round-off in thousands of small volume increments.
            dv = (1-feed)*dt - correction
            new = ret[-1] + dv
            correction = (new-ret[-1])-dv
            ret.append(new)
    assert abs(ext[-1]) < 1e-10 and abs(ret[-1]) < 2 / steps**4
    assert abs(max(ext)-min(ext)-1) < 2 / steps**4
    return max(ret)-min(ret)


def timing_check():
    for f in (0.4, 0.5, 0.6):
        exact = analytic_swing(f)
        errors = [abs(integrate(f, n)-exact) for n in (50, 500, 5000)]
        assert errors[-1] < 1e-7 and errors[-1] < errors[0]/100
        assert 1-f < exact < 1
        print(f"Filling {f:.0%}: swing {exact:.9f}, absolute errors {errors}")


def check_inventory():
    rng = Random(238)
    for _ in range(2000):
        # Arbitrary signed net inflows, periodicised by the final step.
        changes = [rng.randint(-8, 8) for i in range(12)]
        changes.append(-sum(changes))
        values = [0]
        for change in changes:
            values.append(values[-1]+change)
        assert values[-1] == 0
        low, high = rng.randint(0, 5), rng.randint(6, 60)
        first, last = low-min(values), high-max(values)
        assert (first <= last) == (max(values)-min(values) <= high-low)
        for start in (first-1, first, last, last+1, rng.randint(0, 60)):
            direct = all(low <= start+v <= high for v in values)
            assert direct == (first <= start <= last)
    print("10,000 starting volume comparisons passed.")


def tank_check():
    rng = Random(239)
    for _ in range(2000):
        area, weight = rng.uniform(1, 4), rng.uniform(1, 6)
        h0, gas0, p0 = 4, rng.uniform(2, 6), rng.uniform(1, 5)
        exponent = rng.uniform(1, 1.5)
        def vented(v):
            return weight*(h0 + v/area)
        def absolute(v):
            if gas0-v <= 0:
                raise ValueError("Headspace exhausted")
            return p0*(gas0/(gas0-v))**exponent
        def sealed(v):
            return vented(v)+absolute(v)-1.0
        v1, v2 = rng.uniform(-1, -0.05), rng.uniform(0.05, 1)
        swing = vented(v2) - vented(v1)
        assert isclose(swing, weight*(v2-v1)/area)
        assert sealed(v2)-sealed(v1) > swing
        v, step = rng.uniform(v1, v2), 1e-5
        fd = (sealed(v+step)-sealed(v-step))/(2*step)
        slope = weight/area + exponent*absolute(v)/(gas0-v)
        assert isclose(fd, slope, rel_tol=1e-8)
    try:
        absolute(gas0)
    except ValueError:
        pass
    else:
        raise AssertionError("Zero headspace should be rejected")
    print("2,000 tank pressure and slope comparisons passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions.")
    timing_check()
    check_inventory()
    tank_check()
