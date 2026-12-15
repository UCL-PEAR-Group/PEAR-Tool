"""First-pass displacement accounting for discussion. No selected V2 hardware.

Units are mm, mm², L/min and full mechanical cycles/min.
See derivation/pump.tex, sections 1 and 2. Each mode uses one stroke
amplitude for advance and return. Efficiencies only account for cycle totals.
"""
from dataclasses import dataclass
from enum import Enum
from math import isfinite, pi


class Route(Enum):
    CAP = "Cap delivery only"
    SPLIT = "Separate paths · minimum per path"
    JOINED = "Joined outlets · total flow"


@dataclass(frozen=True)
class Geometry:
    bore_mm: float
    rod_mm: float

    def __post_init__(self):
        if not (isfinite(self.bore_mm) and 0 <= self.rod_mm < self.bore_mm):
            raise ValueError("Require a finite bore and 0 <= rod < bore in mm")

    @property
    def cap_mm2(self):
        return pi * self.bore_mm**2 / 4

    @property
    def annulus_mm2(self):
        return self.cap_mm2 - pi * self.rod_mm**2 / 4


@dataclass(frozen=True)
class Estimate:
    stroke_mm: float
    cap_lpm: float
    rod_lpm: float | None
    events_per_min_per_line: float

    def internal_length_mm(self, piston_mm, cap_allowance_mm, rod_allowance_mm):
        """Allowances include all intrusions and independent end reserves."""
        values = (piston_mm, cap_allowance_mm, rod_allowance_mm)
        if piston_mm == 0 or not all(isfinite(x) and x >= 0 for x in values):
            raise ValueError("Require positive piston thickness and non-negative allowances")
        return self.stroke_mm + sum(values)


def size(geometry: Geometry, route: Route, *, cycles_min, flow_lpm,
         eta_cap, eta_rod=None, rod_min_lpm=None) -> Estimate:
    """For split paths, flow_lpm means cap minimum. Check the resulting excess.

    The cap-only case defines delivery accounting only. Its rear pressure
    and fluid return path must be specified separately before computing loads.
    """
    if not isinstance(route, Route):
        raise ValueError("Select a Route")
    if not all(isfinite(x) and x > 0 for x in (cycles_min, flow_lpm)):
        raise ValueError("Flow and mechanical cycle rate must be positive and finite")
    if not 0 < eta_cap <= 1:
        raise ValueError("Cap efficiency must be in (0,1]")
    if route == Route.SPLIT:
        if rod_min_lpm is None or not isfinite(rod_min_lpm) or rod_min_lpm <= 0:
            raise ValueError("Separate paths need a positive rod flow minimum")
    elif rod_min_lpm is not None:
        raise ValueError("Only separate paths can have a rod minimum")
    # Each coefficient has units of (L/min)/mm. 10^6 mm³ = 1 L.
    cap = cycles_min * eta_cap * geometry.cap_mm2 / 1e6
    if route == Route.CAP:
        if eta_rod is not None:
            raise ValueError("Do not assign a delivery efficiency to an inactive line")
        return Estimate(flow_lpm / cap, flow_lpm, None, cycles_min)
    if eta_rod is None or not 0 < eta_rod <= 1:
        raise ValueError("A wet delivery face needs a rod efficiency in (0,1]")
    rod = cycles_min * eta_rod * geometry.annulus_mm2 / 1e6
    if route == Route.SPLIT:
        stroke = max(flow_lpm / cap, rod_min_lpm / rod)
        events = cycles_min
    else:
        stroke = flow_lpm / (cap + rod)
        events = 2 * cycles_min
    return Estimate(stroke, cap * stroke, rod * stroke, events)
