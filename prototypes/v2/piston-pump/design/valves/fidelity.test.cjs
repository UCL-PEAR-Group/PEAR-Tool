const assert=require('node:assert/strict');
const {compare,phase}=require('./fidelity.js');
const {sqrt,PI,abs,max,hypot}=Math;
let n=0;
function near(actual,expected,tol=2e-12){
  assert.ok(Number.isFinite(actual)&&abs(actual-expected)<=tol*max(abs(expected),1),
    actual+' versus '+expected);
  n++;
}
function identities(v){
  near(v.rms,hypot(v.bias,v.ac));
  if(v.alt!==null)near(v.rms,hypot(v.common,v.alt));
  if(v.rho!==null)near(v.D**2,(v.gain-1)**2+2*v.gain*(1-v.rho));
}
// Exact linear segment moments and unequal sampling. The end values alone
// would imply a mean square of 2, but the affine integral is 4/3.
const ramp=compare([[0,0,0],[1,2,0]],1,0);
near(ramp.mean,1);near(ramp.rms,2/sqrt(3));near(ramp.ac,1/sqrt(3));
assert.equal(ramp.D,null);assert.equal(ramp.common,null);assert.equal(ramp.alt,null);
const x=[[0,-6,0],[75,-2.4,1.8],[500,18,12],[525,16.8,11.4],[1000,-6,0]];
const a=compare(x,1,0);
near(a.mean,6);near(a.refMean,6);near(a.bias,0);near(a.rms,sqrt(12));
near(a.amp,sqrt(48));near(a.refAmp,sqrt(12));near(a.D,1);near(a.rho,1);near(a.gain,2);
identities(a);
for(const floor of [null,undefined,4]){
  const v=compare(x,1,floor);
  assert.equal(v.D,null);assert.equal(v.gain,null);assert.equal(v.rho,null);
  near(v.ac,sqrt(12));
}
const reversed=compare(x.map(([t,,r])=>[t,20-r,r]),1,0);
near(reversed.gain,1);near(reversed.D,2);near(reversed.rho,-1);near(reversed.bias,8);
identities(reversed);
const flat=compare(x.map(([t,,r])=>[t,6,r]),1,0);
near(flat.D,1);near(flat.gain,0);assert.equal(flat.rho,null);
const tiny=compare(x.map(([t,,r])=>[t,.1*r,r]),1,.5);
near(tiny.D,.9);assert.equal(tiny.gain,null);assert.equal(tiny.rho,null);
const same=compare([[0,1,1],[10,1,1]],2,0);
near(same.rms,0);near(same.common,0);near(same.alt,0);
assert.equal(same.D,null);assert.equal(same.rho,null);
// A large baseline and a small physical ripple do not require subtracting
// two almost equal raw second moments.
const d=2**40;
const high=compare([[0,d+5,d],[.25,d+5.5,d+.5],[1,d+7,d+2]],1,0);
near(high.ac,0);near(high.bias,5);near(high.amp,1/sqrt(3));near(high.rho,1);
identities(high);
// Opposite triangle errors cancel on averaging. Unequal knot locations
// within the two beats and no knot at their common boundary.
const pair=compare([[0,0,0],[.5,1,0],[1,2,0],[2.25,-.5,0],[3,-2,0],[4,0,0]],2,0);
near(pair.rms,2/sqrt(3));near(pair.common,0);near(pair.alt,2/sqrt(3));
identities(pair);
const shifted=compare([[0,0,0],[2,2,0]],2,0);
near(shifted.alt,.5);near(shifted.common,sqrt(13/12));identities(shifted);
identities(compare([[0,2,-4],[1.4,-7,1],[3.9,-1,4],[4,5,1],[5.8,11,-2],[9,0,8]],2,0));
// Piecewise-linear triangle Q peaks halfway through the period. P leads Q
// by one quarter. Y1(Q)=−4/π². Equal delays in both channels cancel.
const tri=[[0,0,0,1,0],[250,1,1,2,1],[500,2,2,1,2],[750,1,1,0,1],[1000,0,0,1,0]];
const p=phase(tri,1,0,0);
for(const x of p.amps)near(x,4/PI**2);
near(p.measured,90);near(p.reference,0);near(p.delta,90);
const quarter=phase(tri.map(([t,q,,pr])=>[t,pr,q,2-q,pr]),1,0,0);
near(quarter.measured,90);near(quarter.reference,90);near(quarter.delta,0);
const lag=phase(tri.map(([t,q,q0,p,p0])=>[t,q,q0,2-p,p0]),1,0,0);
near(lag.delta,-90);
const inverted=phase(tri.map(([t,q])=>[t,q,q,2-q,q]),1,0,0);
near(inverted.delta,-180);
const fine=[[0,0,0,1,0],[.001,.000004,.000004,1.000004,.000004],[12,.048,.048,1.048,.048],...tri.slice(1)];
const refined=phase(fine,1,0,0);
near(refined.delta,90);near(refined.amps[2],4/PI**2);
const elevated=phase(tri.map(([t,q,r,p,s])=>[t,q+d,r+d,p+d,s+d]),1,0,0);
near(elevated.delta,90);near(elevated.amps[2],4/PI**2);
for(const u of [phase(tri,1),phase(tri,1,0,null),phase(tri,1,1,0),phase(tri,2,0,0)]){
  assert.equal(u.measured,null);assert.equal(u.reference,null);assert.equal(u.delta,null);
}
const unpaired=phase(tri.map(([t,q,q0,p])=>[t,q,q0,p,1]),1,0,0);
near(unpaired.measured,90);assert.equal(unpaired.reference,null);assert.equal(unpaired.delta,null);
const twice=[...tri,...tri.slice(1).map(([t,...r])=>[t+1000,...r])];
near(phase(twice,2,0,0).delta,90);assert.equal(phase(twice,1,0,0).delta,null);
// A ramp on the finite interval has purely imaginary coefficient i/(2πk).
for(const k of [1,2]){
  const h=phase([[0,0,0,0,0],[100,1,1,1,1]],k,0,0);
  near(h.amps[0],1/(2*PI*k));near(h.delta,0);
}
for(const bad of [[],[[0,1,2]],[[1,1,2],[2,2,2]],[[0,1,2],[0,1,2]],[[0,1,2],[2,3,4],[1,3,4]],
  [[0,1,2],[3,1]],[[0,1,2],[1,1,null]],[[0,1,2],[1,NaN,1]],[[0,1,2],[Infinity,1,2]]])
  assert.throws(()=>compare(bad,1,0),RangeError);
for(const f of [-1,'',NaN,Infinity]){
  assert.throws(()=>compare(x,1,f),RangeError);assert.throws(()=>phase(tri,1,0,f),RangeError);
}
assert.throws(()=>compare(x,3),RangeError);assert.throws(()=>phase(tri,0),RangeError);
assert.throws(()=>phase(x,1),RangeError);
console.log('Study 12 · '+n+' waveform identities and analytical checks plus timing and amplitude guards passed.');
