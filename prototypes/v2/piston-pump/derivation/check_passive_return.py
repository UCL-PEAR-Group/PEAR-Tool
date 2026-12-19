"""Section 2.37 arithmetic checks. Run with Python 3, without -O.

Dimensionless unit scales and synthetic integer pressure samples are used
only to test equations. No PEAR operating point or tubing size is assigned.
"""
from math import cos, isclose, pi, sin, sqrt
from random import Random
from typing import NamedTuple


def swept(u):
    return u**3 * (10 - 15*u + 6*u*u)


def quintic_test():
    # Infer flow and acceleration directly from successive displaced volumes.
    # Normalise the volume per beat and inertance to unity.
    def rates(n, fraction, frequency):
        dt = fraction / (n * frequency)
        volume = [swept(i / n) / frequency for i in range(n+1)]
        flow = [(b - a) / dt for a, b in zip(volume, volume[1:])]
        slopes = [(b - a) / dt for a, b in zip(flow, flow[1:])]
        assert isclose(sum(flow) * dt, 1 / frequency, abs_tol=1e-11)
        assert isclose(max(slopes), -min(slopes), rel_tol=1e-7)
        return max(flow), max(slopes)

    errors = []
    for n in (40, 80, 160, 320, 640, 1280, 2560):
        q, peak = rates(n, 1.0, 1.0)
        errors.append(abs(peak - 10 / sqrt(3)))
    assert errors[-1] < 5e-5 and errors[-1] < errors[0] / 100
    _, ref = rates(2560, 0.6, 1.0)
    for fraction, ratio in ((0.4, 2.25), (0.5, 1.44), (0.6, 1.0)):
        q, peak = rates(2560, fraction, 1.0)
        q2, peak2 = rates(2560, fraction, 2.0)
        assert isclose(peak/ref, ratio, rel_tol=1e-8)
        assert isclose(q, q2, rel_tol=1e-9)
        assert isclose(peak2, 2 * peak, rel_tol=1e-8)
    print("Quintic peak absolute errors at 40 to 2560 intervals:", errors)


def storage_test():
    # One synthetic cycle with Qret = 1 and Qf = 1 + sin(2 pi t).
    # Net storage relative to t=0 is (cos(2 pi t) - 1) / (2 pi).
    errors = []
    for n in (32, 64, 128, 256, 512):
        net_volume = 0.0
        max_error = 0.0
        compliance, p0, resistance, inertance = 0.5, 5.0, 2.0, 0.25
        mean_inlet = 0.0
        for i in range(n):
            t = (i + 0.5) / n
            feed = 1 + sin(2*pi*t)
            slope = 2*pi*cos(2*pi*t)
            stored_midpoint = net_volume + (1-feed)/(2*n)
            p_ret = p0 + stored_midpoint / compliance
            inlet = p_ret - resistance * feed - inertance * slope
            mean_inlet += inlet / n
            net_volume += (1-feed) / n
            exact = (cos(2*pi*(i+1)/n)-1) / (2*pi)
            max_error = max(max_error, abs(exact - net_volume))
        assert abs(net_volume) < 1e-12
        exact_mean = p0 - 1 / (2*pi*compliance) - resistance
        assert abs(mean_inlet - exact_mean) < 2 * max_error / compliance
        errors.append(max_error)
    assert all(a/b > 3.9 for a, b in zip(errors, errors[1:]))
    print("Storage errors at 32 to 512 intervals:", errors)


class State(NamedTuple):
    ret: int
    gravity: int
    friction: int
    inertia: int
    valve_path: int
    lower: int
    ceiling: int
    downstream: int
    crack: int


def direct(trace, g):
    for x in trace:
        cap = x.ret + g - x.gravity - x.friction - x.inertia - x.valve_path
        if not x.lower <= cap <= x.ceiling or cap-x.downstream >= x.crack:
            return False
    return g >= 0


def bounds(trace):
    offset = [x.valve_path + x.gravity + x.friction + x.inertia - x.ret
              for x in trace]
    return (
        max(0, max(b + x.lower for b, x in zip(offset, trace))),
        min(b + x.ceiling for b, x in zip(offset, trace)),
        min(b + x.downstream + x.crack for b, x in zip(offset, trace)),
    )


def pressure_test():
    base = State(4, 0, 0, 0, 1, 3, 3, 3, 1)
    assert direct([base], 0)
    assert not direct([base._replace(crack=0)], 0)
    assert not direct([base._replace(inertia=1)], 0)
    assert direct([base._replace(inertia=1)], 1)
    assert direct([base._replace(gravity=1)], 1)
    assert not direct([base._replace(gravity=-1)], 0)
    # Separate instants can pass although no single addition works.
    early = base._replace(inertia=2)
    assert direct([early], 2) and not direct([early, base], 2)
    assert bounds([early, base]) == (2, 0, 1)
    rng = Random(237)
    count = 0
    for _ in range(10000):
        r = rng.randint
        trace = [State(r(0, 12), r(-3, 3), r(0, 6), r(-5, 5), r(0, 5),
                       r(-3, 5), r(6, 15), r(4, 15), r(0, 4))
                 for _ in range(rng.choice([1, 2, 4, 8]))]
        need, high, opening = bounds(trace)
        assert direct(trace, need) == (need <= high and need < opening)
        for g in (0, -1, need, need-1, need+1, high, opening, r(0, 15)):
            assert direct(trace, g) == (need <= g <= high and g < opening)
            count += 1
    print(f"{count:,} comparisons on 10,000 synthetic pressure traces passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions.")
    quintic_test()
    storage_test()
    pressure_test()
