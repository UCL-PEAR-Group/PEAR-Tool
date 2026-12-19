"""Arithmetic checks for PEAR Section 2.41. Run with Python 3, without -O.

These are dimensionless synthetic test fixtures, except for the explicit
reference times. They check the equations, not the physical pump.
"""
from fractions import Fraction as F
from math import acos, cos, exp, isclose, pi, sin, sqrt
from random import Random


def static_checks(rng, repeats=5000):
    """Compare independent geometry and force checks to the flow law."""
    for _ in range(repeats):
        cd = rng.uniform(.2, .95)
        rho, q, stop, area, ceiling = [rng.uniform(.1, 5) for _ in range(5)]
        geometric = q*sqrt(rho/(2*ceiling))/cd
        size = max(sqrt(4*geometric/pi), geometric/(pi*stop))
        for scale in (.99, 1, 1.01):
            d = scale*size
            opening = min(pi*d*stop, pi*d*d/4)
            capacity = cd*opening*sqrt(2*ceiling/rho)
            if scale == 1:
                assert isclose(capacity, q)
            else:
                assert (capacity > q) == (scale > 1)

        # Make the geometry non-limiting to isolate the stiffness bounds.
        d = 1.2*size
        h = geometric/(pi*d)
        load = area*ceiling
        preload = rng.random()*.95*load
        compression = rng.uniform(0, 3)
        limits = ((load-preload)/h, load/(compression+h))
        for fixed_compression, limit in enumerate(limits):
            for scale in (.99, 1, 1.01):
                k = scale*limit
                f0 = k*compression if fixed_compression else preload
                lift = min(stop, max(0, (load-f0)/k))
                flow = cd*min(pi*d*lift, pi*d*d/4)*sqrt(2*ceiling/rho)
                if scale == 1:
                    assert isclose(flow, q)
                else:
                    assert (flow > q) == (scale < 1)
    print(f"{repeats} seat and spring cases passed, both preload conventions.")


def interval_checks(rng, repeats=5000):
    """Use exact squared flow for a prescribed conducting pressure.

    Common positive flow factors are cancelled. Each fixture has one
    geometrical limit and a monotone, saturated spring response.
    """
    total = excluded = accepted = 0
    for _ in range(repeats):
        af, hg, k = [rng.randint(1, 9) for _ in range(3)]
        f0 = rng.randint(0, 8)

        def flow2(p):
            return p*min(hg, max(0, F(af*p-f0, k)))**2

        p = F(f0, af) + F(rng.randint(1, 20), 3)
        target = flow2(p)
        assert target > 0
        for low, high, sep in [(p, p+1, 0), (0, p, 0), (0, p+1, p),
                               tuple(rng.randint(0, 12) for _ in range(3))]:
            original = low <= p <= high and p > sep
            screened = flow2(low) <= target <= flow2(high) and flow2(sep) < target
            assert screened == original
            total += 1
            excluded += sep == p and low <= p <= high
            accepted += original and p in (low, high)
    print(f"{total} interval tests including {excluded} excluded and "
          f"{accepted} accepted boundary ties.")


def timing_checks():
    """Check the rising roots by direct substitution and the four table rows."""
    for n in range(1, 10001):
        f = n/10000
        u = (1-sqrt(1-sqrt(f)))/2
        assert 0 < u <= .5
        assert isclose(30*u*u*(1-u)**2 / (15/8), f, rel_tol=1e-12)
    for f, elapsed, travel, ms in ((4/9, 21.13, 6.70, 28.18),
                                   (.5, 22.94, 8.30, 30.59),
                                   (.9, 38.67, 29.48, 51.56),
                                   (1, 50., 50., 66.67)):
        u = (1-sqrt(1-sqrt(f)))/2
        g = 10*u**3-15*u**4+6*u**5
        row = (100*u, 100*g, 1000*.4*(60/180)*u)
        assert all(round(a, 2) == b for a, b in zip(row, (elapsed, travel, ms)))
    for rate in (40, 60, 80, 180):
        for systole in (.4, .5, .6):
            windows = [60*systole/rate, 60*(1-systole)/rate]
            assert isclose(sum(windows), 60/rate)
            for duration in windows:
                # Invert the time-dependent reference for both I1 and O1.
                demand = 7*(60/rate)/duration
                half_time = duration*(1-sqrt(1-sqrt(.5)))/2
                u = half_time/duration
                assert isclose(demand*30*u**2*(1-u)**2, .5*demand*15/8)
    print("10,000 rising roots, three timing splits and all four deadline rows passed.")


def dynamics_checks(rng, repeats=5000):
    """Compare first arrival with exact undamped and damped step responses.

    Dimensionless response is in units of F*/k. Use dimensionless time
    sqrt(k/m)*t, restricted to the monotone first rise of each step.
    """
    for _ in range(repeats):
        mass, k, force = [rng.uniform(.1, 5) for _ in range(3)]
        ratio = rng.uniform(.001, 1.999)
        target = ratio*force/k
        tau = sqrt(mass/k)*acos(1-k*target/force)
        angle = tau*sqrt(k/mass)
        assert isclose(force/k*(1-cos(angle)), target, rel_tol=1e-12)
        assert isclose(k*(tau/acos(1-ratio))**2, mass, rel_tol=1e-12)
        assert isclose(k*(.5*tau/acos(1-ratio))**2, mass/4, rel_tol=1e-12)
        zeta = rng.uniform(.05, .95)
        w = sqrt(1-zeta*zeta)
        damped = 1-exp(-zeta*angle)*(cos(w*angle)+zeta/w*sin(w*angle))
        assert 0 < damped < ratio
    assert isclose(acos(-1), pi)  # first turning point at twice static lift
    eps = 1e-6
    assert isclose(acos(1-eps)/sqrt(2*eps), 1, rel_tol=1e-6)
    # Unit ramp under unit mass and stiffness, no damping: h = t - sin(t).
    errors = [abs((t-sin(t))/(t**3/6)-1) for t in (.1, .05, .025)]
    assert errors[2] < errors[1] < errors[0]
    assert 3.99 < errors[0]/errors[1] < 4.01
    print(f"{repeats} step-response and mass cases, weak-spring and ramp limits passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions. Run without -O.")
    rng = Random(241)
    static_checks(rng)
    interval_checks(rng)
    timing_checks()
    dynamics_checks(rng)
