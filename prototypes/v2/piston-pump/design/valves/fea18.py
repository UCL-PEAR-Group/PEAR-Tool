"""Study 18 | generate axisymmetric Abaqus/Standard verification cases.

From the design folder run python3 valves/fea18.py NEW_DIRECTORY.
Python 3.9+ and the standard library suffice. No solver is invoked.
The default numbers are illustrative, with no tested material or hardware.
"""
import argparse
import csv
from dataclasses import asdict, dataclass
import hashlib
import json
from math import isfinite, pi, sqrt
from pathlib import Path


@dataclass(frozen=True)
class Tube:
    """mm, N, MPa, K. All increments referred to a stress-free 20 deg C."""
    a: float = 38.
    b: float = 48.
    length: float = 100.
    E: float = 3000.
    nu: float = .35
    alpha: float = 70e-6
    force: float = 3000.
    pressure: float = .04
    delta: float = 17.

    def __post_init__(self):
        if not all(isfinite(x) for x in asdict(self).values()):
            raise ValueError("All inputs must be finite.")
        if not 0 < self.a < self.b or min(self.length, self.E) <= 0:
            raise ValueError("Require 0 < inner radius < outer radius, L and E positive.")
        if not -1 < self.nu < .5 or min(self.force, self.pressure) <= 0:
            raise ValueError("Require -1 < nu < 0.5 and positive applied force and pressure.")
        if self.delta == 0 or self.alpha == 0:
            raise ValueError("Thermal benchmark needs a nonzero temperature change and expansion.")
        if not isfinite(self.area) or self.area <= 0 or not isfinite(self.force/self.area):
            raise ValueError("Check wall area and compressive traction.")

    @property
    def area(self):
        return pi * (self.b - self.a) * (self.b + self.a)

    def loads(self, case):
        if case not in ("A", "P", "T", "X"):
            raise ValueError("Case must be A, P, T or X.")
        return (self.force if case in ("A", "X") else 0.,
                self.pressure if case in ("P", "X") else 0.,
                self.delta if case in ("T", "X") else 0.)


def reference(t, case, radius):
    """At radius r, return ur, axial strain, then radial, axial and hoop stress."""
    if not t.a <= radius <= t.b:
        raise ValueError("Evaluate the reference inside the wall.")
    C, p, dT = t.loads(case)
    m = p*t.a*t.a / ((t.b - t.a)*(t.b + t.a))
    d = m*(t.b / radius)**2
    sr, sz, sh = m-d, -C/t.area, m+d
    free = t.alpha*dT
    ur = radius*((sh-t.nu*(sr+sz))/t.E + free)
    ez = (sz-t.nu*(sr+sh))/t.E + free
    return ur, ez, sr, sz, sh


KEYS = ["job", "case", "nr", "nz", "C_N", "p_MPa", "dT_K", "r_ip_mm", "z_ip_mm"]
RESULTS = ["U1_INNER_mm", "U1_OUTER_mm", "U2_TOP_mm", "RF2_BASE_N",
           "S11_MPa", "S22_MPa", "S33_MPa"]
CASES = ("A", "P", "T", "X")


def fmt(x):
    if not isfinite(x):
        raise ValueError("Derived non-finite value.")
    text = format(x, ".15g") if x else "0"
    return text if "." in text or "e" in text else text+".0"


def deck(t, case, nr, nz):
    """A rectangular CAX4 mesh, with r increasing first and z second."""
    if any(type(k) is not int or k < 2 or k % 2 for k in (nr, nz)):
        raise ValueError("Use positive even mesh counts so all three probes are nodes.")
    C, p, dT = t.loads(case)
    job = f"PEAR18_{case}_{nr:02d}"
    dr, dz = (t.b-t.a)/nr, t.length/nz
    node = lambda i, j: 1+i+j*(nr+1)
    elem = lambda i, j: 1+i+j*nr
    r = [float(fmt(t.a+i*dr)) for i in range(nr+1)]
    z = [float(fmt(j*dz)) for j in range(nz+1)]
    if any(a >= b for arr in [r, z] for a, b in zip(arr, arr[1:])):
        raise ValueError("Node coordinates collapse in input precision.")
    lines = [
        "*HEADING", job+" | open cylinder verification only | mm, N, MPa, deg C",
        "** No end pressure thrust. C = net wall compression. NLGEOM off.",
        f"** C = {fmt(C)} N, p = {fmt(p)} MPa, dT = {fmt(dT)} K",
        "*NODE, NSET=ALLN",
    ]
    for j in range(nz+1):
        for i in range(nr+1):
            lines.append(f"{node(i,j)}, {fmt(r[i])}, {fmt(z[j])}")
    lines.append("*ELEMENT, TYPE=CAX4, ELSET=WALL")
    for j in range(nz):
        for i in range(nr):
            lines.append(f"{elem(i,j)}, {node(i,j)}, {node(i+1,j)}, "
                         f"{node(i+1,j+1)}, {node(i,j+1)}")
    # Numbered counter-clockwise. Positive P4 points towards +r and P3 towards -z.
    lines.extend([
        "*NSET, NSET=BASE, GENERATE", f"1, {nr+1}, 1",
        "*NSET, NSET=INNER_MID", str(node(0,nz//2)),
        "*NSET, NSET=OUTER_MID", str(node(nr,nz//2)),
        "*NSET, NSET=TOP_MID", str(node(nr//2,nz)),
        "*ELSET, ELSET=BORE, GENERATE", f"1, {elem(0,nz-1)}, {nr}",
        "*ELSET, ELSET=ENDWALL, GENERATE", f"{elem(0,nz-1)}, {nr*nz}, 1",
        "*ELSET, ELSET=PROBE", str(elem(0,nz//2)),
        "*SOLID SECTION, ELSET=WALL, MATERIAL=TRIAL", ",",
        "*MATERIAL, NAME=TRIAL", "*ELASTIC", f"{fmt(t.E)}, {fmt(t.nu)}",
        "*EXPANSION, ZERO=20.", fmt(t.alpha),
        "*INITIAL CONDITIONS, TYPE=TEMPERATURE", "ALLN, 20.",
        "*BOUNDARY", "BASE, 2, 2, 0.",
        "*STEP, NAME=BENCHMARK, NLGEOM=NO",
        "*STATIC", "1., 1.",
    ])
    if p or C:
        lines.append("*DLOAD")
        if p:
            lines.append("BORE, P4, "+fmt(p))
        if C:
            lines.append("ENDWALL, P3, "+fmt(C/t.area))
    if dT:
        lines.extend(["*TEMPERATURE", "ALLN, "+fmt(20+dT)])
    lines.extend([
        "*OUTPUT, FIELD, FREQUENCY=1",
        "*NODE OUTPUT", "U, RF",
        "*ELEMENT OUTPUT, POSITION=INTEGRATION POINTS", "S, COORD",
        "*END STEP",
    ])
    # Smallest r and smallest z in the four-point PROBE integration rule.
    f = (1.-1./sqrt(3.))/2.
    rip, zip_ = t.a+f*dr, t.length/2+f*dz
    ui, ez, *_ = reference(t,case,t.a)
    uo = reference(t,case,t.b)[0]
    stress = reference(t,case,rip)[2:]
    row = [job,case,nr,nz]+[fmt(v) for v in
                            (C,p,dT,rip,zip_,ui,uo,t.length*ez,C,*stress)]
    return "\n".join(lines)+"\n", row


NOTES = """# Study 18 · open-cylinder verification

These are input files and analytical reference targets only. No Abaqus job
has been run by the generator. Do not apply these loads as a test procedure.
This benchmark omits faceplates, fasteners, seals, friction, support
restraint, creep and all circumferential variation.

## Model

Use mm, N, MPa and degrees Celsius. See parameters.json for the assumptions
and mesh sizes. Length is the entire modelled distance from BASE to ENDWALL.
The mesh occupies a ≤ r ≤ b and 0 ≤ z ≤ length. BASE has only U2 = 0.
Positive pressure on face P4 of BORE acts radially outwards. ENDWALL face P3
carries a uniform compressive traction equal to C divided by the annular
wall area. C is the *net* axial force in the tube wall. The free exterior
has zero pressure. No additional end thrust belongs in these open cases.

- A applies only the compressive end load.
- P applies only the internal pressure. Both ends are open to axial motion
  apart from the BASE axial datum. Axial stress is zero in this case.
- T imposes only a spatially uniform temperature change from 20 °C.
- X combines the above actions in one linear step. Its response should
  equal the sum of the three single-action responses on each mesh.

The node order follows increasing r, then increasing z around each cell.
CAX4 is a full integration, bilinear axisymmetric solid with no twist.
A and X use a prescribed resultant. Reactions are ring totals.

## Running and recording

1. Preserve these files. Use a separate work folder and record Abaqus version,
   deck hash, precision and logs. In a licensed Abaqus/Standard environment,
   perform a data check first, for example
   `abaqus job=check_A04 input=PEAR18_A_04.inp datacheck interactive`.
   Address errors and review warnings before a separate analysis job,
   e.g. `abaqus job=PEAR18_A_04 input=PEAR18_A_04.inp interactive`.
   Use the actual job stem for each case and mesh. This is a static,
   geometrically linear benchmark, with no inertia, contact or plasticity.
2. At the final converged BENCHMARK frame (step time 1), read U1 in mm at
   INNER_MID and OUTER_MID, both at z = length/2. Diameter change equals
   twice INNER_MID U1. Read U2 in mm at TOP_MID, radius (a+b)/2. Positive
   values indicate outward displacement and axial extension respectively.
   Sum RF2 in N over BASE once, without another circumference multiplier.
   Expected sign is positive under compression.
3. Read unaveraged integration-point stresses in MPa from the single element
   in PROBE, immediately above the bore midpoint. Match the point with both
   the smallest r and the smallest z using its COORD output. Verify against
   r_ip_mm and z_ip_mm in the CSV. Use S11 radial, S22 axial, S33 hoop.
   The probe radius changes with mesh refinement. Compare each stress with
   its own analytical target at that radius. Surface stress and extrapolated
   nodal contours are different quantities.
4. Copy observed.csv and fill the seven empty response cells per completed
   job from its output. Keep missing data blank. Never paste reference values
   into the observations. Compare with expected.csv and review all three
   mesh levels. Use absolute residuals in physical units for near-zero
   targets. Assess pressure-specific errors in P before trusting the larger
   combined displacement in X. Where a mesh-independent comparison of
   stresses is needed, compare errors against the exact field at each point
   or interpolate all three solutions to one common interior radius.
5. Reproduce the reference fields with reference() in fea18.py. This uses
   Lamé stresses and isotropic thermoelastic strain. The generator and its
   tests check arithmetic and deck structure. Passing those tests establishes
   neither solver convergence nor physical validation.

## Optional extraction after analysis

Keep fea18_extract.py beside fea18.py. In an Abaqus Python 3 environment run
`abaqus python valves/fea18_extract.py DECK_DIRECTORY ODB_DIRECTORY NEW.csv`.
The script expects all 12 input files, parameters.json and one .odb and .sta
for each matching stem. It checks source deck hashes, English completion
markers in .sta, the final frame, probe labels and integration coordinates.
It reads ODBs in read-only mode and writes one new CSV only after all
jobs have been read. Where a release or locale differs, use the manual
extraction above. Record job provenance separately. Matching file names
and geometry cannot prove which loads were actually run. Preserve solver
warnings and logs. The extraction logic was checked with synthetic data
only. No solver, data check or live ODB test was run by the authors.

## Sources

- [Abaqus 2026, axisymmetric solid elements and face numbers](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEELMRefMap/simaelm-r-axisymelem.htm)
- [Axisymmetric coordinates and ring totals](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEELMRefMap/simaelm-c-dimension.htm)
- [Abaqus distributed loading](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-dload.htm)
- [Read-only openOdb](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKERRefMap/simaker-c-odbopenodbcommandpyc.htm)
- [FieldOutput subsets](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKERRefMap/simaker-c-fieldoutputpyc.htm)
- [FieldValue precision and location](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKERRefMap/simaker-c-fieldvaluepyc.htm)
- [Integration-point coordinates](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEOUTRefMap/simaout-c-std-elementintegrationpointvariables.htm)
- [University of Washington, thick-walled cylinders, p. 4](https://courses.washington.edu/me354a/Thick%20Walled%20Cylinders.pdf#page=4)
"""


def generate(folder, tube=Tube()):
    folder = Path(folder)
    meshes = [(nr, 10*nr) for nr in (4, 8, 16)]
    jobs = [deck(tube, case, nr, nz) for case in CASES for nr, nz in meshes]
    folder.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for text, row in jobs:
        filename = row[0]+".inp"
        data = text.encode("ascii")
        (folder/filename).write_bytes(data)
        hashes[filename] = hashlib.sha256(data).hexdigest()
    manifest = {"source":"Illustrative analytical verification. No solver outputs.",
                "assumptions":asdict(tube), "mesh_nr_nz":meshes,
                "units":"mm, N, MPa, deg C, 1/K", "initial_degC":20,
                "sha256":hashes}
    (folder/"parameters.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    (folder/"README.md").write_text(NOTES,encoding="utf-8")
    for filename in ("expected.csv", "observed.csv"):
        with (folder/filename).open("w",encoding="utf-8",newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(KEYS+RESULTS)
            for _, row in jobs:
                writer.writerow(row if filename=="expected.csv" else row[:len(KEYS)]+[""]*len(RESULTS))
    return len(jobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,help="New output folder")
    for key, default in asdict(Tube()).items():
        parser.add_argument("--"+key,type=float,default=default,help=f"Trial {key}, default {default}")
    args = vars(parser.parse_args())
    folder = args.pop("directory")
    count = generate(folder,Tube(**args))
    print(f"Wrote {count} input decks and analytical targets. No solver invoked.")


if __name__ == "__main__":
    main()
