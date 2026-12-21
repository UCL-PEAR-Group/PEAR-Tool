'use strict';
const assert=require('node:assert/strict');
const {solve}=require('./clamp.js');
let count=0;
const near=(a,b)=>{
  assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=2e-11*Math.max(1,Math.abs(b)),a+' ≠ '+b);
  count++;
};
// Manufactured arithmetic checks only. All forces in N per bolt.
const F=Object.freeze({q:300,seat:350,capacity:1400,Clo:.1,Chi:.3,loss:80,gain:40});
const X=Object.freeze({...F,d:5,kLo:.15,kHi:.22,err:.05});
const base=solve(F);
near(base.fMin,700);
near(base.fMax,1270);
near(base.qMax,775);
assert.ok(base.preloadWindow&&!base.window&&!base.hasTorque);
assert.equal(base.tMin,null);
assert.equal(base.tMax,null);
assert.equal(base.trial,null);
assert.deepEqual(base,solve({...F,d:null,kLo:undefined,kHi:'',err:null}));
const r=solve({...X,tSet:.875});
assert.ok(r.window&&r.trial.inside);
near(r.tMin,.77/.95);
near(r.tMax,.9525/1.05);
near(r.trial.fLo,.875*.95/.0011);
near(r.trial.fHi,1225);
near(r.trial.seatMargin,.875*.95/.0011-700);
near(r.trial.boltMargin,45);
for(const tSet of [r.tMin,r.tMax,r.tMin*.98,r.tMax*1.02]){
  assert.equal(solve({...X,tSet}).trial.inside,false);
}
// A positive width in force can still give no width in torque.
const lost=solve({...X,q:400});
assert.ok(lost.preloadWindow&&!lost.window&&lost.tMin>lost.tMax);
const noForce=solve({...X,q:775});
near(noForce.fMin,noForce.fMax);
assert.ok(!noForce.window&&!noForce.preloadWindow);
const noUpper=solve({...X,gain:1400,tSet:.875});
assert.ok(noUpper.fMax<0&&!noUpper.window&&!noUpper.trial.inside);
for(const key of ['tMin','tMax','qMax'])assert.equal(noUpper[key],null);
assert.equal(solve({...X,q:0,seat:1000}).qMax,null);
const tie=solve({...X,q:r.qMax});
near(tie.tMin,tie.tMax);
assert.equal(tie.window,false);
const exact=solve({...X,err:0,kHi:.2,kLo:.2});
near(exact.tMin,.700);
near(exact.tMax,1.270);
near(exact.qMax,base.qMax);
const d2=solve({...X,d:10});
near(d2.tMin,2*r.tMin);
near(d2.tMax,2*r.tMax);
near(d2.qMax,r.qMax);
// Verify the forward preload at each extreme, without using the inverse
// formula for the selected load. Include both ends of C and zero load.
for(const Clo of [0,.25,1])for(const Chi of [Clo,1])for(const err of [0,.05]){
  const x={...X,Clo,Chi,err,q:0},limit=solve(x).qMax;
  assert.ok(limit>0&&solve({...x,q:limit*.999}).window);
  assert.equal(solve({...x,q:limit*1.001}).window,false);
  for(const q of [0,limit*.5,limit*.999]){
    const z=solve({...x,q});
    for(const tSet of [z.tMin,(z.tMin+z.tMax)/2,z.tMax]){
      const trial=solve({...x,q,tSet}).trial;
      const residual=[],remaining=[];
      for(const K of [x.kLo,x.kHi])for(const e of [-err,err])for(const C of [Clo,Chi]){
        const pre=1000*tSet*(1+e)/(K*x.d);
        const bolt=pre+x.gain+C*q, clamp=pre-x.loss+C*q-q;
        residual.push(clamp-x.seat);
        remaining.push(x.capacity-bolt);
      }
      near(Math.min(...residual),trial.seatMargin);
      near(Math.min(...remaining),trial.boltMargin);
    }
  }
}
for(const key of Object.keys(X)){
  for(const bad of ['1',false,null,NaN,Infinity,undefined])assert.throws(()=>solve({...X,[key]:bad}),RangeError);
}
for(const bad of [{q:-1},{seat:-1},{loss:-1},{gain:-1},{capacity:0},{Clo:-.1},{Chi:1.5},{Clo:.4},
  {kLo:.25},{kLo:0},{d:0},{err:1},{err:-.01},{tSet:0},{tSet:'0.875'},{kHi:Number.MAX_VALUE,d:1e6},
  {seat:Number.MAX_VALUE,loss:Number.MAX_VALUE}])assert.throws(()=>solve({...X,...bad}),RangeError);
assert.throws(()=>solve({...F,tSet:.875}),RangeError);
console.log('Study 15 • '+count+' clamp comparisons plus missing input, contact, torque-width and numeric guards passed.');
