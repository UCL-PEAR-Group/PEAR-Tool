"""Unrun rigid-plane verification decks. Python 3.9+, no solver invoked.

python3 fea22_benchmark.py PLAN.json NEW_DIRECTORY --stiffness K
python3 fea22_benchmark.py NEW_DIRECTORY REVIEW.csv --review FILLED.csv
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

MESHES = ((2, 4), (4, 8), (8, 16))
OBS = ('job', 'node', 'u3_mm')
OWN = ('job', 'node', 'element', 'sector', 'band', 'x_mm', 'y_mm', 'area_mm2', 'spring_N_per_mm')
EXP = ('job', 'sector', 'band', 'quantity', 'expected')
README = """# Study 22 | Numerical reference only

No solver has run on generation. Each deck is an independent face viewed from
outside with +Z outwards. Never combine the two decks as a shared joint.
Read plan.json for the loaded event and manifest.json for the chosen stiffness
in N/mm³. No further bolt, seal or pressure loads are needed.

The two lands use independent, bilateral springs to ground in direction 3.
All spring nodes follow a single rigid plane. The only free reference degrees
of freedom are U3, UR1 and UR2. A centred compressive force −R and moments
−Y, +X reproduce the required land resultant and first moments in N and N mm.
Each polar cell has equal area within its band. Its spring acts at the angular
midpoint and the midpoint in squared radius. The spring constant is the supplied
uniform foundation stiffness times cell area. The arbitrary common stiffness
sets a numerical displacement scale only. Keep rotations and displacements
small. These are neither gland motions nor evidence for a physical stiffness.
Bilateral springs cannot predict lift. Use nominal full-contact cases only.
No pressure rating, actual plate comparison or leakage criterion is supplied.

Run a data check on each deck in a separate Abaqus/Standard job directory.
Inspect all warnings, completion and final loads. Save the input files, solver
versions, logs, status, results and output precision. For each mesh (2/4, 4/8,
8/16 radial cells per band / angular cells per sector) export the signed
global U3 from the completed CHECK step for every PINS node in mm. Use
a copy of observed.csv and keep job and node identifiers unchanged. Prefer
full precision. ownership.csv assigns each node to its bolt sector and land.
Do not enter displacements from the full 3D assembly.

From the source directory run
    python3 fea22_benchmark.py NEW_DIRECTORY REVIEW.csv --review FILLED.csv

Normal reaction is −spring stiffness × U3. Compare the signed residuals to
predeclared numerical tolerances, examining convergence for every sector and
land. Whole-face R_N is total reaction, X_Nmm and Y_Nmm are its x and y first
moments. A non-compressive cell contradicts the reference. No automatic
acceptance. Check the job identities, solver completion and provenance separately.

Abaqus documentation
- https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-rigidbody.htm
- https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-spring.htm
- https://docs.software.vt.edu/abaqusv2025/English/SIMACAEELMRefMap/simaelm-r-springlibrary.htm
- https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-nodeprint.htm
"""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(v):
    require(type(v) in (int, float) and math.isfinite(v), 'Expected a finite number.')
    return v


def reference(face):
    """Cross-check the face free body before exporting the analytical targets."""
    p = face.get('prediction')
    require(p and p.get('valid') is True, 'Nominal full-contact prediction required for each face.')
    a = face['args']
    n = a['n']
    require(type(n) is int and 3 <= n <= 360, 'Invalid bolt count.')
    ri, ro, g, w, d, phi, total, mx, my, line = (number(a[k]) for k in
        ('bore', 'od', 'gOD', 'width', 'pcd', 'phi', 'total', 'mx', 'my', 'line'))
    bands = {'inner': (ri/2, g/2-w), 'outer': (g/2, ro/2)}
    require(0 < ri < g-2*w < g < ro and d > 0 and line >= 0, 'Invalid lands or loading.')
    forces = [number(f) for f in a['forces']]
    require(len(forces) == n and min(forces) >= 0, 'Expected a loaded tension per bolt.')
    angles = [math.radians(phi % 360)+math.tau*i/n for i in range(n)]
    R = math.fsum(forces) - total - line*math.pi*(g-w)
    X = d/2*math.fsum(f*math.cos(t) for f, t in zip(forces, angles)) + 1000*my
    Y = d/2*math.fsum(f*math.sin(t) for f, t in zip(forces, angles)) - 1000*mx
    area = math.pi*sum(v*v-u*u for u, v in bands.values())
    inertia = math.pi/4*sum(v**4-u**4 for u, v in bands.values())
    require(R/area > ro/2*math.hypot(X, Y)/inertia, 'Full land contact unavailable.')
    for k, value in zip('RXY', (R, X, Y)):
        require(math.isclose(value, number(p['totals'][k]), rel_tol=1e-9, abs_tol=1e-7),
                'Free body and prediction disagree on '+k)
    require(len(p['sectors']) == n, 'Missing sector.')
    for i, sector in enumerate(p['sectors']):
        require(sector['i'] == i+1, 'Expected sectors in local bolt order.')
        for name, (u, v) in bands.items():
            q = 2/3*(v**3-u**3)*math.sin(math.pi/n)
            expected = math.pi*(v*v-u*u)/n*R/area + q*(
                X*math.cos(angles[i])+Y*math.sin(angles[i]))/inertia
            require(math.isclose(number(sector[name]['R']), expected, rel_tol=1e-9, abs_tol=1e-8),
                    'Sector load does not match geometry and event.')
    return bands, angles, p


def deck(job, ref, nr, nt, k, owner, expected, observed):
    bands, angles, p = ref
    n = len(angles)
    totals = p['totals']
    lines = ['*HEADING', 'PEAR 22 '+job+' - rigid plane only, N mm',
             '*NODE, NSET=CENTRE', '1, 0., 0., 0.', '*NODE, NSET=PINS']
    element = 0
    for name, (a, b) in bands.items():
        dr2 = (b*b-a*a)/nr
        area = math.pi*dr2/(n*nt)
        stiffness = number(k*area)
        require(stiffness > 0, 'Invalid cell stiffness.')
        for i, theta in enumerate(angles, 1):
            expected.writerow((job, i, name, 'R_N', p['sectors'][i-1][name]['R']))
            for j in range(nr):
                r = math.sqrt(a*a+(j+0.5)*dr2)
                for u in range(nt):
                    t = theta + math.tau/n*((u+0.5)/nt - 0.5)
                    x, y = r*math.cos(t), r*math.sin(t)
                    element += 1
                    node = element + 1
                    lines.append(f'{node}, {x:.15g}, {y:.15g}, 0.')
                    owner.writerow((job, node, element, i, name, x, y, area, stiffness))
                    observed.writerow((job, node, ''))
    size = nr*n*nt
    for index, (name, (a, b)) in enumerate(bands.items()):
        lines.append('*ELEMENT, TYPE=SPRING1, ELSET='+name.upper())
        lines.extend(f'{j}, {j+1}' for j in range(index*size+1, (index+1)*size+1))
        lines.extend(['*SPRING, ELSET='+name.upper(), '3', f'{k*(math.pi*(b*b-a*a)/size):.15g}'])
    for k1, unit in [('R', 'N'), ('X', 'Nmm'), ('Y', 'Nmm')]:
        expected.writerow((job, 'all', 'both', k1+'_'+unit, totals[k1]))
    lines.extend(['*RIGID BODY, REF NODE=1, PIN NSET=PINS', '*BOUNDARY',
                  '1, 1, 2', '1, 6, 6', '*STEP, NAME=CHECK, NLGEOM=NO',
                  '*STATIC', '1., 1.', '*CLOAD', f"1, 3, {-totals['R']:.15g}",
                  f"1, 4, {-totals['Y']:.15g}", f"1, 5, {totals['X']:.15g}",
                  '*OUTPUT, FIELD, FREQUENCY=1', '*NODE OUTPUT', 'U',
                  '*NODE PRINT, NSET=PINS, FREQUENCY=1', 'U3',
                  '*NODE PRINT, NSET=CENTRE, FREQUENCY=1', 'U3, UR1, UR2',
                  '*END STEP', ''])
    return '\n'.join(lines)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(path, out, k):
    require(number(k) > 0, 'Use a positive stiffness in N/mm³.')
    source = path.read_bytes()
    plan = json.loads(source.decode('utf-8-sig'))
    require(plan['schema'] == 'PEAR-22' and all(isinstance(plan[key], str)
            and plan[key].strip() for key in ('design', 'case')), 'Identify a PEAR-22 design and case.')
    faces = plan['faces']
    require(faces and set(faces) <= {'cap', 'rear'}, 'Expected cap or rear.')
    refs = {face: reference(data) for face, data in faces.items()}
    tag = hashlib.sha256(source + repr(k).encode('ascii')).hexdigest()[:12]
    out.mkdir()
    (out/'plan.json').write_bytes(source)
    (out/'README.md').write_text(README, encoding='utf-8')
    with (out/'ownership.csv').open('x', newline='') as a, (out/'expected.csv').open('x', newline='') as b, \
            (out/'observed.csv').open('x', newline='') as c:
        owner, expected, observed = map(csv.writer, (a, b, c))
        owner.writerow(OWN)
        expected.writerow(EXP)
        observed.writerow(OBS)
        for face, ref in refs.items():
            for nr, nt in MESHES:
                job = f'land_{face}_{nr}_{nt}_{tag}'
                body = deck(job, ref, nr, nt, k, owner, expected, observed)
                (out/(job+'.inp')).write_text(body, encoding='ascii')
    manifest = dict(stiffness_N_mm3=k, files={f.name: digest(f) for f in sorted(out.iterdir())})
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='ascii')


def read(path, fields):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f)
        require(next(rows, None) == list(fields), 'Check header for '+path.name)
        for row in rows:
            require(len(row) == len(fields), 'Check column count for '+path.name)
            yield row


def review(folder, filled, output):
    manifest = json.loads((folder/'manifest.json').read_text(encoding='ascii'))
    for file, expected in manifest['files'].items():
        require(Path(file).name == file and digest(folder/file) == expected, 'Changed source file '+file)
    values, sums, weakest = {}, {}, {}
    for job, node, u in read(filled, OBS):
        require((job, node) not in values and u.strip(), 'Missing or duplicate U3.')
        values[job, node] = number(float(u))
    for job, node, _, i, band, x, y, _, k in read(folder/'ownership.csv', OWN):
        require((job, node) in values, 'Unmatched spring node.')
        r = number(-float(k)*values.pop((job, node)))
        key = job, i, band, 'R_N'
        sums.setdefault(key, []).append(r)
        weakest[key] = min(weakest.get(key, r), r)
        for q, val in [('R_N', r), ('X_Nmm', r*float(x)), ('Y_Nmm', r*float(y))]:
            sums.setdefault((job, 'all', 'both', q), []).append(number(val))
    require(not values, 'Unexpected spring nodes.')
    with output.open('x', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow((*EXP, 'observed', 'residual', 'min_cell_force_N', 'check'))
        for *fields, target in read(folder/'expected.csv', EXP):
            key = tuple(fields)
            found = math.fsum(sums.pop(key))
            minimum = weakest.get(key)
            flag = 'NON-COMPRESSIVE' if minimum is not None and minimum <= 0 else ''
            writer.writerow((*fields, target, found, found-float(target), weakest.get(key, ''), flag))
        require(not sums, 'Unexpected result channel.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--stiffness', type=float, help='Uniform numerical spring modulus, N/mm³')
    mode.add_argument('--review', type=Path, help='Copy of observed.csv with signed U3 in mm')
    args = parser.parse_args()
    try:
        if args.review is None:
            generate(args.source, args.destination, args.stiffness)
        else:
            review(args.source, args.review, args.destination)
    except (KeyError, TypeError, ValueError, OSError, ArithmeticError) as error:
        parser.error(str(error))
