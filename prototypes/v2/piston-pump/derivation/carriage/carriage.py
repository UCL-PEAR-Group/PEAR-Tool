"""PEAR Rev B study. CadQuery, dimensions in mm. Nominal interfaces only.
Origin at nut axis on motor face. Y points toward pump, Z points up.
Output body only. Do not machine from this proposal without fit checks.
"""
import cadquery as cq
from pathlib import Path
from math import sqrt
from itertools import product
import sys,json
OUT=Path('parts')
OUT.mkdir(exist_ok=True)

def cyl(p,d,h,axis=(0,1,0)):
    return cq.Solid.makeCylinder(d/2,h,p,axis)

def profile(root=0, head=14):
    # Mid-plane landmarks before tangent blends, ordered around the XZ outline.
    if not root:
        corners=[(44,-22,0),(44,21,0),(14,21,4),(14,77,0)]
    else:
        corners=[(18,-22,14),(44,-12,7),(44,21,4),(root,21,9),
                 (head,55,12),(head,77,5)]
    coords=corners+[(-x,z,r) for x,z,r in corners[::-1]]
    part=cq.Workplane('XZ',origin=(0,24,0)).polyline([(x,z) for x,z,r in coords]).close().extrude(24).val()
    for x,z,r in coords:
        if not r: continue
        edges=[e for e in part.Edges() if abs(e.Center().x-x)<1e-4 and abs(e.Center().z-z)<1e-4 and abs(e.Length()-24)<1e-5]
        assert len(edges)==1
        part=part.fillet(r,edges)
    return part

def make(root=0, web=0, slot=12, head=14, drills=True):
    body=profile(root,head)
    if web:
        # Side entry, slots viewed along X. 28 mm long, centred at Z=40.
        for sign in (-1,1):
            pocket=(cq.Workplane("YZ",origin=(sign*web/2,12,40)).slot2D(28,slot,90)
                   .extrude(sign*44).val())
            body=body.cut(pocket)
    holes=[cyl((x,-1,0),12,26) for x in (-32,32)]
    holes += [cyl((0,-1,0),18.2,26),cyl((0,-1,0),36.4,6),
              cyl((0,-1,65),8.1,26),cyl((-48,12,65),2.4,96,(1,0,0))]
    if drills:
        holes += [cyl((0,18,78),2.5,13,(0,0,-1))]
        p=13.5/sqrt(2)
        holes += [cyl((i*p,4,j*p),3.3,13) for i,j in product((-1,1),repeat=2)]
    body=body.cut(*holes).clean()
    assert body.isValid() and len(body.Solids())==1
    return body.Solids()[0]

# X half-width at theoretical root, remaining web, slot width, head half-width
CASES={'straight':(0,0,12,14)}
for b in (18,20,21,22):
    CASES['s'+str(b)] = (b,0,12,14)
for b in (22,26,28,30,32):
    CASES['p'+str(b)] = (b,14,12,14)
for b in (24,26,27,28):
    CASES['w'+str(b)] = (b,20,10,14)

def export(name):
    s=make(*CASES[name])
    f=OUT/(name+'.step')
    cq.exporters.export(s,str(f))
    v=s.Volume()
    re=cq.importers.importStep(str(f)).val()
    assert re.isValid() and len(re.Solids())==1 and abs(re.Volume()-v)<.01
    print(name, 'volume, mm^3',round(v,3),flush=True)
    (OUT/(name+'.json')).write_text(json.dumps(dict(params=CASES[name],volume_mm3=v)))
if __name__=='__main__':
    for name in sys.argv[1:] or CASES:
        export(name)

