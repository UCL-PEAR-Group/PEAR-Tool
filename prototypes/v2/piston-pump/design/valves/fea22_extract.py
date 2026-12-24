"""Read global axial gland movement from an existing Abaqus/Standard job.

abaqus python fea22_extract.py JOB.odb MAP.csv DATUM SERVICE NEW.csv --xy-mm TOL

Use a stationary 3D pump axis, dimensions in mm, cap outward along global
+Z and rear outward along -Z. Map a unique matched plate and barrel node
at each material probe. TOL bounds their undeformed transverse mismatch
in mm. Check each probe's intended XY, side, units, design, case and seated
datum independently against the model. Keep the map, job files and command.

The result is the change in axial separation relative to the datum. It is
not an absolute gap or contact pressure. For significant rotation, sliding,
remeshing or non-matching material points, supply a different mapping method.
Only final frames of two general static steps in the same job are supported.
"""
import argparse
import csv
from math import fsum, hypot, isclose, isfinite
from pathlib import Path

KEYS = ("design", "case", "face", "probe")
MAP = KEYS + ("plate_instance", "plate_node", "barrel_instance", "barrel_node")
RESULTS = KEYS + ("opening_um",)
SIGN = {"cap": 1, "rear": -1}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_map(path):
    rows, probes, nodes = [], set(), set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        require(tuple(next(reader, ())) == MAP, "Expected columns " + ",".join(MAP))
        for row in reader:
            tag = "Map row %d. " % reader.line_num
            require(len(row) == len(MAP) and all(
                x and x == x.strip() and x.isprintable() for x in row
            ), tag + "Complete all identifiers and both node pairs.")
            key = tuple(row[:4])
            require(key[2] in SIGN, tag + "Expected cap or rear.")
            require(not rows or key[:2] == rows[0][0][:2], tag + "Mixed design or case.")
            require(key not in probes, tag + "Duplicate probe.")
            probes.add(key)
            pair = []
            for name, label in ((row[4], row[5]), (row[6], row[7])):
                require(label.isascii() and label.isdigit() and int(label) > 0,
                        tag + "Expected a positive node label.")
                node = (name, int(label))
                require(node not in nodes, tag + "Repeated instance/node " + str(node))
                nodes.add(node)
                pair.append(node)
            rows.append((key, *pair))
    require(rows, "No mapped probes.")
    return rows


def check_pairs(odb, rows, xy_mm):
    require(isfinite(xy_mm) and xy_mm >= 0, "Check the XY matching tolerance in mm.")
    instances = odb.rootAssembly.instances

    def xyz(node):
        name, label = node
        require(name in instances.keys(), "Unknown instance " + name)
        loc = instances[name].getNodeFromLabel(label).coordinates
        require(len(loc) == 3 and all(isfinite(x) for x in loc),
                "Expected finite 3D coordinates at " + str(node))
        return loc

    for key, plate, barrel in rows:
        p, b = xyz(plate), xyz(barrel)
        require(hypot(p[0]-b[0], p[1]-b[1]) <= xy_mm,
                "Plate and barrel XY differ beyond tolerance for " + str(key))


def final_u3(step, wanted):
    tag = step.name + ". "
    require(str(step.domain) == "TIME" and step.procedure in ("*STATIC", "*STATIC, DIRECT")
            and not len(step.loadCases), tag + "Use a general static step without subcases.")
    require(len(step.frames) > 0 and isfinite(step.timePeriod) and step.timePeriod > 0,
            tag + "Missing frames or duration.")
    frame = step.frames[-1]
    require(frame.incrementNumber > 0 and
            isclose(frame.frameValue, step.timePeriod, rel_tol=1e-7),
            tag + "Incomplete final frame.")
    require("U" in frame.fieldOutputs.keys(), tag + "Missing displacement field.")
    field = frame.fieldOutputs["U"]
    labels = tuple(field.componentLabels)
    require(not field.isComplex and labels.count("U3") == 1, tag + "Expected real U3.")
    index = labels.index("U3")
    found = {}
    for value in field.values:
        if str(value.position) != "NODAL" or value.instance is None:
            continue
        key = (value.instance.name, value.nodeLabel)
        if key not in wanted:
            continue
        require(key not in found, tag + "Duplicate nodal displacement at " + str(key))
        precision = str(value.precision)
        require(precision in ("SINGLE_PRECISION", "DOUBLE_PRECISION"),
                tag + "Unknown precision at " + str(key))
        raw = value.dataDouble if precision == "DOUBLE_PRECISION" else value.data
        require(len(raw) > index and isfinite(raw[index]), tag + "Invalid U3 at " + str(key))
        found[key] = float(raw[index])
    missing = wanted - found.keys()
    require(not missing, tag + "Missing nodal U3 for " + str(sorted(missing)))
    return found


def collect(odb, rows, datum, service, xy_mm):
    require(all(name in odb.steps.keys() for name in (datum, service)),
            "Both named steps must belong to this ODB.")
    before, after = odb.steps[datum], odb.steps[service]
    require(before.number < after.number, "Datum must precede service.")
    check_pairs(odb, rows, xy_mm)
    wanted = {node for _, p, b in rows for node in (p, b)}
    u0, u1 = final_u3(before, wanted), final_u3(after, wanted)
    result = []
    for key, p, b in rows:
        opening = 1000 * SIGN[key[2]] * fsum((u1[p], -u1[b], -u0[p], u0[b]))
        require(isfinite(opening), "Non-finite displacement at " + str(key))
        result.append((*key, opening))
    return result


def extract(job, mapping, datum, service, output, xy_mm, opener):
    require(not output.exists(), "Output must be a new file.")
    rows = read_map(mapping)
    status = job.with_suffix(".sta")
    lock = job.with_suffix(".lck")
    require(job.suffix.lower() == ".odb" and job.is_file() and status.is_file()
            and not lock.exists(), "Expected an inactive ODB and matching .sta file.")
    marker = "THE ANALYSIS HAS COMPLETED SUCCESSFULLY"
    with status.open(encoding="utf-8", errors="replace") as stream:
        require(any(" ".join(line.upper().split()) == marker for line in stream),
                "Cannot confirm analysis completion.")
    odb = opener(path=str(job.resolve()), readOnly=True)
    try:
        results = collect(odb, rows, datum, service, xy_mm)
    finally:
        odb.close()
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(RESULTS)
        writer.writerows(results)
    return len(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("mapping", type=Path)
    parser.add_argument("datum")
    parser.add_argument("service")
    parser.add_argument("output", type=Path)
    parser.add_argument("--xy-mm", type=float, required=True)
    args = parser.parse_args()
    from odbAccess import openOdb
    count = extract(**vars(args), opener=openOdb)
    print("Exported %d axial probes. Check mapping, solver logs and convergence." % count)
