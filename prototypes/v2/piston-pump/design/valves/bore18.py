"""Study 18 | reduce equally spaced FEA rays at two ring stations.

Use a common loaded datum. Compute the four surface radii by intersection
in the deformed configuration before export. Use the bore centre for the
form channel only and the local plunger centre for the three gap channels.
All radii, sections and station coordinates in mm. Offsets in µm.
"""
import csv
import math
import argparse
from pathlib import Path
from collections import defaultdict

HEADER='record,ring,z_mm,angle_deg,bore_centred_mm,bore_from_plunger_mm,root_mm,land_mm,section_mm,dx_um,dy_um'.split(',')
RESULTS='record,ring,z_mm,count,axis_slope_mrad,mean_ID_mm,diameter_spread_um,form_span_um,min_clearance_um,max_gap_um,min_squeeze_pct,max_squeeze_pct,angle_min_clearance,angle_min_squeeze,angle_max_squeeze,check'.split(',')


def reduce_rays(rows):
    pairs=defaultdict(lambda:defaultdict(list))
    for row in rows:
        if len(row)!=len(HEADER) or not row[0].strip() or row[1] not in ('1','2'):
            raise ValueError('One record and ring 1 or 2 required per complete row.')
        values=list(map(float,row[2:]))
        if not all(map(math.isfinite,values)):
            raise ValueError('Non-finite geometry.')
        z,t,b,d,g,l,c,x,y=values
        if min(b,d,g,c)<=0 or l<=g or not 0<=t<360:
            raise ValueError('Check radii, section and angle range [0,360).')
        pairs[row[0]][row[1]].append(values)
    if not pairs:
        raise ValueError('No registered rays supplied.')
    output=[]
    for name,pair in pairs.items():
        if set(pair)!={'1','2'}:
            raise ValueError('Both ring stations must use one event ID.')
        a,b=pair['1'][0],pair['2'][0]
        dz=abs(b[0]-a[0])
        if dz==0:
            raise ValueError('Duplicate station plane.')
        tilt=math.hypot(b[-2]-a[-2],b[-1]-a[-1])/dz
        for station in ('1','2'):
            rows=sorted(pair[station],key=lambda v:v[1])
            n=len(rows)
            if n<8 or n%2 or any(abs(v[1]-i*360/n)>1e-6 for i,v in enumerate(rows)):
                raise ValueError('Use an even, complete uniform sweep from 0 degrees, no 360 duplicate.')
            if any((v[0],v[-2:])!=(rows[0][0],rows[0][-2:]) for v in rows):
                raise ValueError('One station coordinate and offset per plane required.')
            radius=[v[2] for v in rows]
            diam=[v+radius[i+n//2] for i,v in enumerate(radius[:n//2])]
            clear=[1000*(v[3]-v[5]) for v in rows]
            squeeze=[100*(1-(v[3]-v[4])/v[6]) for v in rows]
            angle=lambda series,fun: rows[series.index(fun(series))][1]
            interference=min(clear)<=0
            flag='LAND CONTACT' if interference else 'LOSS OF SQUEEZE' if min(squeeze)<=0 else 'REVIEW'
            bounds=['',''] if interference else [min(squeeze),max(squeeze)]
            angles=['',''] if interference else [angle(squeeze,min),angle(squeeze,max)]
            output.append([name,station,rows[0][0],n,tilt,math.fsum(diam)/len(diam),
                1000*(max(diam)-min(diam)),1000*(max(radius)-min(radius)),
                min(clear),max(clear),*bounds,angle(clear,min),*angles,flag])
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('report',type=Path)
    args=p.parse_args()
    with args.input.open(encoding='utf-8-sig',newline='') as f:
        data=csv.reader(f)
        if next(data,None)!=HEADER:
            raise ValueError('Preserve the station template header.')
        rows=reduce_rays(data)
    with args.report.open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(RESULTS)
        w.writerows(rows)
    print('Reported sampled extrema. Check angular refinement, tolerance and detection limits.')


if __name__=='__main__':
    main()
