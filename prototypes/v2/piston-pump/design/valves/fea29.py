"""Study 29 · turn a synchronised motor CSV into MAPDL parameter files.

python3 valves/fea29.py INPUT.csv NEW_DIRECTORY
python3 valves/fea29.py --verify NEW_DIRECTORY

Only Python 3.9+ is required. No solver, mesh, loads or constraints are run.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

HEADER = ('case_id,source,drive,mode,D_mm,d_mm,Q_lpm,H_bpm,s,back,u,pc_kPa,pr_kPa,'
          'S_mm,z_mm,v_mm_s,a_mm_s2,mass_kg,drag_N,Fh_N,Fdrive_N,k_mm,omega_rad_s,'
          'alpha_rad_s2,Jout_kg_mm2,rot_Nm,Tout_Nm,g,Tmotor_Nm,criterion').split(',')
HINTS = {
    'P29_CAP': 'Cap-side wetted plunger face. Pressure acts towards the rod.',
    'P29_ROD': 'Rod-side wetted annulus. Pressure acts towards the cap. Dry in I.',
    'P29_IN': 'Choose the actual nut or yoke contact transmitting the axial drive.',
    'P29_DRAG': 'Identify real seal and guide contacts if friction is resolved.',
    'P29_GUID': 'Record physical guide locations, freedoms and reactions from CAD.',
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def check(row):
    """Independent signed balance on the translating body, +z towards the cap."""
    x = {key: float(row[key]) for key in HEADER[4:-1]}
    require(all(map(math.isfinite, x.values())), 'Non-finite input')
    require(row['source'] in ('demo', 'trial') and row['drive'] in ('screw', 'disc')
            and row['mode'] in ('I', 'II', 'III'), 'Unknown source, drive or mode')
    require(row['case_id'].strip() and row['criterion'].strip(), 'Missing case or criterion')
    D, d, S, z = (x[key] for key in ('D_mm', 'd_mm', 'S_mm', 'z_mm'))
    require(D > d > 0 and S > 0 and -1e-8 <= z <= S+1e-8, 'Invalid bore, rod or stroke')
    require(x['back'] in (0, 1) and 0 <= x['u'] <= 1 and 0 < x['s'] < 1
            and min(x['Q_lpm'], x['H_bpm']) > 0, 'Invalid duty or movement phase')
    require(min(x['mass_kg'], x['drag_N'], x['Jout_kg_mm2']) >= 0 and x['g'] >= 1,
            'Invalid mass, drag, inertia or ratio')
    screw = row['drive'] == 'screw'
    sign = 1-2*x['back']
    k, w, alpha = x['k_mm'], x['omega_rad_s'], x['alpha_rad_s2']
    pc, pr = x['pc_kPa']/1000, x['pr_kPa']/1000
    require(row['mode'] != 'I' or pr == 0, 'Dry Mode I requires zero rear gauge pressure')
    require(x['rot_Nm']*(sign if screw else 1) >= 0, 'Wrong rotary loss sign')

    def match(key, expected):
        require(math.isfinite(expected) and math.isclose(x[key], expected, rel_tol=1e-8,
                abs_tol=1e-8), f'{key} inconsistent with simultaneous inputs')

    if screw:
        match('k_mm', 12/(2*math.pi))
        match('g', 1)
    else:
        require(w >= 0 and k*sign >= -1e-8, 'Wrong disc direction or arm')
        require(math.isclose(k*k, z*(S-z), rel_tol=1e-8, abs_tol=1e-8),
                'Pin arm inconsistent with stroke and position')
    require(sign*x['v_mm_s'] >= -1e-8, 'Wrong piston direction')
    match('v_mm_s', k*w)
    match('a_mm_s2', k*alpha + (0 if screw else (S/2-z)*w*w))
    cap = math.pi*D*D/4
    rear = math.pi*(D*D-d*d)/4
    hyd = pc*cap-pr*rear
    drag = -sign*x['drag_N']
    inertia = -x['mass_kg']*x['a_mm_s2']/1000
    force = hyd-drag-inertia
    match('Fh_N', hyd)
    match('Fdrive_N', force)
    # Verify the separate drive model. Neither torque belongs on this free body.
    tout = k*force/1000+x['Jout_kg_mm2']*1e-6*alpha+x['rot_Nm']
    match('Tout_Nm', tout)
    match('Tmotor_Nm', tout/x['g']+21.4e-6*x['g']*alpha)
    params = {'P29D': D, 'P29ROD': d, 'P29STR': S, 'P29Z': z,
              'P29PC': pc, 'P29PR': pr, 'P29DRV': x['Fdrive_N'],
              'P29HYD': -hyd, 'P29DRAG': drag, 'P29INER': inertia,
              'P29MASS': x['mass_kg']/1000, 'P29ACC': x['a_mm_s2']}
    residual = math.fsum([x['Fdrive_N'], -hyd, drag, inertia])
    return params, residual


def deck(params):
    # Only fixed ASCII names and finite numbers. No CSV labels enter MAPDL.
    return ('! PEAR 29 translating body only. Parameter definitions only.\n'
            '! N, mm, s, tonne. Positive Z towards cap. Z measured from BDC.\n'
            '! PC and PR are gauge MPa. HYD is their signed force alternative.\n'
            '! DRV and DRAG are signed forces. INER is a static equivalent only.\n'
            '! Do not duplicate pressure, resolved friction or dynamic inertia.\n'
            + ''.join(f'{name}={value:.12E}\n' for name, value in params.items())).encode('ascii')


def build(data):
    rows = csv.reader(io.StringIO(data.decode('utf-8-sig'), newline=''), strict=True)
    require(next(rows, None) == HEADER, 'Expected the Study 29 motor case CSV')
    cases, files, seen = [], {}, set()
    for i, values in enumerate(rows, 1):
        require(len(values) == len(HEADER), f'Case {i} has missing or extra columns')
        row = dict(zip(HEADER, values))
        require(row['case_id'] not in seen, f'Duplicate case identifier at case {i}')
        seen.add(row['case_id'])
        try:
            params, residual = check(row)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f'Case {i} · {exc}') from exc
        name = f'case_{i:04d}.inp'
        files[name] = deck(params)
        cases.append({'file': name, 'source_record': row, 'parameters': params,
                      'translation_balance_residual_N': residual})
    require(cases, 'No simultaneous cases')
    manifest = {
        'schema': 'PEAR-29-MAPDL-1', 'source_sha256': hashlib.sha256(data).hexdigest(),
        'status': 'Parameter preparation only. No physical acceptance or solver results.',
        'units': 'N, mm, s, tonne, MPa. Positive z towards the cap, relative to BDC.',
        'parameters': 'P29D bore, P29ROD rod OD, P29STR stroke, P29Z position, P29MASS translating mass, P29ACC acceleration.',
        'balance': 'P29DRV + P29HYD + P29DRAG + P29INER = 0 for the entire translating group.',
        'numerical_tolerances': 'Input consistency only. Relative 1e-8 and absolute 1e-8 in the checked units.',
        'suggested_selections': HINTS,
        'review': [
            'Keep one file per synchronous case. Record CAD revision, material, mesh, supports and contact choices separately.',
            'Use either P29PC and P29PR on the physical faces or P29HYD as their resultant, never both.',
            'Use P29INER only in an equivalent static balance. Do not add it to dynamic mass or an acceleration load.',
            'Replace P29DRAG when resolving friction. Derive cut forces separately for a carriage alone.',
            'Motor and output torques are checks only. No pin side load, guide reaction or faceplate clamp load is prescribed.',
            'Demo and trial cases are analytical. Check load histories, reactions and convergence before interpretation.',
        ],
        'cases': cases,
    }
    files['manifest.json'] = (json.dumps(manifest, indent=2, allow_nan=False)+'\n').encode()
    files['source.csv'] = data
    return files


def verify(folder):
    expected = build((folder/'source.csv').read_bytes())
    require({p.name for p in folder.glob('*.inp')} == {n for n in expected if n.endswith('.inp')},
            'Missing or extra parameter file')
    for name, data in expected.items():
        require((folder/name).read_bytes() == data, f'Changed file · {name}')
    return len(expected)-2


def prepare(source, folder):
    files = build(source.read_bytes())
    folder.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        with (folder/name).open('xb') as stream:
            stream.write(data)
    return verify(folder)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    args = parser.parse_args()
    if args.verify != (args.output is None):
        parser.error('Use INPUT.csv NEW_DIRECTORY or --verify DIRECTORY')
    try:
        count = verify(args.input) if args.verify else prepare(args.input, args.output)
    except (ValueError, OSError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))
    print(f'{count} parameter files verified against source.csv. No solver run.')
