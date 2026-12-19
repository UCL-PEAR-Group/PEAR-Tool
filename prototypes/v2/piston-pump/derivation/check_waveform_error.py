"""Arithmetic verification for PEAR 2.44. Run with Python 3 without -O.

All traces are dimensionless synthetic functions of time. No measurements
are fitted. The beat fractions and rates reproduce the stated comparisons.
"""
import cmath
from fractions import Fraction as F
from math import cos, isclose, pi, sqrt
from random import Random


def close(a, b, tol=2e-11):
    assert isclose(a, b, rel_tol=tol, abs_tol=tol), (a, b)


def rms2(x):
    return sum(t*t for t in x)/len(x)


def centre(x):
    avg = sum(x)/len(x)
    return [t-avg for t in x]


def check_metrics(rng):
    for _ in range(2000):
        n = rng.randint(2, 24)
        ref, obs = [[rng.uniform(-5, 5) for _ in range(2*n)] for _ in range(2)]
        err = [y-r for r, y in zip(ref, obs)]
        bias = sum(err)/len(err)
        close(rms2(err), bias**2+rms2(centre(err)))
        x, y = centre(ref), centre(obs)
        ratio = sqrt(rms2(y)/rms2(x))
        corr = sum(a*b for a, b in zip(x, y))/len(x)/sqrt(rms2(x)*rms2(y))
        close(rms2(centre(err))/rms2(x), (ratio-1)**2+2*ratio*(1-corr))
        common = [(a+b)/2 for a, b in zip(err[:n], err[n:])]
        alt = [(a-b)/2 for a, b in zip(err[:n], err[n:])]
        close(rms2(err), rms2(common)+rms2(alt))
    # Vanishing pulsation and exact cancellation of two equal opposite errors.
    assert rms2(centre([3, 3, 3])) == 0
    assert rms2([2, -2]) == 4 and rms2([(2-2)/2]) == 0
    # A common shift cancels in relative phase. Different shifts do not.
    for k in (1, 2):
        n = 128
        angles = [2*pi*i/n for i in range(n)]

        def coefficient(delay, offset):
            return sum(cos(k*(t-delay)+offset)*cmath.exp(-1j*k*t)
                       for t in angles)/n

        for shift in (0., .18, 1.4):
            for extra in (0., .21, -.37):
                p = coefficient(shift+extra, 3.09)
                q = coefficient(shift, 0.)
                phase = cmath.phase(p*q.conjugate())
                close(cmath.phase(cmath.exp(1j*(phase-3.09+k*extra))), 0.)
    print("2,000 RMS, amplitude and beat-pair identities plus phase checks passed.")


def pulse(t, s):
    u = (t % 1)/s
    return 30*u*u*(1-u)**2/s if u <= 1 else 0.


def overlap(d):
    if d >= 1:
        return 0.
    return 10/7*(1-d)**5*(1+5*d+9*d**2+5*d**3+d**4)


def relative_squared(s, lag):
    r = abs((lag+.5) % 1-.5)
    return 2*(10/7-overlap(r/s)-overlap((1-r)/s))/(10/7-s)


def integrate(fn, breaks):
    # Five Gauss-Legendre nodes integrate the degree-eight squared error
    # on each smooth piece. Work with the pulse directly, without C(d).
    a, b = (sqrt(5+v*2*sqrt(10/7))/3 for v in (-1, 1))
    wa, wb = ((322+v*13*sqrt(70))/900 for v in (1, -1))
    total = 0.
    for x1, x2 in zip(breaks, breaks[1:]):
        mid, r = (x1+x2)/2, (x2-x1)/2
        total += r*(128/225*fn(mid)+wa*(fn(mid-r*a)+fn(mid+r*a))
                    + wb*(fn(mid-r*b)+fn(mid+r*b)))
    return total


def check_delay(rng):
    rates = (40, 70, 100, 120, 180)
    rows = {0.4: ['0.680', '1.191', '1.701', '2.041', '3.062'],
            0.5: ['0.573', '1.003', '1.432', '1.719', '2.578'],
            0.6: ['0.505', '0.884', '1.263', '1.516', '2.274']}
    events = wrapped = 0
    for s, row in rows.items():
        scale = sqrt(120/(10-7*s))/s
        assert [f"{100*scale*h/60000:.3f}" for h in rates] == row
        ac = integrate(lambda t: (pulse(t, s)-1)**2, [0., s, 1.])
        close(ac, 10/(7*s)-1)
        close(integrate(lambda t: pulse(t, s), [0., s, 1.]), 1.)
        lags = [0., .5, s, 1-s, -1., 1., .01, -.01, 1e-5]
        lags += [rng.uniform(-2., 2.) for _ in range(1000)]
        for lag in lags:
            cuts = sorted({0., s, lag % 1, (lag+s) % 1, 1.})
            err2 = integrate(lambda t: (pulse(t, s)-pulse(t-lag, s))**2, cuts)
            direct = sqrt(err2/ac)
            close(direct**2, relative_squared(s, lag))
            r = abs((lag+.5) % 1-.5)
            assert direct <= scale*r+1e-11
            if lag == 1e-5:
                close(direct/lag, scale, 5e-9)
            events += 1
            wrapped += (1-r < s-1e-12)
    pct = [f"{100*sqrt(relative_squared(s, .01)):.2f}" for s in rows]
    assert pct == ["10.20", "8.59", "7.58"]
    assert wrapped > 0
    print(f"{events:,} periodic shift integrations passed, including {wrapped} "
          "with two overlaps. All 15 slopes and three 1% shifts passed.")
    # Independent sampled comparison on all splits, including cycle wrap.
    errors = []
    for n in (32, 64, 128, 256, 512, 1024):
        worst = 0.
        for s in rows:
            for lag in (.017, .079, .411, .465):
                err2 = rms2([pulse(i/n, s)-pulse(i/n-lag, s) for i in range(n)])
                worst = max(worst, abs(err2/(10/(7*s)-1)-relative_squared(s, lag)))
        errors.append(worst)
    assert errors[-1] < 1e-7 and errors[-1] < errors[0]/10000
    print(f"Maximum sampled error in D^2, 32 to 1,024 bins: "
          f"{errors[0]:.4g} to {errors[-1]:.4g}.")

def check_limits(rng):
    # Test exact finite sample bounds, both contiguous and split windows.
    for n in range(2, 30):
        for k in range(1, n):
            marked = set(rng.sample(range(n), k))
            h = [F(n if i in marked else 0) for i in range(n)]
            hc = centre(h)
            assert rms2(hc) == k*(n-k)
            for v in [hc, centre([F(rng.randrange(-5, 9)) for _ in h])]:
                volume = sum(v[i] for i in marked)
                assert volume == sum(q*r for q, r in zip(hc, v))/n
                assert volume**2 <= k*(n-k)*rms2(v)
                if v == hc:
                    assert volume**2 == k*(n-k)*rms2(v)
    for _ in range(4000):
        a, c, x = [F(rng.randrange(-10, 11)) for _ in range(3)]
        lim, u, b = F(rng.randrange(1, 21)), F(rng.randrange(4)), F(rng.randrange(4))
        ell = lim-u-b
        probes = [x]
        if c:
            lo, hi = sorted(((-ell-a)/c, (ell-a)/c))
            probes.extend([lo, hi, lo-1, hi+1])
        for t in probes:
            direct = max(abs(a+c*t+r) for r in (-b, b))+u <= lim
            interval = (ell >= 0 and lo <= t <= hi) if c else (abs(a) <= ell)
            assert direct == interval
            if abs(c*t) <= ell-abs(a):
                assert direct
    print("406 fixed-window bounds and 4,000 signed response cases passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use Python without -O to enable checks.")
    rng = Random(244)
    check_metrics(rng)
    check_delay(rng)
    check_limits(rng)
