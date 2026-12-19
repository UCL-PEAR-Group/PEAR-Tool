"""Numerical checks for PEAR Section 2.53. Python 3, standard library only.

Run python3 check_rod_joint.py from the derivation directory.
Normalise EI = length = 1, displacements by gap C. These are synthetic
checks and geometry examples, with no inferred hardware limits.
"""
from itertools import product
from math import asin, cos, fsum, hypot, isclose, pi, sin, sqrt, tan
from pathlib import Path
from random import Random


def close(a, b, tol=2.e-10):
    assert isclose(a, b, rel_tol=tol, abs_tol=tol), (a, b, tol)


def motion(u):
    return u**3*(10+u*(-15+6*u))


def contact_time(beta):
    assert 0 <= beta < 1
    lo, hi = 0., 1.
    for _ in range(60):
        mid = (lo + hi) / 2
        if motion(mid) < beta:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def geometry_and_reversal():
    # F2.637. Independent midpoint integration of remaining cross-section
    # with z=sin(t) on a unit disk. Integrate the two surviving caps.
    for rho in (0., .05, .3, .5, .9, .999, 1.):
        area = 1-2/pi*(asin(rho)+rho*sqrt(1-rho*rho))
        n = 16384
        dt = (pi/2-asin(rho))/n
        numerical = 4*dt/pi*fsum(sin((i+.5)*dt)**2 for i in range(n))
        close(area, numerical, 2.e-9)
        if rho == .3:
            close(area*16*pi, 31.357501195341293)
            print(f"Rod example: {100*area:.4f}% remaining, {area*16*pi:.4f} mm^2")
    close(.1/24*1e3, 4.166666666666667)
    # F2.643. Extreme relative positions lie at opposite sides of the bores.
    gaps = (.003, .005)
    positions = [i*gaps[0]/2+j*gaps[1]/2 for i, j in product((-1,1), repeat=2)]
    close(max(positions)-min(positions), sum(gaps))
    # F2.644. The displacement is also an integrated velocity law. Simpson
    # integration checks the inverse using only the derivative.
    for beta in (0., .0001, .001, .01, .25, .5, .99):
        u = contact_time(beta)
        n = 512
        t = [i*u/n for i in range(n+1)]
        v = [30*x*x*(1-x)**2 for x in t]
        close((v[0]+v[-1]+4*fsum(v[1::2])+2*fsum(v[2:-1:2]))*u/(3*n), beta)
        if beta in (.0001,.001,.01):
            print(f"{100*beta:.2f}% play => {100*u:.6f}% of moving time")
    close(motion(.05), .001158125)


def retention_and_fit(n=6000):
    rng = Random(253)
    pick = rng.uniform
    for _ in range(n):
        # F2.639. Distributed Coulomb patches satisfy the resultant bound.
        traction = []
        for i in range(8):
            cap, angle = pick(.01, 1), pick(-pi, pi)
            force = pick(0, cap)
            traction.append((force*cos(angle), force*sin(angle), cap))
        a, b, limit = map(fsum, zip(*traction))
        assert hypot(a,b) <= limit
        # F2.640-641. Solve spring equilibrium directly at both extremes.
        kb, ks, push, pull = [pick(.01, 4) for _ in range(4)]
        lam = kb/(kb+ks)
        ba, qa = [pick(.01, 8) for _ in range(2)]
        low = max(lam*push, (1-lam)*pull)
        high = min(ba-lam*pull, qa-(1-lam)*push)
        for preload in (low*.99, low*1.01, (low+high)/2, high*1.01, pick(.01,8)):
            ok = True
            for f in (push, -pull):
                w = f/(kb+ks)
                bolt = preload-kb*w
                face = preload+ks*w
                close(face-bolt, f)
                ok &= (0 < bolt <= ba and 0 < face <= qa)
            assert ok == (low < preload <= high)
        # F2.645. At a fixed rotation the feasible translation is an interval.
        x, z = sorted([pick(.1,.45),pick(.55,1)])
        e1, e2, angle = [pick(-2,2) for _ in range(3)]
        c1, c2, travel = [pick(0,1) for _ in range(3)]
        y1, y2 = e1+x*angle, e2+z*angle
        lo, hi = max(-travel,-c1-y1,-c2-y2), min(travel,c1-y1,c2-y2)
        # Check equivalent pairwise overlap condition for intervals.
        assert (lo <= hi) == (abs(y1) <= travel+c1 and abs(y2) <= travel+c2
                              and abs(y1-y2) <= c1+c2)
        # F2.646. Convex minimax vs independent ternary search.
        def error(phi):
            return max(abs(e1+x*phi),abs(e1+z*phi))
        lo, hi = -10, 10
        for _j in range(70):
            a, b = (2*lo+hi)/3, (lo+2*hi)/3
            if error(a) < error(b):
                hi = b
            else:
                lo = a
        close(error((lo+hi)/2), abs(e1)*(z-x)/(x+z), 2.e-10)
    print(n, "synthetic traction, preload, alignment and swivel cases passed")


def threshold(p):
    assert 0 <= p < pi*pi/4
    return sqrt(p)*tan(sqrt(p))


def arm(x, p):
    if p == 0:
        return x
    b = sqrt(p)
    return (sin(b)-sin(b*(1-x)))/(b*cos(b))


def clamped(x, z, p):
    a, w = sorted([x,z])
    if p == 0:
        return a*a*(3*w-a)/6
    # Used away from the cancellation-prone near-zero branch.
    b = sqrt(p)
    return (arm(a,p)-a-(1-cos(b*a))*sin(b*(1-w))/(b*cos(b)))/p


def flex(x, z, p, r):
    assert r > threshold(p)
    return clamped(x,z,p) + arm(x,p)*arm(z,p)/(r-threshold(p))


def mesh_column(n, x, z, p, r):
    """F2.649-650 cross-check using continuous piecewise linear slope.

    Weak form integral theta' psi' - p theta psi plus r theta(0) psi(0).
    Unit point force at z has load integral psi over [0,z]; the measured
    displacement at x is the slope integral over [0,x]. Stations are nodes.
    No analytic trigonometric flexibilities enter this tridiagonal solve.
    """
    h = 1/n
    ix, iz = round(x*n), round(z*n)
    close(ix*h, x)
    close(iz*h, z)
    half = 1/h-p*h/3
    diag = [half+r]+[2*half]*(n-1)+[half]
    off = -1/h-p*h/6
    rhs = [0.]*(n+1)
    for i in range(iz):
        rhs[i] += h/2
        rhs[i+1] += h/2
    for i in range(1,n+1):
        mult = off/diag[i-1]
        diag[i] -= mult*off
        rhs[i] -= mult*rhs[i-1]
    assert min(diag) > 0
    theta = [0.]*(n+1)
    theta[-1] = rhs[-1]/diag[-1]
    for i in reversed(range(n)):
        theta[i] = (rhs[i]-off*theta[i+1])/diag[i]
    return h*fsum(theta[i]+theta[i+1] for i in range(ix))/2


def mesh_checks():
    previous = float("inf")
    for n in (16,32,64,128,256,512):
        errors = []
        for p, r, x, z in product((0., .25, 1., 1.44), (4., 8., 20.),
                                   (.25,.5,.75,1.), (.25,.5,.75,1.)):
            ref = flex(x,z,p,r)
            numerical = mesh_column(n,x,z,p,r)
            errors.append(abs(numerical/ref-1))
            close(ref, flex(z,x,p,r))
            if p and x == z == 1.:
                close(clamped(x,z,p), (tan(sqrt(p))/sqrt(p)-1)/p)
        worst = max(errors)
        print(f"{n:3d} elements: {len(errors)} comparisons, max rel. error {worst:.6g}")
        assert worst < previous/3.8
        previous = worst
    assert previous < 2.e-5


def solve_contacts(e, h, kg=50.):
    """Enumerate the nine side choices in F2.653. Physical gaps equal 1."""
    a, b, d = h[0][0]+1/kg, h[0][1], h[1][1]+1/kg
    assert a*d > b*b
    sols = []
    for s, t in product((-1, 0, 1), repeat=2):
        u, v = s-e[0], t-e[1]
        if s and t:
            r = ((u*d-v*b)/(a*d-b*b), (v*a-u*b)/(a*d-b*b))
        else:
            r = (u/a if s else 0., v/d if t else 0.)
        y = [ei+hi[0]*r[0]+hi[1]*r[1] for ei,hi in zip(e,h)]
        if all((si*ri <= 1.e-10 if si else abs(yi) <= 1+1.e-10)
               for si,ri,yi in zip((s,t), r, y)):
            for ri, yi in zip(r,y):
                # Substitute into original independent force-displacement law.
                close(ri, -kg*(max(0.,yi-1)+min(0.,yi+1)))
            sols.append((r,y))
    assert sols
    for other in sols[1:]:
        for ri, rj in zip(other[0], sols[0][0]):
            close(ri,rj)
    return sols[0]


def guide_checks():
    x = (.5, .75)
    p, target, kg = 1., 1.44, 50.
    def matrix(r):
        return [[flex(xi,xj,p,r) for xj in x] for xi in x]

    lo = threshold(target)
    added = 1/6 - clamped(x[0], x[0], p) - 1/kg
    hi = threshold(p) + arm(x[0],p)**2/added
    print(f"Stiffness interval, open on left: ({lo:.9f}, {hi:.9f}]")
    assert round(lo,5) == 3.08658 and round(hi,5) == 6.82671
    # The free far-edge position after solving for R1 is fractional linear
    # in r - K(P). Its denominator is positive, so check both endpoints.
    for r in (lo,hi):
        h = matrix(r)
        yfar = 2-h[1][0]/(h[0][0]+1/kg)
        assert abs(yfar)<1
        print(f"Far offset at r={r:.6f}: {yfar:.6f} gap units")
    for e, r, ref in (((2,2),4.,(-3.770,0.)), ((2,2),8.,(-6.616,0.)),
                      ((2,-2),4.,(-48.304,28.423)), ((0.,.5),4.,(0.,0.))):
        reactions, positions = solve_contacts(e,matrix(r))
        print("Guide example", e, r, reactions, positions)
        assert tuple(round(q,3) for q in reactions) == ref
        hmesh = [[mesh_column(512,xi,xj,p,r) for xj in x] for xi in x]
        for a, b in zip(solve_contacts(e,hmesh)[0], reactions):
            close(a,b,2.e-5)
    # Check the actual printed figure data, including the open/closed points.
    tex = Path(__file__).with_name("rod-joint.tex").read_text(encoding="utf8")
    for pct, beta in (("2.17821",.0001),("4.75519",.001),("10.56398",.01)):
        assert pct in tex
        close(float(pct), 100*contact_time(beta), 5.e-6)
    assert "domain=3.08658:14,samples=81" in tex
    assert ".08145494+.4490064/(\\x-1.557408)" in tex
    for i in range(81):
        r = 3.08658+(14.-3.08658)*i/80
        reactions, _ = solve_contacts((2.,2.),matrix(r))
        plotted = 1/(.08145494+.4490064/(r-1.557408))
        close(plotted,-reactions[0],2.e-6)
        close(reactions[1],0.)
    assert "3.08658,2.66609" in tex
    close(2.66609,-solve_contacts((2.,2.),matrix(lo))[0][0],5.e-6)
    close(6.,-solve_contacts((2.,2.),matrix(hi))[0][0])
    print("Plot checks passed for both endpoints, 81 curve samples and 3 timing bars.")
    rng = Random(2531)
    for _ in range(6000):
        r = rng.uniform(3.1, 50)
        offsets = tuple(rng.uniform(-3,3) for _i in (0,1))
        reactions, _ = solve_contacts(offsets,matrix(r))
        neg, _ = solve_contacts(tuple(-y for y in offsets),matrix(r))
        for a,b in zip(reactions,neg):
            close(a,-b)
        interference = rng.uniform(0,2)
        permitted = rng.uniform(.2,25.)
        allowance = interference/permitted - clamped(.5,.5,p) - 1/kg
        actual = interference/(flex(.5,.5,p,r)+1/kg)
        upper_ok = allowance <= 0 or r <= threshold(p)+arm(.5,p)**2/allowance
        assert upper_ok == (actual <= permitted)
    print("6000 direct vs inverted one-edge limits and signed two-edge cases passed.")


if __name__ == "__main__":
    geometry_and_reversal()
    retention_and_fit()
    mesh_checks()
    guide_checks()

