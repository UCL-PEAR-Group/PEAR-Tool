"""Local Study 29 helpers for the PEAR design folder. No solver or network calls."""
import argparse
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VIEWER = ROOT / "PEAR_GUI_Review.html"


def executable(name):
    path = shutil.which(name)
    if not path:
        raise SystemExit(f"{name} was not found on PATH.")
    return path


def preflight():
    """Inspect only paths and version metadata. Do not probe a solver or licence."""
    try:
        system = platform.freedesktop_os_release().get("PRETTY_NAME")
    except (OSError, AttributeError):
        system = None
    print("System:", system or platform.system(), platform.machine())
    print("Python:", sys.version.split()[0], sys.executable)
    for name in ("python3", "node", "code", "xdg-open"):
        print(name, shutil.which(name) or "not found on PATH")
    print("Handler:", VIEWER, "present" if VIEWER.is_file() else "missing")
    print("ANSYS path checks only. No solver, licence or connection test.")
    roots = {Path(p) for p in ("/ansys_inc", "/usr/ansys_inc", "/opt/ansys_inc")}
    found = set()
    for key, value in sorted(os.environ.items()):
        if not value or not re.fullmatch(
            r"AWP_ROOT\d*|ANSYS_ROOT|ANSYS\d+_DIR|ANSYS_MAPDL_EXE|PYMAPDL_MAPDL_EXEC|MAPDL_EXEC",
            key,
        ):
            continue
        path = Path(value)
        if not path.is_absolute() or value.startswith("//"):
            print(key, "does not name an absolute local path")
            continue
        print(key, path, "(present)" if path.exists() else "(missing)")
        if key in {"ANSYS_MAPDL_EXE", "PYMAPDL_MAPDL_EXEC", "MAPDL_EXEC"}:
            found.add(path)
        else:
            roots.add(path)
    for root in sorted(roots):
        if not root.is_dir():
            continue
        print("Installation directory:", root)
        for folder in [root, *root.glob("v[0-9]*")]:
            for rel in ("ansys/bin", "ansys/bin/linx64", "bin", "bin/linx64"):
                for path in (folder / rel).glob("ansys*"):
                    if re.fullmatch(r"ansys\d*", path.name):
                        found.add(path)
    for part in os.get_exec_path():
        folder = Path(part)
        if folder.is_absolute() and not part.startswith("//"):
            for path in folder.glob("ansys*"):
                if re.fullmatch(r"ansys\d*", path.name):
                    found.add(path)
    candidates = [p for p in sorted(found) if p.is_file() and os.access(p, os.X_OK)]
    for path in candidates:
        print("MAPDL executable candidate:", path)
    if not candidates:
        print("No MAPDL executable found in the checked locations. Offline preparation remains available.")


def viewer():
    if not VIEWER.is_file():
        raise SystemExit(f"Offline handler missing at {VIEWER}")
    uri = VIEWER.resolve(strict=True).as_uri() + "#valves"
    return subprocess.run([executable("xdg-open"), uri], cwd=ROOT).returncode


def node_tests():
    runner = executable("node")
    suites = sorted(HERE.glob("*.test.cjs"))
    if not suites:
        raise SystemExit("No Node test suites found.")
    for path in suites:
        print(path.name, flush=True)
        status = subprocess.run([runner, str(path)], cwd=ROOT).returncode
        if status:
            return status
    print(f"{len(suites)} Node test suites passed.")
    return 0


if __name__ == "__main__":
    actions = {"preflight": preflight, "viewer": viewer, "node-tests": node_tests}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=actions, default="preflight")
    raise SystemExit(actions[parser.parse_args().action]())
