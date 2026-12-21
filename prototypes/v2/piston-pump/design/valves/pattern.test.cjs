'use strict';
const assert=require('node:assert/strict');
const {solve}=require('./pattern.js');
const base=Object.freeze({p:100,seal:80,rod:0,external:0,mx:0,my:0,n:6,pcd:104,phi:0,
  hole:6.6,tool:15,plate:124,inner:90,web:3});
const calc=x=>solve({...base,...x});
let checks=0;
function near(a,b) {
  checks++;
  assert.ok(Number.isFinite(a) && Math.abs(a-b)<1e-9*Math.max(1,Math.abs(b)),a+' vs '+b);
}

// 100 kPa = 0.1 N/mm². The pressure load on one end is not doubled.
const cap=solve(base),rear=calc({rod:8});
near(cap.thrust,160*Math.PI);
near(cap.thrust-rear.thrust,1.6*Math.PI);
near(cap.q,cap.total/6);
near(cap.min,cap.q);
near(cap.compression,0);
near(calc({p:-100}).q,0);
near(calc({p:-100}).compression,cap.q);
near(calc({external:12}).q,cap.q+2);
near(calc({p:0,external:0}).q,0);
assert.equal(cap.toolGap,null);
assert.equal(cap.toolStation,null);
assert.equal(calc({ports:[]}).toolPort,null);
assert.ok(cap.stations.every(s=>s.toolGap===null));

// A 10 N m couple about +x on four stations at 50 mm gives ±100 N.
// Preserve signed sectors before splitting the tensile and compressive demands.
const cross={n:4,pcd:100,p:0,mx:10,my:5,external:-40};
const loaded=calc(cross);
[-60,90,40,-110].forEach((expected,i)=>near(loaded.stations[i].signed,expected));
near(loaded.q,90);
near(loaded.compression,110);
near(loaded.stations[0].tension,0);
near(loaded.stations[0].compression,60);
near(calc({...cross,pcd:200}).q,40);
near(calc({...cross,mx:-5,my:10,phi:90}).q,90);

// Force and both moments recovered from the sector demands in N and N m.
for (const n of [3,4,5,6,7,12,24,360]) {
  for (const phi of [-13.75,0,72,357,730]) {
    const c=calc({n,phi,p:-19,rod:8,external:34,mx:5.9,my:-7.3});
    const sum=fn=>c.stations.reduce((a,s)=>a+fn(s),0);
    near(sum(s=>s.signed),c.total);
    near(sum(s=>s.tension-s.compression),c.total);
    near(sum(s=>s.y*s.signed)/1000,5.9);
    near(sum(s=>-s.x*s.signed)/1000,-7.3);
    near(Math.min(...c.stations.map(s=>s.signed)),c.min);
    near(Math.max(...c.stations.map(s=>s.signed)),c.peak);
    const s=c.stations[0],t=c.stations[1];
    near(Math.hypot(t.x-s.x,t.y-s.y)-base.hole,c.neighbour);
  }
}

// Radial and neighbouring hole ligaments are distinct from service access.
near(cap.inside,3.7);
near(cap.outside,6.7);
near(cap.neighbour,45.4);
near(cap.ligament,3.7);
near(cap.webMargin,0.7);
near(cap.pcdMin,102.6);
near(cap.pcdMax,111.4);
assert.ok(calc({plate:110}).pcdMin>calc({plate:110}).pcdMax);
for (const n of [6,36]) {
  const config={n,plate:160},c=calc(config);
  if (n===36) near(c.pcdMin,(6.6+3)/Math.sin(Math.PI/36));
  for (const [pcd,sign] of [[c.pcdMin,1],[c.pcdMax,-1]]) {
    near(calc({...config,pcd}).webMargin,0);
    assert.ok(calc({...config,pcd:pcd-0.01*sign}).webMargin<0);
    assert.ok(calc({...config,pcd:pcd+0.01*sign}).webMargin>0);
  }
}
const ports=Object.freeze([Object.freeze({x:4,y:2,d:9,gap:2}),Object.freeze({x:32.5,y:0,d:22,gap:1})]);
const tangent=calc({ports});
near(tangent.toolGap,0);
assert.equal(tangent.toolStation,1);
assert.equal(tangent.toolPort,2);
near(calc({ports,tool:17}).toolGap,-1);
near(calc({ports,tool:17}).webMargin,cap.webMargin);
near(calc({ports,hole:10}).toolGap,0);
assert.ok(calc({ports,tool:17,phi:30}).toolGap>0);
assert.equal(calc({ports,phi:-60}).toolStation,2);
assert.ok(calc({ports:[{x:52,y:0,d:10,gap:1}]}).toolGap<0);

for (const field of Object.keys(base)) {
  for (const bad of [null,'',undefined,Infinity,NaN]) {
    assert.throws(()=>calc({[field]:bad}),RangeError);
  }
}
for (const x of [{n:2},{n:5.1},{n:361},{seal:91},{rod:80},{rod:-1},{hole:0},{pcd:0},{tool:0},{web:-1},
                 {plate:0},{ports:null},{ports:[null]},{ports:[{x:0,y:1,d:10}]},
                 {ports:[{x:0,y:1,d:10,gap:-1}]},{ports:[{x:0,y:1,d:-10,gap:1}]},
                 {p:Number.MAX_VALUE},{mx:Number.MAX_VALUE}]) {
  assert.throws(()=>calc(x),RangeError);
}
console.log('Study 15 · '+checks+' sector, load, moment, ligament and clearance comparisons plus input guards passed.');
