"""Re-open a checked snapshot in a disposable CAD process for one tool test."""
from pathlib import Path
import sys

import run
from . import access_plan, step_geometry, step_job, step_sweep


def execute(folder):
    request = run.read_json((folder/"request.json").read_bytes())
    source = folder.parent/"source.step"
    if source.is_symlink() or run.digest(source) != request["source"]:
        raise ValueError("The STEP snapshot changed. Re-import the part.")
    parts = step_geometry.read_step(source, max_parts=step_job.MAX_PARTS)
    part, solid = parts[request["index"]]
    part["name"] = request["name"]
    if step_job.fingerprint(part) != request["geometry"]:
        raise ValueError("The measured STEP solid changed. Re-import the part.")
    hole = part["bores"][request["number"]-1]
    data = access_plan.dimensions(hole, request["inputs"])
    if not data:
        raise ValueError("Complete the approach inputs.")
    result = step_sweep.check(solid, hole, **data)
    if run.digest(source) != request["source"]:
        raise ValueError("STEP snapshot changed during the tool test.")
    step_job.write_json(folder/"sweep.json", result)


def replay(solid, part, records):
    """Recompute every requested test, including inactive workshop alternatives."""
    results = {}
    for scope, group in records.items():
        for k, raw in group.items():
            if raw["checked"]:
                bore = part["bores"][int(k)-1]
                result = step_sweep.check(solid, bore, **access_plan.dimensions(bore, raw))
                results.setdefault(scope, {})[k] = result
    return results


if __name__ == "__main__":
    job = Path(sys.argv[1])
    try:
        execute(job)
    except Exception as exc:
        step_job.write_json(job/"error.json", dict(error=(str(exc) or type(exc).__name__)[:500]))
        raise
