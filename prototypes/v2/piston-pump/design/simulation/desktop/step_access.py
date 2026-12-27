"""Straight axial entry screen on one placed, finished STEP solid.

Each probe sweeps the whole cylindrical land, including the approach from
the specified side of the part's bounds. This checks obstructions such as
an overhanging rib, a smaller pilot or an island inside an annular pocket.
No assumption about workholding, stock removal order or tool reach is made.
"""
from math import fsum, isfinite, ulp

from .step_geometry import AXES, EPS

# Inset the nominal radius and stop just short of the far end to avoid
# coincident wall and floor faces. Intrusions within this numerical guard
# may be missed. It is not a fit, a runout allowance or a machining clearance.
GUARD_MM = 10 * EPS
MAX_SWEEPS = 128
MAX_FACE_CHECKS = 32_768


def common_volume(target, probe):
    """OCCT B-rep intersection in mm³. Contacts alone contribute no volume."""
    import cadquery as cq
    from OCP.BOPAlgo import BOPAlgo_BOP, BOPAlgo_COMMON

    op = BOPAlgo_BOP()
    op.SetOperation(BOPAlgo_COMMON)
    op.SetNonDestructive(True)
    op.SetRunParallel(False)
    op.AddArgument(target.wrapped)
    op.AddTool(probe.wrapped)
    op.Perform()
    if op.HasErrors() or op.HasWarnings() or op.Shape().IsNull():
        raise ValueError("Inconclusive solid intersection.")
    common = cq.Shape.cast(op.Shape())
    if not common.isValid():
        raise ValueError("Invalid intersection geometry.")
    volumes = [body.Volume() for body in common.Solids()]
    if any(not isfinite(v) or v <= 0 for v in volumes):
        raise ValueError("Invalid intersection volume.")
    return fsum(volumes)


def _entry(solid, part, bore, i, sign, capped):
    def unknown(reason, setback=None):
        return dict(state="unknown", setback_mm=setback, detail=reason)

    centre, length = bore["centre_mm"], bore["length_mm"]
    radius = bore["diameter_mm"]/2
    lower, upper = part["min_mm"][i], part["max_mm"][i]
    bounds = (*centre, length, radius, lower, upper)
    if not all(isfinite(x) and ulp(x) < EPS for x in bounds):
        return unknown("Check the model scale and origin.")
    plane = upper if sign > 0 else lower
    gap = sign*(plane-centre[i]) - length/2
    if gap < -EPS or gap+length > upper-lower+EPS:
        return unknown("Land lies outside the measured bounds.")
    gap = 0.0 if abs(gap) <= EPS else gap
    if capped:
        return unknown("Entry check limit reached for this solid.", gap)
    if min(radius, length) <= 2*GUARD_MM:
        return unknown("Land is too small for the probe tolerance.", gap)

    # Start beyond the extreme plane and finish just inside the far rim.
    # For +Z entry the probe axis points in the -Z cutting direction.
    origin = list(centre)
    origin[i] = plane + sign*GUARD_MM
    direction = [0, 0, 0]
    direction[i] = -sign
    try:
        import cadquery as cq
        probe = cq.Solid.makeCylinder(radius-GUARD_MM, gap+length, origin, direction)
        hit = common_volume(solid, probe) > 0
    except Exception:
        # Native exceptions vary with kernel builds. Keep the STEP measurements
        # even when a particular boolean operation cannot be completed.
        return unknown("CAD intersection inconclusive. Inspect this entry manually.", gap)
    if hit:
        return dict(state="obstructed", setback_mm=gap,
                    detail="Finished material intersects the straight bore envelope.")
    return dict(state="open", setback_mm=gap, detail="No overlap detected along the bore envelope.")


def measure(solid, part):
    """One signed entry pair per principal-axis land in STEP bore order.

    The sign names the exterior side. Setback runs from that bounding plane
    to the near end of the cylindrical wall, in mm. Inclined lands retain an
    empty record. A deterministic per-solid budget limits the number of
    boolean operations and also scales it down for parts with many faces.
    """
    limit = min(MAX_SWEEPS, MAX_FACE_CHECKS // max(1, part["face_count"]))
    bores = []
    checked = 0
    for bore in part["bores"]:
        row = {}
        bores.append(row)
        axis = bore["axis"]
        if axis in ("X", "Y", "Z"):
            for label, sign in (("+", 1), ("-", -1)):
                row[label+axis] = _entry(solid, part, bore, AXES.index(axis), sign, checked >= limit)
                checked += 1
    return dict(bores=bores, truncated=checked > limit)
