'use strict';
const assert=require('node:assert/strict');
const {solve,usableTime,applicable,shape,events}=require('./opening.js');
const {demand}=require('./duty.js');
const {marker}=require('./limits.js');
const {boreWindow}=require('./hydraulics.js');
function near(x,y){
  assert(Number.isFinite(x)&&Number.isFinite(y)&&Math.abs(x-y)<1e-9*Math.max(1,Math.abs(y)),x+' vs '+y);
}
const settings={q:5,h:70,mode:0,b:8/60,s:.4,D:60};
const [fill,out]=demand(settings).rows;
const p={rho:1051,B:.1333224,db:20};
const i=solve(fill,p),m=marker(settings);
near(i.points[0].q,m.inlet.flow);near(i.points[0].t,m.inlet.time);
near(i.points[4].q,m.inlet.flow);near(i.points[1].q,15.625*64/81);
near(i.points[1].t,1200/7);near(i.points[3].q,i.points[1].q);
near(i.areaMin,15.625/60000*Math.sqrt(1051/(2*133.3224))*1e6);
near(i.points[2].phi,i.areaMin/(100*Math.PI));
near(solve(fill,{...p,B:4*p.B}).eqDiameter,i.eqDiameter/Math.sqrt(2));
near(solve(fill,{...p,B:4*p.B}).riseMin,i.riseMin/2);
near(solve(out,p).riseMin,i.riseMin*2.25);
near(solve(demand({...settings,h:140}).rows[0],p).riseMin,i.riseMin*2);
for(const row of [out,fill,...demand({...settings,mode:1,h:180,q:7}).rows]){
  const x=solve(row,p),q=row.peak,T=row.ms;
  near(q*T*8/15/60,row.ml);
  const ideal=solve(row,{...p,A:x.areaMin,R:x.riseMin});
  near(ideal.cap,q);near(ideal.pressureMin,p.B);
  const a={...p,A:x.areaMin,R:x.areaMin/(.45*T)};
  const slow=solve(row,a);
  assert(slow.points[0].top>slow.points[0].need);
  near(slow.points[2].top,slow.points[2].need);
  near(slow.points[1].top/slow.points[1].need,15/16);
  near(slow.cap,q*15/16);near(slow.pressureMin,p.B*(16/15)**2);
  near(slow.volumeDelay/T,1-8/15-.225);
  near(solve(row,{...a,A:2*a.A}).cap,slow.cap);
  near(solve(row,{...a,R:2*a.R}).cap,q);
  const varying=solve(row,{...a,local:[null,null,null,null,.1*p.B]});
  near(varying.cap,9/4*Math.sqrt(.1)*q);
  assert.equal(varying.governing,'Falling marker');
  near(varying.areaMin,x.areaMin*4/9/Math.sqrt(.1));
  near(varying.points[0].head,p.B);
  near(solve(row,{...a,local:[2*p.B]}).cap,slow.cap);
}
near(usableTime(10,12,.12),100);
near(usableTime(2.5,12,.12),50);
near(usableTime(15,12,.12),125);
assert.equal(usableTime(10,0,1),null);
for(const field of ['rho','B','A','R'])for(const v of [null,undefined,NaN,'',Infinity,-1]){
  const result=solve(out,{...p,A:200,R:2,[field]:v});
  if(field==='B'&&v===-1)assert.equal(result.cap,0);
  else assert.equal(result.cap,null,field+' '+v);
}
assert.equal(solve(out).areaMin,null);
assert.equal(solve(out,{...p,B:0}).cap,0);
assert.equal(solve(out,{...p,local:[0]}).areaMin,null);
assert.equal(solve(out,{...p,R:0,A:300}).cap,0);
assert.equal(solve(out,{rho:1051,local:[p.B]}).cap,null);
near(solve(out,{rho:1051,local:[p.B]}).points[0].need,solve(out,p).points[0].need);
assert.equal(solve(null,p),null);
near(shape(0),0);near(shape(1),0);near(shape(.5),1);near(shape(1/3)/(1/3),64/27);
assert.equal(events.length,5);
assert.deepEqual([0,1,2].map(mode=>[0,1,2,3].filter(j=>applicable(mode,j))),[[0,1],[0,1,2,3],[1,2]]);
// Same fixed rod test as §2.56.12. Capacities here are constructed fixtures.
const two={...settings,q:7,mode:1};
const K=.06*Math.sqrt(2000*p.B/p.rho);
const bounds=demand(two).rows.map((row,j)=>solve(row,{...p,A:[33,35,34,32.7][j]/K,R:100}).cap);
const original=boreWindow(two,[33,35,34,32.7]),inverse=boreWindow(two,bounds);
near(inverse.lower,original.lower);near(inverse.upper,original.upper);
console.log('Study 08 • pressure, opening, timing, volume and fixed-rod checks passed.');
