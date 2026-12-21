'use strict';
const assert=require('node:assert/strict');
const {solve}=require('./radial.js');
const wet={name:'Wet opening',R:null,g:null,bi:12,bo:12,ei:1,eo:1,wi:0,wo:0,s:2};
const close=(a,b)=>assert.ok(Number.isFinite(a)&&Math.abs(a-b)<1e-10,a+' vs '+b);

// F2.697 on one depth. With no central feature, pair clearance controls.
const single=solve([wet],28);
assert.equal(single.Dmin,28);
assert.equal(single.Li,0);
assert.equal(single.P,14);
assert.equal(single.fit,true);
assert.equal(single.Hi,null);
assert.equal(single.marginPair,0);
assert.equal(single.witness.reserve,0);
assert.deepEqual(single.governing,['Bore pair separation']);
assert.equal(solve([wet],27.99).fit,false);
assert.equal(solve([wet]).fit,null);
assert.equal(solve([wet]).Ui,null);
assert.equal(solve([wet]).Dmin,28);
const roomy=solve([wet],40);
assert.deepEqual(roomy.witness,{ri:9,ro:9,theta:180,reserve:4});
assert.equal(solve([wet],40,roomy.witness).fixed.marginPair,4);

// Reproduce §2.56.18's two intervals. Each depth alone works at 50 mm.
const A={...wet,g:10,wi:2,wo:2};
const B={...wet,name:'Outer recess',R:33,g:16,bi:16,bo:16,wi:3,wo:3,ei:2,eo:2};
const combined=solve([A,B],50);
assert.deepEqual(combined.depths.map(r=>[r.Li,r.Ui]),[[13,18],[19,23]]);
for(const row of [A,B])assert.ok(solve([row],50).fit);
assert.equal(combined.fit,false);
assert.equal(combined.witness,null);
assert.equal(combined.Dmin,52);
assert.equal(combined.marginI,-1);
assert.equal(combined.marginO,-1);
assert.deepEqual(combined.governing,['Inlet radial fit','Outlet radial fit']);
assert.ok(solve([A,B],52).fit);
assert.deepEqual(solve([A,B],52).witness,{ri:19,ro:19,theta:180,reserve:0});

// The two mixed bounds can govern independently. Opposed centres maximise distance.
const pair={...wet,ei:0,eo:0,s:8};
const cap={...wet,name:'Access',R:25,bi:6,bo:6,ei:0,eo:16};
const rear={...cap,ei:16,eo:0};
const cases=[
  [[wet],28,'Bore pair separation'],
  [[{...wet,g:4,wi:3}],36,'Inlet radial fit'],
  [[{...wet,g:4,wo:3}],36,'Outlet radial fit'],
  [[pair,cap],40,'Bore inlet and fixed outlet'],
  [[pair,rear],40,'Bore outlet and fixed inlet'],
  [[{...wet,g:0,wi:4}],34,'Inlet radial fit'],
  [[{...wet,bi:11.3,bo:9.5,ei:.75,eo:.8,s:.8}],23.15,'Bore pair separation']
];
for(const [rows,id,label] of cases) {
  const basis=solve(rows);
  close(basis.Dmin,id);
  assert.deepEqual(basis.governing,[label]);
  const boundary=basis.Dmin;
  for(const d of [boundary-1e-6,boundary,boundary+1e-6,boundary+10]){
    const r=solve(rows,d);
    assert.equal(r.fit,d>=boundary);
    if(!r.fit)continue;
    const {ri,ro,reserve}=r.witness;
    const w=solve(rows,d,r.witness).fixed;
    assert.equal(w.fit,true);
    close(Math.min(w.marginI,w.marginO,w.marginPair),reserve);
    // Check the original dimensions directly at every depth.
    for(const {R,g,bi,bo,ei,eo,wi,wo,s} of rows){
      const rad=R??d/2;
      assert.ok(ri+bi/2+ei+reserve<=rad+1e-10);
      assert.ok(ro+bo/2+eo+reserve<=rad+1e-10);
      assert.ok(ri+ro+1e-10>=(bi+bo)/2+s+reserve);
      if(g===null)continue;
      assert.ok(ri>=bi/2+g/2+wi+reserve-1e-10);
      assert.ok(ro>=bo/2+g/2+wo+reserve-1e-10);
    }
  }
}

// Fixed constraints survive arbitrary bore growth. No bore row implies no ID bound.
const impossible={...wet,R:15,bi:16,bo:16,s:0};
assert.deepEqual(solve([wet,impossible],200).hard,['Fixed pair separation']);
assert.equal(solve([wet,impossible],200).Dmin,null);
assert.equal(solve([wet,impossible],200).fit,false);
const conflict=solve([A,cap],200);
assert.deepEqual(conflict.hard,['Fixed outlet radius']);
assert.equal(conflict.Dmin,null);
assert.equal(solve([cap]).Dmin,0);
assert.equal(solve([cap]).mi,null);
assert.equal(solve([cap],1).Uo,6);
assert.equal(solve([cap],1).fit,true);
assert.equal(solve([cap],1).depths[0].Ui,22);

// Candidate centres are checked separately, including non-opposed configurations.
for(const theta of [0,90,180,270,360]){
  const f=solve([wet],40,{ri:9,ro:9,theta});
  close(f.fixed.distance,theta===180?18:theta%360===0?0:Math.sqrt(162));
  assert.equal(f.fixed.fit,theta===180);
  assert.equal(f.fit,true);
}
assert.equal(solve([wet],40,{ri:14,ro:10,theta:180}).fixed.marginI,-1);
assert.equal(solve([wet],40,{ri:14,ro:10,theta:180}).fixed.fit,false);
assert.equal(solve([wet],40,{ri:13,ro:1,theta:180}).fixed.fit,true);
assert.equal(solve([wet],40,{ri:12,ro:2,theta:0}).fixed.distance,10);
assert.equal(solve([A],50,{ri:12,ro:16,theta:180}).fixed.marginI,-1);
assert.equal(solve([wet],40,{ri:10,ro:10,theta:90}).fixed.fit,true);

for (const patch of [{name:''},{R:undefined},{g:undefined},{s:null},{ei:-1},{bo:0},{bi:'2'},{R:NaN},
    {R:-1},{wi:Infinity},{g:-2},{wo:null},{eo:undefined},{bi:Number.MAX_VALUE,bo:Number.MAX_VALUE}])
  assert.throws(()=>solve([{...wet,...patch}]),RangeError);
for (const bad of [0,-1,NaN,'40',Infinity])assert.throws(()=>solve([wet],bad),RangeError);
for (const rows of [[],null,[null],new Array(2)])assert.throws(()=>solve(rows),RangeError);
for (const patch of [{ri:null},{ro:undefined},{theta:361},{theta:-1},{theta:NaN}])
  assert.throws(()=>solve([wet],40,{ri:5,ro:6,theta:180,...patch}),RangeError);
console.log('Study 14 · five bore bounds, depth intersections, fixed obstructions, witness and proposed centres passed.');
