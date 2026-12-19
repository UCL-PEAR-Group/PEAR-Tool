"""Section 2.51. Reproduce the arithmetic checks with standard Python 3.

All quantities are synthetic and dimensionless in a consistent unit system.
These are verification cases only. They supply no engineering inputs for PEAR.
"""
from itertools import product
from math import copysign, isclose
from random import Random


def compare(actual, expected):
    assert isclose(actual, expected, rel_tol=2e-11, abs_tol=2e-11), (actual, expected)


def fit_checks(rng, count):
    """Intersect actual rod positions with the seal envelope (F2.587–593)."""
    pick = rng.uniform
    signs = (-1, 1)
    feasible = interior = 0
    for case in range(count):
        d0, td, tb, tg = pick(8, 14), pick(0.001, 0.015), pick(0, 0.01), pick(0, 0.03)
        b0 = d0 + td + tb + 2 * pick(0.001, 0.03)
        g0 = d0 + 2 * pick(0.76, 0.94)
        dm, dp, bp = d0 - td, d0 + td, b0 + tb
        cm, cp = pick(0.95, 1), pick(1, 1.05)
        sl, su = 0.04, 0.28
        u = pick(0, 0.01)
        a_over_l = 0 if case % 4 == 0 else pick(0.01, 1.5)
        kappa = 1 + 2 * a_over_l
        # Extrapolate the straight line through both guide endpoints. One shared
        # diameter, seven binary factors, 128 corners per geometry.
        low, high = float("inf"), -float("inf")
        for d, b, g, c, left, right, datum in product(
            (dm, dp), (b0 - tb, bp), (g0 - tg, g0 + tg), (cm, cp), signs, signs, signs
        ):
            play = (b - d) / 2
            y0, y1 = left * play, right * play
            local = (g - d) / 2 + y1 + (y1 - y0) * a_over_l + datum * u
            assert local > 0
            squeeze = 1 - local / c
            low, high = min(low, squeeze), max(high, squeeze)

        cmin, cmax = (b0 - tb - dp) / 2, (bp - dm) / 2
        e = u + kappa * cmax
        compare(low, 1 - ((g0 + tg - dm) / 2 + e) / cm)
        compare(high, 1 - ((g0 - tg - dm) / 2 - e) / cp)
        jl, ju = cp * (1 - su), cm * (1 - sl)
        gl, gu = dm + tg + 2 * (jl + e), dm - tg + 2 * (ju - e)
        assert (low >= sl and high <= su) == (gl <= g0 <= gu)
        feasible += gl <= g0 <= gu
        er = (ju - jl - tg) / 2
        assert (gl <= gu) == (e <= er)
        compare((gl + gu) / 2, dm + jl + ju)

        # Whole-travel envelope. Test the nominal range and its existence.
        paths = [(pick(0, 0.02), pick(0, 0.01), pick(1, 3)) for _ in range(3)]
        ep = pick(0.03, 0.19)
        free = max(b for b, _, _ in paths)
        lim = min((er - u) / kappa, min((ep - up) / kp for _, up, kp in paths))
        dl = b0 + tb + td - 2 * lim
        du = b0 - tb - td - 2 * free
        direct = gl <= gu and all(b <= cmin and up + kp * cmax <= ep
                                  for b, up, kp in paths)
        assert direct == (dl <= d0 <= du)
        assert (dl <= du) == (td + tb <= lim - free)

        # Place the change of active constraint below, inside or above the
        # interval. Choose points on a fixed grid for independent enumeration.
        j = (-8, rng.randrange(1, 64), 65)[case % 3]
        ec = u + kappa * (bp - (dm + (dp - dm) * j / 64)) / 2
        assert ec >= 0
        crossover = min(dp, max(dm, bp - 2 * (ec - u) / kappa))

        def spaces(d):
            y = min(ec, u + kappa * (bp - d) / 2)
            return (g0 - tg - d) / 2 - y, (g0 + tg - d) / 2 + y

        tight, loose = zip(*(spaces(dm + (dp - dm) * i / 64) for i in range(65)))
        compare(min(tight), spaces(crossover)[0])
        compare(max(loose), spaces(dm)[1])
        if 0 < j < 64 and kappa > 1:
            assert min(tight) < min(tight[0], tight[-1])
            interior += 1

        # Endpoints of the polygon |d_guide - d_gland| <= variation.
        variation = pick(0, dp - dm)
        vertices = [(dm, dm), (dm, dm + variation), (dm + variation, dm),
                    (dp, dp), (dp, dp - variation), (dp - variation, dp)]
        smallest = min((g0 - tg - ds) / 2 - u - kappa * (bp - db) / 2
                       for db, ds in vertices)
        compare(smallest, (g0 - tg - dm) / 2 - e - variation / 2)
    assert 0 < feasible < count and interior > 0
    print(f"PASS {count} geometries, {128*count} independent corner evaluations")
    print(f"{feasible} inside the synthetic squeeze range, {interior} strict interior minima")


def guide_checks(rng, count):
    """Clearance, stroke span, statics and elastic contact (F2.594–601)."""
    pick = rng.uniform
    for case in range(count):
        length = pick(0.2, 2)
        delta = pick(-0.02, 0.02)
        slope = 0 if case % 5 == 0 else pick(-0.02, 0.02)
        reserve, cmin = pick(0, 0.01), pick(0.01, 0.04)
        cmax = cmin + pick(0, 0.02)
        edges = (-length / 2, length / 2)
        needed = max(abs(delta + slope * x) for x in edges) + reserve
        compare(needed, abs(delta) + abs(slope) * length / 2 + reserve)
        seats = [(length / 2 + pick(0, 1), pick(0.02, 0.18)) for _ in range(2)]
        lower = max(2 * abs(z) * cmax / budget for z, budget in seats)
        upper = (2 * (cmin - reserve - abs(delta)) / abs(slope) if slope
                 else (float("inf") if abs(delta) + reserve <= cmin else 0))
        fits = needed <= cmin and all(
            cmax * (1 + 2 * (abs(z) - length / 2) / length) <= budget
            for z, budget in seats)
        assert fits == (lower <= length <= upper)
        positions = [pick(-2, 2) for _ in range(6)]
        tracks = [edge - z for edge, z in product(edges, positions)]
        compare(max(tracks) - min(tracks), length + max(positions) - min(positions))

        # General distributions and two-end contacts including a pure couple.
        loads = [(pick(*edges), pick(-2, 2)) for _ in range(6)]
        force = sum(r for _, r in loads)
        moment = sum(x * r for x, r in loads)
        normal = sum(abs(r) for _, r in loads)
        if case % 7 == 0:
            force = 0
            normal += abs(sum(r for _, r in loads))  # balancing force at centre
        left, right = force / 2 - moment / length, force / 2 + moment / length
        compare(left + right, force)
        compare((right - left) * length / 2, moment)
        compare(abs(left) + abs(right), max(abs(force), 2 * abs(moment) / length))
        assert abs(left) + abs(right) <= normal + 1e-12
        p, a = pick(-2, 2), pick(0, 1)
        reaction = p * (length + a) / length   # moment about left plane
        compare(abs(reaction) + abs(p - reaction), abs(p) * (1 + 2 * a / length))

        # Simpson quadrature is exact for the product of two linear moments.
        ky, kt, ei = (pick(0.2, 3) for _ in range(3))
        x, y = (pick(0.1, 2) for _ in range(2))
        m, n = sorted((x, y))
        bend = m / (6 * ei) * (x * y + 4 * (x - m / 2) * (y - m / 2))
        compare(bend, m**2 * (3 * n - m) / (6 * ei))
        h = 1 / ky + x**2 / kt + x**3 / (3 * ei)
        free, spring = pick(-0.2, 0.2), pick(0.2, 10)
        if case % 8 == 0:
            free = cmin
        lo, hi = sorted((free, 0.0))
        for _ in range(60):
            offset = (lo + hi) / 2
            reaction = -spring * copysign(max(0, abs(offset) - cmin), offset)
            if offset - free - h * reaction < 0:
                lo = offset
            else:
                hi = offset
        compare(abs(reaction), max(0, abs(free) - cmin) / (h + 1 / spring))
        assert reaction * free <= 0
    print(f"PASS {count} path, reaction, beam and contact checks")


def observation_checks(rng, count):
    """Recover injected contributions from synthetic observations (F2.602–605)."""
    pick = rng.uniform
    for case in range(count):
        bias, guide, seal, cross, acc = (pick(-1, 1) for _ in range(5))
        if case % 2:
            cross = 0
        corrected = {}
        for g, s in product((0, 1), repeat=2):
            mass = pick(0.1, 5)
            sensor = mass * acc + bias + g * guide + s * seal + g * s * cross
            corrected[g, s] = sensor - mass * acc
        r00, r01, r10, r11 = (corrected[g, s] for g, s in product((0, 1), repeat=2))
        compare((r11 - r10) - (r01 - r00), cross)
        compare(r11 - r00, guide + seal + cross)

        ar, ac = pick(0.01, 0.4), pick(0.5, 1.2)
        px, pr, pc = (pick(1, 3) for _ in range(3))
        if case % 3 == 0:
            pc = pr
        if case % 3 == 1:
            pr = px
        sensor = mass * acc + r11 + pr * ar - px * ar
        compare(sensor - mass * acc - ar * (pr - px), r11)
        # Sum signed forces from cap face, annulus and exposed rod independently.
        fluid = -pc * ac + pr * (ac - ar) + px * ar
        sensor = mass * acc + r11 - fluid
        compare(sensor - mass * acc - ac * (pc - pr) - ar * (pr - px), r11)
        density, duration = pick(0.1, 2), pick(0.1, 10)
        rate, blank = pick(0, 1), pick(-0.2, 0.2)
        collected = density * rate * duration + blank
        compare((collected - blank) / (duration * density), rate)
    print(f"PASS {count} matched fixture, pump pressure and collection checks")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so the verification assertions are enabled")
    random = Random(251)
    fit_checks(random, 12000)
    guide_checks(random, 5000)
    observation_checks(random, 5000)
