"""Feature-level checks for one nominal STEP solid. All linear dimensions are mm.

A bore number indexes the measured walls in the hashed geometry record.
Drawing instructions and actual cutters are user inputs, never STEP guesses.
"""
from decimal import Decimal

from . import manufacturing, tube_stock

TAP_SOURCE = "https://voelkel.com/en/product-info/instructions-for-use/tap-drill-size-chart"
DEPTH_SOURCE = "https://unisig.com/wp-content/uploads/2016/08/UNISIG-Deep-Hole-Drilling-Technical-Reference.pdf"
BORE_SOURCE = "https://www.sandvik.coromant.com/en-gb/knowledge/boring"
CORNER_SOURCE = "https://www.sandvik.coromant.com/en-gb/knowledge/milling/milling-inside-corners"
# VÖLKEL guide, reviewed 2026-12-26. Nominal diameter, pitch, cutting-tap
# pre-drill. Keep the published rounding. These are not forming-tap sizes.
TAPS = {f"M{d} × {p:g}": (d, p, pilot) for d, p, pilot in (
    (3, .5, 2.5), (4, .7, 3.3), (5, .8, 4.2), (6, 1, 5), (6, .75, 5.2),
    (8, 1.25, 6.8), (8, 1, 7), (10, 1.5, 8.5), (10, 1.25, 8.8),
    (12, 1.75, 10.2), (12, 1.5, 10.5), (12, 1.25, 10.8))}
ROLES = ("plain", "port", "thread", "seat")
CALL = dict(role="plain", tap="", engagement="", chamfer="", clearance="", point="",
            seat_min="", seat_max="", od_min="", od_max="", fit="check")
TOOLS = {"insert_width": "insert width", "insert_depth": "grooving reach",
         "end_mill": "end mill diameter", "ld": "available drill L/D",
         "sink_angle": "countersink included angle", "counterbore": "counterbore cutter diameter",
         "seat_band": "achievable bore tolerance band"}
EPS = manufacturing._EPS_MM


def defaults():
    return dict(**tube_stock.defaults(), drawing="", bores={}, tools={})


def scope(site, values):
    return "/".join((site, values["process"], values["axis"]))


def _value(text, label, zero=False):
    result = manufacturing._number(text, label, zero)
    if result is not None and result > 1e9:
        raise ValueError(f"Check the units for {label}.")
    return result


def _valid_fields(row, keys):
    return (isinstance(row, dict) and row.keys() == keys
            and all(isinstance(v, str) and len(v) <= 80 and v.isprintable() for v in row.values()))


def validate(part, raw):
    """Check every saved scope, including inactive tools, before accepting a plan."""
    if (not isinstance(raw, dict) or raw.keys() != defaults().keys()
            or not isinstance(raw["bores"], dict) or not isinstance(raw["tools"], dict)
            or not _valid_fields({k: raw[k] for k in ("drawing", *tube_stock.defaults())},
                                 {"drawing", *tube_stock.defaults()})
            or raw["stock_mode"] not in ("solid", "tube")):
        raise ValueError("Invalid feature review settings.")
    _value(raw["tube_id"], "tube ID")
    _value(raw["inside_allowance"], "inside allowance", True)
    for k, c in raw["bores"].items():
        if (not isinstance(k, str) or not k.isascii() or not k.isdecimal() or not 1 <= int(k) <= len(part["bores"])
                or str(int(k)) != k or not _valid_fields(c, CALL.keys())
                or c["role"] not in ROLES or (c["tap"] and c["tap"] not in TAPS)
                or c["fit"] not in ("check", "clearance", "interference")):
            raise ValueError("Invalid bore number or drawing callout.")
        for key in c.keys()-{"tap", "role", "fit"}:
            _value(c[key], key.replace("_", " "), key in ("chamfer", "point", "clearance"))
    valid = {f"{s}/{p}/{a}" for s in ("manual", "roberts", "mechspace")
             for p in ("mill", "turn", "turn_mill") for a in "XYZ"}
    for name, tools in raw["tools"].items():
        if name not in valid or not _valid_fields(tools, TOOLS.keys()):
            raise ValueError("Unknown cutting tool fields or setup.")
        for key, value in tools.items():
            _tool_value(key, value)


def _tool_value(k, text):
    n = _value(text, TOOLS[k])
    if k == "sink_angle" and n is not None and n >= 180:
        raise ValueError("Use a countersink angle under 180 degrees.")
    return n


def _ring(axis, centre, diameter, length, second=None):
    # Wire rings are a location cue, never a replacement for the actual CAD face.
    if axis not in ("X", "Y", "Z"):
        return [0]
    return [1, *centre, "XYZ".index(axis), diameter, length, diameter if second is None else second]


def _thread(f, c, bore, options):
    f.update(name=f"Thread · bore {f['id'][1:]}", status="review", source=TAP_SOURCE,
             operation="Confirm the cutting tap, pilot and inspection gauge against the drawing.")
    if not c["tap"]:
        f["detail"] = "Select a metric thread from the drawing. The STEP diameter does not specify pitch."
        return
    nominal, pitch, pilot = TAPS[c["tap"]]
    f.update(tap_drill_mm=pilot, nominal_mm=nominal, pitch_mm=pitch)
    f["name"] += "  /  " + c["tap"]
    f["operation"] = (f"Check a Ø{pilot:g} mm pilot for the {c['tap']} cutting tap. "
                      "Confirm the actual tool, material and thread gauge.")
    d = bore["diameter_mm"]
    if abs(d-nominal) <= EPS:
        notes = ["STEP matches the major diameter. Confirm a cosmetic thread before drilling."]
    elif abs(d-pilot) <= EPS:
        notes = ["STEP matches the guide pilot. Verify the finished minor diameter."]
    else:
        notes = ["STEP differs from both the nominal thread and the guide pilot. Resolve the drawing."]
        if d > nominal+EPS:
            f["status"] = "blocked"
    if options["limit_tool_diameter"] is not None and pilot > options["limit_tool_diameter"]+EPS:
        notes.append("Pilot exceeds the recorded drill diameter. Check alternative preparation.")
    length = _value(c["engagement"], "required thread length")
    if length is None:
        notes.append("Enter required full thread length.")
    else:
        f["thread_length_mm"] = length
        notes.append(f"Required full thread {length:g} mm.")
        if length > bore["length_mm"]+EPS:
            f["status"] = "blocked"
            notes.append("Thread is longer than this cylindrical land.")
        if bore["kind"] == "blind":
            extras = [_value(c[k], k, True) for k in ("chamfer", "clearance", "point")]
            if None in extras:
                notes.append("Enter axial tap lead, bottom clearance and drill point height.")
            else:
                tip = length + sum(extras)
                f["tip_mm"] = tip
                notes.append(f"Drill tip depth {tip:.6g} mm. Check the flat floor and remaining wall.")
                if tip > bore["length_mm"]+EPS:
                    f["status"] = "blocked"
                    notes.append("Tip exceeds the modelled flat floor. Revise the tool or drawing.")
    f["detail"] = " ".join(notes)


def _seat(f, c, tools):
    f.update(name=f"Bearing seat · bore {f['id'][1:]}", status="review", source=BORE_SOURCE,
             operation="Check finish boring or reaming allowance. Inspect bore size, axis, roundness and finish.")
    keys = ("seat_min", "seat_max", "od_min", "od_max")
    for k in keys:
        _value(c[k], k.replace("_", " "))
    if any(not c[k].strip() for k in keys):
        f["detail"] = "Enter absolute limits for the housing bore and mating bearing OD from their drawings."
        return
    lo, hi, small, large = (Decimal(c[k].strip()) for k in keys)
    if hi < lo or large < small:
        raise ValueError("A maximum diameter is below its minimum.")
    minimum, maximum = lo-large, hi-small
    kind = "clearance" if minimum > 0 else "interference" if maximum < 0 else "transition or line fit"
    f.update(clearance_min_mm=float(minimum), clearance_max_mm=float(maximum), fit=kind)
    notes = [f"Diametral clearance {minimum:+f} to {maximum:+f} mm · {kind}.",
             f"Seat {lo}–{hi} mm. Bearing OD {small}–{large} mm."]
    if c["fit"] != "check":
        notes.append("Required " + c["fit"] + ".")
        if kind != c["fit"]:
            f["status"] = "blocked"
            notes.append("Limits cannot guarantee this fit.")
    if not float(lo)-EPS <= f["diameter_mm"] <= float(hi)+EPS:
        notes.append("STEP nominal lies outside the entered seat limits. Confirm drawing deviations.")
    band = _tool_value("seat_band", tools["seat_band"])
    if band is not None:
        notes.append(f"Process band {band:g} mm against {hi-lo} mm permitted.")
        if Decimal(tools["seat_band"]) > hi-lo:
            f["status"] = "blocked"
            notes.append("Recorded process spread exceeds the specified band.")
    f["detail"] = " ".join(notes)


def _bore(f, c, hole, tools, options, tubing):
    d, length = hole["diameter_mm"], hole["length_mm"]
    ratio = length/d
    f.update(axis=hole["axis"], bore=int(f["id"][1:]), ratio=ratio, diameter_mm=d, length_mm=length, role=c["role"],
             marker=_ring(hole["axis"],hole["centre_mm"],d,length),
             summary=f"Ø{d:.8g} × {length:.8g} mm · {hole['axis']} · {hole['kind']} · L/D {ratio:.3g}",
             detail=hole["detail"].partition(" mm land. ")[2],
             operation="Check entry, tool reach and breakout against the drawing.")
    if tubing:
        f["operation"] = "Check the supplied tube ID and boring bar clearance."
    if c["role"] == "thread":
        _thread(f,c,hole,options)
    elif c["role"] == "seat":
        _seat(f,c,tools)
    elif c["role"] == "port":
        f.update(name=f"Port · bore {f['id'][1:]}", status="review",
                 operation="Confirm port depth, sealing face and connector clearance. Deburr and inspect the passage.")
    reach = options["limit_reach"]
    if c["role"] in ("seat", "thread") and hole["kind"] not in ("through", "blind"):
        f["detail"] += " Check the unresolved bore ends, adjoining steps and full usable depth."
    if hole.get("conflict"):
        f["status"] = "blocked"
        f["detail"] += " " + hole["conflict"]
    elif f["status"] == "measured" and (hole["kind"] not in ("blind", "through")
            or hole["axis"] != options["axis"] or (reach is not None and length > reach+EPS)):
        f["status"] = "review"
    available = _tool_value("ld", tools["ld"])
    # Wall span / diameter is a geometric indicator. Drill approach and
    # breakout are unknown. A flag alone cannot establish infeasibility.
    check_ratio = length / f.get("tap_drill_mm", d)
    if not tubing and (check_ratio >= 10 or (available is not None and check_ratio > available+EPS)):
        if f["status"] != "blocked":
            f["status"] = "review"
        if "tap_drill_mm" in f:
            f["detail"] += f" Land length / guide pilot diameter is {check_ratio:.3g}."
        f["detail"] += " Review reach, coolant and chip removal for this land L/D."
        if available is not None and check_ratio > available+EPS:
            f["detail"] += f" Above the entered {available:g} L/D. Check opposed access or a different tool."
        if not f["source"]:
            f["source"] = DEPTH_SOURCE


def _groove(f, g, tools, axis, process):
    w, depth, d = g["width_mm"], g["depth_mm"], g["diameter_mm"]
    f.update(axis=axis, width_mm=w, depth_mm=depth, diameter_mm=d, marker=_ring(axis,g["centre_mm"],d,w),
             summary=f"{w:.8g} mm wide · {depth:.8g} mm radial · floor Ø{d:.8g} mm",
             status="review", detail="Confirm gland function, shoulder radii, side clearance and finish.",
             operation="Check an external grooving tool against the shoulders and floor.")
    if process == "mill":
        f["operation"] = "Confirm indexed or rotary access to the full groove."
        return
    width, reach = (_tool_value(k,tools[k]) for k in ("insert_width","insert_depth"))
    if width is not None:
        if width > w+EPS:
            f["status"] = "blocked"
            f["detail"] += " Insert is wider than the groove."
        elif width < w-EPS:
            f["detail"] += " Check axial indexing for multiple cuts."
    if reach is not None and reach+EPS < depth:
        f["status"] = "blocked"
        f["detail"] += " Insufficient radial reach."


def _recess(f, r, tools):
    d, length, pilot = r["diameter_mm"], r["depth_mm"], r["pilot_mm"]
    f.update(axis=r["axis"], entry=r["entry"], pilot_mm=pilot, bore=r["bore"], outer_bore=r["outer_bore"],
             diameter_mm=d, depth_mm=length, angle_deg=r["angle_deg"], status="review",
             summary=f"Ø{d:.8g} to Ø{pilot:.8g} mm · depth {length:.8g} mm · {r['entry']}",
             detail=f"Joins bore {r['bore']}. Check the intended seat and fastener on the drawing.",
             operation="Check flat-bottom tooling, corner clearance and pilot alignment.")
    if r["kind"] == "countersink":
        angle = r["angle_deg"]
        f["summary"] += f" · {angle:.6g}° included"
        f["operation"] = "Check a matching included-angle cutter. This may be a chamfer."
        cutter = _tool_value("sink_angle",tools["sink_angle"])
        if cutter is not None and abs(cutter-angle) > 1.e-4:
            f["status"] = "blocked"
            f["detail"] += " The selected angle differs from this cone."
    if r["kind"] == "counterbore":
        cutter = _tool_value("counterbore", tools["counterbore"])
        if cutter is not None and cutter > d+EPS:
            f["status"] = "blocked"
            f["detail"] += " Cutter diameter exceeds the recess."
        elif cutter is not None and cutter < d-EPS:
            f["detail"] += " Check interpolation or finish boring."
    centre = [(a+b)/2 for a,b in zip(r["centre_mm"], r["mouth_mm"])]
    first, second = (d,pilot) if r["entry"].startswith("-") else (pilot,d)
    if r["kind"] != "countersink":
        first = second = d
    f["marker"] = _ring(r["axis"],centre,first,length,second)


def _corner(f, corner, tools, process):
    r = corner["radius_mm"]
    f.update(sweep_deg=corner["sweep_deg"], axis=corner["axis"], radius_mm=r, length_mm=corner["length_mm"], status="review", source=CORNER_SOURCE,
             summary=f"R{r:.8g} mm · {corner['sweep_deg']:.5g}° arc · {corner['axis']} axis",
             detail="Check concave fillet, cutter engagement and holder clearance.",
             operation=f"For parallel side milling the geometric diameter ceiling is {2*r:.8g} mm. Leave path clearance.")
    if process != "turn":
        tool = _tool_value("end_mill",tools["end_mill"])
        if tool is not None and tool > 2*r+EPS:
            f["status"] = "blocked"
            f["detail"] += " End mill is too large for parallel side milling of this radius."


def apply(part, result, raw, site):
    single = raw["bores"].get("1", CALL)
    threaded = single["role"] == "thread"
    pilot = TAPS[single["tap"]][2] if threaded and single["tap"] else None
    result = tube_stock.assess(part, result, raw, pilot=pilot, threaded=threaded)
    tubing = result["tube"]["selected"] and result["tube"]["eligible"]
    options = result["inputs"]
    tools = raw["tools"].get(scope(site, options), dict.fromkeys(TOOLS, ""))
    features, errors = [], []
    measured = part.get("machining", {})
    result.update(features=features, feature_errors=errors, tool_inputs=tools, drawing=raw["drawing"])
    if measured.get("truncated"):
        result["notes"].append("Feature list incomplete. Inspect the original CAD for additional features.")
    def add(number, kind, label, point, check, *args):
        f = dict(id=number, kind=kind, name=label, centre_mm=point, status="measured",
                 summary="", detail="", operation="", source="", marker=[0])
        try:
            check(f, *args)
        except ValueError as exc:
            f.update(status="blocked",detail=str(exc))
            errors.append(f"{label} · {exc}")
        features.append(f)
        if f["status"] == "blocked":
            result["blockers"].append(f["name"]+" · "+f["detail"])
        elif f["status"] == "review" and kind != "groove":
            result["notes"].append(f["name"]+" · "+f["operation"])
        if kind != "bore" or f.get("role") != "plain":
            result["operations"].insert(-1, f["name"]+" · "+f["operation"])
    for i, hole in enumerate(result["holes"], 1):
        c = raw["bores"].get(str(i), CALL)
        add("B"+str(i),"bore",f"Bore {i}",hole["centre_mm"],_bore,c,hole,tools,options,tubing)
    for i, g in enumerate(result["grooves"],1):
        add("G"+str(i),"groove",f"Groove {i}",g["centre_mm"],_groove,g,tools,options["axis"],options["process"])
    for i,r in enumerate(measured.get("recesses",[]),1):
        add("R"+str(i),r["kind"],r["kind"].capitalize()+f" {i} candidate",r["centre_mm"],_recess,r,tools)
    for i,c in enumerate(measured.get("corners",[]),1):
        add("C"+str(i),"corner",f"Internal corner {i}",c["centre_mm"],_corner,c,tools,options["process"])
    if any(c["role"] == "thread" for c in raw["bores"].values()):
        result["tools"] = [t for t in result["tools"] if t["name"] != "Spotting and drilling tools"]
        other = [h for i,h in enumerate(result["holes"],1)
                 if raw["bores"].get(str(i), CALL)["role"] != "thread"]
        if other and not tubing:
            result["tools"].insert(0, manufacturing.drill_schedule(other))
        result["tools"].insert(0,dict(name="Pilot drills and cutting taps",
            detail="Use the assigned thread guides under Features. Confirm the pilot, thread limits and gauge."))
    if any(c["role"] == "seat" for c in raw["bores"].values()):
        result["tools"].insert(0,dict(name="Seat finishing and inspection",
            detail="Select a boring tool or reamer and bore gauge against the stated limits."))
    if not raw["drawing"].strip() and any(c["role"]!="plain" for c in raw["bores"].values()):
        result["notes"].append("Record the drawing and revision for the assigned bore functions.")
    if result["blockers"]:
        result.update(status="blocked", title="Outside selected limits")
    elif result["notes"]:
        result.update(status="review", title="Review required")
    return result
