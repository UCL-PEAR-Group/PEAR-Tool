const assert=require('node:assert/strict');
const X=require('./waveform.js'),S=require('./pressure.js');
let n=0;
function near(x,y){assert.ok(Number.isFinite(x)&&Math.abs(x-y)<1e-8*Math.max(1,Math.abs(y)),x+' versus '+y);n++;}
const raw=`ms,Q,Qref,P,Pref
0,0,0,80,80
20,0,2.6,84,84
200,23.4,26,120,120
220,26,23.4,117.333333333,117.333333333
400,2.6,0,93.333333333,93.333333333
408,1.56,-0.64,92.266666667,92.266666667
410,1.3,-0.8,128,92
412,1.04,-0.96,91.733333333,91.733333333
420,0,-1.6,90.666666667,90.666666667
450,-2.4,-4,86.666666667,86.666666667
470,-4,-2.4,84,84
500,-1.6,0,80,80
520,0,0,80,80
1000,0,0,80,80`;
const z=X.analyse(raw,1000,1,{start:400,end:500,contact:410,qFloor:0,pFloor:0});
near(z.Q.metrics.mean,5);near(z.Q.metrics.bias,0);near(z.Q.metrics.gain,1);
near(z.Q.total.lag,20);near(z.Q.total.deltaR,0);
near(z.Q.event.deltaR,-4/15);near(z.Q.event.otherMeasured,4/15);
near(z.Q.event.otherReference,0);near(z.Q.event.target.onset,400);
near(z.Q.event.actual.onset,420);near(z.Q.total.actual.r,10/3);
near(z.Q.metrics.D,.20654272797);near(z.P.metrics.rms,Math.sqrt(36**2*4/3000));
near(z.P.metrics.bias,.072);near(z.P.metrics.refMean,90);near(z.P.total.m.peak.value,128);
near(z.P.total.m.peak.time,410);near(z.P.event.e.peak.value,36);
near(z.P.event.e.peak.fromContact,0);near(z.P.total.lag,210);
near(z.phase[0].delta,6.74252327);
assert.equal(S.tracking('SYS','Pmax',128,120,1).state,'Outside');
assert.equal(S.tracking('PH','Pmax',128,120,1),null);
assert.equal(S.tracking('SYS','Pmean',z.P.metrics.mean,z.P.metrics.refMean,1).state,'Inside');
const loose=X.analyse(raw,1000,1,{start:100,end:500,contact:520});
assert.ok(!loose.clock&&loose.window&&loose.P.event.e.peak.fromContact===undefined);
assert.equal(loose.phase[0].delta,null);assert.equal(loose.Q.metrics.D,null);
for(const [start,end] of [[-1,0],[1,0],[1000,1001],[20,20],[0,null]]){
  const t=X.analyse(raw,1000,1,{start,end});assert.ok(!t.window&&!t.P.event);
}
const flat=X.analyse('ms,P,Pref\n-2,2,1\n12,2,1',10,1,{start:1,end:2});
assert.ok(!flat.Q&&flat.P&&flat.phase.length===0);near(flat.P.event.e.mean,1);
assert.equal(flat.P.total.lag,undefined);
const pair=X.analyse('ms\tQ\tQref\n-5\t-1\t0\n5\t1\t0\n15\t-1\t0\n25\t1\t0',20,2,{start:2,end:7});
near(pair.Q.beats[0].m.peak.time,5);near(pair.Q.beats[1].m.low.time,15);
near(pair.Q.metrics.common,0);near(pair.Q.metrics.alt,1/Math.sqrt(3));
near(pair.Q.total.actual.r,5/60);near(pair.Q.event.m.peak.value,1);
near(pair.Q.local[0][1],.4);near(pair.Q.local[2][1],.6);
assert.equal(pair.Q.total.ref.peak.time,null);
for(const bad of ['ms,P,Q\n0,1,1\n10,1,1','ms,Q,Qref\n0,1,1\n9,2,2','ms,P,Pref\n1,1,1\n10,1,1',
 'ms,Q,Qref\n0,2,2\n0,1,1\n10,0,0','ms,Q,Qref\n0,1,\n10,1,1','ms,Q,Qref\n0,2,3\n10,2,NaN'])
  assert.throws(()=>X.analyse(bad,10,1));
// Figure 48, printed percentage errors at a one per cent beat offset.
[10.20,8.59,7.58].forEach((d,i)=>{
  const s=[.4,.5,.6][i],z=X.shift(60,s,10,.1);
  near(Math.round(z.D*1e4)/100,d);near(X.shift(60,s,-10).D,z.D);
  near(X.shift(60,s,1e-6).D*1e9,z.K);
  assert.ok(X.shift(60,s,z.sufficient).D<=.1);
});
near(X.shift(60,.4,0).D,0);
near(X.shift(60,.4,500).D,Math.sqrt(20/7.2));
near(X.shift(60,.6,500).D,1.85341749630509);
assert.equal(X.shift(60,.4,501),null);
assert.equal(X.shift(60,.4,5).sufficient,null);
console.log('Study 12 · '+n+' numerical comparisons plus channel, coverage, event and scope guards passed.');
