'use strict';
const assert=require('node:assert/strict');
const L=require('./limits.js');
const D=require('./duty.js');
const A=require('./acceptance.js');
function near(a,b){assert(Number.isFinite(a)&&Math.abs(a-b)<1e-9,a+' vs '+b);}
const base={mode:0,q:5,h:70,s:.4,b:8/60,D:60};
const two={...base,mode:1};
near(L.inlet(.533,-3,100,100,.1),.433);
near(L.inlet(.533,.3,100,100,.1),.233);
near(L.inlet(-.1,-2,99,99,.1),-.2);
const pair=L.pair(two);
near(pair.rearN,D.resistance(two,[0,0,1,0],true));
near(pair.exchange,1-(8/60)**2);
near(pair.equalKPaPerN*D.resistance(two,[0,1,1,0],true),1);
assert.equal(L.pair(base),null);
assert.equal(L.pair({...two,D:null}),null);
assert.equal(L.marker(two),null);
assert.equal(L.marker({...base,mode:2}),null);
assert.equal(L.marker({...base,etaC:.9}),null);
for(const options of [base,{...base,h:180,q:7},{...base,q:2,s:.6,h:40}]){
  const m=L.marker(options);
  for(const [i,r] of [m.inlet,m.outlet].entries()){
    const {peak,ms,ml}=D.demand(options).rows[i];
    const u=r.time/ms;
    near(r.flow,4*peak/9);
    near(r.flow,30*u*u*(1-u)**2*60*ml/ms);
    near(1-6*u+6*u*u,0);
    near(r.duration,ms-2*r.time);
    near(r.pre+r.remaining*(ms-r.time)/60,ml);
    near(r.msPerLmin*60*u*(1-u)*(1-2*u)*60*ml/ms**2,1);
  }
}
near(L.band(.2,.2),0);
near(L.band(.3,.2),-.1);
near(L.gap(3,-2,1),4);
near(L.gap(1,2,.3),-1.3);
near(L.latest(A.scales(base).advanceMs,A.scales(base).target,12.5),0);
near(L.latest(100,10,5),-20);
near(L.leak(.02,0,2*A.scales({...two,h:180}).holdMs),3);
near(L.leak(.02,.02,200),0);
near(L.leak(.02,.03,200),-3);
near(L.phase(70,1),.42);near(L.phase(180,1),1.08);
near(L.reversal(100,.1),1/6);near(L.reversal(100,0),0);
for(const [k,args] of Object.entries({inlet:[1,-1,101,100,0],band:[1,2],gap:[3,1,0],
  latest:[200,4,30],leak:[1,0,400],phase:[70,1],reversal:[100,1]})){
  for(let i=0;i<args.length;i++)for(const blank of [null,'',undefined,NaN,Infinity]){
    const a=args.slice();a[i]=blank;
    assert.equal(L[k](...a),null,k+' missing argument '+i);
  }
}
assert.equal(L.latest(300,10,0),null);
assert.equal(L.leak(0,0,0),null);
assert.equal(L.phase(60,-1),null);
assert.equal(L.inlet(1,1,1,1,-.3),null);
console.log('Study 07 conditional bounds and independent unit checks passed.');
