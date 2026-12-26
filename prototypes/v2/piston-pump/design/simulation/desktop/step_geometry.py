"""Read placed STEP solids and collect geometric evidence for stock and process review.

Open CASCADE converts file coordinates to millimetres. All measurements use the
boundary representation before meshing. The small tolerances below are for
identifying coincident geometry, never for assigning machining tolerances.
"""
from math import cos, dist, hypot, isclose, isfinite, pi, sin
from pathlib import Path

AXES = "XYZ"
EPS = 1e-6  # mm


def _axis(direction):
    for i, axis in enumerate(AXES):
        if hypot(*(v for j, v in enumerate(direction) if j != i)) < 1e-10:
            return axis
    return "inclined"


def _radial(a, b, index):
    return hypot(*(x-y for j, (x, y) in enumerate(zip(a, b)) if j != index))


def _box_diameter(lo, hi, centre, index):
    return 2 * hypot(*(max(abs(a-c), abs(b-c)) for j, (a, b, c)
                       in enumerate(zip(lo, hi, centre)) if j != index))


def _bounds(solid):
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box

    box = Bnd_Box()
    # Never infer stock from a tessellation (a polygon can miss an extremum).
    BRepBndLib.AddOptimal_s(solid.wrapped, box, False, False)
    limits = list(box.Get())
    return limits[:3], limits[3:]


def _cylinder(face, surface):
    """Canonicalise the axis so opposite STEP parameterisations can share a land."""
    cyl = surface.Cylinder()
    direction = cyl.Axis().Direction().Coord()
    u = (surface.FirstUParameter()+surface.LastUParameter())/2
    a, b = surface.FirstVParameter(), surface.LastVParameter()
    normal, point = face.normalAt(u, (a+b)/2)
    centre = [x + d*(a+b)/2 for x, d in zip(cyl.Location().Coord(), direction)]
    inside = sum(n*(x-c) for n, x, c in zip(normal.toTuple(), point.toTuple(), centre)) < 0
    if max(direction, key=abs) < 0:
        direction = tuple(-d for d in direction)
    feature = dict(axis=_axis(direction), direction=list(direction), centre_mm=centre,
                   diameter_mm=2*cyl.Radius(), length_mm=b-a)
    return inside, feature


def _surfaces(solid):
    """Group split cylindrical faces. Omit interrupted walls and fillets as holes."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    walls = {}
    discs = []
    planes = []
    rotational = []
    other = 0
    faces = solid.Faces()
    for face in faces:
        kind = face.geomType()
        if kind == "CYLINDER":
            inner, wall = _cylinder(face, BRepAdaptor_Surface(face.wrapped))
            key = (inner, *(round(x, 9) for x in wall["direction"]),
                   *(round(x, 6) for x in (*wall["centre_mm"], wall["diameter_mm"], wall["length_mm"])))
            if key not in walls:
                walls[key] = wall, []
            walls[key][1].append(face.Area())
        elif kind in ("CONE", "TORUS"):
            surface = BRepAdaptor_Surface(face.wrapped)
            feature = surface.Cone() if kind == "CONE" else surface.Torus()
            rotational.append((_axis(feature.Axis().Direction().Coord()), feature.Location().Coord()))
        elif kind == "PLANE":
            normal = face.normalAt().toTuple()
            planes.append(_axis(normal))
            # A demonstrably flat, solid bottom distinguishes a simple blind
            # bore from a step, a recess with a pilot, or a conical drill point.
            edges = face.Edges()
            if edges and all(e.geomType() == "CIRCLE" for e in edges):
                diameter = 2*edges[0].radius()
                if isclose(face.Area(), pi*diameter**2/4, rel_tol=1e-8):
                    discs.append((face.Center().toTuple(), diameter))
        else:
            other += 1
    cylinders = []
    for key, (wall, areas) in walls.items():
        area = pi * wall["diameter_mm"] * wall["length_mm"]
        complete = area > 0 and isclose(sum(areas), area, rel_tol=1e-8)
        cylinders.append((key[0], wall, len(areas), complete))
    return cylinders, discs, planes, rotational, other


def _bore_kind(bore, lo, hi, discs):
    # Require the wall to reach both extreme planes to claim through access.
    # A blind feature must reach one extreme and end on a matching flat disc.
    if bore["axis"] != "inclined":
        i = AXES.index(bore["axis"])
        midpoint, half = bore["centre_mm"], bore["length_mm"]/2
        start, end = midpoint[i]-half, midpoint[i]+half
        first, last = abs(start-lo[i]) <= EPS, abs(end-hi[i]) <= EPS
        if first and last:
            return "through"
        if first or last:
            bottom = midpoint.copy()
            bottom[i] = end if first else start
            for centre, diameter in discs:
                if dist(bottom, centre) <= EPS and abs(diameter-bore["diameter_mm"]) <= EPS:
                    return "blind"
    return "unknown"


def _turning(i, lo, hi, walls, planes, rotational, other):
    """Choose a principal spindle axis through the largest outside cylindrical land."""
    axis = AXES[i]
    outer = [w for inner, w, _, full in walls if not inner and full and w["axis"] == axis]
    centre = [(a+b)/2 for a, b in zip(lo, hi)]
    if outer:
        main = max(outer, key=lambda w: (w["diameter_mm"], w["length_mm"]))
        centre = main["centre_mm"].copy()
        centre[i] = (lo[i]+hi[i])/2

    def off_axis(direction, point):
        return direction != axis or _radial(centre, point, i) > EPS

    non_axial = sum(p != axis for p in planes) + sum(off_axis(*r) for r in rotational)
    extra = non_axial + other
    lands = []
    for inner, wall, count, full in walls:
        if off_axis(wall["axis"], wall["centre_mm"]):
            non_axial += count
            extra += count
        elif not full:
            extra += count
        elif not inner:
            lands.append(wall)
    lands.sort(key=lambda w: w["centre_mm"][i])
    diameters = sorted({w["diameter_mm"] for w in lands})
    return dict(centre_mm=centre, outer_diameters_mm=diameters, outer_lands=lands, extra_faces=extra,
                non_axial_faces=non_axial, coaxial=bool(outer) and not extra)


def _round_stock(solid, i, lo, hi, turning):
    """Conservative diameter around the chosen axis, not an optimised nesting.

    An axial cylinder is bounded by its radius plus eccentricity. On planar
    faces the maximum distance to the spindle lies on the boundary. Lines are
    bounded by their endpoints and arcs by their entire supporting circles.
    Fall back to the enclosing box diagonal for unsupported geometries.
    """
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface

    centre = turning["centre_mm"]
    fallback = _box_diameter(lo, hi, centre, i)
    if not turning["outer_diameters_mm"]:
        return fallback, True
    radius = 0.
    for face in solid.Faces():
        kind = face.geomType()
        if kind in ("CYLINDER", "CONE", "TORUS"):
            surface = BRepAdaptor_Surface(face.wrapped)
            if kind == "TORUS":
                torus = surface.Torus()
                radius = max(radius, _radial(torus.Location().Coord(), centre, i)
                             + torus.MajorRadius() + torus.MinorRadius())
                continue
            # Even minute axis drift matters on long stock. The distance
            # bound for a straight ruling is largest at one of its endpoints.
            feature = surface.Cylinder() if kind == "CYLINDER" else surface.Cone()
            line = feature.Axis()
            if _axis(line.Direction().Coord()) != AXES[i]:
                return fallback, True
            base, angle = (feature.Radius(), 0.) if kind == "CYLINDER" else (feature.RefRadius(), feature.SemiAngle())
            for v in (surface.FirstVParameter(), surface.LastVParameter()):
                p = [x + d*v*cos(angle) for x, d in zip(line.Location().Coord(), line.Direction().Coord())]
                radius = max(radius, _radial(p, centre, i) + abs(base + v*sin(angle)))
        elif kind == "PLANE":
            for edge in face.outerWire().Edges():
                if edge.geomType() == "CIRCLE":
                    circle = BRepAdaptor_Curve(edge.wrapped).Circle()
                    radius = max(radius, _radial(circle.Location().Coord(), centre, i) + circle.Radius())
                elif edge.geomType() == "LINE":
                    for v in edge.Vertices():
                        radius = max(radius, _radial(v.toTuple(), centre, i))
                else:
                    return fallback, True
        else:
            return fallback, True
    return min(fallback, 2*radius), fallback < 2*radius - EPS


def _measure(solid, number, name, units):
    from OCP.BRep import BRep_Tool

    if not solid.isValid() or not all(BRep_Tool.IsClosed_s(s.wrapped) for s in solid.Shells()):
        raise ValueError(f"Solid {number} is invalid or open. Repair it in CAD and export again.")
    lo, hi = _bounds(solid)
    size = [b-a for a, b in zip(lo, hi)]
    volume, area = solid.Volume(), solid.Area()
    if not all(isfinite(x) and x > 0 for x in (*size, volume, area)):
        raise ValueError(f"Solid {number} has invalid dimensions, area or volume.")
    walls, discs, planes, rotational, other = _surfaces(solid)
    partial = sum(n for _, _, n, full in walls if not full)
    bores = [dict(w, kind=_bore_kind(w, lo, hi, discs)) for inner, w, _, full in walls if inner and full]
    turning = {}
    diameters = []
    for i, axis in enumerate(AXES):
        profile = _turning(i, lo, hi, walls, planes, rotational, other)
        diameter, profile["box_fallback"] = _round_stock(solid, i, lo, hi, profile)
        diameters.append(diameter)
        turning[axis] = profile
    return dict(id=number, name=name, source_units=units, min_mm=lo, max_mm=hi, size_mm=size,
                volume_mm3=volume, area_mm2=area, face_count=len(solid.Faces()), diameters_mm=diameters,
                bores=bores, complex_faces=other+len(rotational), partial_cylinders=partial, turning=turning)


def _occurrences(root, reader):
    # TopoDS iteration keeps instance placements, including repeated occurrences
    # of the same part. Reject loose surfaces rather than silently omitting them.
    stack = [root]
    while stack:
        shape = stack.pop()
        if shape.ShapeType() in ("Compound", "CompSolid"):
            stack.extend(reversed(list(shape)))
        elif shape.ShapeType() == "Solid":
            entity = reader.WS().TransferReader().EntityFromShapeResult(shape.wrapped, 1)
            # Instance labels are optional. Legacy text encodings must not
            # invalidate an otherwise readable solid or become rich text in Qt.
            label = entity.Name() if entity and hasattr(entity, "Name") else None
            try:
                name = label.ToCString() if label else ""
            except UnicodeError:
                name = ""
            name = " ".join(name.replace("<", "").replace(">", "").split())[:80]
            yield shape, name if name.isprintable() else ""
        else:
            raise ValueError("STEP contains loose faces, shells or curves. Export closed solids only.")


def read_step(path, *, max_parts=None):
    """Return (JSON-ready measurements, placed CadQuery solid) pairs in STEP order."""
    import cadquery as cq
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TColStd import TColStd_SequenceOfAsciiString as Strings

    path = Path(path)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError("The STEP file is missing or empty.")
    # Keep arbitrary binary data out of the native Part 21 parser.
    with path.open("rb") as stream:
        start = stream.read(1024).removeprefix(b"\xef\xbb\xbf").lstrip().upper()
    if start and not start.startswith((b"ISO-10303-21", b"/*")):
        raise ValueError("Select a text STEP exchange file (ISO 10303-21).")
    try:
        reader = STEPControl_Reader()
        if reader.ReadFile(str(path)) != IFSelect_RetDone:
            raise ValueError("The CAD kernel could not read this STEP file.")
        lengths = Strings()
        reader.FileUnits(lengths, Strings(), Strings())
        units = [lengths.Value(i+1).ToCString() for i in range(lengths.Size())]
        if not units or not all(u.strip() for u in units):
            raise ValueError("The STEP model has no declared length unit.")
        reader.SetSystemLengthUnit(1.)  # one model unit in memory = one millimetre
        count = reader.NbRootsForTransfer()
        if not count or reader.TransferRoots() != count:
            raise ValueError("One or more STEP roots could not be transferred.")
        result = []
        root = cq.Shape.cast(reader.OneShape())
        for number, (solid, label) in enumerate(_occurrences(root, reader), 1):
            if max_parts is not None and number > max_parts:
                raise ValueError(f"STEP contains more than {max_parts} solids. Export a smaller assembly.")
            name = f"{number:02d} · {label}" if label else f"Solid {number:02d}"
            result.append((_measure(solid, number, name, units), solid))
        if not result:
            raise ValueError("No solid bodies were found in this STEP file.")
        return result
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Cannot inspect this STEP geometry. Check the solid model in CAD.") from exc
