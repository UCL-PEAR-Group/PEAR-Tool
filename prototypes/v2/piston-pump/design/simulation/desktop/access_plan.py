"""Straight entry screening. Pure calculations on measured STEP evidence in mm."""
from itertools import combinations
import math

from . import feature_plan, manufacturing

AXES = ("X", "Y", "Z")
TOOL = ("diameter", "flute", "shank", "projection", "holder", "holder_length")
BOX = ("xmin", "ymin", "zmin", "xmax", "ymax", "zmax")
DEFAULT = dict.fromkeys(TOOL + BOX, "") | dict(entry="", fixture="off", reference="", checked=False)
MAX_CHECKS = 64  # per plan, including alternative setups
EPS = manufacturing._EPS_MM


def sides(axis):
    return ["+"+axis, "-"+axis] if axis in AXES else []


def dimensions(bore, inputs):
    """Blank fields mean pending. Reject partial or impossible tools before CAD."""
    if inputs["entry"] not in ("", *sides(bore["axis"])) or inputs["fixture"] not in ("off", "box"):
        raise ValueError("Invalid approach direction or fixture mode.")
    tool = {key: feature_plan._value(inputs[key], key.replace("_", " ")) for key in TOOL}
    if tool["flute"] and tool["projection"] and tool["projection"] < tool["flute"]:
        raise ValueError("Projection must extend at least to the end of the flute.")
    fixture = None
    if inputs["fixture"] == "box":
        coords = []
        for k in BOX:
            v = inputs[k].strip()
            n = float(v) if manufacturing._NUMBER.fullmatch(v) else None
            if v and (n is None or not math.isfinite(n) or abs(n) > 1e9):
                raise ValueError(f"Check {k} in STEP coordinates.")
            coords.append(n)
        if None in coords:
            return None
        if any(hi <= lo for lo, hi in zip(coords[:3], coords[3:])):
            raise ValueError("Each fixture maximum must exceed its minimum.")
        fixture = dict(min_mm=coords[:3], max_mm=coords[3:])
    if None in tool.values() or not inputs["entry"]:
        return None
    return dict(tool=tool, fixture=fixture, entry=inputs["entry"])


def validate(part, records):
    allowed = {f"{s}/{p}/{a}" for s in ("manual", "mechspace", "roberts")
               for p in ("mill", "turn", "turn_mill") for a in AXES}
    if not isinstance(records, dict) or records.keys()-allowed:
        raise ValueError("Invalid access setup.")
    count = 0
    for group in records.values():
        if not isinstance(group, dict):
            raise ValueError("Invalid access records.")
        for k, raw in group.items():
            if (not isinstance(k, str) or not k.isascii() or not k.isdecimal() or str(int(k)) != k
                    or not 1 <= int(k) <= len(part["bores"]) or not isinstance(raw, dict)
                    or raw.keys() != DEFAULT.keys() or type(raw["checked"]) is not bool
                    or not all(isinstance(v, str) and len(v) <= 80 and v.isprintable()
                               for key, v in raw.items() if key != "checked")):
                raise ValueError("Invalid bore or access inputs.")
            try:
                data = dimensions(part["bores"][int(k)-1], raw)
                if raw["checked"] and data is None:
                    raise ValueError("Incomplete tool or fixture for a saved sweep.")
            except ValueError as exc:
                raise ValueError(f"B{k} · {exc}") from exc
            count += int(raw["checked"])
    return count


def overlay(bore, data):
    """At full insertion. The swept volume and the drawing are separate."""
    if not data:
        return [0]
    i = AXES.index(bore["axis"])
    sign = 1 if data["entry"][0] == "+" else -1
    tip = list(bore["centre_mm"])
    tip[i] -= sign*bore["length_mm"]/2
    frame = [1, *tip, i, sign, *(data["tool"][k] for k in TOOL)]
    box = data["fixture"]
    return frame + (box["min_mm"] + box["max_mm"] if box else [])


def _cover(choices, axis):
    """Enumerate at most 64 signed-direction sets. Prefer the chosen axis on ties."""
    ordered = [s for a in sorted(AXES, key=lambda v: v != axis) for s in sides(a)]
    for size in range(7):
        for group in combinations(ordered, size):
            if all(any(s in group for s in options) for options in choices):
                return list(group)
    raise ValueError("Unexpected entry direction.")


def _row(number, bore, directions, raw, sweep, result):
    options = result["inputs"]
    length, axis, reach = bore["length_mm"], bore["axis"], options["limit_reach"]
    evidence, open_sides, usable = [], [], []
    for side in sides(axis):
        probe = directions.get(side, {})
        state = probe.get("state", "unknown")
        setback = probe.get("setback_mm")
        depth = None if setback is None else length + setback
        label = state
        if state == "open" and depth is not None:
            open_sides.append(side)
            if reach is None or depth <= reach + EPS:
                usable.append(side)
            else:
                label = "short reach"
        evidence.append(dict(side=side, state=state, label=label, setback_mm=setback, depth_mm=depth,
                             detail=probe.get("detail", "No geometry check.")))
    pair = (not usable and len(open_sides) == 2 and bore["kind"] == "through" and reach is not None
            and length <= 2*reach + EPS and all(x["setback_mm"] <= EPS for x in evidence))
    entry = raw["entry"]
    if entry and entry not in sides(axis):
        raise ValueError("Approach does not match the bore axis.")
    proposal = [entry] if entry and entry in usable else [] if entry else usable
    blocked, notes = [], []
    if not evidence:
        notes.append("Inclined axis. Align the datum in CAD or review an indexed setup.")
    elif entry and entry not in usable:
        picked = next(x for x in evidence if x["side"] == entry)
        if picked["state"] == "obstructed":
            blocked.append(f"Nominal cylinder from {entry} intersects the finished part.")
        elif picked["label"] == "short reach":
            blocked.append(f"One pass from {entry} needs {picked['depth_mm']:.6g} mm from the outer plane.")
        else:
            notes.append("The chosen side has no conclusive geometric result.")
    elif not usable:
        if pair:
            notes.append("Opposed machining needs both sides. Verify overlap and alignment.")
        elif all(x["state"] == "obstructed" for x in evidence):
            notes.append("Both nominal entries intersect material. Check smaller tooling or another process.")
        else:
            notes.append("No single direction confirmed within the recorded reach.")
    if axis in AXES and axis != options["axis"]:
        notes.append(f"Reorient for {axis} access. Verify machine limits in that fixture.")
    if options["process"] == "turn" and "Off-axis" in bore.get("conflict", ""):
        notes.append("Off the spindle axis. Review milling or live tooling.")
    error = ""
    try:
        data = dimensions(bore, raw)
    except ValueError as exc:
        error, data = str(exc), None
    if raw["checked"] and not sweep:
        error = "No verified sweep result. Recheck the tool."
    if sweep and raw["checked"]:
        if sweep["state"] == "conflict":
            blocked.append(sweep["detail"])
        else:
            notes.append(sweep["detail"])
    elif any(raw[k] for k in TOOL) or raw["fixture"] == "box":
        notes.append("Sweep pending. Run the test for the chosen entry." if data
                     else "Sweep pending. Complete the tool and fixture dimensions.")
    if data:
        pilot = result["features"][number-1].get("tap_drill_mm")
        if pilot and abs(data["tool"]["diameter"]-pilot) > EPS:
            notes.append(f"Tool differs from the Ø{pilot:g} mm guide pilot. Review the thread operation.")
        if data["tool"]["diameter"] < bore["diameter_mm"]-EPS:
            notes.append("A smaller tool tests the centreline pass only. Verify the finishing path.")
        if not data["fixture"] and not sweep:
            notes.append("No fixture model included.")
    return dict(id=f"B{number}", number=number, axis=axis, diameter_mm=bore["diameter_mm"],
                length_mm=length, directions=evidence, candidates=proposal, opposed=bool(pair and not entry),
                raw=raw, error=error, frame=overlay(bore, data), ready=bool(data),
                sweep=sweep if raw["checked"] else None, blockers=blocked, notes=notes,
                detail=" ".join(blocked+notes), selected=entry, assigned=[])


def apply(part, result, site, records, sweeps):
    """Use geometric approach constraints separately from fixture and machine proof."""
    options = result["inputs"]
    axis = options["axis"]
    key = feature_plan.scope(site, options)
    group, checked = records.get(key, {}), sweeps.get(key, {})
    measured = part["access"]
    rows, needs, errors = [], [], []
    for i, (hole, evidence) in enumerate(zip(result["holes"], measured["bores"], strict=True), 1):
        row = _row(i, hole, evidence, group.get(str(i), DEFAULT), checked.get(str(i)), result)
        rows.append(row)
        if row["error"]:
            errors.append(f"B{i} · {row['error']}")
        if row["opposed"]:
            needs.extend([[s] for s in sides(row["axis"])])
        elif row["candidates"]:
            needs.append(row["candidates"])
        for msg in row["blockers"]:
            result["blockers"].append(f"B{i} · {msg}")
        if row["notes"]:
            result["notes"].append(f"B{i} · "+" ".join(row["notes"]))
    # A conical mouth or counterbore fixes a side even when a pilot can
    # be approached from either end. Count only identified external mouths.
    mouths = [(f["id"], f["entry"]) for f in result.get("features", [])
              if f["kind"] in ("counterbore", "countersink") and f["entry"] != "inclined"]
    needs.extend([[entry] for _, entry in mouths])
    cover = _cover(needs, axis)
    for row in rows:
        row["assigned"] = sides(row["axis"]) if row["opposed"] else [
            s for s in cover if s in row["candidates"]][:1]
        row["suggested"] = (row["selected"] or next(iter(row["assigned"]), "")
                            or next(iter(sides(row["axis"])), ""))
    unresolved = sum(not r["assigned"] for r in rows)
    groups = []
    for side in cover:
        ids = [r["id"] for r in rows if side in r["assigned"]] + [name for name,s in mouths if s == side]
        groups.append(dict(side=side, ids=ids))
    summary = ("   ·   ".join(g["side"]+"   "+", ".join(g["ids"]) for g in groups)
               or "No principal bore direction assigned.")
    if options["process"] == "mill":
        holding = "Review vice jaws or clamps on opposing side faces. Keep the entry and breakout clear."
    elif options["process"] == "turn":
        holding = "Check chuck support at the negative spindle end and radial tool clearance."
    else:
        holding = "Check chuck grip, then locate on the turned datum for a separate mill fixture."
    if "-"+axis in cover:
        holding += " Review access at the negative end and re-clamping."
    if len(cover) > 1:
        holding += " Plan indexing or a datum transfer between directions."
    if measured.get("truncated"):
        result["notes"].append("Access probes limited by model complexity. Review omitted entries in CAD.")
    if rows:
        result["notes"].append("Confirm workholding and approach clearances. Direction count covers bores and external recesses only.")
    result["access"] = dict(rows=rows, groups=groups, count=len(cover), unresolved=unresolved, summary=summary,
                            errors=errors, holding=holding)
    if errors:
        result["feature_errors"].extend(errors)
    if result["blockers"] or errors:
        result.update(status="blocked", title="Check inputs" if errors else "Outside selected limits")
    elif result["notes"]:
        result.update(status="review", title="Review required")
    return result


def trial(bore, entry, diameter, depth):
    """Illustrative editable dimensions for a visual trial, never inventory."""
    # Use the measured land span with extra projection to make the three
    # sections distinct in the preview. No capability is inferred.
    return dict(entry=entry, reference="Illustrative dimensions only",
                diameter=f"{diameter:.10g}", shank=f"{diameter:.10g}",
                flute=f"{depth+2:.10g}", projection=f"{depth+8:.10g}",
                holder=f"{max(20, diameter*1.6):.10g}", holder_length="25")


def trial_box(part, bore, entry):
    """Example bounding box on the low transverse edge of the entry face."""
    i = AXES.index(bore["axis"])
    u, v = [j for j in range(3) if j != i]
    lo, hi = list(part["min_mm"]), list(part["max_mm"])
    hi[u] = lo[u] + min(10., (hi[u]-lo[u])/4)
    lo[v], hi[v] = bore["centre_mm"][v]-8, bore["centre_mm"][v]+8
    if entry[0] == "+":
        lo[i], hi[i] = hi[i], hi[i]+12
    else:
        lo[i], hi[i] = lo[i]-12, lo[i]
    return dict(zip(BOX, (f"{x:.12g}" for x in lo+hi)), fixture="box")
