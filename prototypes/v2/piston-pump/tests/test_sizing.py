from math import inf, nan, pi

import pytest
from pytest import approx

from sizing import Geometry, Route, size

example = Geometry(60, 8)


def test_man_step_6_single_face():
    s = size(example, Route.CAP, cycles_min=40, flow_lpm=7, eta_cap=0.90)
    assert s.stroke_mm == approx(68.77, abs=0.005)
    assert s.internal_length_mm(10, 2.5, 2.5) == approx(83.77, abs=0.005)
    assert s.rod_lpm is None
    assert (example.cap_mm2 - example.annulus_mm2) * 50 / 1000 == approx(0.8 * pi)


def test_split_meets_minima_but_does_not_enforce_equality():
    for front, rear in [(5, 5), (6, 3), (3, 6)]:
        s = size(example, Route.SPLIT, cycles_min=70, flow_lpm=front,
                 rod_min_lpm=rear, eta_cap=.9, eta_rod=.9)
        assert min(s.cap_lpm / front, s.rod_lpm / rear) == approx(1)
        assert s.rod_lpm / s.cap_lpm == approx(1 - (8/60)**2)
        assert s.events_per_min_per_line == 70


def test_joined_delivery_and_event_count():
    args = dict(geometry=example, route=Route.JOINED, flow_lpm=5, eta_cap=.92, eta_rod=.83)
    s = size(**args, cycles_min=35)
    assert s.cap_lpm + s.rod_lpm == approx(5)
    assert s.events_per_min_per_line == 70
    assert s.stroke_mm == approx(2 * size(**args, cycles_min=70).stroke_mm)


def test_rod_free_limit_and_bore_scaling():
    for bore in [38, 60, 82]:
        args = dict(geometry=Geometry(bore, 0), cycles_min=60, flow_lpm=5, eta_cap=1)
        cap = size(**args, route=Route.CAP)
        joined = size(**args, route=Route.JOINED, eta_rod=1)
        assert cap.stroke_mm == approx(2 * joined.stroke_mm)
        assert cap.stroke_mm * bore**2 == approx(4 * 5e6 / (pi * 60))


@pytest.mark.parametrize("bore,rod", [(0, 0), (8, 8), (8, 9), (8, -1), (inf, 1), (8, nan)])
def test_bad_geometry(bore, rod):
    with pytest.raises(ValueError):
        Geometry(bore, rod)


@pytest.mark.parametrize("changes", [
    dict(cycles_min=0), dict(flow_lpm=-1), dict(eta_cap=nan), dict(eta_cap=1.1),
    dict(eta_rod=0), dict(rod_min_lpm=2), dict(route=Route.SPLIT), dict(route="unknown")
])
def test_bad_case(changes):
    base = dict(cycles_min=70, flow_lpm=5, eta_cap=.9, eta_rod=.9, route=Route.JOINED)
    with pytest.raises(ValueError):
        size(example, **(base | changes))


def test_derivation_comparison_is_current():
    from examples import TABLE, table
    assert TABLE.read_text(encoding="utf-8") == table()
