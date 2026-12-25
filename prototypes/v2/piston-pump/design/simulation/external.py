"""Inspect the host, or run a bundled external benchmark in a new folder.

No pump load cases are executed. Inspect logs and actual fields before using results.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
FOAM = ("blockMesh", "checkMesh", "foamRun")


def preflight():
    tools = ("g++","make","node","python3","freecad","gmsh","ccx","cgx",*FOAM,"paraview","code")
    return {"system":platform.platform(),"paths":{k:shutil.which(k) for k in tools},
            "WM_PROJECT":os.environ.get("WM_PROJECT"),
            "WM_PROJECT_VERSION":os.environ.get("WM_PROJECT_VERSION")}


def prepare(kind, out):
    env = preflight()
    missing = [x for x in (FOAM if kind=="foam" else ("ccx",)) if not env["paths"][x]]
    if missing:
        raise ValueError("Missing executables on PATH: "+", ".join(missing))
    if kind == "foam" and (env["WM_PROJECT"] != "OpenFOAM" or env["WM_PROJECT_VERSION"] != "14"):
        raise ValueError("Load the OpenFOAM Foundation 14 environment before running this case")
    files = (["patch.inp"] if kind=="ccx" else [
        "0/U","0/p","constant/physicalProperties","constant/momentumTransport",
        "system/controlDict","system/fvSchemes","system/fvSolution",
        "system/functions","system/blockMeshDict"])
    out.mkdir(parents=True,exist_ok=False)
    env["inputs"] = {}
    for filename in files:
        path = out/filename
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(HERE/kind/filename,path)
        env["inputs"][filename] = hashlib.sha256(path.read_bytes()).hexdigest()
    (out/"job.json").write_text(json.dumps(env,indent=2)+"\n")

    def job(name,*args):
        log = out/("log."+name)
        with log.open("xb") as stream:
            subprocess.run([env["paths"][name],*args],cwd=out,stdout=stream,
                           stderr=subprocess.STDOUT,check=True)
        return log.read_text(errors="replace")

    if kind=="ccx":
        log = job("ccx","-i","patch")
        if "*ERROR" in log or "Job finished" not in log or any(
                not (out/f).is_file() or not (out/f).stat().st_size for f in ("patch.frd","patch.dat")):
            raise ValueError("Check log.ccx for errors or missing output")
    else:
        job("blockMesh")
        if "Mesh OK" not in job("checkMesh"):
            raise ValueError("Mesh check failed. Inspect log.checkMesh")
        job("foamRun","-solver","incompressibleFluid")
        for patch in ("inletFlow","outletFlow"):
            if not any((out/"postProcessing"/patch).rglob("*.dat")):
                raise ValueError("No patch history for "+patch+". Inspect log.foamRun")
    print("Outputs found. Review logs, convergence, signs and reference values before acceptance.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture",choices=["ccx","foam"],nargs="?")
    parser.add_argument("folder",type=Path,nargs="?")
    opt=parser.parse_args()
    if bool(opt.fixture) != bool(opt.folder):
        parser.error("Use no arguments or supply FIXTURE NEW_DIRECTORY")
    if not opt.fixture:
        print(json.dumps(preflight(),indent=2))
    else:
        try:
            prepare(opt.fixture,opt.folder.resolve())
        except (OSError,ValueError,subprocess.CalledProcessError) as error:
            parser.error(str(error))
