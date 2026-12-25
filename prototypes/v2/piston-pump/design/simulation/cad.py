"""Optional CadQuery 2.7 geometry for inspection at commanded BDC, all lengths in mm.

features.json supplies illustrative dimensions only. Both plates follow the tube OD.
The two straight holes in each plate are centred at x = ±port_offset_mm. Rear
holes are vents in mode I. Shaft and plunger clearances are radial. Rectangular
grooves are spaced centre to centre. The rod ends flush against the plunger
and overhangs the rear plate by rod_overhang_mm at the furthest checked TDC.

No selected components, threads, joint detail, seal solids or preload. The open
clearances do not define a sealed CFD domain or a structural contact model.
"""
from itertools import combinations
from math import isclose, isfinite, pi
from pathlib import Path


FEATURE_KEYS = ("wall_mm", "plate_mm", "port_diameter_mm", "port_offset_mm",
                "shaft_radial_clearance_mm", "plunger_radial_clearance_mm",
                "groove_width_mm", "groove_depth_mm", "groove_pitch_mm", "rod_overhang_mm")


def dimensions(case, features):
    """Check CAD inputs and return the assembly dimensions without importing CadQuery."""
    if not isinstance(case, dict) or case.get("mode") not in ("I", "II", "III"):
        raise ValueError("Choose hydraulic mode I, II or III")

    def read(source, keys):
        values = []
        for key in keys:
            x = source.get(key) if isinstance(source, dict) else None
            if type(x) not in (float, int) or not isfinite(x) or x < 0 or (
                    x == 0 and key not in ('cap_gap_mm','rod_gap_mm')):
                raise ValueError(f"Invalid dimension in mm for {key}")
            values.append(float(x))
        return values

    D, d, L, S, t, cap_gap, rear_gap, design = read(case, (
        "bore_mm", "rod_mm", "length_mm", "stroke_mm", "plunger_mm",
        "cap_gap_mm", "rod_gap_mm", "design_stroke_mm"))
    wall, plate, port, offset, shaft_clear, slide_clear, width, depth, pitch, tail = read(features, FEATURE_KEYS)
    if set(features) != set(FEATURE_KEYS):
        raise ValueError("Unexpected CAD features. Check the parameter names")
    bore, shaft, hole = D / 2, d / 2, port / 2
    outer, gland, piston = bore + wall, shaft + shaft_clear, bore - slide_clear
    # Both strokes are centred. The whole travel is clear if both limits are clear.
    travel = max(S, design)
    gap = (L - t - travel) / 2
    if gap + 1e-9 < max(cap_gap, rear_gap) or gap <= 0:
        raise ValueError("Insufficient end clearance over the specified travel")
    if not (gland < offset - hole and offset + hole < bore):
        raise ValueError("Ports must clear the shaft opening and lie within the bore")
    if not (piston - depth > shaft and width < pitch and pitch + width < t):
        raise ValueError("Check the rod core, groove depth, inter-groove land and edge lands")
    bdc = (L - S) / 2
    result = {
        "bdc_mm": bdc, "tdc_mm": bdc + S, "minimum_end_gap_mm": gap,
        "rod_length_mm": (L + travel - t) / 2 + plate + tail,
        "barrel_od_mm": 2 * outer, "plunger_od_mm": 2 * piston,
    }
    if not all(isfinite(v) for v in result.values()):
        raise ValueError("Assembly dimensions exceed the numerical range")
    return result


def build(case, features, folder: Path):
    """Export pump.step and five display meshes to an existing empty folder."""
    if not folder.is_dir() or any(folder.iterdir()):
        raise ValueError("CAD needs an existing empty output directory")
    dims = dimensions(case, features)
    bore, shaft = case["bore_mm"] / 2, case["rod_mm"] / 2
    L, t = case["length_mm"], case["plunger_mm"]
    outer, piston = dims["barrel_od_mm"] / 2, dims["plunger_od_mm"] / 2
    plate, hole, offset = features["plate_mm"], features["port_diameter_mm"] / 2, features["port_offset_mm"]
    gland = shaft + features["shaft_radial_clearance_mm"]
    width, depth, pitch = features["groove_width_mm"], features["groove_depth_mm"], features["groove_pitch_mm"]
    bdc, rod_length = dims["bdc_mm"], dims["rod_length_mm"]
    back = bdc - t / 2
    rod_z = back - rod_length

    import cadquery as cq

    def cylinder(radius, z, height, x=0.0):
        return cq.Solid.makeCylinder(radius, height, (x, 0, z))

    def face(z, rear=False):
        shape = cylinder(outer, z, plate)
        for x in (-offset, offset):
            shape = shape.cut(cylinder(hole, z, plate, x))
        if rear:
            shape = shape.cut(cylinder(gland, z, plate))
        return shape

    plunger = cylinder(piston, back, t)
    for sign in (-1, 1):
        z = bdc + (sign * pitch - width) / 2
        ring = cylinder(bore, z, width).cut(cylinder(piston - depth, z, width))
        plunger = plunger.cut(ring)
    parts = {
        "barrel": cylinder(outer, 0, L).cut(cylinder(bore, 0, L)),
        "cap": face(L),
        "rear": face(-plate, rear=True),
        "plunger": plunger,
        "rod": cylinder(shaft, rod_z, rod_length),
    }
    # Independent analytical volumes and bounds, retained for the STEP round trip.
    net_plate = pi * (outer**2 - 2 * hole**2) * plate
    groove_volume = pi * (piston**2 - (piston - depth)**2) * width
    expected = {
        "barrel": (pi * (outer**2 - bore**2) * L, outer, 0, L),
        "cap": (net_plate, outer, L, L + plate),
        "rear": (net_plate - pi * gland**2 * plate, outer, -plate, 0),
        "plunger": (pi * piston**2 * t - 2 * groove_volume, piston, back, back + t),
        "rod": (pi * shaft**2 * rod_length, shaft, rod_z, back),
    }

    def check(name, shape):
        volume, radius, lo, hi = expected[name]
        if not shape.isValid() or len(shape.Solids()) != 1:
            raise ValueError(f"Invalid solid for {name}")
        if not isclose(shape.Volume(), volume, rel_tol=1e-8, abs_tol=1e-7):
            raise ValueError(f"Volume mismatch for {name}")
        box = shape.BoundingBox()
        bounds = (box.xmin, box.ymin, box.zmin, box.xmax, box.ymax, box.zmax)
        target = (-radius, -radius, lo, radius, radius, hi)
        if not all(isclose(v, w, abs_tol=1e-6) for v, w in zip(bounds, target)):
            raise ValueError(f"Bounding box mismatch for {name}")

    assembly = cq.Assembly(name="PEAR")
    for name, part in parts.items():
        check(name, part)
        assembly.add(part, name=name)
    for first, second in combinations(parts, 2):
        overlap = parts[first].intersect(parts[second])
        if sum(s.Volume() for s in overlap.Solids()) > 1e-7:
            raise ValueError(f"Interference between {first} and {second}")

    step = str(folder / "pump.step")
    assembly.export(step, exportType="STEP", mode="default")
    solids = cq.importers.importStep(step).solids().vals()
    if len(solids) != len(parts):
        raise ValueError("Unexpected component count in STEP assembly")
    # Distinct minimum axial positions identify each component without relying
    # on persistence of names through neutral-file conversion.
    names = sorted(parts, key=lambda key: expected[key][2])
    for name, shape in zip(names, sorted(solids, key=lambda s: s.BoundingBox().zmin)):
        check(name, shape)

    for name, part in parts.items():
        path = folder / f"{name}.stl"
        if not part.exportStl(str(path), tolerance=0.01, angularTolerance=0.08,
                              relative=False) or path.stat().st_size <= 84:
            raise ValueError(f"Could not export mesh for {name}")
    return {
        "step_solids": len(solids), **dims,
        "rear_vents": 2 if case["mode"] == "I" else 0,
        "step_volume_mm3": sum(shape.Volume() for shape in solids),
        **{f"{name}_volume_mm3": part.Volume() for name, part in parts.items()},
    }
