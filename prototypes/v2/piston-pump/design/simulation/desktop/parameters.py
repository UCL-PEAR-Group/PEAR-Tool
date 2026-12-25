"""The editable Study 30 and CAD fields shared by the form and raw data sheet."""
import math
import re

import cad
import run
from .duty import coarse_intervals, propose


def _field(key, label, group, note, unit="mm", options=()):
    return dict(key=key, label=label, unit=unit, group=group, note=note, options=list(options))


FIELDS = [
    _field("mode", "Operating mode", "Duty",
           "I single chamber, II parallel delivery, III rod-to-cap transfer.", "", ("I", "II", "III")),
    _field("drive", "Drive", "Duty",
           "Direct leadscrew or adjustable disc. F2.138–140 and Study 28.", "", ("screw", "disc")),
    _field("flow_L_min", "Mean flow", "Duty", "Ideal delivery target. F2.1–7.", "L/min"),
    _field("rate_bpm", "Heart rate", "Duty", "Two beats per cycle in Mode II, one otherwise.", "bpm"),
    _field("move_fraction", "Move fraction", "Duty",
           "Fraction of a beat advancing or, in Mode II, moving. F2.122–131.",
           "fraction", ("0.4", "0.5", "0.6")),
    _field("disc_ramp", "Disc ramp", "Duty",
           "Enter 0 for the screw. A uniform disc needs equal moves without dwell.", "fraction"),

    _field("bore_mm", "Cylinder bore", "Cylinder", "Inside diameter of the barrel. G1.1–11."),
    _field("wall_mm", "Wall thickness", "Cylinder", "Radial thickness of the barrel wall."),
    _field("design_stroke_mm", "Design stroke", "Cylinder", "Maximum one-way stroke used to size the barrel."),
    _field("utilisation", "Utilisation limit", "Cylinder",
           "Fraction of total travel, strictly between 0 and 1. F2.24.", "fraction"),
    _field("rod_gap_mm", "Rear clearance", "Cylinder", "Minimum axial gap at the rear inner plane."),
    _field("cap_gap_mm", "Cap clearance", "Cylinder", "Minimum axial gap at the cap inner plane."),

    _field("rod_mm", "Rod diameter", "Plunger", "Outside diameter of the piston rod."),
    _field("plunger_mm", "Plunger thickness", "Plunger", "Axial distance between the two plunger faces."),
    _field("plunger_radial_clearance_mm", "Plunger clearance", "Plunger", "Radial gap between plunger and bore."),
    _field("groove_width_mm", "Groove width", "Plunger", "Axial width of each rectangular groove."),
    _field("groove_depth_mm", "Groove depth", "Plunger", "Radial depth below the plunger surface."),
    _field("groove_pitch_mm", "Groove pitch", "Plunger", "Centre-to-centre distance between grooves."),
    _field("rod_overhang_mm", "Rod overhang", "Plunger", "Rod beyond the rear plate at the design stroke limit."),

    _field("plate_mm", "Plate thickness", "Plates", "Axial thickness of each end plate."),
    _field("port_diameter_mm", "Port diameter", "Plates", "Diameter of each straight through-hole."),
    _field("port_offset_mm", "Port offset", "Plates", "Distance from the shaft axis to either port centre."),
    _field("shaft_radial_clearance_mm", "Shaft clearance", "Plates", "Radial gap between rod and rear plate opening."),
]

DERIVED = [
    _field("stroke_mm", "Commanded stroke", "Derived", "Ideal beat volume divided by delivery area. F2.10–16."),
    _field("length_mm", "Internal length", "Derived", "Minimum inner plate separation for the design stroke. F2.24."),
    _field("available_mm", "Total travel", "Derived", "Internal length less plunger thickness and both minimum gaps."),
    _field("centred_mm", "Centred limit", "Derived", "Centred travel limited by the larger end gap."),
    _field("bdc_mm", "BDC position", "Derived", "Plunger centre from the rear inner plane at minimum position."),
    _field("tdc_mm", "TDC position", "Derived", "Plunger centre from the rear inner plane at maximum position."),
    _field("barrel_od_mm", "Barrel diameter", "Derived", "Outside diameter including both walls."),
    _field("plunger_od_mm", "Plunger diameter", "Derived", "Bore less twice the plunger radial clearance."),
    _field("rod_length_mm", "Rod length", "Derived", "Rod to the plunger face, including plate thickness and overhang."),
]

_LENGTH_INPUTS = ("plunger_mm", "rod_gap_mm", "cap_gap_mm", "design_stroke_mm", "utilisation")
_STROKE_INPUTS = ("flow_L_min", "rate_bpm", "bore_mm")
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _parse(field, value):
    key, label = field["key"], field["label"]
    if isinstance(value, str):
        value = value.strip()
    if key in ("mode", "drive"):
        if value not in field["options"]:
            raise ValueError(f"{label} must be one of {', '.join(field['options'])}.")
        return value
    if type(value) not in (int, float, str) or (isinstance(value, str) and not _NUMBER.fullmatch(value)):
        raise ValueError(f"Enter a number for {label.lower()}.")
    try:
        value = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"Enter a finite number for {label.lower()}.") from exc
    if not math.isfinite(value):
        raise ValueError(f"Enter a finite number for {label.lower()}.")
    if key in ("disc_ramp", "cap_gap_mm", "rod_gap_mm"):
        if value < 0:
            raise ValueError(f"{label} cannot be negative.")
    elif value <= 0:
        raise ValueError(f"{label} must be positive.")
    return value


def resolve(parent, raw):
    """Resolve a full draft atomically, preserving unedited imported dimensions."""
    if not isinstance(raw, dict) or not isinstance(parent, dict):
        raise ValueError("Open a Study 30 case and supply its editable inputs.")
    for field in FIELDS:
        if field["key"] not in raw:
            raise ValueError(f"Missing input for {field['label'].lower()}.")
    if len(raw) != len(FIELDS):
        raise ValueError("Only editable input fields can be supplied.")
    values = {f["key"]: _parse(f, raw[f["key"]]) for f in FIELDS}
    features = {key: values.pop(key) for key in cad.FEATURE_KEYS}
    case = {**parent, **values}
    if case["rod_mm"] >= case["bore_mm"]:
        raise ValueError("Rod diameter must be smaller than the cylinder bore.")
    if case["utilisation"] >= 1:
        raise ValueError("Utilisation must be a fraction strictly between 0 and 1.")
    if case["move_fraction"] not in (.4, .5, .6):
        raise ValueError("Choose a move fraction of 0.4, 0.5 or 0.6.")
    if case["disc_ramp"] > .5 or (case["drive"] == "screw" and case["disc_ramp"] != 0):
        raise ValueError("Use a ramp of 0 for a screw or 0 to 0.5 for a disc.")
    try:
        if "length_mm" not in case or any(case[k] != parent.get(k) for k in _LENGTH_INPUTS):
            case["length_mm"] = run.required_length_mm(case)
        # Modes I and III both deliver on the cap face. Only Mode II uses the rod area.
        parallel = case["mode"] == "II"
        stroke_inputs = _STROKE_INPUTS + (("rod_mm",) if parallel else ())
        if ("stroke_mm" not in case or parallel != (parent.get("mode") == "II")
                or any(case[k] != parent.get(k) for k in stroke_inputs)):
            case, preview = propose(case, case["mode"], case["flow_L_min"],
                                    case["rate_bpm"], case["move_fraction"])
            if case is None:
                raise ValueError(preview["error"])
        else:
            run.validate(case)
            coarse_intervals(case)
        dims = cad.dimensions(case, features)
    except ArithmeticError as exc:
        raise ValueError("Input dimensions exceed the numerical range.") from exc
    free = case["length_mm"] - case["plunger_mm"]
    cc, cr = case["cap_gap_mm"], case["rod_gap_mm"]
    dims.update(available_mm=free-cc-cr, centred_mm=free-2*max(cc, cr),
                stroke_mm=case["stroke_mm"], length_mm=case["length_mm"])
    return case, features, {f["key"]: dims[f["key"]] for f in DERIVED}
