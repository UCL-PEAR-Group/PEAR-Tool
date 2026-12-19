"""Arithmetic verification for Section 2.49, using the Python standard library.

Run python check_piston_seal.py. Quantities below are dimensionless synthetic
tests except the published normalised stress fits in check_curves(). No ring,
tolerance or constitutive coefficient for the rig is selected here.
"""
from itertools import product
from math import cos, fsum, hypot, isclose, pi, sin, sqrt
from random import Random


def close(a, b, eps=1e-10):
    assert isclose(a, b, rel_tol=eps, abs_tol=eps), (a, b)


def geometry(count=5000):
    pick = Random(249).uniform
    passes = 0
    for _ in range(count):
        d = pick(10, 40)       # bore, working dimensions scaled by section
        dt, gt = pick(0, .06), pick(0, .06)
        e = pick(0, .08)
        cl, ch = pick(.955, 1), pick(1, 1.045)
        sl, su = pick(.02, .12), pick(.15, .32)
        lo = d + dt + gt + 2*e - 2*cl*(1 - sl)
        hi = d - dt - gt - 2*e - 2*ch*(1 - su)
        g = d - 2*pick(.69, 1.0)
        # Independent corner enumeration. Displacing two circles adds the
        # full radial offset on one side and removes it on the other.
        corners = [1 - ((b - root)/2 + off)/c for b, root, off, c in
                   product((d-dt, d+dt), (g-gt, g+gt), (-e, e), (cl, ch))]
        ok = sl <= min(corners) and max(corners) <= su
        assert (lo <= g <= hi) == ok
        passes += ok
        # The loose and tight constraints saturate at opposite endpoints.
        close(1 - ((d+dt - (lo-gt))/2 + e)/cl, sl)
        close(1 - ((d-dt - (hi+gt))/2 - e)/ch, su)
        step = pick(.0001, .01)
        lo2 = d + dt + gt + 2*(e+step) - 2*cl*(1-sl)
        hi2 = d - dt - gt - 2*(e+step) - 2*ch*(1-su)
        close((hi2-lo2)-(hi-lo), -4*step)
        # The calculated intersection lies on the translated root circle.
        a = pick(-pi, pi)
        rho = e*cos(a) + sqrt((g/2)**2 - (e*sin(a))**2)
        close(hypot(rho*cos(a)-e, rho*sin(a)), g/2)
        assert (d-g)/2-e-1e-12 <= d/2-rho <= (d-g)/2+e+1e-12
    assert 0 < passes < count
    print(f"PASS: {count} geometry cases, {16*count} corners, {passes} feasible")


def check_curves():
    # Green and English, 1994, Eq. (10), Table I. Fractional radial squeeze.
    def fits(s):
        return (s*(3.4591+s*(-11.2857+21.7583*s)),
                s*(4.9363+s*(-32.3232+123.630*s)))

    u, r = fits(.096)
    close(u, .2473149401088)
    close(r, .28537410048)
    close(100*(r/u-1), 15.3889451055633)
    for i in range(1, 161):
        a, b = fits(i/1000)
        assert 0 < a < b
    print(f"PASS: normalised stress at 0.096: {u:.4f}, {r:.4f}")


def angular(e, n):
    # Exact gap, section c=1. Synthetic g(s)=s+s^2 and q_n(s)=2s+s^2
    # test the expansion for smooth, fully contacting conditions only.
    r, R = 5, 5.85
    axial, lateral, area = [], [], []
    for k in range(n):
        a = 2*pi*k/n
        rho = e*cos(a) + sqrt(r*r - (e*sin(a))**2)
        s = 1-(R-rho)
        assert s > 0
        axial.append(s+s*s)
        lateral.append(-(2*s+s*s)*cos(a))
        area.append((R*R-rho*rho)/2)
    close(fsum(area)*2*pi/n, pi*(R*R-r*r))
    return fsum(axial)/n, fsum(lateral)/n  # both divided by pi D


def check_offset():
    s0 = .15
    f0, x0 = angular(0, 128)
    close(f0, s0+s0**2)
    close(x0, 0)
    errors = []
    for e in (.08, .04, .02, .01):
        f, x = angular(e, 256)
        fr, xr = angular(-e, 256)
        close(fr, f)
        close(xr, -x)
        # Error after division by the predicted leading order term.
        errors.append((abs((f-f0)/e**2-(2-(1+2*s0)/5)/4),
                       abs(x/e+(2+2*s0)/2)))
    for a, b in zip(errors, errors[1:]):
        for prev, curr in zip(a, b):
            assert 3.98 < prev/curr < 4.02
    print("PASS: offset parity, area invariance and second-order convergence")


def check_split():
    # Integral of cos(theta) over one semi-circle is 2.
    errors = []
    for n in (32, 64, 128, 256, 512, 1024):
        h = pi/n
        sep = h*fsum(cos(-pi/2+(i+.5)*h) for i in range(n))
        errors.append(abs(sep-2))
    assert all(3.99 < x/y < 4.01 for x, y in zip(errors, errors[1:]))
    close(2*pi/sep, pi, eps=1e-6)
    print(f"PASS: split fixture quadrature error {errors[0]:.3g} to {errors[-1]:.3g}")


if __name__ == "__main__":
    geometry()
    check_curves()
    check_offset()
    check_split()
