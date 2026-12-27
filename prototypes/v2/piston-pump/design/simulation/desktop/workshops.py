"""Local workshop evidence and per-solid checks. No web access at run time.

The published machine references are deliberately separate from usable limits.
Only an entered setup supplies measurements for manufacturing.plan.
"""
from . import access_plan, feature_plan, manufacturing

REVIEWED = "2026-12-26"
LIMITS = tuple(k for k in manufacturing.defaults() if k.startswith("limit_"))
CHECKS = {"access": "Project access", "tools": "Tooling and fixtures", "stock_check": "Stock and grade"}
SITES = {
    "manual": dict(name="Custom", location="", source="", guidance="", equipment="", route=""),
    "mechspace": dict(
        name="MechSpace", location="44 Wicklow Street · King’s Cross",
        source="https://www.ucl.ac.uk/engineering/mechanical-engineering/about/facilities/mechspace",
        guidance="Check the setup, operator training and booking with the MechSpace technicians.",
        equipment="CNC turning and milling. Also routing, laser cutting, 3D printing and precision measurement.",
        route="Mechanical Engineering student projects"),
    "roberts": dict(
        name="Roberts G13", location="Roberts Building · Ground floor",
        source="https://www.ucl.ac.uk/engineering/biochemical-engineering/about/design-and-fabrication-facility",
        guidance="Check MECH0073 eligibility with G13. Discuss the job before a requisition with grant details and supervisor signature.",
        equipment="Six CNC mills and four CNC lathes. Manual milling and turning, waterjet, laser and 3D printing.",
        route="Design and Fabrication Facility"),
}
UCL = ("mechspace", "roberts")
# The case study names the families. The linked Pro specifications do not
# identify the variant, accessories or fixtures installed on a particular day.
DENFORD = "https://denford.co.uk/case-studies/ucl-case-study"
STAFF = "https://www.ucl.ac.uk/engineering/mechanical-engineering/people/professional-services"
REFERENCES = (
    dict(process="turn", family="Turn 270", label="Turn 270 Pro",
         detail="Ø190 mm swing over bed · 270 mm between centres",
         url="https://denford.co.uk/products/turn-270-pro-lathe"),
    dict(process="turn", family="Turn 370", label="Turn 370 Pro",
         detail="Ø260 mm swing over bed · 370 mm between centres",
         url="https://denford.co.uk/products/turn-370-pro-lathe"),
    dict(process="mill", family="VMC 1300", label="VMC 1300 Pro",
         detail="Travel in mm · X 250 with tool changer or 375 without · Y 160 · Z 235",
         url="https://denford.lon1.digitaloceanspaces.com/files/VMC-1300-Pro.pdf"),
)


def blank():
    return dict.fromkeys((*LIMITS, "machine", "evidence"), "") | dict.fromkeys(CHECKS, "unknown")


def new(settings):
    # A legacy plan's machine limits have no attributable workshop.
    return dict(site="manual", records={"manual": blank() | {k: settings[k] for k in LIMITS}})


def key(site, settings):
    if site == "manual":
        return site
    return "/".join((site, settings["process"], settings["axis"]))


def current(book, settings, site=None):
    return book["records"].get(key(site or book["site"], settings), blank())


def switch(book, settings, site):
    if site not in SITES:
        raise ValueError("Unknown workshop.")
    book["site"] = site
    setup = current(book, settings)
    settings.update({k: setup[k] for k in LIMITS})


def change(book, settings, field, value):
    """Invalidate job-specific evidence when the setup it refers to changes."""
    site = book["site"]
    if field in LIMITS or field in CHECKS or field in ("machine", "evidence"):
        setup = book["records"].setdefault(key(site, settings), blank())
        if field in CHECKS and value not in ("unknown", "yes", "no"):
            raise ValueError("Select a recorded workshop response.")
        if setup[field] == value:
            return False
        if field in LIMITS:
            settings[field] = value
        if field not in CHECKS and site != "manual":
            setup.update(dict.fromkeys(CHECKS, "unknown"))
        setup[field] = value
    elif field in settings:
        settings[field] = value
        if field in ("process", "axis"):
            switch(book, settings, site)
        elif field not in ("density", "price"):
            for name, setup in book["records"].items():
                if name != "manual":
                    setup.update(dict.fromkeys(CHECKS, "unknown"))
    else:
        return False
    return True


def validate(book, settings):
    if (not isinstance(book, dict) or book.keys() != {"site", "records"}
            or not isinstance(book["site"], str) or book["site"] not in SITES
            or not isinstance(book["records"], dict) or "manual" not in book["records"]):
        raise ValueError("Invalid workshop selection.")
    allowed = {key(site, dict(process=p, axis=a)) for site in SITES
               for p in ("turn", "mill", "turn_mill") for a in "XYZ"}
    for name, setup in book["records"].items():
        if (name not in allowed or not isinstance(setup, dict) or setup.keys() != blank().keys()
                or not all(isinstance(v, str) and len(v) <= 80 and v.isprintable() for v in setup.values())
                or not all(setup[k] in ("unknown", "yes", "no") for k in CHECKS)):
            raise ValueError("Invalid saved workshop setup.")
        for k in LIMITS:
            manufacturing._number(setup[k], k.replace("_", " "))
    if any(current(book, settings)[k] != settings[k] for k in LIMITS):
        raise ValueError("Saved limits differ from the selected workshop.")


def details(site, setup, process):
    fields = dict(id=site, reviewed=REVIEWED, **SITES[site], **setup)
    if site == "mechspace":
        fields.update(inventory=DENFORD, contacts=STAFF,
                      references=[dict(r) for r in REFERENCES if process in ("turn_mill", r["process"])])
    return fields


def assess(part, settings, book, site=None, features=None, access=None, sweeps=None):
    """Identical part and blank at each site. Recompute using only that site's inputs."""
    site = site or book["site"]
    setup = current(book, settings, site)
    raw = settings | {k: setup[k] for k in LIMITS}
    result = manufacturing.plan(part, raw)
    if features is not None:
        result = feature_plan.apply(part, result, features, site)
        if "access" in part:
            access_plan.apply(part, result, site, access or {}, sweeps or {})
    result["workshop"] = details(site, setup, raw["process"])
    if site == "manual":
        return result
    blockers, notes = result["blockers"], result["notes"]
    for k, label in CHECKS.items():
        if setup[k] == "no":
            blockers.insert(0, f"{label} unavailable at {SITES[site]['name']} for this setup.")
    missing = [label.lower() for k, label in CHECKS.items() if setup[k] == "unknown"]
    if missing:
        notes.insert(0, "Confirm " + ", ".join(missing) + " with " + SITES[site]["name"] + ".")
    if not setup["machine"].strip() or not setup["evidence"].strip():
        notes.append("Record the machine or machine pair and the source of the usable limits.")
    if blockers:
        result.update(status="blocked", title="Outside selected limits")
    elif notes:
        result.update(status="review", title="Review required")
    result["assumptions"].append("Workshop checks are user records. Verify availability before booking.")
    return result


def compare(part, settings, book, features=None, access=None, sweeps=None):
    rows = []
    for site in UCL:
        try:
            result = assess(part, settings, book, site, features, access, sweeps)
            rows.append(dict(site=result["workshop"], status=result["status"], title=result["title"],
                             blockers=result["blockers"], notes=result["notes"]))
        except ValueError as exc:
            props = details(site, current(book, settings, site), settings["process"])
            rows.append(dict(site=props, status="invalid", title="Check inputs", blockers=[str(exc)], notes=[]))
    return rows
