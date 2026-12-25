"""One desktop job per process. Run from simulation with python -B -m desktop.worker."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import run
from .duty import plan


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


def process(action, source, job, expected_hash=None):
    if action == "run":
        run.require(source.name == "input.json" and not source.is_symlink(),
                    "Snapshot changed. Reopen the case")
    source, job = source.resolve(), job.resolve()
    run.require(job.is_dir(), "Choose an existing output directory for the desktop job")
    run.require(not any((p/"manifest.json").exists() for p in (job, *job.parents)),
                "Keep desktop output outside completed runs")
    run.require(not any((job/name).exists() for name in ("input.json", "result.json", "run",
                                                        "trace.npy", "chart.png")),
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

    if action == "run":
        opened = run.read_json((source.parent/"result.json").read_bytes())
        run.require(opened["case_hash"] == case_hash, "Snapshot changed. Reopen the case")
        # Run the bytes we just checked, never read the original selection again.
        with (job/"input.json").open("xb") as snapshot:
            snapshot.write(raw)
        run.execute(job/"input.json", folder)
    if action != "open":
        manifest = run.verify(folder)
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
    args = cli.parse_args()
    try:
        process(args.action, args.input, args.job, args.expected_hash)
    except (KeyError, TypeError, IndexError) as error:
        sys.exit(f"Malformed case or run record ({error})")
    except (ValueError, ArithmeticError, OSError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
