'use strict';
const assert=require('node:assert/strict');
const {boreWindow,summaries}=require('./hydraulics.js');
const source=require('./hydraulics.json');
const {demand}=require('./duty.js');
const rows=summaries(source);
assert.equal(source.mechanisms.length,12);
assert.equal(source.mechanisms.flatMap(m=>m.records).length,93);
assert.equal(rows.length,14);
assert.equal(new Set(rows.map(r=>r.id)).size,10);
assert.deepEqual(rows.map(r=>+r.mean.toFixed(4)),
  [149.5,2.3,22.75,4.1,4.45,57.5,31.25,.28,51.75,6.7167,11.81,6.865,1.9,17.2]);
assert.equal(rows.find(r=>r.id==='M07').n,3);
function mutated(f){
  const doc=JSON.parse(JSON.stringify(source));
  f(doc.groups[0],doc.mechanisms[0].records);return summaries(doc);
}
for(const f of [
  g=>g.refs.pop(),g=>g.refs.push('H01'),g=>g.refs[1]='H09',
  (g,r)=>r[1].part=r[0].part,(g,r)=>r[0].unit='other',(g,r)=>r[0].quantity='Different test',
  (g,r)=>r[0].value='4–6',(g,r)=>r[0].value='',(g,r)=>r[1].value='<2',
  (g,r)=>r[1].ref=r[0].ref])assert.throws(()=>mutated(f));
assert.equal(mutated((g,r)=>r[0].value='0')[0].lo,0);
const a={q:7,h:70,mode:1,s:.4,D:60,b:8/60};
const caps=[33,35,34,32.7],x=boreWindow(a,caps);
assert.equal(x.state,'window');assert.equal(x.q0,32.8125);
assert.equal(x.lower.toFixed(2),'75.05');assert.equal(x.upper.toFixed(2),'96.77');
const active=(D)=>demand({...a,D,b:8/D}).rows.map(r=>r.peak);
assert(Math.abs(active(x.lower)[0]-x.cap)<1e-10);
assert(Math.abs(active(x.upper)[2]-x.rear)<1e-10);
assert(active(60)[0]>x.cap && active(80)[0]<x.cap && active(80)[2]<x.rear && active(100)[2]>x.rear);
assert.deepEqual(boreWindow({...a,D:80,b:.1},caps),x);
for(const edit of [{etaC:.9},{etaR:.95},{mode:0},{mode:2}])
  assert.equal(boreWindow({...a,...edit},caps).state,'outside');
for(const v of [null,'',NaN,-1,undefined])assert.equal(boreWindow(a,[v,40,35,35]).state,'unknown');
assert.equal(boreWindow({...a,D:null},caps).state,'unknown');
for(const v of [[32,40,33,33],[33,33,0,40],[33,33,32,32],[x.q0,50,50,50]])
  assert.equal(boreWindow(a,v).state,'empty');
assert.equal(boreWindow({...a,b:0},[33,33,33,33]).state,'rodless');
assert.equal(boreWindow({...a,b:0},caps).state,'empty');
const wide=boreWindow(a,[2*x.q0,70,x.q0,40]);
assert.equal(wide.lowerOpen,true);assert.equal(wide.upper,null);
const one=boreWindow(a,[33,33,32.625,32.625]);
assert.equal(one.lower,one.upper);
console.log('PASS · reviewed hydraulic groups and fixed-rod Mode II inverse limits, §2.56.12');
