"""Verify the analytical relations in PEAR Section 2.43 with Python 3.

Run without -O. Apart from the stated comparison duties on p. 158, all
inputs are dimensionless arithmetic fixtures. No valve limit is fitted.
"""
from fractions import Fraction as F
from math import isclose, pi, sin, sqrt
from random import Random


def check_mean_and_recovery(rng):
    # L/min, beats/min, beats per cycle, target mL and 2% shortfall (mL).
    for q, h, n, volume, shortfall in (
        (5, 70, 1, "71.43", "1.429"), (7, 40, 1, "175.00", "3.500"),
        (7, 180, 1, "38.89", "0.778"), (7, 180, 2, "77.78", "1.556"),
    ):
        target = F(1000*q*n, h)
        assert f"{float(target):.2f}" == volume
        assert f"{float(target/50):.3f}" == shortfall

    for j in range(4000):
        # Include exact lower and upper boundaries and exhausted uncertainty.
        period = F(rng.randrange(1, 12), rng.randrange(1, 8))
        q = F(rng.randrange(1, 60))
        target = q*period
        uncertainty = q*F(j % 6, 200)
        e = (q/50-uncertainty)*period
        forward = target*F(rng.randrange(90, 116), 100)
        reverse = (forward-target+e, forward-target-e, 0,
                   target*F(rng.randrange(16), 100))[j % 4]
        direct = reverse >= 0 and abs((forward-reverse)/period-q)+uncertainty <= q/50
        interval = e >= 0 and max(0, forward-target-e) <= reverse <= forward-target+e
        assert direct == interval

        # Test against overlap in stroke space, independently of the inverse.
        area = F(rng.randrange(1, 8))
        lo = F(rng.randrange(1, 10))
        hi = lo+rng.randrange(16)
        other, swept, gap = [F(rng.randrange(5)) for _ in range(3)]
        loss = other+swept+gap
        for margin in (F(0), e):
            possible = margin >= 0 and max(lo, (target-margin+loss)/area) <= min(
                hi, (target+margin+loss)/area)
            bounded = margin >= 0 and max(0, area*lo-target-margin) <= loss <= (
                area*hi-target+margin)
            assert possible == bounded
        assert (gap <= area*hi-target-other-swept) == ((target+loss)/area <= hi)
        assert ((target+loss)/area-target/area)/(target/area) == loss/target
    print("Four duty rows and 4,000 mean, travel and event-volume cases passed.")


def check_ports(rng):
    def split(trace):
        return sum(max(x, 0) for x in trace), sum(max(-x, 0) for x in trace)

    # Two simultaneous opposite signed flows can cancel at the common meter.
    assert split([5-3])[1] == 0 < split([-3])[1]
    for j in range(1500):
        stroke = rng.randrange(1, 10)
        ac, ar = rng.randrange(7, 12), rng.randrange(1, 7)
        # External faces in Modes I, II and III. The III transfer is internal.
        areas = [(ac,), (ac, ar), (ac,)][j % 3]
        traces = [[rng.randrange(-3, 8) for _ in range(12)] for _ in areas]
        forward, reverse = split([sum(z) for z in zip(*traces)])
        gross_gain, net_gain, loss = F(0), F(0), 0
        for a, trace in zip(areas, traces):
            f, r = split(trace)
            gross_gain += a*F(f, a*stroke)
            net_gain += a*F(f-r, a*stroke)
            loss += r
        assert reverse <= loss
        assert forward-reverse == gross_gain*stroke-loss == net_gain*stroke
        if len(areas) == 1:
            assert reverse == loss
    print("1,500 external branch balances and junction cancellation passed.")


def check_drive(rng):
    # Derivatives at the speed and acceleration extrema of the quintic.
    assert 30*(.5**2)*(1-.5)**2 == 15/8
    for sign in (-1, 1):
        u = (3-sign*sqrt(3))/6
        assert isclose(60*u*(1-u)*(1-2*u), sign*10/sqrt(3))
    for fraction in (F(2, 5), F(1, 2), F(3, 5)):
        def increments(rate, volume):
            duration = fraction*60/rate
            return volume/duration, volume/duration**2
        v, m = increments(60, F(1))
        assert increments(180, F(1)) == (3*v, 9*m)
        assert increments(180, F(1, 3)) == (v, 3*m)

    # Compare signed affine interval inversion with a direct sweep in stroke.
    for _ in range(1000):
        rows = [(rng.randrange(-10, 11), rng.randrange(-3, 4), -6, 8)
                for _ in range(3)]
        low, high = F(0), F(10)
        for b, slope, left, right in rows:
            if slope:
                x, y = sorted((F(left-b, slope), F(right-b, slope)))
                low, high = max(low, x), min(high, y)
            elif not left <= b <= right:
                high = F(-1)
        for s in [F(k, 2) for k in range(21)]+[low, high]:
            direct = 0 <= s <= 10 and all(l <= b+m*s <= r for b, m, l, r in rows)
            assert direct == (low <= s <= high)
    print("Motion peaks, rate scaling and 1,000 signed drive interval tests passed.")


def check_waveform(rng):
    # The two-window bound is sharp for constant error in each window.
    n = 24
    for k in range(1, n):
        err = [k-n]*k+[k]*(n-k)
        d = -sum(err[:k])
        assert sum(err) == 0
        assert d*d == F(sum(x*x for x in err), n)*k*(n-k)
        assert d == max(map(abs, err))*min(k, n-k)
    for j in range(3000):
        # Unit time bins. The negative set can contain several disjoint events.
        q = [-1, 1]+[rng.randrange(-5, 8) for _ in range(n-2)]
        ref = [rng.randrange(-6, 9) for _ in q]
        if j % 2:
            ref[1] += sum(q)-sum(ref)
        err = [a-b for a, b in zip(q, ref)]
        w = [i for i, v in enumerate(q) if v < 0]
        k, delta = len(w), sum(err)
        d = -sum(err[i] for i in w)
        assert d == -sum(q[i] for i in w)+sum(ref[i] for i in w)
        energy = sum(x*x for x in err)
        bound = F(d*d, k)+F((delta+d)**2, n-k)
        margin = abs(delta)+rng.randrange(3)
        relaxed = F(d*d, k)+F(max(0, abs(d)-margin)**2, n-k)
        assert energy >= bound >= relaxed
        if not delta:
            assert d*d <= F(energy, n)*k*(n-k)
            assert abs(d) <= max(map(abs, err))*min(k, n-k)

        # Compare the proposed local response test to direct squared errors.
        w_y = [rng.randrange(-2, 3) if j % 5 else 0 for _ in q]
        x, eps = rng.randrange(-9, 10), rng.randrange(1, 6)
        a = sum(v*v for v in w_y)
        b = 2*sum(e*v for e, v in zip(err, w_y))
        c = energy-n*eps**2
        residual = sum((e+x*v)**2 for e, v in zip(err, w_y))-n*eps**2
        assert a*x*x+b*x+c == residual
        if a == 0:
            assert residual == c
        else:
            assert (residual <= 0) == ((2*a*x+b)**2 <= b*b-4*a*c)
    # Cyclic trapezoidal integration of the negative part of a unit sine.
    errors = []
    for count in (64, 128, 256, 512, 1024):
        reverse = sum(max(0., -sin(2*pi*i/count)) for i in range(count))/count
        errors.append(abs(reverse-1/pi))
    assert all(3.99 < a/b < 4.01 for a, b in zip(errors, errors[1:]))
    print("23 equality cases, 3,000 signed waveform and sensitivity cases passed.")
    print(f"Sine reverse integral, 64 to 1024 samples, errors {errors[0]:.3g} to {errors[-1]:.3g}.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable arithmetic checks.")
    generator = Random(243)
    check_mean_and_recovery(generator)
    check_ports(generator)
    check_drive(generator)
    check_waveform(generator)
