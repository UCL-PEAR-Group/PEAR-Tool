"""Conservative STEP feature candidates, measured before tessellation.

Only adjacent analytic faces count. A seat and a counterbore, or a chamfer
and a countersink, can have identical geometry. The drawing decides their use.
Numbers refer to the 1-based order of the original part's cylindrical lands.
"""
from math import cos, degrees, dist, hypot, isclose, pi, sin

from .step_geometry import AXES, EPS, _bounds, _cylinder

MAX_FEATURES = 256


def _offset(point, direction, length):
    return [x+d*length for x, d in zip(point, direction)]


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _land_key(wall):
    # Match the grouping precision used by step_geometry._surfaces, including
    # cylinders exported as multiple faces. Always report unrounded dimensions.
    return (*(round(x, 9) for x in wall["direction"]),
            *(round(x, 6) for x in (*wall["centre_mm"], wall["diameter_mm"], wall["length_mm"])))


def _joint(wall, normal, end):
    return (abs(_dot(wall["direction"], normal)) >= 1-1e-10
            and dist(_offset(wall["centre_mm"], normal, wall["length_mm"]/2), end) <= EPS)


def _shoulder(face, edges, ids, bores):
    # The annular shoulder must share its two complete rings with the two
    # cylindrical lands. Coaxial but disconnected holes are insufficient.
    if len(ids) != 2 or None in ids or len(face.Wires()) != 2:
        return None
    i, j = sorted(ids, key=lambda k: (bores[k-1]["diameter_mm"], k))
    pilot, outer = bores[i-1], bores[j-1]
    d, diameter = pilot["diameter_mm"], outer["diameter_mm"]
    area = pi*(diameter-d)*(diameter+d)/4
    if diameter-d <= EPS or not isclose(face.Area(), area, rel_tol=1e-8):
        return None
    if not all(e.geomType() == "CIRCLE" for e in edges):
        return None
    end = face.Center().toTuple()
    normal = face.normalAt().toTuple()  # points into the larger cavity
    if not (_joint(pilot, normal, end) and _joint(outer, [-x for x in normal], end)):
        return None
    depth = outer["length_mm"]
    return dict(kind="step", bore=i, outer_bore=j, axis=pilot["axis"], diameter_mm=diameter,
                pilot_mm=d, depth_mm=depth, angle_deg=None, centre_mm=list(end),
                mouth_mm=_offset(end, normal, depth)), normal


def _cone(face, surface):
    """Return the two end circles of an inward-facing conical frustum."""
    cone = surface.Cone()
    origin, axis = cone.Location().Coord(), cone.Axis().Direction().Coord()
    angle = cone.SemiAngle()
    a, b = surface.FirstVParameter(), surface.LastVParameter()
    u = (surface.FirstUParameter()+surface.LastUParameter())/2
    normal, point = face.normalAt(u, (a+b)/2)
    centre = _offset(origin, axis, (a+b)/2*cos(angle))
    if _dot(normal.toTuple(), [x-y for x, y in zip(point.toTuple(), centre)]) >= 0:
        return None
    ends = [(cone.RefRadius()+v*sin(angle), _offset(origin, axis, v*cos(angle))) for v in (a, b)]
    # A cone that ends at or crosses its apex can be a drill point.
    if ends[0][0]*ends[1][0] <= 0:
        return None
    (r, end), (radius, mouth) = sorted((abs(rad), pt) for rad, pt in ends)
    depth = dist(end, mouth)
    if min(r, radius-r, depth) <= EPS:
        return None
    return dict(kind="countersink", outer_bore=None, diameter_mm=2*radius, pilot_mm=2*r,
                depth_mm=depth, angle_deg=2*degrees(abs(angle)), centre_mm=end, mouth_mm=mouth)


def _taper(record, faces, owners, bores):
    # A partial cone from a cross-cut or intersecting pocket is not a seat.
    d, diameter = record["pilot_mm"], record["diameter_mm"]
    area = pi*(diameter+d)/2*hypot((diameter-d)/2, record["depth_mm"])
    if not isclose(sum(f.Area() for f in faces), area, rel_tol=1e-8):
        return None
    rim = [e for f in faces for e in f.Edges()
           if e.geomType() == "CIRCLE" and abs(2*e.radius()-d) <= EPS]
    ids = {owners.get(e) for e in rim}
    if len(ids) != 1 or None in ids or not isclose(sum(e.Length() for e in rim), pi*d, rel_tol=1e-8):
        return None
    i, = ids
    pilot = bores[i-1]
    end = record["centre_mm"]
    normal = [(x-y)/record["depth_mm"] for x, y in zip(record["mouth_mm"], end)]
    if abs(pilot["diameter_mm"]-d) > EPS or not _joint(pilot, normal, end):
        return None
    return dict(record, bore=i, axis=pilot["axis"]), normal


def _corner(wall, faces, normals):
    """Constant-radius internal arc between two tangent planar walls.

    Exclude cut-through holes, convex rounds and partial drill breakouts. A
    semicircular slot end can qualify. The axis determines cutter orientation.
    """
    radius, length = wall["diameter_mm"]/2, wall["length_mm"]
    sweep = sum(span for _, span in faces)
    if not 0 < sweep <= pi+1e-9:
        return None
    if not isclose(sum(f.Area() for f, _ in faces), radius*length*sweep, rel_tol=1e-8):
        return None
    tangents = []
    for face, _ in faces:
        for edge in face.Edges():
            n = normals.get(edge)
            if n is None or abs(edge.Length()-length) > EPS:
                continue
            if (abs(_dot(edge.tangentAt().toTuple(), wall["direction"])) >= 1-1e-10
                    and dist(_offset(edge.Center().toTuple(), n, radius), wall["centre_mm"]) <= EPS):
                tangents.append(n)
    if len(tangents) != 2 or abs(_dot(*tangents)-cos(sweep)) > 1e-8:
        return None
    return dict(axis=wall["axis"], radius_mm=radius, length_mm=length,
                centre_mm=wall["centre_mm"], sweep_deg=degrees(sweep))


def measure(solid, part):
    """Measure one placed solid in mm without modifying the input or its order."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    bores = part["bores"]
    index = {_land_key(b): i for i, b in enumerate(bores, 1)}
    cones, partial, owners, planes = {}, {}, {}, []
    for face in solid.Faces():
        kind = face.geomType()
        if kind == "CYLINDER":
            surface = BRepAdaptor_Surface(face.wrapped)
            inside, wall = _cylinder(face, surface)
            if not inside:
                continue
            key = _land_key(wall)
            if key in index:
                for edge in face.Edges():
                    if edge.geomType() == "CIRCLE":
                        owners[edge] = index[key]
            else:
                span = surface.LastUParameter()-surface.FirstUParameter()
                partial.setdefault(key, (wall, []))[1].append((face, span))
        elif kind == "CONE" and bores:
            band = _cone(face, BRepAdaptor_Surface(face.wrapped))
            if band:
                key = tuple(round(n, 6) for n in (*band["centre_mm"], *band["mouth_mm"],
                                                   band["pilot_mm"], band["diameter_mm"]))
                cones.setdefault(key, (band, []))[1].append(face)
        elif kind == "PLANE":
            planes.append(face)

    recesses, corners = [], []
    normals, supports = {}, {}
    truncated = False

    def add(pair):
        nonlocal truncated
        if not pair:
            return
        record, n = pair
        mouth = record["mouth_mm"]
        if record["axis"] == "inclined":
            # Check the support plane in a temporary frame for a rotated part.
            # Bound the cost for files with many differently inclined axes.
            import cadquery as cq
            direction = tuple(round(x, 12) for x in n)
            if direction not in supports:
                if len(supports) >= 16:
                    truncated = True
                    return
                frame = cq.Location(cq.Plane((0, 0, 0), normal=n))
                supports[direction] = _bounds(solid.moved(frame.inverse))[1][2]
            exterior = abs(_dot(n, mouth)-supports[direction]) <= EPS
            record["entry"] = "inclined"
        else:
            i = AXES.index(record["axis"])
            bound = part["max_mm" if n[i] > 0 else "min_mm"][i]
            exterior = abs(mouth[i]-bound) <= EPS
            record["entry"] = ("+" if n[i] > 0 else "-")+record["axis"]
        if exterior and record["kind"] == "step":
            record["kind"] = "counterbore"
        if not exterior and record["kind"] == "countersink":
            return  # an internal taper has no proven exposed opening
        recesses.append(record)

    for face in planes:
        if not partial and len(bores) < 2:
            break
        edges = face.Edges()
        if len(bores) >= 2:
            add(_shoulder(face, edges, {owners.get(e) for e in edges}, bores))
        if partial:
            n = face.normalAt().toTuple()
            normals.update((e, n) for e in edges if e.geomType() == "LINE")
    for band, faces in cones.values():
        add(_taper(band, faces, owners, bores))
    for wall, faces in partial.values():
        corner = _corner(wall, faces, normals)
        if corner:
            corners.append(corner)

    recesses.sort(key=lambda r: (r["bore"], r["centre_mm"], r["kind"], r["diameter_mm"]))
    corners.sort(key=lambda c: (c["radius_mm"], c["centre_mm"], c["axis"]))
    return dict(recesses=recesses[:MAX_FEATURES], corners=corners[:MAX_FEATURES],
                truncated=truncated or max(len(recesses), len(corners)) > MAX_FEATURES)
