"""Study 30. A single exported case per run. No network, hardware or external solver."""
import argparse
import hashlib
import json
import math
import platform
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BIN = HERE / "build"
PROGRAMS = ("motion", "elastic", "pipe")


def binary(name):
    return BIN / (name + (".exe" if sys.platform == "win32" else ""))


FIELDS = ("bore_mm rod_mm plunger_mm cap_gap_mm rod_gap_mm utilisation design_stroke_mm "
          "length_mm stroke_mm flow_L_min rate_bpm move_fraction disc_ramp").split()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_json(data):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "Duplicate object key")
        return dict(pairs)
    return json.loads(data, object_pairs_hook=unique)


def delivery_area_mm2(c):
    """F2.10–16, unit delivery per beat. Mode II averages the two wet faces."""
    bore, rod = c["bore_mm"], c["rod_mm"]
    return math.pi/4 * (bore**2 - (rod**2/2 if c["mode"] == "II" else 0))


def required_length_mm(c):
    """F2.24, centred minimum internal length at the hardware design stroke."""
    cc, cr = c["cap_gap_mm"], c["rod_gap_mm"]
    span = c["design_stroke_mm"]
    return c["plunger_mm"] + max(span + 2*max(cc, cr), cc + cr + span/c["utilisation"])


def validate(c):
    require(isinstance(c, dict) and set(c) == set(FIELDS + ["schema", "source", "drive", "mode"]),
            "Use a PEAR motion case, exported under Study 30")
    require(c["schema"] == "PEAR-motion-1" and c["source"] in ("example", "trial"),
            "Unsupported schema or provenance")
    require(c["drive"] in ("screw", "disc") and c["mode"] in ("I", "II", "III"),
            "Unknown drive or route")
    for field in FIELDS:
        v = c[field]
        nonnegative = field in ("cap_gap_mm", "rod_gap_mm", "disc_ramp")
        require(type(v) in (float, int) and math.isfinite(v) and (v >= 0 if nonnegative else v > 0),
                f"Invalid {field}")
    bore, rod, _, _, _, use, span, length, stroke, flow, rate, split, ramp = (c[k] for k in FIELDS)
    require(rod < bore and stroke <= span + 1e-10 and use < 1, "Check bore, stroke and utilisation")
    require(math.isclose(required_length_mm(c), length, rel_tol=1e-9), "Length disagrees with F2.24")
    require(split in (.4, .5, .6) and ramp <= .5 and (c["drive"] == "disc" or ramp == 0),
            "Check motion law")
    if c["drive"] == "disc" and ramp == 0:
        require(c["mode"] != "II" and split == .5, "Uniform disc needs equal moves without dwell")
    area = delivery_area_mm2(c)
    require(math.isclose(stroke * area, 1e6 * flow / rate, rel_tol=1e-9),
            "Stroke disagrees with unit delivery")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    try:
        return subprocess.check_output(["git", *args], cwd=HERE, stderr=subprocess.DEVNULL,
                                       text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def command(c, n):
    return [str(binary("motion")), c["drive"], c["mode"],
            *(str(c[k]/1000) for k in ("bore_mm", "rod_mm", "stroke_mm", "length_mm")),
            *(str(c[k]) for k in ("flow_L_min", "rate_bpm", "move_fraction", "disc_ramp")), str(n)]


def capture(args, target):
    with target.open("xb") as stream:
        subprocess.run(args, stdout=stream, check=True)
    a = np.genfromtxt(target, delimiter=",", names=True)
    require(a.ndim == 1 and all(np.isfinite(a[k]).all() for k in a.dtype.names),
            f"Invalid numerical output in {target.name}")
    return a


def reduce_cycle(c, a, n):
    t, z, v = (a[k] for k in ("time_s", "z_m", "v_m_s"))
    beats = 2 if c["mode"] == "II" else 1
    require(len(t) == n*beats+1 and t[0] == 0 and np.all(np.diff(t) > 0) and
            math.isclose(t[-1], 60*beats/c["rate_bpm"]), "Unexpected mechanical cycle")
    stroke = c["stroke_mm"]/1000
    lo = (c["length_mm"]/1000 - stroke)/2
    require(np.allclose([z[0], z[-1], min(z), max(z)], [lo, lo, lo, lo+stroke],
                        rtol=1e-10, atol=1e-12), "Reversal or cycle closure mismatch")
    ac = math.pi*(c["bore_mm"]/2000)**2
    ar = ac-math.pi*(c["rod_mm"]/2000)**2 if c["mode"] != "I" else 0.
    qc, qr, out = (a[k] for k in ("Qcap_m3_s", "Qrod_m3_s", "Qout_m3_s"))
    residual = np.max(np.abs(qc + qr - (ac-ar)*v))
    require(residual <= 1e-11*max(abs(qc)), "Chamber flow sign or rod-volume imbalance")
    volumes = [float(1e6*np.trapezoid(out[i:i+n+1], t[i:i+n+1])) for i in range(0, beats*n, n)]
    expected = np.array([ac, ar][:beats])*stroke*1e6
    error = float(np.max(np.abs(volumes/expected - 1)))
    require(error < 1e-5, "Refine the time grid before interpreting beat volumes")
    return dict(intervals_per_beat=n, cycle_s=float(t[-1]), stroke_mm=float(1000*np.ptp(z)),
                bdc_mm=float(1000*min(z)), tdc_mm=float(1000*max(z)),
                beat_mL=volumes, ideal_mean_L_min=float(.06*sum(volumes)/t[-1]),
                sampled_peak_L_min=float(60000*max(out)),
                sampled_peak_speed_mm_s=float(1000*max(abs(v))),
                sampled_peak_acceleration_m_s2=float(max(abs(a["a_m_s2"]))),
                sampled_peak_output_rpm=float(max(abs(a["omega_rad_s"]))*30/math.pi),
                beat_volume_relative_error=error, max_balance_residual_m3_s=float(residual),
                makeup_mL_cycle=float(1e6*np.trapezoid(np.maximum(0, -qc-qr), t))
                if c["mode"] == "III" else None)


def ramp_resolved(c, n):
    """The shortest ramp must span at least 20 time intervals."""
    move = c["move_fraction"]
    shortest = move if c["mode"] == "II" else min(move, 1-move)
    return not c["disc_ramp"] or n*shortest*c["disc_ramp"] >= 20


def execute(path, folder, features=None, n=1000, *, export_cad=True, components=None):
    raw = path.read_bytes()
    c = read_json(raw)
    validate(c)
    require(100 <= n <= 50000 and n % 10 == 0, "Use 100–50000 intervals in multiples of ten")
    require(ramp_resolved(c, n), "Increase --intervals to resolve the disc ramp")
    require(all(binary(k).is_file() for k in PROGRAMS), "Build the C++ programs with pear.py setup first")
    for name in PROGRAMS:
        require(binary(name).stat().st_mtime_ns >= max((HERE/x).stat().st_mtime_ns
                for x in ("Makefile", name+".cpp")), "Rebuild with pear.py build")
    folder.mkdir(parents=True, exist_ok=False)
    (folder/"case.json").write_bytes(raw)
    state = git("status", "--porcelain")
    compiler = BIN / "compiler.txt"
    meta = dict(schema="PEAR-run-1", created_utc=datetime.now(timezone.utc).isoformat(),
                revision=git("rev-parse", "HEAD"), dirty=None if state is None else bool(state),
                platform=platform.platform(), python=sys.version.split()[0],
                compiler=compiler.read_text(encoding="utf-8", errors="replace").strip() if compiler.exists() else "unrecorded",
                packages={k:version(k) for k in ["numpy","matplotlib"]},
                binary_sha256={k:digest(binary(k)) for k in PROGRAMS},
                source_sha256={p.name:digest(p) for p in HERE.iterdir()
                               if p.suffix in (".py", ".cpp") or p.name=="Makefile"},
                scope="Prescribed motion and ideal displacement. Independent synthetic verification cases.",
                motion=[], benchmarks={})
    for count, name in [(n, "coarse"), (2*n, "cycle")]:
        a = capture(command(c, count), folder/(name+".csv"))
        meta["motion"].append(reduce_cycle(c, a, count))
    coarse, fine = meta["motion"]
    key = "sampled_peak_acceleration_m_s2"
    meta["peak_acceleration_relative_change"] = abs(coarse[key]/fine[key]-1)
    require(meta["peak_acceleration_relative_change"] < .005, "Increase --intervals for peak acceleration")
    for name in ("elastic", "pipe"):
        rows = capture([str(binary(name))], folder/(name+".csv"))
        meta["benchmarks"][name] = {k:float(rows[k][-1]) for k in rows.dtype.names}
    if features is not None:
        # Preserve the desktop geometry even on a motion-only installation.
        data = features.read_bytes()
        (folder/"features.json").write_bytes(data)
    if components is not None:
        # Keep the checked drawing specifications separate from motion and nominal CAD.
        (folder/"components.json").write_bytes(components)
    if features is not None and export_cad:
        import cad
        meta["packages"].update({k:version(k) for k in ("cadquery","vtk","cadquery-ocp")})
        (folder/"cad").mkdir()
        meta["cad"] = cad.build(c, read_json(data), folder/"cad")
    from plots import report
    report(folder, c)
    meta["files_sha256"] = {p.relative_to(folder).as_posix():digest(p)
                             for p in sorted(folder.rglob("*")) if p.is_file()}
    # Write the completion record last. A partial folder never becomes a completed run.
    (folder/"manifest.json").write_text(json.dumps(meta, indent=2, allow_nan=False)+"\n")
    return meta


def verify(folder):
    m = read_json((folder/"manifest.json").read_bytes())
    require(m["schema"] == "PEAR-run-1", "Unknown run type")
    files = {p.relative_to(folder).as_posix():digest(p) for p in folder.rglob("*")
             if p.is_file() and p != folder/"manifest.json"}
    require(files == m["files_sha256"], "Changed, missing or additional run files")
    c = read_json((folder/"case.json").read_bytes())
    validate(c)
    for name, result in zip(("coarse","cycle"), m["motion"], strict=True):
        a = np.genfromtxt(folder/(name+".csv"), names=True, delimiter=",")
        require(reduce_cycle(c, a, result["intervals_per_beat"]) == result, "Motion summary mismatch")
    return m


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, help="Motion case JSON or completed folder with --verify")
    cli.add_argument("output", type=Path, nargs="?")
    cli.add_argument("--features",type=Path,help="Optional CAD parameter JSON, dimensions in mm")
    cli.add_argument("--intervals",type=int,default=1000)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if args.verify != (args.output is None) or (args.verify and args.features):
        cli.error("Use CASE NEW_DIRECTORY [--features JSON] or --verify DIRECTORY")
    try:
        if args.verify:
            verify(args.path)
            print("Run files and motion reductions verified.")
        else:
            r = execute(args.path,args.output,args.features,args.intervals)
            print(json.dumps(r["motion"][-1],indent=2))
    except (ValueError, OverflowError, OSError, ImportError, subprocess.CalledProcessError) as error:
        cli.error(str(error))
