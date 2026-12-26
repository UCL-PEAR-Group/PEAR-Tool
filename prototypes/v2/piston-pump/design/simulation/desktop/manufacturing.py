"""Manufacturing screen for one STEP solid, independent of Qt and the motion model.

Lengths use mm and volumes use mm³. The entered machine envelopes describe a
usable blank, after workholding and tool clearances. No CAM paths are inferred.
"""
from collections import Counter
from decimal import Decimal, InvalidOperation
import math
import re


_PROCESSES = ("mill", "turn", "turn_mill")
_LABELS = {
    "allowance": "side allowance", "end": "end allowance", "grip": "extra grip",
    "stock_u": "blank U", "stock_v": "blank V", "stock_diameter": "blank diameter",
    "stock_length": "blank length", "limit_u": "machine U", "limit_v": "machine V",
    "limit_length": "machine length", "limit_diameter": "machine diameter",
    "limit_reach": "bore reach", "limit_tool_diameter": "largest drill diameter",
    "density": "density", "price": "price per kg",
}
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
DRILL_UNKNOWN = "Enter the largest available drill diameter in mm."
DRILL_OVERSIZE = "Some bores exceed the drill limit. Verify an alternative boring tool."
_EPS_MM = 1e-6   # Ignore geometric kernel round-off, never drawing tolerance.


def defaults():
    """Editable example allowances only. Never assume workshop capacity or material."""
    return {**dict.fromkeys(_LABELS, ""), "axis": "Z", "process": "mill",
            "material": "", "allowance": "1", "end": "1", "grip": "0"}


def _number(value, label, zero=False):
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
    try:
        if type(value) in (float, int, str) and _NUMBER.fullmatch(str(value)):
            n = float(value)
            if math.isfinite(n) and (n > 0 or (zero and n == 0 and Decimal(str(value)) == 0)):
                return n
    except (OverflowError, ValueError, InvalidOperation):
        pass
    sign = "non-negative" if zero else "positive"
    raise ValueError(f"Enter a finite {sign} number for {label}.")


def _inputs(raw):
    if not isinstance(raw, dict) or raw.keys() - defaults().keys():
        raise ValueError("Check the manufacturing input fields.")
    values = {**defaults(), **raw}
    process = values["process"]
    if process not in _PROCESSES or values["axis"] not in ("X", "Y", "Z"):
        raise ValueError("Select a machining route and X, Y or Z as the stock axis.")
    material = values["material"]
    if not isinstance(material, str) or len(material) > 80 or not material.isprintable():
        raise ValueError("Use a plain material grade of up to 80 characters.")
    values["material"] = material.strip()
    inactive = ({"stock_diameter", "limit_diameter"} if process == "mill"
                else {"stock_u", "stock_v"})
    if process == "turn":
        inactive.update(("limit_u", "limit_v"))
    for key, label in _LABELS.items():
        allowance = key in ("allowance", "grip", "end")
        values[key] = None if key in inactive else _number(values[key], label, allowance or key == "price")
        if allowance and values[key] is None:
            raise ValueError(f"Enter {label} in mm. Use zero if none is required.")
    return values


def _mm(n):
    # Round the displayed minimum upwards. Keep full precision in the report.
    if n > 1e9 or n < .001:
        return str(n)
    value = round(n, 3)
    if n - value > _EPS_MM:
        value += .001
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _display(d):
    if d["diameter"] is not None:
        return f"Ø{_mm(d['diameter'])} × {_mm(d['length'])} mm"
    return " × ".join(_mm(d[key]) for key in ("u", "v", "length")) + " mm"


def _stock(part, inputs, axes, blockers, notes):
    """Minimum cut blank plus optional purchased sizes, in local U/V/length axes."""
    u, v, axis = axes
    sizes = dict(zip("XYZ", part["size_mm"], strict=True))
    mill = inputs["process"] == "mill"
    i = "XYZ".index(axis)
    centre = [(lo+hi)/2 for lo, hi in zip(part["min_mm"], part["max_mm"])]
    turn = part["turning"][axis]
    if not mill:
        for j in range(3):
            if j != i:
                centre[j] = turn["centre_mm"][j]
    centre[i] -= inputs["grip"]/2
    side = 2*inputs["allowance"]
    required = dict(u=None, v=None, diameter=None,
                    length=sizes[axis] + 2*inputs["end"] + inputs["grip"])
    if mill:
        required.update(u=sizes[u] + side, v=sizes[v] + side)
    else:
        required["diameter"] = part["diameters_mm"]["XYZ".index(axis)] + side
    if any(n is not None and (n <= 0 or not math.isfinite(n)) for n in required.values()):
        raise ValueError("Check the part dimensions and allowances in mm.")
    # The radial extent to a box corner is conservative for an unclassified
    # shape. Only the extreme projected coordinates are proven lower bounds.
    lower = 2*max(abs(bound[j]-centre[j]) for bound in (part["min_mm"], part["max_mm"])
                  for j in range(3) if j != i) + side
    fallback = not mill and turn.get("box_fallback", False)
    stock = {}
    fits = True
    labels = dict(u=f"U ({u})", v=f"V ({v})", length=f"length ({axis})", diameter="diameter")
    for key, minimum in required.items():
        purchased = inputs["stock_" + key]
        stock[key] = purchased if purchased is not None else minimum
        if purchased is not None and purchased + _EPS_MM < minimum:
            fits = False
            if key == "diameter" and fallback and purchased + _EPS_MM >= lower:
                notes.append("Diameter is below the conservative box envelope. Check radial clearance in CAD.")
            else:
                blockers.append(f"Blank {labels[key]} is {purchased:g} mm. Supply at least {_mm(minimum)} mm.")

    # In a combined route check the full round blank against both envelopes.
    # A reduced intermediate blank needs a separate, confirmed work plan.
    check = {key: n for key, n in stock.items() if n is not None}
    if inputs["process"] == "turn_mill":
        check.update(u=stock["diameter"], v=stock["diameter"])
    missing = []
    for key, size in check.items():
        limit = inputs["limit_" + key]
        if limit is None:
            missing.append(labels[key])
        elif (size > limit + _EPS_MM and fallback and key != "length"
              and inputs["stock_diameter"] is None and limit + _EPS_MM >= lower):
            notes.append(f"Box envelope exceeds machine {labels[key]}. Confirm a tighter round blank in CAD.")
        elif size > limit + _EPS_MM:
            blockers.append(f"Blank {labels[key]} needs {_mm(size)} mm. Machine limit is {limit:g} mm.")
    if missing:
        notes.append("Enter usable machine limits in mm for " + ", ".join(missing) + ".")
    area = stock["u"]*stock["v"] if mill else math.pi*stock["diameter"]*stock["diameter"]/4
    volume = area*stock["length"]
    nominal = part["volume_mm3"]
    if not (0 < volume < math.inf and 0 < nominal < math.inf):
        raise ValueError("Check part and stock volumes in mm³.")
    if nominal > volume and not math.isclose(nominal, volume, rel_tol=1e-7):
        if fits:
            raise ValueError("Part volume exceeds the stock envelope. Check STEP units and geometry.")
        if not blockers:
            blockers.append("Blank volume is smaller than the finished solid.")
    density, price = inputs["density"], inputs["price"]
    # 1 mm³ = 1e-9 m³. Price excludes labour, fixtures, tooling and scrap credit.
    mass = volume*1e-9*density if density is not None else None
    part_mass = nominal*1e-9*density if density is not None else None
    cost = mass*price if mass is not None and price is not None else None
    if any(n is not None and not math.isfinite(n) for n in (mass, part_mass, cost)):
        raise ValueError("Check the density, price and stock dimensions.")
    return dict(required=required, dimensions=stock, centre_mm=centre, minimum=_display(required), stock=_display(stock),
                stock_mm3=volume, removed_mm3=max(0., volume-nominal) if fits else None,
                utilisation_pct=min(100., nominal/volume*100) if fits else None,
                mass_kg=mass, part_kg=part_mass, cost_gbp=cost)


def _grooves(turning, axis):
    """Flag a reduced cylindrical land bounded by two adjoining larger lands."""
    i = "XYZ".index(axis)
    lands = turning["outer_lands"]
    grooves = []
    for left, floor, right in zip(lands, lands[1:], lands[2:]):
        width = floor["length_mm"]
        # A disconnected, overlapping or chamfered wall needs manual review.
        gaps = [abs(floor["centre_mm"][i] - side["centre_mm"][i]) - (width + side["length_mm"])/2
                for side in (left, right)]
        shoulders = [left["diameter_mm"], right["diameter_mm"]]
        if (min(shoulders) > floor["diameter_mm"] + _EPS_MM
                and all(abs(g) <= _EPS_MM for g in gaps)):
            grooves.append(dict(centre_mm=floor["centre_mm"], width_mm=width,
                                diameter_mm=floor["diameter_mm"],
                                depth_mm=(max(shoulders)-floor["diameter_mm"])/2))
    return grooves


def _tooling(part, inputs, axis, blockers, notes, tools, operations):
    process = inputs["process"]
    turning = part["turning"][axis]
    lands = turning["outer_diameters_mm"]
    grooves = _grooves(turning, axis)
    if process != "mill":
        if not turning["coaxial"]:
            if process == "turn" and turning.get("non_axial_faces", 0):
                candidates = [a for a in "XYZ" if part["turning"][a]["coaxial"]]
                route = ("Try axis " + " or ".join(candidates) if candidates else "Consider milling or turn + mill")
                blockers.append(f"Simple turning about {axis} needs a coaxial profile. {route}.")
            elif not lands:
                notes.append(f"No full outside land about {axis}. Verify the spindle datum or choose milling.")
            elif process == "turn":
                notes.append("Inspect unresolved surfaces for symmetry about the spindle.")
        if inputs["grip"] == 0:
            notes.append("Confirm how the blank is held or add axial length for the jaws.")
        tools.append(dict(name="Chuck or collet", detail="Verify the grip length, runout and support."))
        outside = f" Largest identified land Ø{_mm(max(lands))} mm." if lands else ""
        tools.append(dict(name="Facing and OD tools", detail="Check the outside profile." + outside))
        if grooves:
            width = min(g["width_mm"] for g in grooves)
            depth = max(g["depth_mm"] for g in grooves)
            tools.append(dict(name="Grooving tool",
                              detail=f"Check insert width against a {width:.8g} mm minimum floor "
                                     f"and {depth:.8g} mm maximum radial depth."))
            notes.append(f"Check {len(grooves)} possible groove" + ("s" if len(grooves) > 1 else "")
                         + " for side clearance and corner radii.")
        elif len(lands) > 1:
            tools.append(dict(name="Profiling tool",
                              detail="Check shoulder clearance and insert nose radius."))
        operations.append(f"Set the {axis} axis, face the blank and turn accessible profiles.")
        if inputs["grip"] > 0:
            tools.append(dict(name="Parting tool or saw", detail="Allow for cut width and finishing the second face."))
    if process != "turn":
        tools.append(dict(name="Vice or fixture", detail="Locate the datum and confirm cutter and clamp clearances."))
        tools.append(dict(name="Face and end mills",
                          detail="Check corner radii, flute length, toolholder clearance and side access."))
        if process == "mill":
            if lands:
                tools.append(dict(name="Contour end mill",
                                  detail=f"Check outside access from Ø{_mm(min(lands))} to Ø{_mm(max(lands))} mm."
                                  if len(lands) > 1 else f"Check side access to the Ø{_mm(lands[0])} mm land."))
                if len(lands) > 1:
                    notes.append("Check stepped profiles for undercuts and access from each face.")
            operations.append(f"Locate the blank along {axis}, face to datum and mill accessible profiles.")
        else:
            operations.append("Transfer to the mill with a common datum for non-rotational features.")
            if turning["extra_faces"]:
                notes.append("Check access to non-coaxial faces in the second fixture.")
    if part["complex_faces"] or part["partial_cylinders"]:
        notes.append("Inspect curved or interrupted faces for tool access, undercuts and the smallest internal radius.")
    return grooves


def _bores(part, inputs, axis, blockers, notes, tools, operations):
    """The cylindrical land is a lower bound on drilling travel, not a drill depth."""
    holes = []
    if not part["bores"]:
        return holes
    reach, drill = inputs["limit_reach"], inputs["limit_tool_diameter"]
    if reach is None:
        notes.append("Enter available bore reach from one face in mm.")
    if drill is None:
        notes.append(DRILL_UNKNOWN)
    secondary = set()
    spindle = part["turning"][axis]["centre_mm"]
    index_axis = "XYZ".index(axis)
    off_axis = 0
    oversized, unknown = False, False
    for index, bore in enumerate(part["bores"], 1):
        d, length = bore["diameter_mm"], bore["length_mm"]
        if not (0 < d < math.inf and 0 < length < math.inf):
            raise ValueError("Check bore diameters and cylindrical lengths.")
        kind, direction = bore["kind"], bore["axis"]
        radial = math.hypot(*(x-c for j, (x, c) in enumerate(zip(bore["centre_mm"], spindle))
                              if j != index_axis))
        conflict = ""
        if direction != axis:
            secondary.add(direction)
        if direction != axis or radial > _EPS_MM:
            off_axis += 1
        unknown |= kind not in ("blind", "through")
        action = "Check drill and finish size"
        if drill is not None and d > drill + _EPS_MM:
            oversized = True
            action = ("Check pilot and boring bar access" if inputs["process"] == "turn"
                      else "Check pilot and boring or interpolation")
        if direction == axis and radial > _EPS_MM and inputs["process"] != "mill":
            action = f"Offset {radial:.8g} mm. {action}"
        if kind == "blind":
            action += ". Check the flat bottom and tip clearance"
        if reach is not None and length > reach + _EPS_MM:
            if kind == "through" and length <= 2*reach + _EPS_MM:
                action += ". Check machining from both ends"
                notes.append(f"Bore {index} exceeds one-sided reach. Verify opposed access and alignment.")
            elif kind in ("blind", "through"):
                conflict = f"Reach is only {reach:g} mm" + (" per side." if kind == "through" else ".")
                blockers.append(f"Bore {index} has a {_mm(length)} mm land. " + conflict)
            else:
                notes.append(f"Bore {index} exceeds one-sided reach. Confirm its entry and exit faces.")
        detail = f"Ø{d:.8g} mm · {direction} · {kind} · {length:.8g} mm land. {action}."
        if inputs["process"] == "turn" and (direction != axis or radial > _EPS_MM):
            conflict = (conflict + " Off-axis bore requires milling or live tooling.").strip()
        holes.append(dict(**bore, detail=detail, conflict=conflict))
    if off_axis and inputs["process"] == "turn":
        feature = "1 bore off the spindle axis requires" if off_axis == 1 else f"{off_axis} bores off the spindle axis require"
        blockers.append(feature + " milling or live tooling.")
    elif secondary:
        notes.append("Plan a second orientation or indexed access for " + ", ".join(sorted(secondary)) + " bores.")
    if unknown:
        notes.append("Confirm whether unidentified bore ends are open, stepped or enclosed.")
    if oversized:
        notes.append(DRILL_OVERSIZE)
    tools.insert(0, drill_schedule(holes))
    tools.append(dict(name="Boring or finishing tools",
                      detail="Check bar clearance, size tolerance, finish and any drawing callouts for threads."))
    operations.append("Confirm entry faces, machine the bore features and inspect diameters and alignment.")
    return holes


def drill_schedule(holes):
    counts = Counter(f"{b['diameter_mm']:.8g}" for b in holes)
    sizes = sorted(counts, key=float)
    schedule = ", ".join(f"{counts[d]} × Ø{d}" for d in sizes[:6])
    if len(sizes) > 6:
        schedule += f" and {len(sizes)-6} more sizes"
    longest = max(b["length_mm"] for b in holes)
    return dict(name="Spotting and drilling tools",
                         detail=f"Finished bores in mm · {schedule}. Longest land {longest:.8g} mm. "
                                "Check pilot size, finishing allowance and exit travel.")


def plan(part, inputs):
    """Screen a principal-axis setup. A screened blank still requires process review."""
    options = _inputs(inputs)
    axis = options["axis"]
    axes = [a for a in "XYZ" if a != axis] + [axis]
    blockers, notes, tools, operations = [], [], [], []
    stock = _stock(part, options, axes, blockers, notes)
    if not options["material"]:
        notes.append("Select the stock grade and confirm its supplied condition.")
    if options["density"] is None and options["price"] is not None:
        notes.append("Enter material density in kg/m³ to calculate the stock price.")
    grooves = _tooling(part, options, axis, blockers, notes, tools, operations)
    holes = _bores(part, options, axis, blockers, notes, tools, operations)
    operations.append("Finish the remaining faces, deburr and inspect against the drawing.")
    tools.append(dict(name="Inspection equipment",
                      detail="Select calibrated gauges for the specified dimensions and tolerances."))
    assumptions = [
        "One solid blank per part. Entered dimensions override calculated sizes in mm.",
        f"Allowances apply on both sides and both ends. Extra grip is on the negative {axis} end.",
        "Blank mass uses entered density. Gross material cost excludes operations, tooling and scrap credit.",
        "Review tolerances, stock variation, material suitability, fixtures and cutter access before manufacture.",
    ]
    if options["process"] != "mill" and part["turning"][axis].get("box_fallback"):
        assumptions.append("Round stock uses a conservative box envelope. Check a tighter fit in CAD.")
    if options["process"] == "turn_mill":
        assumptions.append("Both machines must accommodate the initial round blank. Use the smaller usable length.")
    if holes:
        assumptions.append("Bore lengths are cylindrical wall spans. They exclude approach, drill tip and breakout.")
    status = "blocked" if blockers else "review" if notes else "screened"
    title = {"blocked": "Outside selected limits", "review": "Review required",
             "screened": "Fits stated limits"}[status]
    return dict(status=status, title=title, axes=axes, inputs=options, **stock,
                blockers=blockers, notes=notes, tools=tools, operations=operations,
                holes=holes, grooves=grooves, assumptions=assumptions)
