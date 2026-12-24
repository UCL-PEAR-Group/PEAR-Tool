const assert=require('node:assert/strict');
const T=require('./torque21.js'),J=require('./joint.js'),S=require('./static19.js');
function near(x,y){assert(Math.abs(x-y)<1e-10,x+' vs '+y);}
const x={method21:'net',err:.05,kLo:.15,kHi:.22,d:5};
const z=J.solve(J.demo('cap')).envelope;
const base=T.bounds(z.fMin,z.fMax,x);
near(base.lower,z.tMin);near(base.upper,z.tMax);near(base.width,-8.3377096328713);
near(base.limit,.04315832378220322);
assert(!base.positive);
assert(!T.bounds(z.fMin,z.fMax,{...x,err:base.limit}).positive);
assert(T.bounds(z.fMin,z.fMax,{...x,err:base.limit-1e-6}).positive);
assert.equal(T.bounds(500,600,x).limit,null);
const dial={...x,method21:'dial',dialErr21:.03,runLo21:.01,runHi21:.04};
const t=T.bounds(300,900,dial);
near((t.lower*.97-.04)/(.005*.22),300);
near((t.upper*1.03-.01)/(.005*.15),900);
near(T.bounds(300,900,{...dial,err:.98}).width,t.width);
assert(t.positive);
assert.throws(()=>T.bounds(300,900,{...dial,runHi21:null}));
assert.throws(()=>T.bounds(300,900,{...dial,dialErr21:1}));
assert.throws(()=>T.bounds(300,900,{...dial,runHi21:0}));
assert.throws(()=>T.bounds(300,900,{...x,kLo:0}));
assert.throws(()=>T.bounds(300,900,{...x,method21:''}));
assert.throws(()=>T.bounds(500,500,x));
assert(T.bounds(300,900,{...x,err:null}).limit>0);
function rec(face,patch={}){
 const x={...J.demo(face),path20:'shared',method21:'net',route19:'ring',lineClose19:1,
   basis21:'Synthetic local allocation',close21:300,kHi:.17,...patch};
 return {face,x,r:J.solve(x),s:S.rows(x)};
}
const cap=rec('cap'),rod=rec('rear');
const group=T.review(cap,rod);
assert.equal(group.status,'Conditional overlap');
near(group.low.lo,z.fMin);near(group.high.hi,z.fMax); // two ends do not add
assert.equal(group.low.label,'Cap · 300 mmHg');
assert.deepEqual(group,T.review(rod,cap));
assert.equal(T.review(cap,rec('rear',{method21:''})).status,'Conditional overlap');
const cross=T.review(cap,rec('rear',{close21:550}));
assert.equal(cross.low.label,'Rod · closure');assert.equal(cross.high.label,'Cap · 300 mmHg');
assert.equal(cross.low.lo,550);assert.equal(cross.high.hi,z.fMax);
assert.equal(T.review(cap,rec('rear',{close21:850})).status,'No preload overlap');
assert.equal(T.review(cap,rec('rear',{phi:60})).status,'Conditional overlap');
for(const patch of [{cases:'Other,10,0,0,0'},{phi:4},{path20:'local'},{route19:'gasket'},
 {close21:10},{lineClose19:null},{basis21:''},{d:6},{kHi:.18},{err:.03},{method21:'dial'}]){
 const r=T.review(cap,rec('rear',patch));
 assert(!r.t&&r.open.length,JSON.stringify(patch));
}
assert(T.review(cap,null).open.length);
const solo=rec('rear',{path20:'blind',...dial,seat:200});
const r=T.review(solo,rec('cap',{path20:'local',close21:2500}));
assert(!r.shared&&r.t.positive);near(r.low.lo,solo.r.envelope.fMin);
assert.equal(T.review(rec('cap',{path20:'local',route19:'gasket'})).status,'Open');
const comp=rec('cap',{path20:'local',cases:'Suction,0,-600,0,0',seat:1,close21:50});
assert.equal(T.review(comp).low.reason,'bolt unloading');
const blocked=T.review(rec('cap',{path20:'local',rating20:850}));
assert(blocked.conflicts.length&&blocked.status.includes('conflict'));
const inherited=T.review(rec('rear',{method21:'',kHi:.22}),rec('cap',dial));
assert.equal(inherited.source,'Cap');assert.equal(inherited.calibration.runLo21,.01);
assert.equal(inherited.calibration.err,undefined);
console.log('Study 21 interval and load-path checks passed.');
