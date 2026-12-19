"""Section 2.52 verification. Run with Python 3, no dependencies.

Synthetic values use consistent dimensionless units. No PEAR parameters
are inferred. Pinarbasi (2012), doi:10.2140/jomms.2012.7.485, Table 2,
middle group (one spring). The VIM numerical columns, to five decimal
places, are the comparison data. At r=10 the adjacent Exact entry reads
2.0517 in the accessible table. The two VIM entries agree with the
characteristic equation and the independent mesh limit instead.
"""
from math import cos, sin, tan, pi, sqrt, isclose
from random import Random
from itertools import product
from pathlib import Path
import re

VIM = {0.5: .42676, 1: .74017, 2: 1.15966, 4: 1.59919, 10: 2.04167, 20: 2.23840}


def check_close(s, t):
    assert isclose(s, t, abs_tol=1e-10, rel_tol=1e-10), (s, t)


def root(negative, lo=0., hi=pi/2):
    for _ in range(65):
        mid = (lo + hi) / 2
        if negative(mid):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def first(r):
    return root(lambda b: b * tan(b) < r)


def pivots(n, r, load):
    """Unit interval, linear slope elements, consistent mass K - load*M.

    Free ends in the slope field, with the base spring on the first DOF.
    A nonpositive LDL pivot identifies loads at or above the first root.
    """
    off = -n - load / (6*n)
    end = n - load / (3*n)
    diag = [end + r]
    for i in range(1, n+1):
        if diag[-1] <= 0:
            return None
        diag.append((1 if i == n else 2)*end - off**2/diag[-1])
    return (diag, off) if diag[-1] > 0 else None


def response(n, r, load):
    """Unit eccentricity imposes a tip moment equal to the axial load."""
    diag, off = pivots(n, r, load)
    slope = [0.] * (n+1)
    slope[-1] = load / diag[-1]
    for i in reversed(range(n)):
        slope[i] = -off * slope[i+1] / diag[i]
    tip = (sum(slope) - .5*(slope[0]+slope[-1])) / n
    return r*slope[0], tip


def beam_checks():
    for r, ref in VIM.items():
        assert abs(first(r)**2 - ref) < 5e-6
    print("PASS six one-spring comparisons with Table 2 numerical columns")
    print(f"r=10: first root squared {first(10)**2:.8f}, adjacent Exact entry 2.0517")
    print("elements | max relative errors in eigenvalue, joint moment, tip travel")
    previous = [1., 1., 1.]
    for n in (16, 32, 64, 128, 256):
        errors = [0., 0., 0.]
        for r in VIM:
            critical = first(r)**2
            assert pivots(n, r, 0.) and pivots(n, r, 4.) is None
            eig = root(lambda p: pivots(n, r, p) is not None, 0., 4.)
            errors[0] = max(errors[0], abs(eig / critical - 1))
            for fraction in (.05, .33, .75, .95):
                load = critical * fraction
                b = sqrt(load)
                denom = cos(b) - b/r*sin(b)
                moment, displacement = response(n, r, load)
                errors[1] = max(errors[1], abs(moment / (load/denom) - 1))
                errors[2] = max(errors[2], abs(displacement / (1/denom - 1) - 1))
        print(n, *(f"{e:.3g}" for e in errors))
        assert all(new < old for new, old in zip(errors, previous))
        previous = errors
    assert errors[0] < 3e-6 and max(errors[1:]) < 6e-5

    # Figure 64 has only calculated dimensionless samples. Reconstruct every
    # point by substituting the plotted diameter into the forward equation.
    source = Path(__file__).with_name("rod-sizing.tex").read_text(encoding="utf-8")
    block = source.split("plot coordinates {", 1)[1].split("};", 1)[0]
    points = re.findall(r"\(([\d.]+),([\d.]+)\)", block)
    assert len(points) == 100
    for index, (cx, cy) in enumerate(points):
        chi, ratio = float(cx), float(cy)
        check_close(index/100, chi)
        b = pi / (2 * ratio**2)
        assert abs(b / tan(b) - chi) < 3e-6
    print("PASS 100 figure samples and five meshes")


def linked_checks(count=12000):
    pick = Random(252).uniform
    pair_ok = stroke_ok = 0
    for i in range(count):
        # Critical diameter from inverse condition compared to forward solution.
        length, young, target = (pick(.25, 3.) for _ in range(3))
        chi = pick(.001, .999)
        spring = target * length / chi
        b = root(lambda t: t / tan(t) > chi)
        limit = (64*target*length**2/(pi*young*b*b))**.25
        for factor in (.98, 1., 1.02):
            ei = young*pi*(limit*factor)**4/64
            pcr = ei * first(spring*length/ei)**2 / length**2
            if factor == 1.:
                check_close(pcr, target)
            else:
                assert (pcr > target) == (factor > 1.)
            assert pcr < spring/length
        # Lateral force inversion, deflection and stress recovery.
        lateral, budget = pick(.1, 1), pick(.1, 2)
        total = budget + lateral*length**2/spring
        diam = (64*lateral*length**3/(3*pi*young*budget))**.25
        inertia = pi*diam**4/64
        check_close(lateral*(length**2/spring + length**3/(3*young*inertia)), total)
        check_close(2*inertia/diam, pi*diam**3/32)

        # Same material cut, computed from opposite free bodies. Include drag
        # of either sign, arbitrary acceleration, holds, ambient shifts and
        # two independent pressure states, including equal and vented cases.
        bore, frac = pick(1., 5.), pick(.03, .88)
        d = frac*bore
        ac, area = pi*bore**2/4, pi*d*d/4
        px, pr, pc = (pick(1., 3.) for _ in range(3))
        if i % 4 == 0:
            pr = px
        if i % 4 == 1:
            pc = pr
        p_load = ac*pc - (ac-area)*pr - area*px
        check_close(p_load - area*(pr-px), ac*(pc-pr))
        shift = pick(-2., 2.)
        check_close(p_load, ac*(pc+shift)-(ac-area)*(pr+shift)-area*(px+shift))
        acc = 0 if i % 7 == 0 else pick(-1., 1.)
        masses = [pick(.1, 2) for _ in range(3)]
        guide, gland, piston = (pick(-1., 1.) for _ in range(3))
        demands = [guide, gland]
        sensor = p_load + sum(masses)*acc + guide + gland + piston
        for cut in (0, 1, 2):
            left = sensor - sum(masses[:cut])*acc - sum(demands[:cut])
            right = p_load + piston + sum(masses[cut:])*acc + sum(demands[cut:])
            check_close(left, right)
            if cut < 2:
                jump = left - masses[cut]*acc - demands[cut]
                check_close(jump, p_load+piston+sum(masses[cut+1:])*acc+sum(demands[cut+1:]))
        # Independent pressure derivative by centred difference at fixed bore.
        delta_d = .001 * d
        def hydraulic(size):
            return ac*(pc-pr)+pi*size**2*(pr-px)/4
        check_close((hydraulic(d+delta_d)-hydraulic(d-delta_d))/(2*delta_d), pi*d*(pr-px)/2)

        # Stroke and unequal efficiency bounds. Each pair spans two beats.
        ec, er = pick(.5, 1.), pick(.5, 1.)
        sa, h, eps = pick(.3, 2.), pick(.1, 1.), pick(0, .45)
        vol = h*ac*sa
        stroke = 2*vol / (ec*ac + er*(ac-area))
        vc, vr = ec*ac*stroke, er*(ac-area)*stroke
        check_close((vc + vr)/2, vol)
        assert (stroke <= sa) == (frac**2 <= 1 - (2*h-ec)/er)
        stroke_ok += stroke <= sa
        k = (1-eps)/(1+eps)
        balanced = abs(vc-vr) <= eps*(vc+vr)
        assert balanced == (1-ec/(k*er) <= frac**2 <= 1-k*ec/er)
        pair_ok += balanced
        check_close(vc-vr, ac*stroke*(ec-er*(1-frac**2)))
        check_close(ac*stroke-(ac-area)*stroke, area*stroke)
        # Test endpoint shortening with an arbitrary carriage datum and offset.
        u0, u1, z0 = (pick(-.01, .01) for _ in range(3))
        z_b, z_t = z0+length-u0, z0+length+stroke-u1
        for a in (ac, ac-area):
            check_close(a*(z_t-z_b) - a*stroke, -a*(u1-u0))
        td, tb = pick(0., .02*d), pick(0., .02*bore)
        corners = [(di/bi)**2 for di,bi in product((d-td,d+td),(bore-tb,bore+tb))]
        check_close(min(corners), ((d-td)/(bore+tb))**2)
        check_close(max(corners), ((d+td)/(bore-tb))**2)
    assert 0 < pair_ok < count and 0 < stroke_ok < count
    print(f"PASS {count} synthetic diameter, load, stroke and transfer checks")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks")
    beam_checks()
    linked_checks()
