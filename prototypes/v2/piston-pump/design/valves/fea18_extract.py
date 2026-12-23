"""Optional Abaqus Python 3 extraction for the unmodified Study 18 decks.

Run from the design folder after the 12 Abaqus/Standard jobs have finished.
    abaqus python valves/fea18_extract.py DECK_DIRECTORY ODB_DIRECTORY NEW.csv
Keep each matching .sta beside its .odb. Keep fea18.py beside this script.
Abaqus API references are in the generated README. No solver is started.
"""
import argparse
import csv
import hashlib
import json
from math import isclose, isfinite, fsum
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fea18 import CASES, KEYS, RESULTS, Tube, deck, fmt


def require(ok, why):
    if not ok:
        raise ValueError(why)


def collect(odb, meta):
    """Read only the final static frame. Match actual IP identities across fields."""
    nr, nz = int(meta["nr"]), int(meta["nz"])
    require(list(odb.steps.keys()) == ["BENCHMARK"], "Expected only BENCHMARK.")
    frames = odb.steps["BENCHMARK"].frames
    require(len(frames) >= 1 and frames[-1].incrementNumber > 0 and
            isclose(frames[-1].frameValue,1.,abs_tol=1e-8), "Missing completed final frame.")
    fields = frames[-1].fieldOutputs
    root = odb.rootAssembly

    def region(name, kind):
        for location in [root]+list(root.instances.values()):
            sets = getattr(location,kind)
            if name in sets.keys():
                return sets[name]
        raise ValueError("Missing set "+name)

    def values(field, name, labels, position):
        nodal = position=="NODAL"
        f = fields[field]
        indices = [tuple(f.componentLabels).index(label) for label in labels]
        where = region(name,'nodeSets' if nodal else 'elementSets')
        subset = f.getSubset(region=where)
        result = {}
        for v in subset.values:
            if str(v.position) != position:
                continue
            k = v.nodeLabel if nodal else (v.elementLabel,v.integrationPoint)
            require(k not in result, "Duplicated field location.")
            raw = v.dataDouble if str(v.precision)=="DOUBLE_PRECISION" else v.data
            result[k] = tuple(float(raw[i]) for i in indices)
            require(all(isfinite(x) for x in result[k]), "Non-finite result.")
        return result

    def get_u(name,label,component):
        d = values("U",name,[component],"NODAL")
        require(set(d)=={label}, "Probe label mismatch at "+name)
        return d[label][0]

    inner = 1+(nz//2)*(nr+1)
    ui = get_u("INNER_MID",inner,"U1")
    uo = get_u("OUTER_MID",inner+nr,"U1")
    uz = get_u("TOP_MID",1+nz*(nr+1)+nr//2,"U2")
    rf = values("RF","BASE",["RF2"],"NODAL")
    require(set(rf)==set(range(1,nr+2)), "Incomplete BASE reaction output.")
    coord = values("COORD","PROBE",["COORD1","COORD2"],"INTEGRATION_POINT")
    stress = values("S","PROBE",["S11","S22","S33"],"INTEGRATION_POINT")
    require(set(coord)==set(stress) and len(coord)==4 and
            all(k[0]==1+(nz//2)*nr for k in coord), "Check PROBE element and integration points.")
    # Coordinate tolerance covers single-precision COORD at normal dimensions.
    target = [float(meta["r_ip_mm"]),float(meta["z_ip_mm"])]
    matches = [k for k in coord if all(isclose(u,v,abs_tol=1e-6,rel_tol=1e-6)
                                       for u,v in zip(coord[k],target))]
    require(len(matches)==1, "Expected a single integration point at the reference coordinates.")
    return (ui,uo,uz,fsum(row[0] for row in rf.values()),*stress[matches[0]])


def extract(folder, runs, output, opener):
    require(not output.exists(), "Output must be a new file.")
    data = json.loads((folder/"parameters.json").read_text(encoding="utf-8"))
    tube = Tube(**data["assumptions"])
    rows = []
    for case in CASES:
        for nr in (4,8,16):
            text, row = deck(tube,case,nr,10*nr)
            key = row[0]
            inp = key+".inp"
            binary = (folder/inp).read_bytes()
            require(hashlib.sha256(binary).hexdigest()==data["sha256"][inp]
                    and binary==text.encode("ascii"), "Unexpected deck for "+key)
            path = runs/(key+".odb")
            status = path.with_suffix(".sta")
            require(path.is_file() and status.is_file() and not path.with_suffix(".lck").exists(),
                    "Missing job files or active lock for "+key)
            lines = status.read_text(encoding="utf-8",errors="replace").upper().splitlines()
            marker = "THE ANALYSIS HAS COMPLETED SUCCESSFULLY"
            require(any(" ".join(line.split())==marker for line in lines),
                    "Cannot confirm analysis completion for "+key)
            odb = opener(path=str(path.resolve()),readOnly=True)
            try:
                numbers = collect(odb,dict(zip(KEYS,row)))
            except Exception as exc:
                raise ValueError(key+": "+str(exc)) from exc
            finally:
                odb.close()
            rows.append(row[:len(KEYS)]+[fmt(x) for x in numbers])
    with output.open("x",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(KEYS+RESULTS)
        writer.writerows(rows)
    return len(rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("decks","runs","output"):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    from odbAccess import openOdb
    count=extract(args.decks,args.runs,args.output,openOdb)
    print(f"Extracted {count} jobs. Review provenance, warnings and convergence separately.")
