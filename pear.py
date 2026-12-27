#!/usr/bin/env python3
"""Set up, check or launch the PEAR V2 Study 30 desktop from the checkout root."""
import argparse
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SIM = ROOT / "prototypes/v2/piston-pump/design/simulation"
BUILD = SIM / "build"
VENV = SIM / ".venv"
WINDOWS = sys.platform == "win32"
BINDIR = VENV / ("Scripts" if WINDOWS else "bin")
PYTHON = BINDIR / ("python.exe" if WINDOWS else "python")
TOOLS = ("cl",) if WINDOWS else ("make", "g++", "cmp")
KERNELS = ("motion", "elastic", "pipe")


def call(*args, **options):
    print("+", " ".join(map(str, args)), flush=True)
    return subprocess.run(args, cwd=SIM, check=True, **options)


def require_tools():
    missing = [name for name in ("git", "node", *TOOLS) if not shutil.which(name)]
    if missing:
        hint = (" Open an x64 Native Tools Command Prompt with the C++ workload."
                if WINDOWS and "cl" in missing else " See SETUP.md.")
        raise SystemExit("Missing on PATH: " + ", ".join(missing) + "." + hint)


def check_python():
    if not PYTHON.is_file():
        raise SystemExit("Project environment missing. Use pear.py setup first.")
    result = subprocess.check_output([PYTHON, "-I", "-c",
        "import sys; print(*sys.version_info[:2], sys.prefix != sys.base_prefix)"], text=True)
    if result.strip() != "3 12 True":
        raise SystemExit(f"Expected a Python 3.12 virtual environment at {VENV}. "
                         "Move the existing environment aside or use a fresh checkout.")


def setup(cad):
    require_tools()
    if not VENV.exists():
        if shutil.which("uv"):
            call("uv", "venv", "--no-project", "--seed", "--python", "3.12", VENV)
        elif sys.version_info[:2] == (3, 12):
            call(sys.executable, "-m", "venv", VENV)
        elif shutil.which("python3.12"):
            call("python3.12", "-m", "venv", VENV)
        else:
            raise SystemExit("Install uv or Python 3.12 with venv. See SETUP.md.")
    check_python()
    packages = ["-r", "desktop/requirements.txt"]
    if cad:
        packages.extend(["-r", "requirements-cad.txt"])
    if subprocess.run([PYTHON, "-m", "pip", "--version"], cwd=SIM).returncode:
        call(PYTHON, "-m", "ensurepip")
    call(PYTHON, "-m", "pip", "install", "--disable-pip-version-check", *packages)
    call(PYTHON, "-m", "pip", "check")
    BUILD.mkdir(exist_ok=True)
    with (BUILD/"packages.txt").open("wb") as out:
        call(PYTHON, "-m", "pip", "freeze", stdout=out)


def build():
    if not WINDOWS:
        call("make", "-B", "all", "build/assembly.so", "build/mesh.so")
        return
    # The same standalone kernels work in an x64 Visual Studio developer shell.
    BUILD.mkdir(exist_ok=True)
    flags = ["/std:c++20", "/EHsc", "/W4", "/utf-8", "/O2", "/fp:precise"]
    for name in ("assembly", "mesh"):
        call("cl", *flags, "/LD", f"/Fobuild/{name}.obj", f"/Febuild/{name}.dll",
             f"desktop/{name}.cpp", "/link", f"/IMPLIB:build/{name}.lib")
    for name in KERNELS:
        result = call("cl", *flags, f"/Fobuild/{name}.obj", f"/Febuild/{name}.exe",
                      name + ".cpp", stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                      text=True, errors="replace")
        print(result.stdout)
        if name == "motion":
            (BUILD/"compiler.txt").write_text(result.stdout + "\ncl " + " ".join(flags) + "\n",
                                               encoding="utf-8")


def check(cad):
    check_python()
    require_tools()
    build()
    # Use identical Node and Python checks on both systems, without shell redirection.
    exe = BUILD / ("motion.exe" if WINDOWS else "motion")
    call("node", "motion.test.cjs", exe)
    sample = call("node", "../valves/case30.test.cjs", "--sample", stdout=subprocess.PIPE).stdout
    if sample.replace(b"\r\n", b"\n") != (SIM/"example.json").read_bytes().replace(b"\r\n", b"\n"):
        raise SystemExit("Study 30 export differs from example.json")
    call(PYTHON, "-B", "test_run.py")
    lint = BINDIR / ("pyside6-qmllint.exe" if WINDOWS else "pyside6-qmllint")
    call(lint, *sorted((SIM/"desktop").glob("*.qml")))
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
    call(PYTHON, "-B", "-m", "unittest", "-v", "desktop.test_worker",
         "desktop.test_actuation", "desktop.test_controller", "desktop.test_window",
         "desktop.test_drive_window", "desktop.test_parameters",
         "desktop.test_access_plan", "desktop.test_access_export", "desktop.test_feature_plan", "desktop.test_feature_export", "desktop.test_tube_stock",
         "desktop.test_workshops", "desktop.test_workshop_report", "desktop.test_machine_presets",
         "desktop.test_manufacturing", "desktop.test_mesh", "desktop.test_shop",
         "desktop.test_parts", "desktop.test_workbook", "desktop.test_design", "desktop.test_rendering", env=env)
    if cad:
        call(PYTHON, "-B", "test_cad.py")
        call(PYTHON, "-B", "-m", "unittest", "-v", "desktop.test_step_geometry",
             "desktop.test_step_features", "desktop.test_step_access", "desktop.test_step_sweep",
             "desktop.test_step_window", env=env)
    with tempfile.TemporaryDirectory(prefix="PEAR check ") as tmp:
        folder = Path(tmp)/"example"
        extra = ["--features", "features.json"] if cad else []
        call(PYTHON, "-B", "run.py", "example.json", folder, *extra)
        call(PYTHON, "-B", "run.py", "--verify", folder)
        if cad:
            call(PYTHON, "-B", "view.py", folder, "--check")
    print("Study 30 checks passed. Use pear.py run from the project root.")


def doctor():
    print(platform.platform(), platform.machine(), "launcher Python", platform.python_version())
    print("Simulation:", SIM)
    for name in ("git", "node", *TOOLS, "uv", "python3.12", "freecad", "ccx", "foamRun"):
        print(f"{name:14} {shutil.which(name) or '-'}")
    if shutil.which("git"):
        call("git", "status", "--short", "--branch")
        call("git", "rev-parse", "HEAD")
    if shutil.which("node"):
        call("node", "--version")
    if not WINDOWS:
        print("Desktop:", os.environ.get("XDG_SESSION_TYPE", "unknown"),
              "Wayland:", bool(os.environ.get("WAYLAND_DISPLAY")),
              "X11:", bool(os.environ.get("DISPLAY")))
    if PYTHON.exists():
        call(PYTHON, "--version")
        call(PYTHON, "-c", "import PySide6; print('PySide6', PySide6.__version__)")
    else:
        print("No project environment yet. Use pear.py setup.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for action, purpose in (("setup", "Install the desktop, rebuild and test"),
                            ("check", "Rebuild and test without installing anything")):
        sub.add_parser(action, help=purpose).add_argument("--cad", action="store_true",
                                                           help="Include optional CAD and VTK")
    sub.add_parser("build", help="Rebuild only the C++ programs")
    sub.add_parser("doctor", help="Show tool paths, environment and Git status")
    launch = sub.add_parser("run", help="Launch the GUI with a case, run directory, STEP file or saved manufacturing plan")
    launch.add_argument("input", nargs="?", type=Path)
    launch.add_argument("--results", type=Path)
    args = cli.parse_args()
    if args.action == "doctor":
        doctor()
    elif args.action == "build":
        build()
    elif args.action == "run":
        check_python()
        options = [args.input.expanduser().resolve()] if args.input else []
        if args.results:
            options.extend(["--results", args.results.expanduser().resolve()])
        call(PYTHON, "-B", "-m", "desktop", *options)
    else:
        if args.action == "setup":
            setup(args.cad)
        check(args.cad)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        if exc.stdout:
            print(exc.stdout, file=sys.stderr)
        sys.exit(f"Command failed with exit status {exc.returncode}. See SETUP.md.")
    except OSError as exc:
        sys.exit(f"{exc}. See SETUP.md.")
