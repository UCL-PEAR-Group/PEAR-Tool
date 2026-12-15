from math import pi, nan

import pytest
from pytest import approx

from cycle import Cylinder, Mode, motion, position_mm
from sizing import Geometry

pump = Cylinder(Geometry(60, 8), 50, 2, 3, 1, 2)


@pytest.mark.parametrize('mode', list(Mode))
def test_valve_order_and_direction(mode):
    wet = int(mode != Mode.SINGLE)
    for speed, expected in [(20, (0, wet, 1, 0)), (-20, (1, 0, 0, wet)), (0, (0, 0, 0, 0))]:
        f = pump.frame(mode, 30, speed)
        if mode == Mode.SERIES_ROD:
            expected = (expected[1], expected[0], expected[3], expected[2])
        assert f.valves == expected
        assert sum(f.valves) <= 2
        assert f.open_areas_mm2((10, 20, 30, 40)) == tuple(
            (i+1) * 10 * v for i, v in enumerate(expected))
        i1, i2, o1, o2 = f.ports_ml_s
        cap, rod = o1 - i1, o2 - i2
        if mode == Mode.SERIES_ROD:
            cap, rod = rod, cap
        assert cap == approx(pump.geometry.cap_mm2 * speed / 1000)
        assert rod == approx(-wet * pump.geometry.annulus_mm2 * speed / 1000)
        series = mode in (Mode.SERIES, Mode.SERIES_ROD)
        assert f.circuit_demand_ml_s == (o2 if series else o1 + o2)
        assert f.transfer_residual_ml_s == (o1 - i2 if series else 0)


def test_dead_centres_and_exposed_areas():
    b = pump.frame(Mode.SERIES, 0, 0)
    t = pump.frame(Mode.SERIES, 50, 0)
    assert b.lengths_mm == (52, 3)
    assert t.lengths_mm == (2, 53)
    assert b.barrel_mm2 == approx((pi*60*52, pi*60*3))
    assert t.exposed_rod_mm2 == approx(pi*8*53)
    assert t.volumes_ml[0] == approx(1 + 2*900*pi/1000)
    assert b.volumes_ml[1] == approx(2 + 3*884*pi/1000)
    assert sum(b.volumes_ml)-sum(t.volumes_ml) == approx(0.8*pi)
    assert pump.transfer_excess_ml == approx(0.8*pi)


def test_carriage_calibration_in_either_direction():
    assert position_mm(60, 60, 10, 50) == 0
    assert position_mm(10, 60, 10, 50) == 50
    assert position_mm(40, 60, 10, 50) == approx(20)
    assert position_mm(40, 10, 60, 50) == approx(30)


def test_zero_rod_limit():
    cyl = Cylinder(Geometry(60, 0), 50, 2, 3)
    assert cyl.transfer_excess_ml == 0
    assert cyl.frame(Mode.SERIES, 20, 50).transfer_residual_ml_s == 0


@pytest.mark.parametrize("a", [.25, .4, .5, .65])
def test_motion_and_integrated_residual(a):
    assert motion(0, 50, 60, a) == (0, 0)
    assert motion(a, 50, 60, a) == (50, 0)
    assert motion(1, 50, 60, a) == (0, 0)
    assert motion(a/2, 50, 60, a)[0] == approx(25)
    assert motion((1+a)/2, 50, 60, a)[0] == approx(25)
    def integrals(n):
        frames = [pump.frame(Mode.SERIES, *motion(i/n, 50, 60, a)) for i in range(n)]
        return (sum(f.transfer_residual_ml_s for f in frames)/n,
                sum(f.circuit_demand_ml_s for f in frames)/n)
    coarse, fine = integrals(100), integrals(1000)
    assert abs(fine[0] - pump.transfer_excess_ml) < abs(coarse[0] - pump.transfer_excess_ml)
    assert fine[0] == approx(pump.transfer_excess_ml, rel=1e-8)
    assert fine[1] == approx(884*pi*50/1000, rel=1e-8)


@pytest.mark.parametrize("case", [
    lambda: position_mm(3, 1, 1, 5), lambda: position_mm(5, 1, 4, 10),
    lambda: motion(1, 20, 40, 1), lambda: motion(1, 20, 0, .4),
    lambda: Cylinder(Geometry(60, 8), 10, -1, 1),
    lambda: pump.frame(Mode.SERIES, 51, 5), lambda: pump.frame(Mode.SINGLE, 5, nan),
    lambda: pump.frame(Mode.SINGLE, 5, 1).open_areas_mm2((0, 1, 2, -2)),
])
def test_invalid_inputs(case):
    with pytest.raises(ValueError):
        case()


def test_rod_feeds_cap_is_deficit_on_return():
    f = pump.frame(Mode.SERIES_ROD, 12, -50)
    assert f.valves == (0, 1, 1, 0)
    assert f.ports_ml_s == approx((0, 45*pi, 44.2*pi, 0))
    assert f.transfer_residual_ml_s == approx(-0.8*pi)
    assert pump.transfer_balance_ml(Mode.SERIES_ROD) == approx(-0.8*pi)
    assert pump.transfer_balance_ml(Mode.SERIES) == approx(0.8*pi)
    assert pump.frame(Mode.SERIES_ROD, 12, 50).transfer_residual_ml_s == 0
    with pytest.raises(ValueError):
        pump.transfer_balance_ml(Mode.PARALLEL)


@pytest.mark.parametrize("rate", [40, 70, 180])
def test_time_integral_with_reversed_stage_order(rate):
    dt = 60 / rate / 1000
    total = sum(pump.frame(Mode.SERIES_ROD, *motion(i*dt, 50, rate, .4))
                .transfer_residual_ml_s * dt for i in range(1000))
    assert total == approx(-0.8*pi, rel=1e-8)


def test_roundoff_at_reversals_across_cycles():
    period = 60 / 70
    for n in range(10):
        assert motion(n * period, 50, 70, .4) == (0, 0)
        assert motion((n + .4) * period, 50, 70, .4) == (50, 0)


def test_symbolic_geometry_and_thresholds():
    import examples as e
    from sympy import diff, simplify
    assert simplify(e.rod_first + e.cap_first) == 0
    assert simplify(e.deficit - (e.d/e.D)**2) == 0
    assert simplify(e.surplus - e.d**2/(e.D**2-e.d**2)) == 0
    assert simplify(e.deficit.subs(e.d, e.rod_max) - e.epsilon) == 0
    assert simplify(e.rate_of_total_volume + (e.A_c-e.A_r)*diff(e.x, e.t)) == 0
    assert simplify(diff(e.deficit, e.S)) == 0
    assert e.rod_first.subs(e.d, 0) == 0
    assert e.rod_first.subs(e.S, 0) == 0
    assert simplify(e.L_c + e.L_r - e.S - e.g_c - e.g_r) == 0


@pytest.mark.parametrize("mode", list(Mode))
def test_similarity(mode):
    from cycle import normalised_frame
    for phase in (0, .2, .4, .65, 1):
        n = normalised_frame(mode, pump.geometry.rod_mm/pump.geometry.bore_mm, phase, .4)
        x, v = motion(phase * 2, pump.stroke_mm, 30, .4)
        f = pump.frame(mode, x, v)
        sweep = pump.geometry.cap_mm2 * pump.stroke_mm / 1000
        assert n.valves == f.valves
        assert n.position == approx(x/pump.stroke_mm)
        assert n.residual == approx(2*f.transfer_residual_ml_s/sweep)
        assert n.delivery == approx(2*f.circuit_demand_ml_s/sweep)
        assert n.surfaces[0]+n.surfaces[1] == approx(1)
