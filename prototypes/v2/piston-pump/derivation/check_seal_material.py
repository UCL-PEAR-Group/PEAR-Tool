"""Verify Section 2.50. Run python check_seal_material.py (standard library).

Other than the previously cited screw, motor and Shore sensitivity inputs,
all numbers represent synthetic tests in a consistent dimensionless system.
Nothing in this script chooses a compound, a lubricant or a hardware setting.
"""
from itertools import product
from math import cos, cosh, exp, fsum, isclose, log1p, pi, sinh
from random import Random


def close(x, y, tol=1e-9):
    assert isclose(x, y, rel_tol=tol, abs_tol=tol), (x, y)


def material():
    def modulus(ha):
        assert 20 < ha < 80
        return 10 ** (.0235*ha - .6403)

    for ha in range(21, 75):
        close(modulus(ha+5) / modulus(ha), 1.3106900423660768)
    rng = Random(250)
    for _ in range(1000):
        G, lam, dt = rng.uniform(.1, 5), rng.uniform(.5, 1), 1e-5
        def psi(x):
            return G*(x*x + 2/x - 3) / 2

        force = G*(1/lam**2 - lam)
        close((psi(lam-dt)-psi(lam+dt))/(2*dt), force, 1e-8)
        close(force*lam, G*(1/lam - lam**2))
        scale, mu, k = rng.uniform(.01, 5), rng.random(), rng.random()
        close(k*(3*G)*mu, k*(3*G*scale)*(mu/scale))
        t, tau = rng.random(), rng.uniform(.05, 2)
        # Continued ageing at fixed compression. A reversal cannot reset t.
        close(exp(-t/tau)*exp(-dt/tau), exp(-(t+dt)/tau))
    print("PASS: hardness ratios, coupon force, rescaling and time continuity")


def split():
    # Midpoint quadrature of a fixed nonuniform load in the lab frame.
    a1, a2 = .20, .15
    def on_half(phi, n=16384):
        d = pi/n
        beta = ((j+.5)*d-pi/2 for j in range(n))
        return d/2 * fsum(cos(b)*(1+a1*cos(phi+b)+a2*cos(2*(phi+b))) for b in beta)

    readings = []
    for j in range(4):
        phi = j*pi/2
        h = on_half(phi)
        close(h, 1+pi*a1*cos(phi)/4+a2*cos(2*phi)/3, 3e-9)
        readings.append(h)
    close(fsum(readings)/4, 1, 3e-9)
    print(f"PASS: one orientation {100*(readings[0]-1):.4f}% high, four mean {sum(readings)/4:.9f}")


def analytic(a, h, w, eta, v, dp, ar, rear):
    """Signed force, lab-frame gap flow, dissipation and conductance."""
    R = a+h
    L = log1p(h/a)
    M = h*(2*a+h)/(2*L)
    B = 2*pi*eta*w/L
    if L < .01:
        factor = L**2*(1/3 + L**2*(1/30 + L**2*(1/840 + L**2/45360)))
    else:
        factor = cosh(L)-sinh(L)/L
    C = pi/(8*eta*w)*4*a*a*R*R*sinh(L)*factor
    assert C > 0 and a*a < M < R*R
    F = B*v + pi*M*dp + ar*rear
    Q = pi*(M-a*a)*v - C*dp
    qc = pi*a*a*v + Q
    qr = qc-ar*v
    loss = B*v*v + C*dp**2
    close(loss, F*v - ((dp+rear)*qc - rear*qr))
    return F, Q, loss, C


def grid(a, h, w, eta, v, dp, ar, rear, n):
    """Independent radial finite-volume balance and no-slip wall values.

    Eliminate the interior velocities by tridiagonal forward/back substitution.
    A one-sided quadratic derivative gives the traction at the piston.
    """
    dr = h/n
    r = [a+j*dr for j in range(n+1)]
    u = [v]+[0.]*n
    upper, rhs = [0.], [v]
    for j in range(1, n):
        left, right = r[j]-dr/2, r[j]+dr/2
        diag = -2*r[j]-left*upper[-1]
        upper.append(right/diag)
        rhs.append((r[j]*dr*dr*dp/(eta*w)-left*rhs[-1])/diag)
    for j in range(n-1, 0, -1):
        u[j] = rhs[j]-upper[j]*u[j+1]
    deriv = (-3*v+4*u[1]-u[2])/(2*dr)
    force = pi*a*a*dp+ar*rear-2*pi*a*w*eta*deriv
    flux = 2*pi*dr*(.5*a*v+fsum(x*y for x, y in zip(r[1:-1],u[1:-1])))
    loss = 2*pi*eta*w/dr*fsum((r[j]+dr/2)*(u[j+1]-u[j])**2 for j in range(n))
    return force, flux, loss


def annulus():
    # Compare the velocity solver with the integrated identities.
    errors = []
    samples = list(product((.04, .18, .4), (-.7, 0., .3), (-2., 0., 1.), (-.4, .5)))
    for n in (16, 32, 64, 128, 256, 512):
        err = 0.
        for h, v, dp, rear in samples:
            args = (1., h, 1.3, .72, v, dp, .13, rear)
            exact = analytic(*args)
            solved = grid(*args, n)
            err = max(err, max(abs(x-y)/max(1., abs(x)) for x, y in zip(exact, solved)))
        errors.append(err)
        print(f"grid {n:3d} max scaled error {err:.5g}")
    assert all(3.7 < old/new < 4.3 for old, new in zip(errors, errors[1:]))
    for k in range(2, 9):
        h = 10**(-k)
        F, Q, loss, C = analytic(1., h, 1., 1., 0., 1., 0., 0.)
        assert Q < 0 and F < pi*(1+h)**2 and loss > 0
        assert abs(C/(pi*h**3/6)-1) < h
    print(f"PASS: {len(samples)} combinations per grid and seven thin gaps")


def sensors():
    kz = .012/(2*pi)
    df = pi*.030**2*133.3224
    di = df*kz/.090
    assert round(df, 3) == .377 and round(di*1000, 2) == 8.
    close(.090/kz*di-df, 0.)
    print(f"PASS: 1 mmHg corresponds to {df:.6f} N or {di*1000:.6f} mA")


if __name__ == "__main__":
    material()
    split()
    annulus()
    sensors()
