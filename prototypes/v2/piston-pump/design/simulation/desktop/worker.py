"""One desktop job per process. Run from simulation with python -B -m desktop.worker."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import cad
import run
from . import parts
from .duty import coarse_intervals, plan


def advisory(case):
    """Study 27 query bounds are separate from the PEAR-motion-1 input contract."""
    q, h = case["flow_L_min"], case["rate_bpm"]
    notes = []
    if not (2 <= q <= 7 and 40 <= h <= 180):
        notes.append("Outside the PDS ranges of 2–7 L/min and 40–180 bpm.")
    elif q == 7 and h == 180:
        notes.append("Stress duty only. Approval pending.")
    elif int(h) != h or abs(10*q - round(10*q)) >= 1e-10:
        notes.append("Outside the browser grid of 0.1 L/min and whole bpm.")
    if case["mode"] == "III":
        notes.append("Rear flow is internal. Cap delivery requires replenishment.")
    return " ".join(notes)


def process(action, source, job, expected_hash=None, features_path=None,
            expected_features=None, export_cad=False, components_path=None, expected_components=None):
    if action == "run":
        run.require(source.name == "input.json" and not source.is_symlink(),
                    "Snapshot changed. Reopen the case")
    source, job = source.resolve(), job.resolve()
    run.require(job.is_dir(), "Choose an existing output directory for the desktop job")
    run.require(not any((p/"manifest.json").exists() for p in (job, *job.parents)),
                "Keep desktop output outside completed runs")
    run.require(not any((job/name).exists() for name in ("input.json", "result.json", "run",
                                                        "trace.npy", "chart.png", "features.json", "components.json")),
                "Use a fresh desktop job directory")

    if action == "verify":
        folder = source
        run.require((folder/"manifest.json").is_file(), "Select a run containing manifest.json")
        source = folder/"case.json"
    else:
        folder = job/"run"
    raw = source.read_bytes()
    case = run.read_json(raw)
    run.validate(case)
    case_hash = hashlib.sha256(raw).hexdigest()
    if expected_hash is not None:
        run.require(case_hash == expected_hash, "Snapshot changed. Reopen the case")
    # GUI_REVIEW.md, Study 27. Unequal gaps reduce the centred geometric limit.
    free = case["length_mm"] - case["plunger_mm"]
    cc, cr = case["cap_gap_mm"], case["rod_gap_mm"]
    result = dict(case=case, case_hash=case_hash, advisory=advisory(case), plan=plan(case),
                  geometry=dict(available_mm=free-cc-cr, centred_mm=free-2*max(cc, cr)))

    # The motion contract stays unchanged. Independent geometry travels with it.
    if action == "verify":
        manifest = run.verify(folder)
        if "components.json" in manifest["files_sha256"]:
            components_path = folder/"components.json"
        if "features.json" in manifest["files_sha256"]:
            features_path = folder/"features.json"
    elif action == "run":
        features_path = source.parent/"features.json"
        components_path = source.parent/"components.json"
    elif features_path is None and source.name in ("input.json", "duty.json"):
        # Reopening a desktop snapshot also restores its checked feature set.
        metadata = source.parent/"result.json"
        if metadata.is_file() and not metadata.is_symlink():
            opened = run.read_json(metadata.read_bytes())
            if isinstance(opened, dict) and "features_hash" in opened:
                run.require(opened.get("case_hash") == case_hash, "Snapshot changed. Reopen the case")
                features_path = source.parent/"features.json"
                expected_features = opened["features_hash"]
                if "components_hash" in opened:
                    components_path = source.parent/"components.json"
                    expected_components = opened["components_hash"]
    location = features_path or run.HERE/"features.json"
    run.require(not location.is_symlink(), "Reopen the original geometry file")
    dimensions = location.read_bytes()
    feature_hash = hashlib.sha256(dimensions).hexdigest()
    if expected_features:
        run.require(feature_hash == expected_features, "Geometry changed. Reopen the case")
    features = run.read_json(dimensions)
    run.require(isinstance(features, dict) and set(features) == set(cad.FEATURE_KEYS),
                "Unexpected geometry inputs")
    result.update(features=features, features_hash=feature_hash,
                  default_features=features_path is None)
    if components_path is None:
        # Older jobs and standalone motion cases have no material or tolerance data.
        spec = parts.blank()
        drawing = (json.dumps(dict(schema="PEAR-components-1", fields=spec), indent=2)+"\n").encode()
    else:
        run.require(not components_path.is_symlink(), "Reopen the original component file")
        drawing = components_path.read_bytes()
    components_hash = hashlib.sha256(drawing).hexdigest()
    if expected_components:
        run.require(components_hash == expected_components, "Component specifications changed. Reopen the case")
    if components_path is not None:
        document = run.read_json(drawing)
        run.require(set(document) == {"schema", "fields"} and document["schema"] == "PEAR-components-1",
                    "Unknown component specifications")
        spec = parts.validate(document["fields"])
        if any(spec.values()):
            parts.evaluate(spec, case, features, cad.dimensions(case, features))
    result.update(components=spec, components_hash=components_hash)
    if action == "verify" and result["default_features"]:
        result["advisory"] = (result["advisory"]+" This run has no recorded CAD features. "
                              "The preview uses current defaults.").strip()
    try:
        result["planned_n"] = coarse_intervals(case)
    except ValueError as exc:
        result["planned_n"] = 0
        result["advisory"] = (result["advisory"]+" "+str(exc)).strip()
    if action == "run":
        opened = run.read_json((source.parent/"result.json").read_bytes())
        run.require(opened["components_hash"] == components_hash, "Component specifications changed. Reopen the case")
        run.require(opened["features_hash"] == feature_hash, "Geometry changed. Reopen the case")
        run.require(opened["case_hash"] == case_hash, "Snapshot changed. Reopen the case")
        # Run the bytes we just checked, never read the original selection again.
        with (job/"input.json").open("xb") as snapshot:
            snapshot.write(raw)
    with (job/"components.json").open("xb") as snapshot:
        snapshot.write(drawing)
    with (job/"features.json").open("xb") as snapshot:
        snapshot.write(dimensions)
    if action == "run":
        run.execute(job/"input.json", folder, job/"features.json", n=coarse_intervals(case),
                    export_cad=export_cad, components=drawing)
        manifest = run.verify(folder)
    if action != "open":
        if "components.json" in manifest["files_sha256"]:
            run.require(manifest["files_sha256"]["components.json"] == components_hash,
                        "Component specifications changed during inspection. Reopen the run")
        if "features.json" in manifest["files_sha256"]:
            run.require(manifest["files_sha256"]["features.json"] == feature_hash,
                        "Geometry changed during inspection. Reopen the run")
        result["has_cad"] = "cad" in manifest and "cad/pump.step" in manifest["files_sha256"]
        run.require(manifest["files_sha256"]["case.json"] == case_hash,
                    "Case changed during inspection. Reopen the case")
        from .chart import render
        chart = render(folder, job, case)
        run.require(run.digest(folder/"cycle.csv") == manifest["files_sha256"]["cycle.csv"],
                    "Cycle changed while drawing the preview. Verify again")
        result.update(run_dir=str(folder), fine=manifest["motion"][-1],
                      revision=manifest["revision"] or "unknown", dirty=manifest["dirty"],
                      chart=chart, coarse_n=manifest["motion"][0]["intervals_per_beat"],
                      python=manifest["python"], packages=manifest["packages"])

    payload = json.dumps(result, allow_nan=False)
    # Any successful job can seed a repeat run without changing the verified folder.
    if action != "run":
        with (job/"input.json").open("xb") as snapshot:
            snapshot.write(raw)
    with (job/"result.json").open("x", encoding="utf-8") as stream:
        stream.write(payload + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("open", "run", "verify"))
    cli.add_argument("input", type=Path)
    cli.add_argument("job", type=Path)
    cli.add_argument("--expected-hash")
    cli.add_argument("--features", type=Path)
    cli.add_argument("--expected-features")
    cli.add_argument("--components", type=Path)
    cli.add_argument("--expected-components")
    cli.add_argument("--cad", action="store_true")
    args = cli.parse_args()
    try:
        process(args.action, args.input, args.job, args.expected_hash, args.features,
                args.expected_features, args.cad, args.components, args.expected_components)
    except (KeyError, TypeError, IndexError) as error:
        sys.exit(f"Malformed case or run record ({error})")
    except (ValueError, ArithmeticError, OSError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
