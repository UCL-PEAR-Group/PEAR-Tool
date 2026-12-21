'use strict';
const assert = require('node:assert/strict');
const {prepare} = require('./section17.js');
const ref = Object.freeze({inner:12,outer:52,t:8,gInner:40.25,gOuter:45,gDepth:2.64,
  portR:26,portDeg:30,hole:16,recess:22,cut:3,boss:28,rise:2});
const rad = Math.PI/180;
let n=0;
function near(a,b,tol=4e-12){
  assert.ok(Number.isFinite(a) && Math.abs(a-b)<=tol*Math.max(1,Math.abs(b)),a+' vs '+b);
  ++n;
}
const p=prepare(ref);
const centre=p.at(30);
near(centre.A,40*8-4.75*2.64-16*8-(22-16)*3+(28-22)*2);
near(centre.minZ,0);
near(centre.maxZ,10);
near(p.at(90).A,40*8-4.75*2.64);
near(p.at(90).maxZ,8);
near(p.at(0).bossWidth,2*Math.sqrt(14**2-13**2));
const flat=prepare({...ref,gDepth:0,rise:0,cut:0});
for (const [deg,width] of [[30,24],[120,40],[210,24],[330,40]]){
  const s=flat.at(deg);
  near(s.I,width*8**3/12);
  near(s.A,width*8);
  near(s.z,4);
}

// Independent raw moments by addition and subtraction. Intersect both
// port circles with the positive radial ray using the quadratic roots.
function check(x,a,actual){
  const {inner,outer,t,gInner,gOuter,gDepth,portR,portDeg,hole,recess,cut,boss,rise}=x;
  const projection=portR*Math.cos((a-portDeg)*rad);
  const chord=D=>[projection,-projection].reduce((s,u)=>{
    const det=u*u-(portR**2-D**2/4);
    return det<=0?s:s+Math.max(0, Math.min(outer,u+Math.sqrt(det))-Math.max(inner,u-Math.sqrt(det)));
  },0);
  const H=chord(hole), C=chord(recess), B=chord(boss);
  const moments=[1,2,3].map(k=>(
    (outer-inner)*t**k-(gOuter-gInner)*gDepth**k-H*t**k-
    (C-H)*(t**k-(t-cut)**k)+(B-C)*((t+rise)**k-t**k))/k);
  const [A,Q,J]=moments;
  near(actual.A,A); near(actual.z,Q/A); near(actual.I,J-Q**2/A);
  near(actual.holeWidth,H); near(actual.recessWidth,C); near(actual.bossWidth,B);
  near(actual.minZ,0); near(actual.maxZ,t+(B>C?rise:0));
}

// Integrate chord × radial midpoint over the full turn. Each pair of
// circular features must recover its exact projected area. A cosine
// change of variable resolves the square-root edge at each tangency.
function area(x,k){
  const {at,breaks}=prepare(x);
  const sum=[0,0,0];
  for(let i=1;i<breaks.length;i++){
    const a=breaks[i-1],b=breaks[i];
    for(let j=1;j<k;j++){
      const u=Math.PI*j/k, theta=a+(b-a)*(1-Math.cos(u))/2;
      const Jacobian=rad*(b-a)*Math.sin(u)/2;
      const r=x.portR*Math.abs(Math.cos((theta-x.portDeg)*rad));
      const s=at(theta);
      const factor=(j%2?4:2)*Jacobian*r*Math.PI/(3*k);
      [s.holeWidth,s.recessWidth,s.bossWidth].forEach((v,l)=>{sum[l]+=factor*v;});
    }
  }
  return sum;
}
for (const x of [ref,{...ref,portDeg:-5.7,boss:22,cut:0},{...ref,inner:10,boss:32,portDeg:711},
  {...ref,inner:0,outer:60,boss:52},{...ref,portDeg:360,cut:7.9,rise:0},
  {...ref,gInner:12,gOuter:14},{...ref,recess:16}]) {
  const s=prepare(x);
  assert.equal(s.breaks[0],0);
  assert.equal(s.breaks.at(-1),360);
  assert.ok(s.breaks.every((a,i)=>!i||a>s.breaks[i-1]));
  for(let j=-90;j<90;j++){
    const a=j*2.003+0.113;
    check(x,a,s.at(a));
    near(s.at(a+180).I,s.at(a).I);
  }
  const estimate=area(x,256);
  [x.hole,x.recess,x.boss].forEach((v,i)=>near(estimate[i],Math.PI*v*v/2,2e-8));
}
for(const [name,D] of [['holeWidth',16],['recessWidth',22],['bossWidth',28]]) {
  for(const c of [30,210])for(const sign of [-1,1]){
    const a=(c+sign*Math.asin(D/52)/rad+360)%360;
    assert.ok(p.breaks.some(v=>Math.abs(v-a)<1e-12));
    near(p.at(a)[name],0);
  }
}
const across=prepare({...ref,inner:10,boss:32});
const angle=Math.acos((40.25**2+26**2-16**2)/(2*40.25*26))/rad;
assert.ok(across.breaks.some(v=>Math.abs(v-30-angle)<1e-12));
for (const k of [0.1,2,25]){
  const s=prepare(Object.fromEntries(Object.entries(ref).map(([key,v])=>[key,key==='portDeg'?v:k*v])));
  for (const a of [0,16,30,45,75,220]) {
    const src=p.at(a), v=s.at(a);
    near(v.A,src.A*k*k); near(v.I,src.I*k**4); near(v.z,src.z*k);
  }
}
for(const key of Object.keys(ref)){
  for(const v of [undefined,null,'0',Infinity,NaN]) assert.throws(()=>prepare({...ref,[key]:v}),RangeError);
}
for(const row of [{inner:-1},{inner:13},{outer:44},{gInner:37},{gOuter:39},{t:0},{gDepth:8},
  {gDepth:-1},{cut:-1},{cut:8},{rise:-1},{hole:0},{hole:23},{boss:32},{recess:29},
  {portR:0},{portR:1},{boss:80},{t:1e250}]){
  assert.throws(()=>prepare({...ref,...row}).at(30),RangeError);
}
for(const v of [null,undefined,'30',NaN,Infinity]) assert.throws(()=>p.at(v),RangeError);
console.log('Study 17 · '+n+' net section comparisons plus feature crossings, area recovery and input guards passed.');
