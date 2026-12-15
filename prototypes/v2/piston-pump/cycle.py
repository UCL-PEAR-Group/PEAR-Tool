"""V2 kinematic demand in mm, s, mm², mL and mL/s.

Port order is I1, I2, O1, O2. For transfer, number by stage. Stage 1
is the rod end in SERIES_ROD and the cap otherwise. All geometry pairs
remain in physical (cap, rod) order. Travel always increases towards the cap. A requested motion can violate
continuity in the transfer line. Do not interpret it as a solved flow.
"""
from dataclasses import dataclass
from enum import Enum
from math import isfinite, pi, ulp

from sizing import Geometry

Ports = tuple[float, float, float, float]


class Mode(Enum):
    SINGLE = "Single · dry rear"
    SERIES = "Direct · cap feeds rod"
    SERIES_ROD = "Direct · rod feeds cap"
    PARALLEL = "Double · common outlet"


def _nonnegative(*values):
    if not all(isfinite(v) and v >= 0 for v in values):
        raise ValueError("Require finite non-negative values")


def position_mm(reading, bdc, tdc, stroke_mm):
    """Affine carriage calibration, including sensors with decreasing readings."""
    _nonnegative(stroke_mm)
    if not all(isfinite(z) for z in (reading, bdc, tdc)) or bdc == tdc or not stroke_mm:
        raise ValueError("Distinct finite datums and a positive stroke are required")
    fraction = (reading - bdc) / (tdc - bdc)
    if not 0 <= fraction <= 1:
        raise ValueError("Carriage outside the selected stroke")
    return fraction * stroke_mm


def motion(time_s, stroke_mm, cycles_min, advance_fraction):
    """Quintic reference with no dwell. Return x [mm] and signed speed [mm/s]."""
    _nonnegative(time_s, stroke_mm, cycles_min)
    if not stroke_mm or not cycles_min or not 0 < advance_fraction < 1:
        raise ValueError("Positive travel and rate, with advance fraction in (0,1)")
    period = 60 / cycles_min
    phase = (time_s % period) / period
    a = advance_fraction
    # Treat floating-point round-off at a commanded reversal as zero speed.
    tol = 4 * max(ulp(time_s) / period, ulp(1.0))
    if min(phase, 1 - phase) <= tol:
        return 0.0, 0.0
    if abs(phase - a) <= tol:
        return stroke_mm, 0.0
    forward = phase < a
    u = phase / a if forward else (phase - a) / (1 - a)
    # Evaluate the polynomial near the closer endpoint to avoid cancellation.
    z = min(u, 1 - u)
    g = z**3 * (10 + z * (-15 + 6*z))
    x = stroke_mm * (g if (u <= 0.5) == forward else 1 - g)
    speed = stroke_mm * 30 * z**2 * (1 - z)**2 / period
    return x, speed / a if forward else -speed / (1 - a)


@dataclass(frozen=True)
class Frame:
    valves: tuple[int, int, int, int]
    lengths_mm: tuple[float, float]
    volumes_ml: tuple[float, float]  # chamber 2 contains gas in single mode
    barrel_mm2: tuple[float, float]  # exposed cylindrical surfaces only
    exposed_rod_mm2: float
    ports_ml_s: Ports              # positive magnitudes in the given port directions
    circuit_demand_ml_s: float      # conditional on the motion being feasible
    transfer_residual_ml_s: float   # O1 minus I2, only for the direct hose

    def open_areas_mm2(self, full_open_mm2: Ports) -> Ports:
        """Ideal switched openings. Actual check-valve lift is a separate input."""
        if len(full_open_mm2) != 4:
            raise ValueError("Expected I1, I2, O1, O2")
        _nonnegative(*full_open_mm2)
        return tuple(v * area for v, area in zip(self.valves, full_open_mm2))


@dataclass(frozen=True)
class Cylinder:
    geometry: Geometry
    stroke_mm: float
    cap_gap_tdc_mm: float
    rod_gap_bdc_mm: float
    cap_pocket_ml: float = 0
    rod_pocket_ml: float = 0

    def __post_init__(self):
        _nonnegative(self.stroke_mm, self.cap_gap_tdc_mm, self.rod_gap_bdc_mm,
                     self.cap_pocket_ml, self.rod_pocket_ml)
        if self.stroke_mm == 0:
            raise ValueError("Positive stroke required")

    def transfer_balance_ml(self, mode: Mode):
        """Signed O1 supply minus I2 demand over one transfer stroke."""
        if mode not in (Mode.SERIES, Mode.SERIES_ROD):
            raise ValueError("Choose a direct transfer orientation")
        return -self.transfer_excess_ml if mode == Mode.SERIES_ROD else self.transfer_excess_ml

    @property
    def transfer_excess_ml(self):
        """Unsigned swept-rod volume per transfer in either orientation."""
        return self.geometry.rod_mm**2 * pi * self.stroke_mm / 4000

    def frame(self, mode: Mode, x_mm, speed_mm_s):
        if not isinstance(mode, Mode):
            raise ValueError("Select a Mode")
        if not 0 <= x_mm <= self.stroke_mm or not isfinite(speed_mm_s):
            raise ValueError("Position must be in the stroke and speed finite")
        geo = self.geometry
        l1 = self.cap_gap_tdc_mm + (self.stroke_mm - x_mm)
        l2 = self.rod_gap_bdc_mm + x_mm
        volumes = (self.cap_pocket_ml + geo.cap_mm2 * l1 / 1000,
                   self.rod_pocket_ml + geo.annulus_mm2 * l2 / 1000)
        barrel = (pi * geo.bore_mm * l1, pi * geo.bore_mm * l2)
        rod = pi * geo.rod_mm * l2
        valves, ports, delivery, residual = _route(
            mode, speed_mm_s, geo.cap_mm2/1000, geo.annulus_mm2/1000)
        return Frame(valves, (l1, l2), volumes, barrel, rod, ports, delivery, residual)


def _route(mode, speed, cap_factor, rod_factor):
    advance, returning = int(speed > 0), int(speed < 0)
    wet = int(mode != Mode.SINGLE)
    q1 = cap_factor * abs(speed)
    q2 = rod_factor * abs(speed)
    if mode == Mode.SERIES_ROD:
        valves = (advance, returning, returning, advance)
        q1, q2 = q2, q1
    else:
        valves = (returning, wet * advance, advance, wet * returning)
    ports = tuple(bit * q for bit, q in zip(valves, (q1, q2, q1, q2)))
    _, i2, o1, o2 = ports
    series = mode in (Mode.SERIES, Mode.SERIES_ROD)
    return valves, ports, o2 if series else o1 + o2, o1 - i2 if series else 0.0


@dataclass(frozen=True)
class NormalisedFrame:
    position: float
    valves: tuple[int, int, int, int]
    spaces: tuple[float, float]
    surfaces: tuple[float, float, float]
    residual: float
    delivery: float


def normalised_frame(mode: Mode, beta, phase, advance_fraction):
    """Evaluate in units of stroke S, cycle time T and full cap sweep Wc."""
    if not isinstance(mode, Mode) or not 0 <= beta < 1 or not 0 <= phase <= 1:
        raise ValueError("Require a mode, 0 <= d/D < 1 and 0 <= t/T <= 1")
    # Unit stroke and period. No numerical hardware dimensions enter the model.
    xi, speed = motion(phase, 1, 60, advance_fraction)
    valves, ports, delivery, residual = _route(mode, speed, 1, 1-beta**2)
    return NormalisedFrame(xi, valves, (1-xi, (1-beta**2)*xi),
                           (1-xi, xi, beta*xi), residual, delivery)
