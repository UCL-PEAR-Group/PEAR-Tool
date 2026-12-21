'use strict';
const assert=require('node:assert/strict');
const {solve}=require('./sealmap.js');
const fixture=Object.freeze({data:'0,12\n45,13\n90,22\n180,11\n270,-14',U:2,slope:.3,open:64,close:36.752,spread:68});
const run=changes=>solve({...fixture,...changes});
const reject=changes=>assert.throws(()=>run(changes),RangeError);
let count=0;
const near=(a,b)=>{
  assert.ok(Number.isFinite(a)&&Math.abs(a-b)<1e-11*Math.max(1,Math.abs(b)),a+' vs '+b);
  count++;
};
// No hidden precision, field, slope or limit defaults.
const empty=solve();
assert.equal(empty.count,0);
for(const k of ['min','max','span','gap','gapStart','gapEnd','sample','full','requiredSlope','sampledConflict','observedConflict'])assert.equal(empty[k],null);
assert.ok(empty.betweenUnknown&&empty.missing.length);
for(const blank of [undefined,null,'','  ']){
  const missingU=run({U:blank});
  assert.equal(missingU.sample,null);
  assert.equal(missingU.full,null);
  assert.equal(missingU.sampledConflict,null);
  assert.equal(missingU.requiredSlope,null);
  assert.ok(missingU.betweenUnknown);
  near(missingU.min,-14);
  near(missingU.max,22);
  const points=run({slope:blank});
  assert.ok(points.sample.ok&&points.betweenUnknown);
  near(points.requiredSlope,22/90);
  assert.equal(points.full,null);
  const noSpread=run({spread:blank});
  assert.equal(noSpread.full.spreadLeft,null);
  assert.ok(noSpread.full.ok);
  const missingLimit=run({open:blank});
  assert.equal(missingLimit.full.openLeft,null);
  assert.equal(missingLimit.full.ok,null);
  const missingClose=run({close:blank});
  assert.equal(missingClose.sample.closeLeft,null);
  assert.equal(missingClose.sample.ok,null);
}
for(const bad of [{slope:-1},{U:-1},{U:'-1e-400'},{close:0},{open:0},{spread:-1},{spread:0},{slope:NaN},{U:Infinity},
  {spread:'85 µm'},{U:true},{slope:[]},{data:7}])reject(bad);
for(const data of ['45,',' ,12','45 12','x,9','45,3,4','45,1e400','1e-400,1','1,0x20','45,1\n45,2','90,1\n-270,1',
  '0,1\n360,1','.1,1\n360.1,1','-360,0\n720,1','0,-1e308\n1,1e308'])reject({data});

// Hand bounds in µm with the largest gap = 90°. Positive means opening.
const z=run({});
near(z.count,5);
near(z.min,-14); near(z.max,22); near(z.span,36);
near(z.gap,90); near(z.gapStart,90); near(z.gapEnd,180);
near(z.requiredSlope,22/90);
near(z.sample.lo,-16); near(z.sample.hi,24); near(z.sample.span,40);
near(z.sample.openLeft,40); near(z.sample.closeLeft,20.752);
near(z.full.lo,-29.5); near(z.full.hi,37.5); near(z.full.span,67);
near(z.full.openLeft,26.5); near(z.full.closeLeft,7.252);
near(z.full.spreadLeft,1);
assert.ok(z.sample.ok&&z.full.ok&&!z.inconsistent&&!z.betweenUnknown);
assert.deepEqual(z.conflicts,[]);
const u=run({data:' -90\t-14\r\n 360,12 \n .45e2,13\n +90,22\n\n180, 11 '});
assert.deepEqual(u,z);
const shift=run({data:'9,12\n54,13\n99,22\n189,11\n279,-14'});
assert.deepEqual(shift.full,z.full);
// Reversing the normal swaps opening and closure. Peak-to-peak stays fixed.
const reverse=run({data:'0,-12\n45,-13\n90,-22\n180,-11\n270,14',open:fixture.close,close:fixture.open});
near(reverse.full.lo,-z.full.hi); near(reverse.full.hi,-z.full.lo);
near(reverse.full.closeLeft,z.full.openLeft);
near(reverse.full.openLeft,z.full.closeLeft);
near(reverse.full.span,z.full.span);

// The gap across the origin can be the longest angular interval.
const seam=run({data:'310,-2\n80,1\n170,2\n270,1',slope:.1});
near(seam.gapStart,310); near(seam.gapEnd,80); near(seam.gap,130);
near(seam.full.lo,-10.5); near(seam.full.hi,10.5);
const alone=run({data:'45,10',U:0,slope:.1});
near(alone.gap,360); near(alone.full.lo,-8); near(alone.full.hi,28);
near(alone.requiredSlope,0);
const constant=run({data:'0,-2\n180,2',slope:0});
assert.ok(constant.full.ok);
near(constant.requiredSlope,0);
assert.deepEqual(constant.full,constant.sample);

// The two end stations constrain the slope more than either adjacent pair
// when U is budgeted at both ends. Also test the shorter arc over 0°.
const inconsistent=run({data:'0,0\n30,10\n60,20',U:3,slope:.2});
near(inconsistent.requiredSlope,14/60);
assert.ok(inconsistent.inconsistent&&inconsistent.betweenUnknown&&inconsistent.sample.ok);
assert.equal(inconsistent.full,null);
const crossing=run({data:'350,-10\n10,10',U:1,slope:.85});
near(crossing.requiredSlope,.9);
assert.ok(crossing.inconsistent);
const exact=run({data:'350,-10\n10,10',U:1,slope:.9});
assert.ok(!exact.inconsistent&&exact.full&&!exact.full.ok);
assert.equal(run({data:'360.1,0\n.2,1',U:0,slope:10}).inconsistent,false);

// Positive residuals are necessary. An envelope conflict can arise solely
// from angular gaps or the optional excursion limit even when samples fit.
assert.equal(run({open:37.5}).full.ok,false);
assert.equal(run({close:29.5}).full.ok,false);
const tight=run({spread:67});
assert.ok(tight.sample.ok&&!tight.full.ok&&tight.conflicts.length);
assert.ok(run({spread:40}).sampledConflict);
const noise=run({open:23});
assert.ok(!noise.observedConflict&&noise.sampledConflict);
assert.ok(run({close:13}).observedConflict);
assert.ok(run({close:13,U:null}).observedConflict);
const more=run({U:3});
near(more.full.span,z.full.span+2);
near(more.full.openLeft,z.full.openLeft-1);
near(more.full.closeLeft,z.full.closeLeft-1);
assert.ok(!more.full.ok);

// A closed-form reference profile y = 10 + 20 cos θ has maximum angular
// slope 20π/180 µm/degree and extrema −10, 30 µm regardless of clocking.
for(const n of [3,4,7,12,15,24]){
  const data=Array.from({length:n},(_,i)=>{
    const angle=11+i*360/n;
    return angle+','+(10+20*Math.cos(angle*Math.PI/180));
  }).join('\n');
  const r=run({data,U:0,slope:20*Math.PI/180});
  near(r.gap,360/n);
  near(r.full.span,r.span+40*Math.PI/n);
  assert.ok(r.full.lo<=-10&&r.full.hi>=30&&!r.inconsistent);
}
console.log('Study 16 • '+count+' seal motion comparisons plus signed, missing, angular, consistency and reserve guards passed.');
