"""Manufactured dimensions in mm for the five solids in cad.py.

Nominals come from the resolved motion and CAD inputs. Material names and
independent size deviations are drawing data, separate from the motion law.
"""
from decimal import Decimal, InvalidOperation
import math
import re


MATERIALS = [
    "Stainless steel 316L", "Stainless steel 304", "Aluminium 6082-T6", "Brass",
    "Acetal (POM)", "Acrylic (PMMA)", "Polycarbonate", "PVC-U", "PEEK", "PTFE",
]


def _part(number, key, label, inputs, **dimensions):
    return dict(id=number, key=key, label=label, inputs=inputs,
                dimensions=[dict(key=k, label=v) for k, v in dimensions.items()])


# The two end plates share nominal OD, thickness and port geometry. Individual
# part prefixes keep their drawing tolerances and material assignments separate.
_PLATE_INPUTS = ["plate_mm", "port_diameter_mm", "port_offset_mm"]
_PLATE_DIMS = dict(plate_mm="Thickness", barrel_od_mm="Outside diameter",
                   port_diameter_mm="Port diameter", port_offset_mm="Port offset")
PARTS = [
    _part(1, "barrel", "Barrel", ["bore_mm", "wall_mm", "design_stroke_mm",
                                 "utilisation", "rod_gap_mm", "cap_gap_mm"],
          bore_mm="Bore diameter", barrel_od_mm="Outside diameter", length_mm="Length"),
    _part(2, "rear", "Rear plate", [*_PLATE_INPUTS, "shaft_radial_clearance_mm"],
          gland_mm="Rod opening", **_PLATE_DIMS),
    _part(3, "cap", "Cap plate", _PLATE_INPUTS, **_PLATE_DIMS),
    _part(4, "plunger", "Plunger", ["plunger_mm", "plunger_radial_clearance_mm",
                                   "groove_width_mm", "groove_depth_mm", "groove_pitch_mm"],
          plunger_od_mm="Outside diameter", plunger_mm="Thickness", groove_width_mm="Groove width",
          groove_depth_mm="Groove depth", groove_pitch_mm="Groove pitch"),
    _part(5, "rod", "Rod", ["rod_mm", "rod_overhang_mm"],
          rod_mm="Diameter", rod_length_mm="Length"),
]


def blank():
    """Empty fields mean unspecified. A zero deviation is an explicit constraint."""
    spec = {}
    for part in PARTS:
        name = part["key"]
        spec[f"{name}_material"] = ""
        for dim in part["dimensions"]:
            for side in ("lo", "hi"):
                spec[f"{name}_{dim['key']}_{side}"] = ""
    return spec


# Spreadsheet writers encode these strings as error cells even in text columns.
_EXCEL_ERRORS = {"#NULL!", "#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A"}
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _deviation(value, label):
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return ""
    if type(value) in (int, float) or (isinstance(value, str) and _NUMBER.fullmatch(value)):
        try:
            number = float(value)
            if number == 0 and Decimal(str(value)) == 0:
                return "0"
            if math.isfinite(number) and number != 0:
                return repr(number).removesuffix(".0")
        except (OverflowError, InvalidOperation, ValueError):
            pass
    raise ValueError(f"Enter a finite deviation in mm for {label}.")


def validate(raw):
    """Canonicalise the complete drawing specification without changing the draft."""
    if not isinstance(raw, dict) or raw.keys() != blank().keys():
        raise ValueError("Check the component material and tolerance fields.")
    result = {}
    for part in PARTS:
        name = part["key"]
        key = f"{name}_material"
        material = raw[key]
        if (not isinstance(material, str) or not material.isprintable() or len(material) > 80
                or material.strip().startswith(("=", "+", "-", "@"))
                or material.strip().upper() in _EXCEL_ERRORS):
            raise ValueError(f"Use a plain material name of up to 80 characters for {part['label']}.")
        result[key] = material.strip()
        for dim in part["dimensions"]:
            prefix = f"{name}_{dim['key']}"
            label = f"{part['label']} {dim['label'].lower()}"
            lo, hi = (_deviation(raw[f"{prefix}_{side}"], label) for side in ("lo", "hi"))
            if bool(lo) != bool(hi):
                raise ValueError(f"Enter both deviations for {label}, or leave both blank.")
            if lo and float(lo) > float(hi):
                raise ValueError(f"Lower deviation exceeds upper deviation for {label}.")
            result[f"{prefix}_lo"], result[f"{prefix}_hi"] = lo, hi
    return result


def _positive(value, label):
    try:
        if type(value) in (float, int) and math.isfinite(value) and value > 0:
            return float(value)
    except OverflowError:
        pass
    raise ValueError(f"Check the positive dimension in mm for {label}.")


def evaluate(raw, case, features, derived):
    """Return drawing limits and worst-case diametral clearances in mm.

    The minimum gap pairs the smallest hole with the largest shaft. The maximum
    pairs the largest hole with the smallest shaft. Negative gaps are interference.
    """
    spec = validate(raw)
    if not all(isinstance(source, dict) for source in (case, features, derived)):
        raise ValueError("Resolve the assembly dimensions first.")
    sizes = {**case, **features, **derived}
    sizes["gland_mm"] = (_positive(sizes.get("rod_mm"), "rod diameter")
                         + 2 * _positive(sizes.get("shaft_radial_clearance_mm"), "shaft clearance"))
    rows, deviations = {}, {}
    for part in PARTS:
        name = part["key"]
        rows[name] = []
        for dim in part["dimensions"]:
            key = dim["key"]
            label = f"{part['label']} {dim['label'].lower()}"
            nominal = _positive(sizes.get(key), label)
            low = high = None
            if spec[f"{name}_{key}_lo"]:
                pair = tuple(Decimal(spec[f"{name}_{key}_{side}"]) for side in ("lo", "hi"))
                low, high = (_positive(float(Decimal(str(nominal)) + d), label) for d in pair)
                deviations[name, key] = pair
            rows[name].append(dict(**dim, nominal=nominal, low=low, high=high))

    def fit(label, hole, shaft, clearance):
        low = high = None
        if hole in deviations and shaft in deviations:
            # The shared nominal diameter cancels. Use the original radial gap
            # to avoid subtracting nearly equal, rounded CAD diameters at contact.
            nominal_gap = 2 * Decimal(str(_positive(sizes.get(clearance), clearance)))
            low = float(nominal_gap + deviations[hole][0] - deviations[shaft][1])
            high = float(nominal_gap + deviations[hole][1] - deviations[shaft][0])
            if not (math.isfinite(low) and math.isfinite(high)):
                raise ValueError(f"Check the deviation range for {label}.")
        return dict(label=label, outer=hole[0], inner=shaft[0], low=low, high=high)

    return rows, [
        fit("Bore / plunger", ("barrel", "bore_mm"), ("plunger", "plunger_od_mm"),
            "plunger_radial_clearance_mm"),
        fit("Rear plate / rod", ("rear", "gland_mm"), ("rod", "rod_mm"),
            "shaft_radial_clearance_mm"),
    ]
