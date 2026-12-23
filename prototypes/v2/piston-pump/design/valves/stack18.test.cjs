'use strict';
const assert=require('node:assert/strict');
const F=require('./stack18.js');
const x=F.demo;
let n=0;
function near(a,b,tol=2e-10){
  assert.ok(Number.isFinite(a)&&Math.abs(a-b)<tol*Math.max(1,Math.abs(b)),a+' vs '+b);n++;
}
const [A,P,T,X]=F.reference();
for(const r of [38,39,43,47,48]){
 for(const k of ['sr','hoop','sz','u'])near(A.at(r)[k]+P.at(r)[k]+T.at(r)[k],X.at(r)[k]);
 near(X.at(r).hoop+X.at(r).sr,2*X.K);
 near(T.at(r).u,70e-6*17*r);
}
near(A.dD,-x.nu*x.bore*A.dL/x.L);near(X.dL,A.dL+P.dL+T.dL);
near(X.inner.sr,-.04);near(X.outer.sr,0);near(X.sz*X.area,-3000);
assert.ok(P.dL<0&&A.dD>0);
for(const nu of [.22,.35,.49])for(const pressure of [0,5,40])for(const loss of [0,5,10]){
 const test={...x,nu,pressure,loss},z=F.compare(test);
 for(const d of z.layouts)for(const v of d.rows){
   near(v.T-v.C,v.P);near(v.C-v.Q,v.H-v.P);
   near(v.T,d.n*v.each);
   if(v.seated){
     const tieMove=(v.T-x.base)*d.st+(x.plateSum+x.L)*x.alphaTie*v.theta*1e-6;
     const gripMove=v.response.dL-F.tube(test,x.base,0,0).dL+x.plateSum*x.alphaPlate*v.theta*1e-6-v.set/1000;
     near(tieMove,gripMove);
   }else assert.equal(v.response,null);
 }
}
const z=F.compare(x);near(z.m,60.00626682993);
for(const a of z.layouts){
 const cold=a.rows[1],hot=a.rows[2];
 assert.ok(!hot.permitted&&cold.permitted&&a.hi<a.lo&&!a.rows[4].seated);
 near(a.threshold*a.k/1000,cold.margin);
 near(cold.T+a.limit*a.k*z.expansion,a.ceiling);
 const shifted=F.compare({...x,loss:a.threshold}).layouts.find(q=>q.n===a.n);
 near(shifted.rows[4].margin,0);
}
const equal=F.compare({...x,alpha:12,alphaPlate:12});
for(const d of equal.layouts)near(d.rows[2].T,d.rows[1].T);
const a=F.compare({...x,extra:20}).layouts[1];
assert.ok(a.headroom>0&&a.lo<3000&&a.hi>3000);
const v={D:76,root:70,land:75.9,cLo:3.5,cHi:3.55,form:2,dx1:0,dy1:0,dx2:9,dy2:12,span:16};
const {tilt,rows}=F.alignment(v);near(tilt,.9375);near(rows[1].e,15);near(rows[1].hMin,2.983);
near(rows[1].lo,100*(1-3.017/3.5));near(rows[1].hi,100*(1-2.983/3.55));
near(F.alignment({...v,dx1:9,dy1:12}).tilt,0);
assert.equal(F.alignment({...v,form:70}).rows[0].lo,null);
for(const k of Object.keys(x))assert.throws(()=>F.compare({...x,[k]:null}));
for(const k of Object.keys(v))assert.throws(()=>F.alignment({...v,[k]:NaN}));
for(const bad of [{nu:.5},{od:76},{width:9},{pressure:-4},{base:0},{loss:-3},{seal:97}])assert.throws(()=>F.compare({...x,...bad}));
assert.throws(()=>X.at(33));
console.log('Study 18 · '+n+' tube, equilibrium, thermal compatibility, alignment and sensitivity comparisons plus input guards passed.');
