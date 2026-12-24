'use strict';
// Study 15 • Composite S09 checks. Values in the fixture exercise the equations
// and missing-data handling. No test identifies a purchased component.
const assert = require('node:assert/strict');
const J = require('./joint.js');
const cap = Object.freeze(J.demo('cap'));
const rear = Object.freeze(J.demo('rear'));
const run = changes => J.solve({...cap,...changes});
const reject = changes => assert.throws(() => run(changes),RangeError);
const blocked = (changes,pattern) => assert.ok(run(changes).conflicts.some(s=>pattern.test(s)),String(pattern));
let comparisons = 0;
function near(x,y) {
  assert.ok(Number.isFinite(x)&&Number.isFinite(y)&&Math.abs(x-y)<=1e-10*Math.max(1,Math.abs(y)),x+' vs '+y);
  comparisons++;
}

// Missing input is distinct from a zero pressure, excluded OD or moment.
const empty = J.solve({});
for (const key of ['envelope','proofN','packing','lands','pattern']) assert.equal(empty[key],null);
assert.deepEqual(empty.rows,[]);
assert.ok(empty.missing.length>0);
const labels = ['200 mmHg','250 mmHg','300 mmHg'];
const bare = J.solve({cases:cap.cases});
assert.deepEqual(bare.rows.map(e=>e.name),labels);
for (const e of bare.rows) {
  for(const k of ['b','thrust','plate','hoop']) assert.equal(e[k],null);
  assert.ok(e.limits==null);
}
const absent = run({cases:'',ports:'',ref:' '});
assert.ok(absent.missing.includes('Local loads')&&absent.missing.includes('Port access')&&absent.missing.includes('Load evidence'));
assert.equal(absent.pattern.toolGap,null);
assert.equal(absent.envelope,null);
for(const k of ['seal','rod','phi','pcd','n','tool','web','hole','inner','plate']){
  const u = run({[k]:null});
  assert.equal(u.pattern,null);
  assert.equal(u.envelope,null);
  assert.ok(u.rows[0].plate&&u.rows[0].hoop>0);
  if(['seal','rod'].includes(k))assert.equal(u.rows[0].thrust,null);
}
for(const k of ['seat','capacity','loss','gain','Clo','Chi']){
  const u = run({[k]:undefined});
  assert.ok(u.pattern&&u.rows[0].b&&u.missing.includes('Clamp inputs'));
  assert.equal(u.envelope,null);
}
for(const k of ['kLo','kHi','err','d']){
  const u = run({[k]:null,tSet:.595});
  assert.ok(u.missing.includes('Torque calibration')&&u.envelope.preloadWindow);
  assert.equal(u.envelope.hasTorque,false);
  for(const k of ['tMin','tMax','trial'])assert.equal(u.envelope[k],null);
  near(u.envelope.fMin,528.7063856502568);
}
assert.equal(run({t:null}).rows[0].plate,null);
assert.equal(run({wLimit:null}).rows[0].plate.simple.tW,null);
assert.equal(run({od:null}).rows[0].hoop,null);
assert.equal(run({width:null}).lands,null);
assert.equal(run({cLo:null}).packing,null);
assert.equal(run({As:12}).proofN,null);

// Syntax, labels and physical-domain guards.
for(const cases of ['A,1,2,3,','A,1,2,3','A,1,2,3,4,5',',0,0,0,0','A,NaN,0,0,0','A,1e400,0,0,0',
  'A,12 kPa,0,0,0','A,0,0,0,0\n A ,0,0,1,0',Array.from({length:101},(_,i)=>i+',0,0,0,0').join('\n')])reject({cases});
for(const ports of ['0,0,2','0,0,3,','1,2,3,4,5','0,0,0,0','0,0,4,-1'])reject({ports});
for(const bad of [{rod:-1},{rod:90},{od:76},{bore:0},{n:2},{n:3.5},{hole:0},{washer:5},{width:45},{width:0},
  {sMax:100},{sMin:31},{cHi:3},{hHi:2},{opening:-.1},{closure:-.1},{Clo:.5},{gain:-1},{seat:-1},{err:1},{kHi:0},{As:0,Sp:500}])reject(bad);
const signed = run({cases:' Suction \t-4.0e1\t+20\t-.25\t.50\r\n\nDelivery,40,20,-.25,.50'}).rows;
assert.deepEqual(signed.map(r=>[r.name,r.p,r.external,r.mx,r.my]),[['Suction',-40,20,-.25,.5],['Delivery',40,20,-.25,.5]]);
near(signed[0].thrust,-signed[1].thrust);
near(signed[0].hoop,-signed[1].hoop);
near(signed[0].plate.simple.w,signed[1].plate.simple.w);
near(signed[0].plate.clamped.stress,signed[1].plate.clamped.stress);
const zero=run({cases:'Static,0,0,0,0'});
for(const x of [zero.envelope.q,zero.rows[0].hoop,zero.rows[0].thrust,zero.rows[0].plate.simple.w])near(x,0);
near(zero.envelope.fMin,480);
near(zero.envelope.fMax,860);

// Unit cross-check using m and Pa. The pressure seal diameter can differ
// from bore diameter. Evaluate the cap and rear as distinct free bodies.
for(const [fixture,rod] of [[cap,0],[rear,.008]]){
  const u=J.solve(fixture);
  assert.deepEqual(u.rows.map(r=>r.name),labels);
  for(const [i,r] of u.rows.entries()){
    const pa=[200,250,300][i]*133.322387415;
    const force=pa*Math.PI*(.090**2-rod**2)/4;
    near(r.p*1000,pa);
    near(r.thrust,force);
    near(r.b.thrust,force);
    near(r.hoop*1e6,pa*(.096**2+.076**2)/(.096**2-.076**2));
    near(r.b.q,force/6+1.2*Math.sqrt(3)/(6*.055));
    const sum=f=>r.b.stations.reduce((a,s)=>a+f(s),0);
    near(sum(s=>s.signed),force);
    near(sum(s=>s.y*s.signed/1000),1.2);
    near(sum(s=>-s.x*s.signed/1000),0);
    const rigidity=70e9*.004**3/(12*(1-.3**2));
    near(r.plate.clamped.w/1000,pa*.045**4/(64*rigidity));
    near(r.plate.clamped.stress*1e6,.75*pa*(.045/.004)**2);
    near(r.limits.fMin,400+80+r.b.q);
    near(r.limits.fMax,900-40-.30*r.b.q);
    near(r.limits.tMin,r.limits.fMin*.005*.22/.95);
    near(r.limits.tMax,r.limits.fMax*.005*.15/1.05);
  }
}
const independent = run({cases:'P,40,0,0,0\nM,0,0,0,9'});
near(independent.envelope.q,9*2/(6*.055));
assert.equal(independent.envelope.governing,'M');
assert.ok(independent.envelope.q<independent.rows.reduce((a,r)=>a+r.b.q,0));

// Footprints, tube ligaments, seat excursion and local squeeze percentages.
const demo=run({});
near(demo.lands.inside,2.25);
near(demo.lands.outside,3);
near(demo.pattern.padMargin,2);
near(demo.pattern.webMargin,1.25);
near(demo.packing.open,.064);
near(demo.packing.close,.059);
for(const k of ['openLeft','closeLeft','lo','hi'])assert.equal(demo.packing[k],null);
assert.ok(demo.missing.includes('Local face motion'));
const moved=run({opening:.010,closure:.015}).packing;
near(moved.openLeft,.054);
near(moved.closeLeft,.044);
near(moved.lo,100*(1-2.69/3.43));
near(moved.hi,100*(1-2.585/3.63));
blocked({opening:.065},/squeeze/i);
blocked({closure:.060},/squeeze/i);
blocked({width:7},/continuous land/i);
blocked({gOD:96},/continuous land/i);
blocked({bore:91},/pressure area/i);
blocked({od:98},/barrel OD/i);
blocked({pcd:104},/ligament/i);
blocked({washer:16},/bearing footprint/i);
blocked({tool:9},/service envelope/i);
blocked({ports:'55,0,1,0'},/interferes/i);
blocked({d:5.5},/through clearance/i);

// Rating and engagement supplementary to, never substituted for, capacity.
const dims={pitch:.8,length:25,grip:16,engage:8,thread:14,path20:'shared',tip20:0,entry20:0,female20:9};
const specimen={...dims,As:10,Sp:100,part:'Test fixture',mates:'Test mating stack',opening:.01,closure:.01,kHi:.21};
const complete=run(specimen);
assert.deepEqual(complete.missing,[]);
assert.deepEqual(complete.conflicts,[]);
near(complete.proofN,1000);
near(complete.envelope.fMax,demo.envelope.fMax);
assert.equal(run({...specimen,capacity:null}).envelope,null);
blocked({...specimen,Sp:90},/proof/i);
blocked({...dims,engage:10},/engagement/i);
blocked({...dims,thread:8},/plain shank/i);
reject({...dims,pitch:0});
reject({...dims,thread:26});

// A common force interval survives while calibrated torque loses overlap.
// The two lower pressure rows retain positive torque width individually.
const envelope=demo.envelope;
assert.deepEqual(demo.rows.map(e=>e.limits.window),[true,true,false]);
assert.equal(envelope.governing,labels[2]);
assert.ok(envelope.preloadWindow&&!envelope.window);
near(envelope.tMin,Math.max(...demo.rows.map(r=>r.limits.tMin)));
near(envelope.tMax,Math.min(...demo.rows.map(r=>r.limits.tMax)));
near(envelope.qMax,42.63013698630133);
near(envelope.kRatioMax,1.4466913095403962);
assert.ok(envelope.kRatioMax<cap.kHi/cap.kLo);
blocked({},/common effective torque/i);
blocked({capacity:500},/common preload/i);
const reduced=run({cases:cap.cases.split('\n').slice(0,2).join('\n')});
assert.equal(reduced.envelope.governing,labels[1]);
assert.ok(reduced.envelope.window);
const permuted=run({cases:cap.cases.split('\n').reverse().join('\n')});
assert.equal(permuted.envelope.governing,labels[2]);
near(permuted.envelope.tMax,envelope.tMax);
assert.ok(run({kHi:.21,tSet:.595}).envelope.trial.inside);
blocked({kHi:.21,tSet:.63},/trial effective torque/i);
assert.ok(run({err:0}).envelope.window);
near(run({n:12}).envelope.q,(demo.rows[2].thrust+2*1.2/.055)/12);
near(run({t:8}).rows[0].plate.simple.w,demo.rows[0].plate.simple.w/8);
for(const [q,tMin,tMax] of envelope.curve){
  near(tMin,.22*.005*(480+q)/.95);
  near(tMax,.15*.005*(860-.30*q)/1.05);
}
assert.ok(envelope.curve[0][0]<envelope.qMax&&envelope.curve.at(-1)[0]>envelope.qMax);

// An isolated compression event sets an additional minimum to retain bolt
// tension. A different event sets the upper bound. Each row keeps its identity.
const mix=run({cases:'Tension,0,120,0,0\nCompression,0,-3000,0,0',seat:50,loss:0});
near(mix.envelope.compression,500);
near(mix.envelope.unload,150);
near(mix.envelope.fMin,150);
near(mix.envelope.fMax,854);
assert.equal(mix.envelope.qMax,null);
near(mix.rows[0].limits.fMin,70);
near(mix.rows[1].limits.fMin,150);
blocked({opening:.064,closure:.059},/squeeze/i);
// Independent rectangular fill and signed opening / closure checks.
reject({closure:2.60});
reject({minWidth:4.76});
reject({fill:100});
assert.equal(run({fill:null}).packing.fillPct,undefined);
near(demo.packing.fillPct,100*Math.PI*(3.63/2)**2/(4.75*2.60));
near(demo.packing.fillClose,2.60-Math.PI*(3.63/2)**2/(4.75*.85));
near(demo.packing.jointClose,.03675218346208364);
const narrow = run({width:5,minWidth:4.75});
near(narrow.packing.fillPct,demo.packing.fillPct);
near(narrow.lands.inside,2);
const small = run({closure:.04});
assert.ok(small.packing.closeLeft>0&&small.conflicts.some(s=>/fill/i.test(s)));
near(demo.pattern.nearPad,42);
near(demo.pattern.confined,-1);
blocked({n:30},/adjacent bearing/i);

// At fixed total seat demand, changing n also changes which bolt is
// nearest the ports and which station carries maximum bending reaction.
for(const face of ['cap','rear']){
  const values=J.sensitivity(face);
  assert.deepEqual(values.map(r=>r.n),[4,6,8]);
  assert.deepEqual(values.map(r=>r.width>0),[false,false,true]);
  for(const v of values){
    const force=300*133.322387415*Math.PI*(.045**2-(face==='cap'?0:.004)**2);
    const trig=v.n===6?Math.sqrt(3)/2:1;
    const q=(force+2*1.2*trig/.055)/v.n;
    const angle=(v.n===8?15:30)*Math.PI/180;
    near(v.seat*v.n,2400);
    near(v.q,q);
    near(v.fMin,2400/v.n+80+q);
    near(v.fMax,900-40-.30*q);
    near(v.width,5*(v.fMax*.15/1.05-v.fMin*.22/.95));
    near(v.total,2400+v.n*(80+q));
    near(v.gap,Math.sqrt(55**2+26**2-2*55*26*Math.cos(angle))-20);
  }
}
console.log('Study 15 • '+comparisons+' integrated joint comparisons plus staging, parser, station, seal, stack and envelope checks passed.');
