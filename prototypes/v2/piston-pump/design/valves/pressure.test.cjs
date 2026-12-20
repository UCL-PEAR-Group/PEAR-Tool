const assert=require('node:assert/strict');
const P=require('./pressure.js');
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-12*Math.max(1,Math.abs(y)),x+' versus '+y);

// Feature-specific limits and expanded uncertainty. The lower confidence
// edge touching the tolerance remains inconclusive, not a clear violation.
const track=P.tracking;
const low=track('IN','Pmean',4.0625,4,.0175);
near(low.error,.0625);near(low.limit,.08);near(low.margin,.0175);
assert.equal(low.state,'Inside');
assert.equal(track('IN','Pmean',4.0625,4,.02).state,'Inconclusive');
assert.equal(track('IN','Pmean',4.10,4,.02).state,'Inconclusive');
assert.equal(track('IN','Pmean',4.11,4,.02).state,'Outside');
assert.equal(track('OUT','Qmean',4.9,5,0).state,'Inside');
assert.equal(track('OUT','Qmean',4.89,5,0).state,'Outside');
assert.equal(track('SYS','Pmax',123,120,.6).state,'Inside');
assert.equal(track('SYS','Pmean',92.7,90,0).state,'Inside');
assert.equal(track('SYS','Pmin',77.59,80,0).state,'Outside');
near(track('SYS','Pmin',78,80,0).error,-2);
assert.equal(track('IN','Pmean',-9.8,-10,0).state,'Inside');
assert.equal(track('OUT','Qmean',1.03e-14,1e-14,0).state,'Outside');
for(const U of [undefined,null,-1,Infinity,NaN,'0'])
  assert.equal(track('SYS','Pmax',120,120,U).state,'Inconclusive');
for(const k of ['PUL','PH','OUT','LOCAL','other'])
  assert.equal(track(k,'Pmean',90,90,0),null);
for(const [plane,feature] of [['SYS','Qmean'],['IN','Pmax'],['IN','Pmin'],['SYS','Prms']])
  assert.equal(track(plane,feature,1,1,0),null);
assert.equal(track('OUT','Qmean',0,0,0),null);
assert.equal(track('IN','Pmean',null,4,0),null);
assert.equal(track('SYS','Pmax',123,NaN,.1),null);

// Point estimates are across independent runs. Distinct features can differ.
const {sys,dia}=P.repeat([[97,47],[100,50],[103,53]]);
near(sys.mean,100);near(sys.sd,3);near(sys.cv,3);
near(dia.mean,50);near(dia.sd,3);near(dia.cv,6);
assert.equal(sys.state,'Within 3%');assert.equal(dia.state,'Above 3%');
const flat=P.repeat([[100,80],[100,80]]);
near(flat.sys.cv,0);near(flat.dia.sd,0);
near(P.repeat([[102,80],[100,78]]).sys.sd,Math.sqrt(2));
for(const rows of [null,[],[[120,80]],[[100,90],[80,90]],[[120,80],[100,0]],
  [[120,80],[Infinity,70]],[[120,80],[110]],[[120,80],[110,70,60]],[[110,'80'],[110,70]]])
  assert.equal(P.repeat(rows),null);

// Absolute R in mL, signed slopes, zero sensitivity, clipping and equality.
const bound=P.interval,empty={empty:true,lo:null,hi:null};
const range=(lo,hi)=>({empty:false,lo,hi});
assert.deepEqual(bound(1,2,4,.5,.5,2,0,6),range(0,3));
assert.deepEqual(bound(1,-2,4,.5,.5,2,0,6),range(1,4));
assert.deepEqual(bound(1,-2,4,.5,.5,2,1.5,3),range(1.5,3));
assert.deepEqual(bound(4,-2,3,.5,.5,1,0,3),range(2,3));
assert.deepEqual(bound(4,2,3,.5,.5,1,0,3),range(0,0));
assert.deepEqual(bound(4,2,3,.5,.5,1,.1,3),empty);
assert.deepEqual(bound(2,0,3,.5,.5,1,0,3),range(0,3));
assert.deepEqual(bound(-2.1,0,3,.5,.5,1,0,3),empty);
assert.deepEqual(bound(0,.5,.3,.1,.2,3,2,4),range(3,3));
assert.deepEqual(bound(0,.5,.299,.1,.2,3,2,4),empty);
assert.deepEqual(bound(.3,-1,0,0,0,0,0,.1+.2),range(.3,.3));
assert.deepEqual(bound(.1+.2,-1,0,0,0,0,0,.3),range(.3,.3));
for(const v of [[0,1,3,.5,.5,1,2,3],[0,1,3,.5,.5,4,1,3],[0,1,3,.5,.5,1,-1,3],
  [0,1,3,null,.5,1,0,3],[0,1,3,.5,-.1,1,0,3],[0,NaN,3,.5,.5,1,0,3]])
  assert.equal(bound(...v),null);
console.log('Study 12 · plane-specific tracking, sample CV and signed event limits passed.');
