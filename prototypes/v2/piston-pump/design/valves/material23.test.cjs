// Algebra and handover checks with synthetic properties. No design rating.
const assert=require('node:assert/strict');
const J=require('./joint.js'),M=require('./material23.js'),S=require('./stack18.js');
const near=(a,b)=>assert(Math.abs(a-b)<1e-10*Math.max(1,Math.abs(b)),a+' vs '+b);
const x={...J.demo('cap'),path20:'shared',plate23:'Fixture',tube23:'Tube',basis23:'test',
  bearing23:18,inside20:6,head23:8,cte23:23,ref18:'test'};
for(const [k,v] of Object.entries(S.demo))x['bar18_'+k]=v;
const d=M.face(x),w=M.face({...x,E:x.E*2}),t=M.face({...x,t:2*x.t});
assert.equal(d.event.name,'300 mmHg');
near(d.D,x.E*x.t**3/(12*(1-x.nu**2)));
near(w.D/d.D,2);near(t.D/d.D,8);
for(const [i,r] of d.edges.entries()){
 near(w.edges[i].tW/r.tW,Math.cbrt(.5));near(r.tS,w.edges[i].tS);
 near(r.Emin,w.edges[i].Emin);near(t.edges[i].Emin,r.Emin/8);
 near(t.edges[i].stress,r.stress/4);
 near(r.tMin,Math.max(r.tS,r.tW));
 const inverse=M.face({...x,E:r.Emin}).edges[i];
 near(inverse.tW,x.t);
}
const missing=M.face({...x,E:'',sLimit:null});
assert.equal(missing.D,null);near(missing.edges[1].Emin,d.edges[1].Emin);
assert.equal(missing.edges[1].tW,null);assert.equal(missing.edges[1].tMin,null);
assert.equal(M.face({...x,cases:'Suction,-70,0,0,0\nFlow,40,0,0,0'}).event.name,'Suction');
assert(M.face({...x,cases:'Vented,0,0,0,0'}).edges.length===0);
near(d.bearing.area,16*Math.PI);near(d.bearing.demand,900/(16*Math.PI));
assert(M.bearing({...x,bearing23:10}).conflict);assert(!d.bearing.conflict);
assert(!M.bearing({...x,inside20:4}).area);
const rear={...x,rod:8};
const mixed=M.pair(x,rear);
const held=S.compare(S.demo).layouts[0];
near(mixed.free_um,held.mismatch*1000);
near(mixed.shift_N,held.rows[2].each-held.rows[1].each);
const c=M.pair(x,{...rear,head23:15,cte23:7});
near(c.free_um,(58*100+(23-12)*8+(7-12)*15)*17/1000);
near(c.shift_N,M.pair({...rear,head23:15,cte23:7},x).shift_N);
assert.equal(M.pair(x,{...rear,bar18_E:5000}).shift_N,null);
assert(M.pair(x,{...rear,tube23:'Other'}).flags.length);
assert.equal(M.pair(x,{...rear,path20:'local'}).shift_N,null);
assert.equal(M.pair(x,{...rear,head23:''}).shift_N,null);
const both={...x,cte23:12,bar18_alpha:12};
near(M.pair(both,both).shift_N,0);
assert(M.pair({...both,bar18_alpha:10},{...both,bar18_alpha:10}).shift_N<0);
assert.equal(M.pair({},{}).local.D,null);
console.log('Study 23 · material limits, bearing, thermal compatibility and missing-input checks passed.');
