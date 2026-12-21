'use strict';
const assert=require('node:assert/strict');
const {solve,at}=require('./clock.js');
const pattern=require('./pattern.js');
const deg=Math.PI/180;
const port=(a,r=26,d=22,gap=1)=>({x:r*Math.cos(a*deg),y:r*Math.sin(a*deg),d,gap});
const pair=a=>[port(a),port(a+180)];
const base={n:6,pcd:110,tool:16,cap:pair(30),rear:pair(30)};
const dist=(angle,r=26)=>Math.hypot(55-r*Math.cos(angle*deg),r*Math.sin(angle*deg));
let checks=0;
function near(a,b) {
  checks++;
  assert.ok(Number.isFinite(a)&&Math.abs(a-b)<1e-9,a+' vs '+b);
}
function expect(input,phi,margin) {
  const c={...base,...input};
  const s=solve(c);
  near(s.step,360/c.n);
  near(s.phi,phi);
  near(s.rearPhi,180-phi);
  near(s.margin,margin);
  near(at(c,s.phi),margin);
  near(Math.min(s.capMargin,s.rearMargin),margin);
  assert.ok(s.phi>=0 && s.phi<s.step);
  assert.equal(s.contact,margin===0);
  return s;
}

// Study 15 opposed Ø22 service envelopes and 1 mm gap at r=26 mm.
// Using the same angle on both exterior views would miss the reflection.
expect({},0,14.988102909081896);
near(at(base,30),9);
near(at(base,-30),9);
expect({cap:pair(0),rear:pair(0)},30,dist(30)-20);
expect({cap:pair(20),rear:pair(20)},0,dist(20)-20);
expect({cap:pair(20),rear:pair(160)},50,dist(30)-20);
expect({cap:pair(0)},15,10.634166168075552);
near(at({...base,cap:pair(0)},45),10.634166168075552);
expect({n:5},18,dist(12)-20); // folded centres 6°, 30°, 42°, 66°
expect({n:5,cap:pair(30).reverse(),rear:pair(30).reverse()},18,dist(12)-20);
expect({cap:pair(-6),rear:pair(2)},26,dist(28)-20);
expect({cap:pair(29),rear:pair(31)},59,dist(30)-20);
expect({cap:pair(30.25),rear:pair(29.75)},0.25,dist(30)-20);

// Unequal radius and diameter. Build the envelopes so the rising and
// falling clearances meet at 10° and 50° with exactly 5 mm left.
const u={cap:[port(0,26,22,dist(10)-24)],rear:[port(150,29,18,dist(20,29)-22)]};
expect(u,10,5);
near(at({...base,...u},50),5);

// A fixed centre may set every margin, or clip a range of optimal phases.
// In the latter case choose the beginning of the plateau rather than its middle.
expect({cap:[port(0,0,80,1)],rear:[port(0,0,72,1)]},0,6);
expect({cap:[port(0,0,92,1)]},0,0);
expect({cap:[port(0,0,96,1)]},0,-2);
const plateau=dist(16)-20;
expect({cap:[port(0)],rear:[port(0,0,2*(55-8-1-plateau))]},16,plateau);
const tangent={cap:[port(0,26,22,dist(30)-19)],rear:[port(0,0)]};
expect(tangent,30,0);
expect({...tangent,tool:16.02},30,-0.01);
expect({...tangent,tool:15.98},30,0.01);
expect({cap:[port(0,55)],rear:[port(0,0)]},30,dist(30,55)-20);
near(at({...base,cap:[port(0,55)]},0),-20);

// Independent direct Cartesian checks using the Study 15 station coordinates.
// Include odd counts, negative angles, wraps and non-identical face data.
const face={p:0,external:0,mx:0,my:0,seal:90,rod:0,inner:96,hole:5.5,plate:124,web:3};
for (const n of [3,4,5,6,7,12,23,360]) {
  const cfg={...base,n,cap:[port(21,43,30,1.5),port(-50,25)],rear:[port(15,40,20),port(262,41,26,2)]};
  const s=solve(cfg);
  for (const phi of [s.phi,0,5.5,-51,355,792,360/n]) {
    const front=pattern.solve({...cfg,...face,phi,ports:cfg.cap});
    const back=pattern.solve({...cfg,...face,phi:180-phi,ports:cfg.rear});
    const v=Math.min(front.toolGap,back.toolGap);
    near(at(cfg,phi),v);
    near(at(cfg,phi+360/n),v);
    assert.ok(v<=s.margin+1e-9);
    if (phi===s.phi) {
      near(s.capMargin,front.toolGap);
      near(s.rearMargin,back.toolGap);
    }
  }
}
for (const invalid of [{cap:[]},{rear:[]},{n:2},{n:3.5},{n:361},{tool:0},{pcd:-10},{pcd:'110'},
    {cap:[{x:1,y:0,d:16}]},{rear:[port(0,0,10,-1)]},{rear:[null]},{cap:undefined},
    {cap:[port(0,0,0)]},{cap:[port(0,NaN)]},{tool:Infinity}]) {
  assert.throws(()=>solve({...base,...invalid}),RangeError);
  assert.throws(()=>at({...base,...invalid},0),RangeError);
}
assert.throws(()=>at(base,null),RangeError);
assert.throws(()=>at(base,Infinity),RangeError);
console.log('Study 16 · '+checks+' common clocking comparisons plus wrap, tangency, reflection and input guards passed.');
