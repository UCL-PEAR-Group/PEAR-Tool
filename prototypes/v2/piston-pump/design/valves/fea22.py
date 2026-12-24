"""Prepare a matched comparison or review existing outputs. No solver call.

python3 valves/fea22.py prepare NEW_FOLDER A.json B.json
python3 valves/fea22.py review FOLDER NEW_REPORT
"""
import argparse
import hashlib
import csv
import json
import math
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
LEVELS = ('coarse', 'medium', 'fine')
ENDS = ('cap', 'rear')
KEY = ['design','case','face']
PROBE = KEY+['probe']
MAP = PROBE+['plate_instance','plate_node','barrel_instance','barrel_node']
OPEN = PROBE+['opening_um']
SECTOR = KEY+['sector','service_bolt_N','inner_N','outer_N','inner_contact_mm2','outer_contact_mm2']
FACE = KEY+['job_ref','mesh_size_mm','net_ring_N','land_X_Nmm','land_Y_Nmm',
            'motion_bound_um','slope_bound_um_per_deg','evidence_ref']
BUDGET = ['protocol','case','force_balance_N','moment_balance_Nmm',
          'mesh_force_N','mesh_opening_um','load_match_N','limit_source']
MATRIX = KEY+['protocol','control','build','bolt_count','retention','PCD_mm','net_plate_mm','E_MPa',
    'plate_grade','tube_grade','D_Nmm','clamped_min_t_mm','simple_min_t_mm','mean_bearing_limit_N',
    'thermal_only_N_per_tie','material_review','S10_materials',
    'tool_gap_mm','web_margin_mm','analytical_total_tension_N','analytical_min_pressure_MPa',
    'analytical_status','torque_screen','design_flags','FE_sum_bolt_N','FE_max_bolt_delta_N','FE_lowest_contact_fraction','FE_lowest_band_mean_MPa','FE_open_reserve_um',
    'FE_close_reserve_um','FE_spread_reserve_um','FE_max_bolt_N','numerical_review',
    'S09_integrity','S11_containment']
BANDS = KEY+['mesh','sector','band','area_mm2','planned_N','matched_analytical_N',
             'FE_N','FE_contact_area_mm2','FE_mean_MPa','FE_minus_matched_N','reference']
CHECKS = KEY+['mesh','job','mesh_size_mm','source','sum_bolt_N','net_ring_N','balance_N',
              'balance_X_Nmm','balance_Y_Nmm','max_change_N','max_change_um',
              'peak_opening_um','peak_opening_probe','min_opening_um','min_opening_probe',
              'gap_deg','max_bolt_N','bolt_reserve_N','review']
def require(ok,why):
    if not ok:
        raise ValueError(why)

def number(s,lower=None):
    f=float(s)
    require(math.isfinite(f) and (lower is None or f>=lower),'Invalid number or sign '+str(s))
    return f

def csv_out(path,header,rows):
    # Numeric fields stay numeric. Do not turn a supplied identifier into a formula.
    def safe(v):
        if isinstance(v,str) and v.lstrip().startswith(('=', '+', '-', '@')):
            raise ValueError('Use a plain identifier or reference without formula prefixes.')
        return v
    with path.open('x',encoding='utf-8',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(header)
        for row in rows:
            require(len(row)==len(header),'Column count for '+str(path))
            w.writerow([safe(v) for v in row])

def keyed(path,header,keys):
    expected=set(keys)
    items={}
    with path.open(encoding='utf-8-sig',newline='') as stream:
        lines=csv.reader(stream,strict=True)
        require(next(lines,None)==header,'Check header of '+str(path))
        n=len(next(iter(expected)))
        for values in lines:
            require(len(values)==len(header),'Column count in '+str(path))
            key=tuple(values[:n])
            require(key in expected and key not in items,'Unknown or duplicate row '+str(key)+' in '+str(path))
            items[key]=[s.strip() for s in values[n:]]
    require(items.keys()==expected,'Missing rows in '+str(path))
    return items

def ids(p,id):
    return [p['design'],p['case'],id]

def plans(files):
    data=[]
    for name in files:
        p=json.loads(Path(name).read_text(encoding='utf-8-sig'))
        require(p['schema']=='PEAR-22' and re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}',p['design']),
                'Use an unedited Study 22 plan.')
        require(p['case'].strip() and p['protocol'].strip() and set(p['faces'])==set(ENDS),
                'Supply both faces, case and matching protocol.')
        require(p['control'] in ('equal','installed'),'Choose a comparison basis.')
        for id,x in p['faces'].items():
            spread=x['limits']['spread_um']
            require(spread is None or number(spread)>0,'Invalid movement range.')
            if p['control']=='equal':
                a=x['args']
                require(len(a['forces'])==a['n'] and sum(a['forces'])>0,'Missing tension targets.')
                if data:
                    ref=math.fsum(data[0]['faces'][id]['args']['forces'])
                    require(math.isclose(math.fsum(a['forces']),ref,rel_tol=1e-10),'Different total tensions. Review the load policy.')
            require(x['case']==p['case'] and len(x['bolts'])==x['args']['n'] and x['probes'],'Missing stations or event mismatch.')
            if data:
                a=data[0]
                load=lambda f: [f['load'][k] for k in ('p_kPa','axial_N','mx_Nm','my_Nm')]
                require(p['control']==a['control'] and p['protocol']==a['protocol'] and p['case']==a['case'] and
                        load(x)==load(a['faces'][id]),'Different protocol, event, pressure, force or moments. Use separate comparisons.')
        data.append(p)
    require(len({p['design'].lower() for p in data})==len(data)>0,'Use unique design IDs.')
    return data

def materials(x):
    # Old exports remain readable, with no implied material equivalence.
    m=x.get('materials') or {}
    local=m.get('local',{})
    edges={s['edge']:s['tMin'] for s in local.get('edges',[])}
    issues=local.get('flags',[])+m.get('flags',[])+local.get('open',[])+m.get('open',[])
    if not m:issues.append('Legacy plan. Re-export material inputs.')
    return [local.get('grade'),m.get('tube'),local.get('D'),edges.get('clamped'),edges.get('simple'),
            local.get('bearing',{}).get('limit'),m.get('shift_N'),' / '.join(issues) or 'Verify evidence','Open']

def base(p,id):
    x=p['faces'][id]
    a=x['args']
    z=x['prediction']
    status='Missing inputs' if not z else 'Redistribution' if not z['valid'] else (
        'Uncertainty open' if z['robust'] is None else 'Positive reference' if z['robust'] else 'At risk')
    flags=list(dict.fromkeys(x['conflicts']+x['tightening']['conflicts']+x['tightening']['open']))
    if x['toolGap_mm'] is None or x['toolGap_mm']<=0: flags.append('Review tool access')
    if not x['limits']['open_um'] or not x['limits']['close_um']:flags.append('Review seal limits')
    return ids(p,id)+[p['protocol'],p['control'],p['build'],a['n'],x['retention'],a['pcd'],x['plate']['net_mm'],
        x['plate']['modulus_MPa'],*materials(x),x['toolGap_mm'],x['webMargin_mm'],
        sum(a['forces']) if a['forces'] else None,z['minMPa'] if z else None,status,x['tightening']['status'],' / '.join(flags)]

def group(i):
    return 'variant_%02d'%(i+1)

def prepare(folder,files):
    data=plans(files)
    folder.mkdir()
    csv_out(folder/'criteria.csv',BUDGET,[[data[0]['protocol'],data[0]['case']]+['']*6])
    csv_out(folder/'comparison.csv',MATRIX,[base(p,id)+['']*8+['Awaiting FE','Open','Open'] for p in data for id in ENDS])
    for i,p in enumerate(data):
        top=folder/group(i)
        top.mkdir()
        (top/'plan.json').write_text(json.dumps(p,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
        fields=[]
        for id,x in p['faces'].items():
            m=x.get('materials') or {}
            local=m.get('local',{})
            for edge in local.get('edges',[]):
                fields.append(ids(p,id)+[edge['edge'],local.get('event',{}).get('name'),
                      edge['Emin'],edge['stress'],edge['tW'],edge['tS'],edge['tMin'],edge['governs']])
        csv_out(top/'material_limits.csv',KEY+['edge','load_case','E_needed_MPa','bending_demand_MPa',
                'movement_t_mm','strength_t_mm','min_net_mm','governing'],fields)
        points=[];sectors=[];pins=[]
        for id,x in p['faces'].items():
            key=ids(p,id)
            for s in x['probes']:
                points.append(key+[s['probe'],s['angle'],s['X'],s['Y'],s['normalZ'],' / '.join(s['tags'])])
            for j,b in enumerate(x['bolts']):
                a=x['args']
                pins.append(key+[b['i'],b['physical'],b['X'],b['Y'],a['forces'][j] if a['forces'] else None])
                z=x['prediction']
                r=z['sectors'][j] if z else None
                sectors.append(key+[b['i'],(b['angle']-180/a['n'])%360,(b['angle']+180/a['n'])%360,
                             r and r['inner']['R'],r and r['outer']['R'],r and r['lower'],z and z['valid']])
        csv_out(top/'probes.csv',PROBE+['local_deg','global_X_mm','global_Y_mm','outward_Z','locations'],points)
        csv_out(top/'bolts.csv',KEY+['sector','physical_bolt','global_X_mm','global_Y_mm','planned_service_N'],pins)
        csv_out(top/'predictions.csv',KEY+['sector','start_deg','end_deg','inner_N','outer_N','lower_total_N','valid_reference'],sectors)
        for level in LEVELS:
            d=top/level
            d.mkdir()
            csv_out(d/'map.csv',MAP,[s[:4]+['']*4 for s in points])
            csv_out(d/'openings.csv',OPEN,[s[:4]+[''] for s in points])
            csv_out(d/'sectors.csv',SECTOR,[s[:4]+['']*5 for s in sectors])
            csv_out(d/'faces.csv',FACE,[ids(p,id)+['']*(len(FACE)-3) for id in ENDS])
    digests=[hashlib.sha256((folder/group(i)/'plan.json').read_bytes()).hexdigest() for i in range(len(data))]
    (folder/'index.json').write_text(json.dumps(digests,indent=2),encoding='utf-8')
    print('Prepared',len(data),'design(s). FEA and acceptance remain open.')

def read_level(p,d):
    ends={id:tuple(ids(p,id)) for id in ENDS}
    probes={id:[ends[id]+(r['probe'],) for r in x['probes']] for id,x in p['faces'].items()}
    sectors={id:[ends[id]+(str(b['i']),) for b in x['bolts']] for id,x in p['faces'].items()}
    face=keyed(d/'faces.csv',FACE,ends.values())
    loads=keyed(d/'sectors.csv',SECTOR,sum(sectors.values(),[]))
    disp=keyed(d/'openings.csv',OPEN,sum(probes.values(),[]))
    results={};ties={}
    for id,x in p['faces'].items():
        ref,h,ring,X,Y,U,slope,source=face[ends[id]]
        rows=[loads[k] for k in sectors[id]]
        motion=[disp[k][0] for k in probes[id]]
        if not all([ref,h,ring,X,Y,source,*motion,*sum(rows,[])]):
            results[id]=None
            continue
        require(number(h)>0,'Mesh size must be positive.')
        forces,inner,outer,ci,co=zip(*[[number(s,0) for s in row] for row in rows])
        for b,v in zip(x['bolts'],forces):
            name=b['physical']
            require(ties.setdefault(name,v)==v,'Supply one common section tension per physical tie.')
        points=[[r['angle'],number(s)] for r,s in zip(x['probes'],motion)]
        job=dict(args=x['args'],forces=forces,ring=number(ring,0),points=points,limits=x['limits'],
                 U=number(U,0) if U else None,slope=number(slope,0) if slope else None)
        results[id]=dict(job=job,ref=ref,source=source,contact=list(zip(ci,co)),h=float(h),X=number(X),Y=number(Y),bands=list(zip(inner,outer)))
    a,b=results.values()
    if a and b:
        require(a['ref']==b['ref'] and a['h']==b['h'],'Use both ends of the same assembly job and mesh.')
    return results

def run_model(rows):
    if not rows:return []
    proc=subprocess.run(['node',str(HERE/'fea22_check.cjs')],input=json.dumps(rows,allow_nan=False),
                        text=True,stdout=subprocess.PIPE,check=True)
    return json.loads(proc.stdout)

def review(folder,out):
    expected=json.loads((folder/'index.json').read_text(encoding='utf-8'))
    inputs=[folder/group(i)/'plan.json' for i in range(len(expected))]
    require(set(inputs)==set(folder.glob('variant_*/plan.json')) and
            [hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs]==expected,
            'Missing or changed design plans. Prepare a new comparison.')
    data=plans(inputs)
    first=data[0]
    crit=keyed(folder/'criteria.csv',BUDGET,[(first['protocol'],first['case'])])
    limits=next(iter(crit.values()))
    budget=list(map(number,limits[:-1])) if all(limits) else None
    require(not budget or min(budget)>0,'Check numerical tolerances.')
    matrix=[];bands=[];checks=[];incomplete=False
    for i,p in enumerate(data):
        top=folder/group(i)
        levels=[read_level(p,top/level) for level in LEVELS]
        items=[r for pair in levels for r in pair.values() if r]
        for d,m in zip(items,run_model([r['job'] for r in items])):
            d['m']=m
        for id,x in p['faces'].items():
            key=ids(p,id);prev=None;prev_delta=None;refs=set();notes=[]
            if not budget:notes.append('Numerical criteria open')
            final=[None]*8
            for level,both in zip(LEVELS,levels):
                d=both[id]
                if d is None:
                    notes.append('Missing '+level)
                    checks.append(key+[level]+[None]*(len(CHECKS)-5)+['Incomplete'])
                    prev=None;prev_delta=None
                    continue
                flags=[];job=d['job'];m=d['m'];t=m['totals']
                if not all(both.values()):flags.append('Other face incomplete')
                planned=x['args']['forces']
                load_delta=max((abs(a-b) for a,b in zip(job['forces'],planned)),default=None)
                if p['control']=='equal' and budget and abs(sum(planned)-sum(job['forces']))>budget[4]:
                    flags.append('Service total off target')
                if d['ref'] in refs: flags.append('Repeated job')
                refs.add(d['ref'])
                force=[j for pair in d['bands'] for j in pair]
                values=force+list(job['forces'])+[job['ring']]
                disps=[r[1] for r in job['points']]
                diff=[math.fsum(force)-t['R'],d['X']-t['X'],d['Y']-t['Y']]
                if budget and (abs(diff[0])>budget[0] or max(map(abs,diff[1:]))>budget[1]):
                    flags.append('Face balance')
                changes=[None,None]
                if prev:
                    if d['h']>=prev[0]:flags.append('Refine mesh')
                    changes=[max(abs(a-b) for a,b in zip(k,l)) for k,l in zip((values,disps),prev[1:])]
                    if level=='fine' and budget:
                        if any(v>lim for v,lim in zip(changes,budget[2:4])):flags.append('Mesh change')
                        if prev_delta and any(v>w+1e-12*lim for v,w,lim in zip(changes,prev_delta,budget[2:4])):
                            flags.append('Growing changes')
                    prev_delta=changes
                prev=d['h'],values,disps
                if not m['valid']:flags.append('Redistribution')
                flags.extend(m['missing']+m['conflicts'])
                if x['limits']['spread_um'] is None:flags.append('Spread limit open')
                means=[];fractions=[]
                for j,pair in enumerate(d['bands']):
                    for k,(band,fe) in enumerate(zip(('inner','outer'),pair)):
                        a=x['args'];pred=x['prediction']
                        radii=(a['bore']/2,a['gOD']/2-a['width']) if k==0 else (a['gOD']/2,a['od']/2)
                        area=math.pi*(radii[1]**2-radii[0]**2)/a['n']
                        mean=fe/area
                        means.append(mean)
                        contact=d['contact'][j][k]
                        fractions.append(contact/area)
                        if contact==0 and fe>0:flags.append('Force on zero area')
                        if contact>area*(1+1e-6):flags.append('Check nominal area')
                        if contact<area*(1-1e-6):flags.append('Review partial contact')
                        match=m['sectors'][j][k]
                        bands.append(key+[level,j+1,band,area,pred['sectors'][j][band]['R'] if pred and pred['valid'] else None,
                            match if m['valid'] else None,fe,contact,mean,fe-match if m['valid'] else None,
                            'Full contact reference' if m['valid'] else 'Redistribution'])
                if min(means)<=0:flags.append('Unloaded band sector')
                high=max(job['forces']);cap=x['limits']['capacity_N']
                if not cap:flags.append('Bolt ceiling open')
                elif high>=cap:flags.append('Bolt ceiling reached')
                if min(job['forces'])<=0:flags.append('Unloaded bolt')
                hi=disps.index(max(disps));lo=disps.index(min(disps))
                checks.append(key+[level,d['ref'],d['h'],d['source'],sum(job['forces']),job['ring'],*diff,*changes,
                            disps[hi],x['probes'][hi]['probe'],disps[lo],x['probes'][lo]['probe'],m['gap'],
                            high,cap-high if cap else None,' / '.join(dict.fromkeys(flags)) or 'Recorded'])
                notes.extend(flags)
                if level=='fine':
                    full=m['full'] or {}
                    final=[sum(job['forces']),load_delta,min(fractions),min(means),full.get('openLeft'),full.get('closeLeft'),full.get('spreadLeft'),high]
            if notes:incomplete=True
            matrix.append(base(p,id)+final+[' / '.join(dict.fromkeys(notes)) or 'Review evidence','Open','Open'])
    out.mkdir()
    csv_out(out/'comparison.csv',MATRIX,matrix)
    csv_out(out/'sector_check.csv',BANDS,bands)
    csv_out(out/'mesh_check.csv',CHECKS,checks)
    print('Review recorded. Missing data or conditions require attention.' if incomplete else
          'Review recorded. Check evidence and model assumptions. No automatic eligibility.')
    return 2 if incomplete else 0

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    cmd=parser.add_subparsers(dest='command',required=True)
    setup=cmd.add_parser('prepare')
    setup.add_argument('folder',type=Path)
    setup.add_argument('plans',type=Path,nargs='+')
    check=cmd.add_parser('review')
    check.add_argument('folder',type=Path)
    check.add_argument('out',type=Path)
    args=parser.parse_args()
    try:
        if args.command=='prepare':prepare(args.folder,args.plans)
        else:raise SystemExit(review(args.folder,args.out))
    except (OSError,KeyError,ValueError,TypeError,subprocess.CalledProcessError,csv.Error) as exc:
        parser.error(str(exc))
