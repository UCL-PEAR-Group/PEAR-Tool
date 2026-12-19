"""Independent arithmetic checks for PEAR Section 2.42. Run with Python 3.

Dimensionless synthetic fixtures. No duty, allowable lag, pressure,
spring or reverse-flow limit is assigned to the rig.
"""
from math import acos, cos, isclose, pi, sin, sqrt
from random import Random


def close(a, b):
    assert isclose(a, b, rel_tol=2e-8, abs_tol=2e-10), (a, b)


def simpson(fn, a, b, n=96):
    if b == a:
        return 0.
    dt = (b-a)/n
    return dt/3 * (fn(a) + fn(b) + sum(
        (4 if i % 2 else 2)*fn(a+dt*i) for i in range(1, n)))


def check_geometry(rng):
    """Compare cosine and clipped-volume formulas to energy quadratures.

    Substitute h = h0*(1-u**2) in the two descent integrals. This removes
    the zero initial speed singularity. Split exactly at the height cap.
    """
    clipped = 0
    for i in range(2000):
        h, mass, k, pressure, area, gamma0 = [rng.uniform(.2, 4) for _ in range(6)]
        cap = h*[1, .5, 1.5, rng.uniform(.02, 1.2)][i % 4]
        clipped += cap < h
        if i % 5 == 0:
            pressure = 0.
        fp, x = (rng.random(), 0.) if i % 2 else (0., rng.random())
        f = fp+area*pressure
        gamma = gamma0*sqrt(pressure)
        length, omega = x+f/k, sqrt(k/mass)
        angle = acos(length/(length+h))
        start = acos((cap+length)/(h+length)) if cap < h else 0.
        elapsed = angle/omega
        volume = gamma/omega*(cap*start+(h+length)*(sin(angle)-sin(start))
                              - length*(angle-start))
        speed = (h+length)*omega*sin(angle)
        close((h+length)*cos(angle)-length, 0.)
        close(mass*speed**2/2, f*h+k*h*(x+h/2))

        def dt_du(u):
            return sqrt(2*h*mass/(f+k*(x+h*(1-u*u/2))))

        def height(u):
            return min(cap, h*(1-u*u))

        split = sqrt(max(0., 1-cap/h))

        def integral(fn):
            return simpson(fn, 0, split)+simpson(fn, split, 1)

        close(elapsed, simpson(dt_du, 0, 1))
        close(volume, gamma*integral(lambda u: height(u)*dt_du(u)))
        j = 2*h/3*(1-max(0, 1-cap/h)**1.5)
        close(j, integral(height))
        # A_m(h) = a + b*h, with both contributions in the closing sign.
        a, b = rng.random(), rng.random()
        at_port = integral(lambda u: gamma*height(u)*dt_du(u)
                           + 2*h*u*(a+b*h*(1-u*u)))
        close(at_port, volume+a*h+b*h*h/2)
    print(f"2,000 time, volume, work and swept-flow checks passed, {clipped} capped.")


def check_bounds(rng):
    """Independent inverse tests. Set one limit exactly at a known k.

    Each non-binding limit has slack. The strict decrease is checked on
    both sides of k. Compare N and S to the known inverse, without using
    them to construct that inverse.
    """
    for i in range(6000):
        h, mass, k, cap = [rng.uniform(.3, 5) for _ in range(4)]
        if i % 3 == 0:
            f, x, gamma = 0., 0., 0.
        else:
            f, gamma = rng.uniform(.2, 5), rng.uniform(.2, 5)
            x = rng.random() if i % 3 == 1 else 0.

        def results(rate):
            ell = x + f/rate
            t = acos(ell/(ell+h))
            a = acos((ell+cap)/(ell+h)) if h > cap else 0.
            scale = sqrt(mass/rate)
            return (scale*t, gamma*scale*(cap*a+(ell+h)*(sin(t)-sin(a))
                                          - ell*(t-a)))

        t, volume = results(k)
        before, after = results(k*.999), results(k*1.001)
        assert before[0] > t > after[0]
        if gamma:
            assert before[1] > volume > after[1]
        else:
            close(volume, 0.)
            close(k, pi**2*mass/(4*t*t))

        time_binds = not gamma or i % 2 == 0
        tl, vl = (t, volume*1.5) if time_binds else (t*1.5, volume)
        j = 2*h/3*(1-max(0, 1-cap/h)**1.5)
        td = min(tl, vl/(gamma*j)) if gamma else tl
        deficit = max(0., 2*mass*h/td**2-f)
        necessary = deficit/(x+h)
        sufficient = deficit/(x+h/2)
        assert necessary <= k <= sufficient
        left, right = necessary, sufficient
        for _ in range(35):
            mid = (left+right)/2
            time_mid, vol_mid = results(mid)
            if time_mid <= tl and vol_mid <= vl:
                right = mid
            else:
                left = mid
        close((left+right)/2, k)
        if f > 0:
            t0 = sqrt(2*mass*h/f)
            assert t < t0 and volume < gamma*j*t0
            # With both limits looser than the zero-stiffness values,
            # the closing checks impose no positive lower limit.
            relaxed = min(1.1*t0, (1.2*gamma*j*t0)/(gamma*j))
            assert max(0., 2*mass*h/relaxed**2-f) == 0
    print("6,000 inverse checks passed for time, volume and spring-only limits.")


def check_limits():
    """Normalised curves and contact energy in Figure 46."""
    phase = pi/3
    time_ratio = phase/sqrt(2)
    volume_ratio = time_ratio*simpson(lambda u: 2*cos(phase*u)-1, 0, 1)/(2/3)
    close(volume_ratio, 3*(sqrt(3)-pi/3)/(2*sqrt(2)))
    close((2*sin(phase))**2/2, 1.5)
    assert [round(100*(1-r)) for r in (time_ratio, volume_ratio)] == [26, 27]
    # A mixture of signs cannot be split into reverse volumes first.
    gap, sweep = [2, -1, -2, 1], [-1, -1, 1, 1]
    port = [a+b for a, b in zip(gap, sweep)]
    pos = sum(max(x, 0) for x in port)
    neg = sum(max(-x, 0) for x in port)
    assert pos-neg == sum(port)
    assert neg != sum(max(-x, 0) for x in gap+sweep)
    # Convergence of a time integral with no circular-port cap.
    exact = 2*sin(phase)-phase
    errs = [abs(simpson(lambda z: 2*cos(z)-1, 0, phase, n)-exact)
            for n in (8, 16, 32, 64)]
    assert all(15.9 < a/b < 16.1 for a, b in zip(errs, errs[1:]))
    print("Figure 46, mixed signs and limiting checks passed. Simpson errors", errs)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions. Run without -O.")
    rng = Random(242)
    check_geometry(rng)
    check_bounds(rng)
    check_limits()
