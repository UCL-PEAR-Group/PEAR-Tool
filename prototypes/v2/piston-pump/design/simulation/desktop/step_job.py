"""Read a local exchange file in a separate process, away from Qt and the solver."""
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

import run


MAX_BYTES = 100 * 1024 * 1024
MAX_PLAN_BYTES = 32 * 1024 * 1024
MAX_PARTS = 128
MAX_TOTAL_TRIANGLES = 2_000_000
LEGACY_SCHEMA = "PEAR-manufacture-1"
WORKSHOP_SCHEMA = "PEAR-manufacture-2"
FEATURE_SCHEMA = "PEAR-manufacture-3"
PLAN_SCHEMA = "PEAR-manufacture-4"


def fingerprint(part):
    return hashlib.sha256(json.dumps(part, sort_keys=True, allow_nan=False).encode()).hexdigest()


def write_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def snapshot(source, dest):
    if not source.is_file() or not 0 < source.stat().st_size <= MAX_BYTES:
        raise ValueError("Choose a non-empty local STEP file up to 100 MiB.")
    digest = hashlib.sha256()
    total = 0
    with source.open("rb") as src, dest.open("xb") as out:
        while chunk := src.read(1 << 20):
            total += len(chunk)
            if total > MAX_BYTES:
                raise ValueError("STEP file exceeds 100 MiB.")
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest()


def prepare(folder, source=None):
    import cad
    from .step_geometry import read_step
    from .step_features import measure
    from . import step_access, access_plan, sweep_job
    from .mesh import tessellate

    step = folder/"source.step"
    previous = None
    from_pump = source is None
    if from_pump:
        draft = run.read_json((folder/"pump.json").read_bytes())
        subdir = folder/"cad"
        subdir.mkdir()
        cad.build(draft["case"], draft["features"], subdir)
        source = subdir/"pump.step"
    elif source.suffix.lower() == ".json":
        if not source.is_file() or source.stat().st_size > MAX_PLAN_BYTES:
            raise ValueError("Choose a saved PEAR plan.")
        previous = run.read_json(source.read_bytes())
        if not isinstance(previous, dict) or previous.get("schema") not in (LEGACY_SCHEMA, WORKSHOP_SCHEMA, FEATURE_SCHEMA, PLAN_SCHEMA):
            raise ValueError("Choose a PEAR manufacturing plan or a STEP model.")
        source = source.with_name("source.step")
        if source.is_symlink():
            raise ValueError("Keep the original source.step alongside the saved plan.")
    elif source.suffix.lower() not in (".step", ".stp"):
        raise ValueError("Choose a .step or .stp file.")
    digest = snapshot(source, step)
    if previous is not None and previous.get("source_sha256") != digest:
        raise ValueError("The STEP snapshot does not match the saved plan.")
    bodies = read_step(step, max_parts=MAX_PARTS)
    # Only cad.build knows the identities in our own generated assembly.
    # Its STEP re-import has already checked each volume and extent in this order.
    grades = {}
    if from_pump:
        identities = [("rod", "Rod"), ("rear", "Rear plate"), ("barrel", "Barrel"),
                      ("plunger", "Plunger"), ("cap", "Cap plate")]
        placed = sorted(bodies, key=lambda pair: pair[0]["min_mm"][2])
        for (part, _), (key, label) in zip(placed, identities, strict=True):
            part["name"] = label
            grades[label] = draft["spec"][key+"_material"].strip()
    name = source.name
    if previous is not None:
        name = previous["filename"]
        saved = previous["items"]
        if not isinstance(saved, list) or len(saved) != len(bodies):
            raise ValueError("The number of STEP solids differs from the saved plan.")
    if not isinstance(name, str) or len(name) > 512 or not name.isprintable():
        raise ValueError("Invalid source label.")

    parts, access, sweeps = [], [], []
    total, count = 0, 0
    for i, (part, shape) in enumerate(bodies):
        # Restore the pump labels before comparing the complete measured record.
        if previous is not None:
            part["name"] = saved[i]["name"]
        digest_part = fingerprint(part)
        if previous is not None and saved[i]["geometry_sha256"] != digest_part:
            raise ValueError("The new STEP geometry or solid order differs from the saved plan.")
        # Keep the stable geometry digest for older plans. Recalculate all
        # derived machining features, never trusting a saved recommendation.
        part["geometry_sha256"] = digest_part
        part["machining"] = measure(shape, part)
        part["access"] = step_access.measure(shape, part)
        raw = saved[i]["access_inputs"] if previous and previous["schema"] == PLAN_SCHEMA else {}
        count += access_plan.validate(part, raw)
        if count > access_plan.MAX_CHECKS:
            raise ValueError("Too many saved sweeps. Split the job into smaller plans.")
        access.append(raw)
        sweeps.append(sweep_job.replay(shape, part, raw))
        mesh = folder/f"part-{i}.npy"
        part["triangles"] = tessellate(shape, mesh)
        total += part["triangles"]
        if total > MAX_TOTAL_TRIANGLES:
            raise ValueError("Preview exceeds two million triangles. Export a smaller assembly.")
        part["mesh_sha256"] = run.digest(mesh)
        parts.append(part)
    if not parts:
        raise ValueError("This STEP file contains no usable solids.")
    if run.digest(step) != digest:
        raise ValueError("STEP snapshot changed while reading.")
    here = Path(__file__).parent
    info = dict(filename=name, source_sha256=digest, parts=parts, units="mm",
                access_inputs=access, sweeps=sweeps,
                revision=run.git("rev-parse", "HEAD"),
                packages={k:version(k) for k in ("cadquery", "cadquery-ocp", "numpy", "PySide6-Essentials")},
                sources={p:run.digest(here/p) for p in ("step_job.py", "step_geometry.py", "mesh.py", "mesh.cpp",
                                                       "manufacturing.py", "shop.py", "shop_report.py",
                                                       "workshops.py", "machine_presets.py",
                                                       "step_features.py", "feature_plan.py", "tube_stock.py",
                                                       "access_plan.py", "step_access.py", "step_sweep.py", "sweep_job.py") if (here/p).is_file()})
    if from_pump:
        info["drawing_grades"] = grades
        info["sources"]["cad.py"] = run.digest(here.parent/"cad.py")
    if previous is not None:
        info.update(restored=[item["settings"] for item in previous["items"]], selected=previous["selected"])
        if previous["schema"] in (FEATURE_SCHEMA, PLAN_SCHEMA):
            info.update(feature_inputs=[item["feature_inputs"] for item in saved])
        if previous["schema"] != LEGACY_SCHEMA:
            info.update(books=[item["workshop_inputs"] for item in saved])
    write_json(folder/"geometry.json", info)


if __name__ == "__main__":
    job = Path(sys.argv[1])
    try:
        prepare(job, Path(sys.argv[2]) if len(sys.argv)>2 else None)
    except Exception as exc:
        write_json(job/"error.json", dict(error=(str(exc) or type(exc).__name__)[:500]))
        raise
