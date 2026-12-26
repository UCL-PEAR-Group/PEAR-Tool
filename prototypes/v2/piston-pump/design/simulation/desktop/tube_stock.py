"""Screen a purchased concentric tube against a measured, straight annular solid.

Dimensions are in mm. For the comparison both blanks have the same outside
diameter, cut length, density and price per kg. The ID is a user input.
"""
import math

from . import manufacturing


def defaults():
    return dict(stock_mode="solid", tube_id="", inside_allowance="1")


def eligible(part, result):
    """Require a single matching pair of complete cylindrical lands, end to end."""
    inputs = result["inputs"]
    axis = inputs["axis"]
    profile = part["turning"][axis]
    if (inputs["process"] not in ("turn", "turn_mill") or not profile["coaxial"]
            or profile.get("box_fallback") or profile["extra_faces"]
            or part["partial_cylinders"] or part["complex_faces"]
            or len(part["bores"]) != 1 or len(profile["outer_lands"]) != 1):
        return False
    inner, outer = part["bores"][0], profile["outer_lands"][0]
    d, D = inner["diameter_mm"], outer["diameter_mm"]
    if inner["kind"] != "through" or not 0 < d < D:
        return False
    i = "XYZ".index(axis)
    length = part["size_mm"][i]
    for land in (inner, outer):
        if (land["axis"] != axis
                or abs(land["length_mm"] - length) > manufacturing._EPS_MM
                or math.dist(land["centre_mm"], profile["centre_mm"]) > manufacturing._EPS_MM):
            return False
    # Independent of the chosen blank. Reject extra material or voids that
    # cannot be accounted for by the two wall measurements.
    volume = math.pi/4 * (D-d) * (D+d) * length
    return (0 < volume < math.inf
            and math.isclose(volume, part["volume_mm3"], rel_tol=1e-7))


def _maximum(mm):
    # A maximum inside diameter must never be rounded up as a minimum OD is.
    if mm < .001 or mm > 1e9:
        return str(mm)
    return f"{math.floor(mm * 1000) / 1000:.3f}".rstrip("0").rstrip(".")


def _tube_tools(result):
    """Avoid suggesting pilot drilling as a necessary operation on an open tube."""
    result["notes"][:] = [n for n in result["notes"]
                          if n not in (manufacturing.DRILL_UNKNOWN, manufacturing.DRILL_OVERSIZE)]
    result["tools"] = [t for t in result["tools"] if t["name"] != "Spotting and drilling tools"]
    result["tools"].insert(0, dict(name="Tube workholding and bore inspection",
                                  detail="Check jaw support, wall thickness and bore runout. Confirm boring tool access."))
    result["operations"] = ["Inspect tube OD, ID and concentricity before machining.", *result["operations"]]
    result["holes"] = [dict(h, detail=h["detail"].partition(" mm land.")[0] +
                            " mm land. Confirm finishing access from the supplied ID.")
                       if " mm land." in h["detail"] else h for h in result["holes"]]


def assess(part, result, raw, *, pilot=None, threaded=False):
    """Return a fresh assessment. Apply once, after evaluating the solid envelope."""
    opts = defaults() | raw
    if opts["stock_mode"] not in ("solid", "tube"):
        raise ValueError("Choose solid or tube stock.")
    selected = opts["stock_mode"] == "tube"
    possible = eligible(part, result)
    bore = part["bores"][0]["diameter_mm"] if possible else None
    meta = dict(eligible=possible, selected=selected, bore_mm=bore, max_id_mm=None, id_mm=None,
                inside_allowance_mm=None, wall_mm=None, saved_pct=None, saved_mm3=None,
                saved_kg=None, saved_gbp=None, solid_mm3=result["stock_mm3"],
                solid_mass_kg=result["mass_kg"], solid_cost_gbp=result["cost_gbp"], summary="")
    if not selected:
        if possible:
            meta["summary"] = "Uniform through bore. Select tube stock to check a supplied inside diameter."
        return dict(result, tube=meta)

    blockers, notes = list(result["blockers"]), list(result["notes"])
    assumptions = [s.replace("One solid blank per part.", "One tube blank per part.")
                   for s in result["assumptions"]]
    out = dict(result, tube=meta, blockers=blockers, notes=notes, assumptions=assumptions,
               stock_mm3=None, mass_kg=None, cost_gbp=None, utilisation_pct=None, removed_mm3=None)

    def issue(reason, *, blocked=True):
        meta["summary"] = reason
        (blockers if blocked else notes).insert(0, reason)
        out["status"] = "blocked" if blockers else "review"
        out["title"] = "Outside selected limits" if blockers else "Review required"
        return out

    out["stock"] = result["stock"] + " · tube ID pending"
    if not possible:
        return issue("Tube check needs a single full-length cylindrical OD and coaxial through bore on the turning axis.")
    _tube_tools(out)
    if threaded and pilot is None:
        return issue("Choose a cutting tap to check the tube ID against its pilot.", blocked=False)
    if pilot is not None and pilot < bore:
        bore = pilot
        notes.insert(0, f"Tube ID allowance uses the Ø{pilot:g} mm cutting-tap pilot.")
    allowance = manufacturing._number(opts["inside_allowance"], "radial bore allowance", zero=True)
    if allowance is None:
        raise ValueError("Enter the radial bore allowance in mm. Use zero if none is required.")
    inside = manufacturing._number(opts["tube_id"], "tube inside diameter")
    maximum = 0.0 if allowance >= bore/2 else bore - 2*allowance
    meta.update(inside_allowance_mm=allowance, max_id_mm=maximum, id_mm=inside)
    if inside is not None:
        out["stock"] = result["stock"] + f" · ID {inside:.10g} mm"
    if maximum <= 0:
        return issue("The radial bore allowance leaves no positive tube ID.")
    limit = f"Maximum ID {_maximum(maximum)} mm"
    if inside is None:
        return issue(limit + ". Enter the available tube ID to compare against solid bar.", blocked=False)
    diameter = result["dimensions"]["diameter"]
    if inside >= diameter:
        return issue("Tube ID must be smaller than the selected blank OD.")
    meta["wall_mm"] = (diameter-inside)/2
    if inside > maximum + manufacturing._EPS_MM:
        return issue(limit + ". The selected ID leaves too little material for the finished bore and allowance.")
    if result["utilisation_pct"] is None:
        return issue("Confirm the outside diameter and length before comparing tube stock.")
    length = result["dimensions"]["length"]
    volume = math.pi/4 * (diameter-inside) * (diameter+inside) * length
    nominal = part["volume_mm3"]
    if (not 0 < volume < math.inf or
            (nominal > volume and not math.isclose(nominal, volume, rel_tol=1e-7))):
        return issue("The tube cannot contain the finished solid. Recheck stock and STEP dimensions.")
    saved = math.pi/4 * inside * inside * length
    density, price = (result["inputs"][k] for k in ("density", "price"))
    mass = volume*1e-9*density if density is not None else None
    saved_mass = saved*1e-9*density if density is not None else None
    cost = mass*price if mass is not None and price is not None else None
    saved_cost = saved_mass*price if saved_mass is not None and price is not None else None
    if any(n is not None and not math.isfinite(n) for n in (saved, mass, saved_mass, cost, saved_cost)):
        raise ValueError("Check tube dimensions, density and price.")
    percentage = 100 * (inside/diameter)**2
    meta.update(saved_mm3=saved, saved_kg=saved_mass, saved_gbp=saved_cost, saved_pct=percentage,
                summary=limit + f". Tube uses {percentage:.1f}% less stock by volume than equal OD and length solid bar.")
    out.update(stock_mm3=volume, removed_mm3=max(0., volume-nominal),
               utilisation_pct=min(100., nominal/volume*100), mass_kg=mass, cost_gbp=cost)
    assumptions.append("Comparison holds OD, length, density and price per kg fixed.")
    notes.insert(0, "Confirm tube tolerances, runout, bore finishing and clamping before selecting stock.")
    if not blockers:
        out.update(status="review", title="Review required")
    return out
