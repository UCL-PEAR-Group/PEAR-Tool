"""Study 18 analytical benchmark checks, Python 3.9+, standard library.
Run python3 fea18_review.py DECK_DIRECTORY FILLED.csv NEW_REPORT.csv.
All thresholds are proposed numerical resolution checks only.
"""
import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from fea18 import Tube, deck, CASES, KEYS, RESULTS


def number(s):
    v = float(s)
    if not math.isfinite(v):
        raise ValueError('Results must be finite.')
    return v


def limit(key, target):
    if key.startswith('U'):
        return max(5e-6, .01*abs(target))  # mm
    if key.startswith('RF'):
        return max(.1, .001*abs(target))   # N
    return max(.0005, .03*abs(target))      # MPa


def load(folder, source):
    manifest = json.loads((folder/'parameters.json').read_text(encoding='utf-8'))
    tube = Tube(**manifest['assumptions'])
    refs = {}
    for case in CASES:
        for n in (4, 8, 16):
            text, row = deck(tube, case, n, 10*n)
            name = row[0] + '.inp'
            if ((folder/name).read_bytes() != text.encode('ascii')
                    or sha256(text.encode('ascii')).hexdigest() != manifest['sha256'][name]):
                raise ValueError('Input does not match the generator and manifest, '+name)
            refs[row[0]] = dict(zip(KEYS + RESULTS, row))
    if source.resolve() == (folder/'expected.csv').resolve():
        raise ValueError('Expected values cannot serve as observations.')
    data = {}
    with source.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != KEYS + RESULTS:
            raise ValueError('Preserve the observed.csv header.')
        for row in reader:
            job = row['job']
            if job in data or job not in refs or None in row or None in row.values():
                raise ValueError('Unknown, repeated or incomplete job row.')
            ref = refs[job]
            if row['case'] != ref['case'] or any(not math.isclose(number(row[k]),float(ref[k]),
                    rel_tol=1e-10,abs_tol=1e-12) for k in KEYS[2:]):
                raise ValueError('Case or integration point mismatch, '+job)
            data[job] = {k:number(row[k]) if row[k].strip() else None for k in RESULTS}
    if set(refs) != set(data):
        raise ValueError('Retain all twelve job rows. Leave unavailable values blank.')
    return refs, data


def checks(folder, source):
    refs, data = load(folder, source)
    detailed = []
    for case in CASES:
        for k in RESULTS:
            jobs = [f'PEAR18_{case}_{nr:02d}' for nr in (4,8,16)]
            vals = [data[j][k] for j in jobs]
            targets = [float(refs[j][k]) for j in jobs]
            residual = [v-t if v is not None else None for v,t in zip(vals,targets)]
            tol = limit(k, targets[-1])
            change = None
            status = 'MISSING'
            if None not in residual:
                # The reference stress is evaluated at a different Gauss point
                # on each grid. Compare signed errors, not raw moving stresses.
                change = abs(residual[2]-residual[1])
                trend = all(abs(b)<=max(abs(a),tol/2) for a,b in zip(residual,residual[1:]))
                status = 'WITHIN' if (abs(residual[-1])<=tol and change<=tol/2 and trend) else 'REVIEW'
            detailed.append([case,k,*targets,*residual,change,tol,status])
    for nr in (4,8,16):
        for k in RESULTS:
            vals = [data[f'PEAR18_{c}_{nr:02d}'][k] for c in CASES]
            tol = .10*max(limit(k,float(refs[f'PEAR18_{c}_{nr:02d}'][k])) for c in CASES)
            err = None if None in vals else vals[3]-sum(vals[:3])
            status = 'MISSING' if err is None else 'WITHIN' if abs(err)<=tol else 'REVIEW'
            detailed.append(['X-A-P-T at '+str(nr),k,0,0,0,None,None,err,None,tol,status])
    return detailed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','observations','report'):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    rows=checks(args.folder,args.observations)
    with args.report.open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['case','channel','exact4','exact8','exact16','error4','error8','error16_or_identity',
                    'change8to16','limit','review'])
        w.writerows(rows)
    counts = {s:sum(z[-1]==s for z in rows) for s in ('MISSING','REVIEW','WITHIN')}
    print(counts)
    print('Numerical benchmark only. Check solver diagnostics and provenance separately.')
    return 2 if counts['MISSING'] or counts['REVIEW'] else 0


if __name__=='__main__':
    raise SystemExit(main())
