"""Change a Study 30 command while preserving the physical case and source."""
import math

import run


def coarse_intervals(case):
    """Keep the reference grid where possible, subject to the existing CLI limits."""
    for n in range(1000, 50001, 10):
        if run.ramp_resolved(case, n):
            return n
    raise ValueError("Increase the disc ramp. It cannot be resolved at 50,000 intervals per beat.")


def propose(parent, mode, flow, bpm, fraction):
    """Return a validated copy and its preview. Never resize an installed barrel."""
    stroke = 0.0
    try:
        run.require(parent, "Open a motion case first.")
        run.require(mode in ("I", "II", "III"), "Select a pump mode.")
        run.require(math.isfinite(flow) and flow > 0, "Enter a positive flow in L/min.")
        run.require(math.isfinite(bpm) and bpm > 0, "Enter a positive heart rate in bpm.")
        run.require(fraction in (.4, .5, .6), "Select 40%, 50% or 60% timing.")
        case = dict(parent, mode=mode, flow_L_min=flow, rate_bpm=bpm, move_fraction=fraction)
        # F2.10–16. The beat volume in mm³ divided by delivery area in mm².
        stroke = 1e6 * flow / bpm / run.delivery_area_mm2(case)
        run.require(math.isfinite(stroke) and stroke > 0, "Check the flow and heart rate.")
        limit = case["design_stroke_mm"]
        run.require(stroke <= limit + 1e-10,
                    f"Required stroke {stroke:.3f} mm exceeds the design stroke of {limit:.3f} mm.")
        case["stroke_mm"] = stroke
        run.validate(case)
        coarse_intervals(case)
    except (ArithmeticError, ValueError) as exc:
        return None, dict(error=str(exc), stroke_mm=stroke if math.isfinite(stroke) else 0.0)
    return case, dict(error="", stroke_mm=stroke)


def phase_ranges(case, n):
    """Boundaries per motion.cpp sample(). Each move starts at the left index."""
    move = round(case["move_fraction"] * n)
    if case["mode"] == "II":
        return [(0, move, "Advance"), (move, n, "TDC hold"),
                (n, n + move, "Return"), (n + move, 2 * n, "BDC hold")]
    return [(0, move, "Advance"), (move, n, "Return")]


def plan(case):
    """F2.122–131. Input timing only, before any motion samples exist."""
    n = 1000  # Default coarse grid per beat. All permitted fractions divide it.
    dt = 60 / case["rate_bpm"] / n
    ranges = phase_ranges(case, n)
    return dict(seconds=ranges[-1][1] * dt, phases=[
        dict(name=name, seconds=(end - start) * dt) for start, end, name in ranges
    ])
