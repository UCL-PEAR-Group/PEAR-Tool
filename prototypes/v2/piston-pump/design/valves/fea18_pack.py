"""Build a portable solver handover for the Study 18 reference only.
Run python3 valves/fea18_pack.py NEW_DIRECTORY. No solver invoked.
"""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import csv
import json
import math
import subprocess
from fea18 import generate
from bore18 import HEADER

HERE=Path(__file__).resolve().parent
PLAN=[
 ('18A','Open tube','A, P, T, X on 4x40, 8x80, 16x160 CAX4','Axisymmetric. Only U2=0 on BASE. No axial thrust from pressure.','Inner/outer U1, top U2, base RF2, S11/22/33 at matched IP','expected.csv plus solver logs and mesh residuals','Inputs generated'),
 ('15B','Joint equilibrium','6 and 8 at common 3000 N initial total','Full circumference. Start with ideal concentric faces. Seat seals, pretension then hold adjustment.','All bolt tensions, pressures, support resultants and moments, sectional axial force','Balance both heads and a wall cut. No opposing thrust sum. Include actual rod and mounts in final model.','Model required'),
 ('16C','Face seal contact','Equal tension then six-tie imbalance d=25 and 50 N at same total','All six ties. Perturb 2,3 by -d and 5,6 by +d. Match loaded forces or report mismatch.','Relative gland movement, land force, area, loss of contact and peak-to-peak movement','Recalculate Study 16 from measured tensions. Verify both faces on the bench.','Model required'),
 ('17D','Plate flexibility','6x8 mm, 8x8 mm, 6x10 mm, 6x8 mm plus boss','Separate matched strip test under 1 N/mm. Then drilled 3D heads with actual pressure, hose reaction and contacts.','Pitch averages for the matched strip only. Local relative movement and joint stress for the assembly.','Compare mean movement for matching restraints only. Track ranking changes.','Model required'),
 ('18E','Locked stack','6 and 8 ties. Aggregate additional compliance 0 or 20 µm/kN.','Equal temperature rise 0 to 17 K, uniform 40 kPa. Then cool and unload. Use shortening 0 or 10 µm as independent scenarios.','Tie histories, end force, T vs temperature, radial form, grip movement, land opening','Compare first with held_reference.csv. Stop interpreting linear estimates when contact or strength limits fail.','Model required'),
 ('18F','Time dependence','Cold, warm, dwell, cool, re-pressurise in separate service model','Calibrate conditioned compression and relaxation with separate coupons. Replace imposed shortening.','Time, temperature, tie load, bore, ring force vs dwell','Refine time increments. Validate retained tension with a separate assembly.','Material data required'),
 ('18G','Plunger and guide alignment','Both rings and rod gland at start, mid and end stroke. Repeat reversal conditions.','Actual shaft restraints and both measured chamber pressures. Use common coordinates.','Angular bore and plunger rays, two centre offsets, guide reactions, land clearance','Use rays at 72,144,288 then refine. Verify form and eccentricity independently.','Model and dimensions required'),
 ('18H','Friction and drive','Matched temperature, dwell, fluid, pressure, position, direction and speed','Calibrate seal normal response and friction. Compare breakaway and running separately.','Tangential contact force by seal, net axial reaction, pressure correction, motor current','Hold out a build. Transfer drag to S07 once. Observe external leaks separately.','Bench data required')]
GUIDE="""# PEAR V2 · Faceplate joint preparation

Open **joint_brief.csv**. It has three rows. Keep a copy per assembly revision.
In the offline handler use **Valves → Port duty → Joint → Both faces · CSV**
to get the same brief with existing references for the active build. Keep
supplier records separately. Use Download study to preserve all original inputs.

1. Fasteners. Record the purchased stack and drawing. Check size, grip, count,
   positions and valve access. Carry the allowable load per bolt forward.
2. Static seal. Record either the O-ring and gland or the gasket and seating
   face. Keep the compression or stress limits and their source. Use only the
   ring route in the existing squeeze calculator.
3. Tightening torque. Leave the final column open until the retained clamp
   requirement and joint limits have been reconciled across both ends and
   all load cases with the actual friction and tool uncertainty.

Use the same ID for a tie across both faces. List shared hardware once in the
decision column. Keep end-specific loads and seal details separate. For independent
fasteners, keep independent settings. If the seal changes, revisit its load,
seating geometry and torque. Keep unrelated pump inputs unchanged.

The earlier technical files are retained for later use. milestones.csv maps the
future FEA checks, benchmark/ contains only free-cylinder examples and
held_reference.csv contains illustrative calculations. No values in those files
are selected hardware, approved loads, a torque specification or solver results.
The observation files remain blank. See FEA_LATER.md when that work begins.
"""

def preparation(folder):
    rows=json.loads((HERE/'joint_brief.json').read_text(encoding='utf-8'))
    assert len(rows)==4 and all(len(r)==6 and not any(r[3:]) for r in rows[1:])
    with (folder/'joint_brief.csv').open('x',encoding='utf-8-sig',newline='') as stream:
        csv.writer(stream).writerows(rows)
    (folder/'START_HERE.md').write_text(GUIDE,encoding='utf-8')
    (folder/'FEA_LATER.md').write_text(START,encoding='utf-8')

START="""# PEAR · Study 18 | Finite element handover

The 12 input decks cover the **free cylinder** only. They are unrun.
Open milestones.csv to see which later tests need assembly geometry or material data.
All loads and material values are hypothetical. No pressure or torque is authorised.

## 1. Check the cylinder

Read benchmark/README.md before use. Copy the input files into a separate job directory.
Use Abaqus/Standard in consistent N, mm, MPa and °C. Keep the original benchmark
folder unchanged. Use data check and examine the solver messages for each deck.
Preserve the .inp, .dat, .msg, .sta and .odb files with version, precision, hash
and run ID. Each model starts stress-free at 20 °C.

Extract the seven responses per case using a copy of benchmark/observed.csv.
Leave missing readings blank. Alternatively, after all 12 jobs complete,
run the optional extractor from this directory with Abaqus Python 3.

    abaqus python extract.py benchmark JOB_DIRECTORY filled.csv

Review a filled file with Python 3.9 or later. No third-party Python packages are needed.

    python3 tools.pyz check benchmark filled.csv review.csv

Output files must have new names. The review returns exit code 2 for missing
values or unresolved comparisons. It checks generated input hashes and recomputes
the exact field. The solver provenance still requires manual review.

Proposed numerical checks for these ideal linear cases only
- Fine error at most the greater of 1% and 0.000005 mm for U, 0.1% and 0.1 N for RF2,
  3% and 0.0005 MPa for stress. Use absolute values of the signed residual.
- Change in signed residual from medium to fine at most half the corresponding
  limit. Require non-growing error on each refinement outside that half-limit band.
  Stress probes move with mesh. Each is compared at its own integration point.
- On every grid the magnitude of X minus A, P and T must be within one tenth
  of the largest channel tolerance among the four cases. Identity residuals
  occupy the error16_or_identity column regardless of mesh.
- The displacement floor is 0.005 µm, small relative to the smallest benchmark
  movement. The reaction floor is below 0.004% of 3000 N. Stress is a local
  integration-point quantity with larger discretisation error. These are
  proposed diagnostic settings, independent of manufacturing and seal tolerances.
  Review mesh behaviour and warnings even if each result reads WITHIN.

## 2. Move to the joint

Use held_reference.csv for the ideal held-stack sensitivity. The free-cylinder
case X uses a prescribed wall force and cannot reproduce this coupled stack.
In the full model, use the actual fitting thrust path, preload distribution,
end supports, rod offsets and a measured pressure history per chamber.
The locked reference treats the plate grip as axially rigid but thermally expanding.
The ring reaction is already part of the face balance. Do not add it again to
the model when seal contact generates this load. After contact loss the listed
linear values are diagnostic continuations only. See the accompanying study.

Use a copy of assembly_log.csv per mesh, stage and face. Keep each bolt history
separately. For preselected critical outputs track three meshes and refine
contacts, step size, angular sampling and time independently. To claim a ranking,
the numerical and input uncertainty intervals must resolve the difference.
Validate on separate assemblies with measured uncertainty and detection limits.

## 3. Ring post-processing for a future 3D model

Use a copy of rings_72.csv per state, replacing the record ID and completing
each column. Retain both ring numbers. Use any complete even angular grid
starting at 0° and excluding the duplicate 360° row. Repeat with 144 and 288
samples, then refine if necessary. Input coordinates are deformed geometry,
not raw nodal labels. Intersect the surfaces in a common registered plane.
Use the fitted bore centre as origin for bore_centred_mm. For the bore, plunger
root and land gap channels use the same rays from the actual plunger centre.
Record the two offsets as plunger minus bore centre in the common axes.
The effective section is the installed, conditioned section before radial squeeze.
Never add the same offset or deformation twice. Retain individual raw curves.

    python3 tools.pyz rings filled_rings.csv ring_review.csv

The summary reports sampled extrema, diametral variation and separate radial form.
The slope in mrad is a small-angle relative centreline estimate. Reported squeeze
is geometric only. No continuous gap, leakage or seal friction is inferred.
Empty output fields on a land interference require a separate contact model.
"""

def bundle(folder):
    generate(folder/'benchmark')
    readme=folder/'benchmark'/'README.md'
    text=readme.read_text(encoding='utf-8')
    text=text.replace('Keep fea18_extract.py beside fea18.py.','From the package root, use the supplied extractor.')
    text=text.replace('abaqus python valves/fea18_extract.py DECK_DIRECTORY ODB_DIRECTORY NEW.csv',
                      'abaqus python extract.py benchmark ODB_DIRECTORY NEW.csv')
    readme.write_text(text,encoding='utf-8')
    preparation(folder)
    def table(name,head,rows):
        with (folder/name).open('x',encoding='utf-8',newline='') as stream:
            w=csv.writer(stream)
            w.writerow(head)
            w.writerows(rows)
    table('milestones.csv',['ID','Study','Comparison','Boundary conditions','Probe','Review','Current state'],PLAN)
    table('rings_72.csv',HEADER,[['REPLACE_ME',r,'',i*5]+['']*7 for r in [1,2] for i in range(72)])
    table('assembly_log.csv','run,revision,mesh,step,time_s,face,temperature_C,pressure_kPa,bolt_file,sum_tension_N,wall_compression_N,land_force_N,min_land_pressure_MPa,max_open_um,max_close_um,ID_mid_mm,bore_form_um,rod_offset_um,breakaway_N,running_N,uncertainty_basis,leakage_limit,notes'.split(','),[])
    code="""const f=require('./stack18.js');
    console.log(JSON.stringify([0,20].map(extra=>f.compare({...f.demo,extra}).layouts)))"""
    all_cases=json.loads(subprocess.check_output(['node','-e',code],cwd=HERE))
    output=[]
    for compliance,layouts in zip((0,20),all_cases):
        for d in layouts:
            n=d['n']
            # Independent algebra in µm and kN. Verify every stack case.
            area=math.pi*(48**2-38**2)
            compliance_wall=100*1e6/(3000*area)
            stiffness=1000/(compliance_wall+116e6/(200000*14*n)+compliance)
            for r in d['rows']:
                p=r['pk']*.001
                thrust=p*math.pi*38**2
                grow=(70*100+23*16-12*116)*r['theta']/1000
                tie=3000+stiffness*(grow+.3*compliance_wall*thrust/1000-r['set'])
                assert math.isclose(tie,r['T'],abs_tol=1e-7)
                state='UNSEATED' if not r['seated'] else 'CEILING' if not r['permitted'] else 'INSIDE TRIAL'
                output.append([n,compliance,r['id'],r['theta'],r['pk'],r['set'],r['T'],r['each'],r['C'],r['Q'],r['margin'],r['upper'],state])
    table('held_reference.csv','n,extra_um_per_kN,state,rise_K,p_kPa,set_um,total_N,mean_N,wall_N,face_N,land_reserve_N,ceiling_reserve_N,screen'.split(','),output)
    with ZipFile(folder/'tools.pyz','w',compression=ZIP_DEFLATED) as app:
        for s in ('fea18','fea18_review','fea18_extract','bore18'):
            app.write(HERE/(s+'.py'),s+'.py')
        app.writestr('__main__.py',"""import sys
if len(sys.argv)<2 or sys.argv[1] not in ('check','rings'):
    raise SystemExit('Use check or rings. See START_HERE.md')
if sys.argv.pop(1)=='check':
    from fea18_review import main
else:
    from bore18 import main
raise SystemExit(main())
""")
    (folder/'extract.py').write_text("""# Launch from the package root using Abaqus Python 3.
import os, sys, runpy
sys.path.insert(0,os.path.abspath('tools.pyz'))
runpy.run_module('fea18_extract',run_name='__main__')
""",encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    bundle(p.parse_args().directory)
