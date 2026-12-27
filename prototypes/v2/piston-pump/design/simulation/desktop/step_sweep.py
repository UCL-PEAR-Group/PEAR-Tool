"""Axial bore approach against the final solid and an optional fixture box.

The tip moves continuously from outside both objects to the far end of the
selected cylindrical land. In the outward coordinate a component occupies
[t + a, t + b] at tip position t. Its full sweep is thus the single cylinder
[a, stroke + b] measured from the final tip. There are no sampled poses.
The separate swept regions can overlap. Do not sum their common volumes.
"""
from math import isfinite, ulp

from .step_access import common_volume
from .step_geometry import AXES, EPS, _bounds


def _mm(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("Expected finite millimetre dimensions.")
    return float(value)


def _size(value):
    if not EPS < _mm(value) <= 1e9:
        raise ValueError("Check tool and bore dimensions in mm.")
    return float(value)


def _point(values):
    if not isinstance(values, (list, tuple)) or len(values) != 3:
        raise ValueError("Expected three STEP coordinates.")
    return [_mm(v) for v in values]


def _components(tool):
    d, cutting, shank, projection, holder, length = (
        _size(tool[k]) for k in ("diameter", "flute", "shank", "projection", "holder", "holder_length"))
    if projection < cutting:
        raise ValueError("Projection must cover the cutting length.")
    components = [("cutter", d, 0, cutting)]
    if projection > cutting:
        components.append(("shank", shank, cutting, projection))
    components.append(("holder", holder, projection, projection + length))
    return components


def _targets(solid, fixture):
    import cadquery as cq

    if not isinstance(solid, cq.Solid) or not solid.isValid():
        raise ValueError("Expected one valid STEP solid.")
    targets = {"part": solid}
    if fixture is not None:
        lo, hi = (_point(fixture[k]) for k in ("min_mm", "max_mm"))
        sizes = [_size(b-a) for a, b in zip(lo, hi)]
        targets["fixture"] = cq.Solid.makeBox(*sizes, tuple(lo))
    return targets


def _path(bore, entry, targets):
    axis = bore["axis"]
    if axis not in tuple(AXES) or entry not in ("+"+axis, "-"+axis):
        raise ValueError("Select a signed entry along the measured principal bore axis.")
    i = AXES.index(axis)
    sign = 1 if entry[0] == "+" else -1
    direction = [0, 0, 0]
    direction[i] = sign
    tip = _point(bore["centre_mm"])
    radii = [_size(bore["diameter_mm"])/2]*3
    radii[i] = _size(bore["length_mm"])/2
    bounds = {k: _bounds(t) for k, t in targets.items()}
    if any(ulp(v) >= EPS for pair in bounds.values() for point in pair for v in point):
        raise ValueError("Check the model scale and origin.")
    for c, r, lo, hi in zip(tip, radii, *bounds["part"]):
        if c-r < lo-EPS or c+r > hi+EPS:
            raise ValueError("Selected bore lies outside the solid.")
    tip[i] -= sign*radii[i]
    # Start 1 mm beyond the extreme plane. This adds no material clearance.
    side = 1 if sign > 0 else 0
    planes = {k: sign*(b[side][i]-tip[i]) for k, b in bounds.items()}
    return tuple(tip), tuple(direction), max(planes.values())+1, planes


def _separated(target, sweep):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    distance = BRepExtrema_DistShapeShape(target.wrapped, sweep.wrapped)
    if not distance.IsDone() or not distance.NbSolution():
        raise ValueError("Incomplete distance check.")
    gap = distance.Value()
    if not isfinite(gap) or gap < 0:
        raise ValueError("Invalid distance.")
    return gap > EPS


def _pair(name, sweep, label, target):
    # Zero-volume contact with the part is expected on a nominal bore wall
    # or floor, and a jaw may touch the part. Elsewhere contact needs
    # review. EPS is a numerical guard, never a recommended clearance.
    record = dict(component=name, target=label, state="unknown", volume_mm3=None)
    try:
        volume = common_volume(target, sweep)
        record["volume_mm3"] = volume
        if volume > 0:
            record["state"] = "conflict"
        elif (name in ("cutter", "fixture") and label == "part") or _separated(target, sweep):
            record["state"] = "clear"
    except Exception:
        # A failed OCCT operation is not evidence of clearance. Preserve
        # independent positive findings from the other component pairs.
        pass
    return record


def check(solid, bore, entry, tool, fixture=None):
    """Screen one straight approach in STEP coordinates. Dimensions are mm.

    The holder and shank are concentric cylinders. The fixture, if supplied,
    is an axis-aligned box. Stock, machine, other solids, tool point, breakout,
    deflection, cutting strategy and holder profile changes are excluded.
    """
    try:
        import cadquery as cq

        components = _components(tool)
        targets = _targets(solid, fixture)
        tip, outward, stroke, planes = _path(bore, entry, targets)
        checks = []
        if fixture is not None:
            checks.append(_pair("fixture", targets["fixture"], "part", solid))
        for name, diameter, start, end in components:
            origin = tuple(c+start*d for c, d in zip(tip, outward))
            sweep = cq.Solid.makeCylinder(diameter/2, stroke+end-start, origin, outward)
            for label, target in targets.items():
                # A component entirely beyond the extreme plane cannot touch
                # this target. Overlapping bounds always require the 3D check.
                if start > planes[label] + EPS:
                    checks.append(dict(component=name, target=label, state="clear", volume_mm3=0.0))
                else:
                    checks.append(_pair(name, sweep, label, target))
    except (KeyError, TypeError, ValueError, OverflowError):
        return dict(state="unknown", detail="Check the bore, entry side, tool and fixture dimensions.", checks=[])
    except Exception:
        return dict(state="unknown", detail="The CAD kernel could not construct the axial sweep.", checks=[])

    states = {c["state"] for c in checks}
    state = "conflict" if "conflict" in states else "unknown" if "unknown" in states else "clear"
    details = []
    for result, message in (("conflict", "Positive overlap"), ("unknown", "Contact or unresolved geometry")):
        pairs = [f"{c['component']} / {c['target']}" for c in checks if c["state"] == result]
        if pairs:
            details.append(message + " · " + ", ".join(pairs) + ".")
    if not details:
        details.append("No volume overlap detected. Cutting contact with the finished part is allowed.")
    if fixture is None:
        details.append("No fixture checked.")
    return dict(state=state, detail=" ".join(details), checks=checks)
