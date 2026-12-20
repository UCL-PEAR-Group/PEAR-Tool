'use strict';
const assert=require('node:assert/strict');
const {link,ids,evaluate}=require('./motion.js');
const {solve}=require('./opening.js');
const {demand}=require('./duty.js');
const pi=Math.PI;
function near(a,b){assert(Number.isFinite(a)&&Math.abs(a-b)<1e-9*Math.max(1,Math.abs(b)),a+' vs '+b);}
const inputs=[
  [[12,20],1,pi*6*(Math.sqrt(117)-100/Math.sqrt(117))],
  [[20,30],2,pi*(20-Math.sqrt(3)/2)],
  [[24],3,72*pi],
  [[20,12],10,240*pi*Math.sin(pi/18)],
  [[20,0,0],30,100],
  [[8,20,.4],2,48],
  [[14],2,28],
  [[20,6,5],1,20*pi],
  [[228],25,57],
  [[12,10],1,12*pi],
  [[12],5,95*pi/4],
  [[120,0,30],44,44]
];
for(const [i,[p,x,g]] of inputs.entries()){
  const id=ids[i],m=link(id,p),j={p,x,C:.75,F:999,need:g*.75};
  near(m.area(x),g);near(m.inverse(g),x);
  const a=evaluate(id,j);
  near(a.geometric,g);near(a.effective,g*.75);near(a.coordinate,x);
  near(a.residual,0);assert.equal(a.excluded,i===11);
  assert.equal(evaluate(id,{...j,F:g/2}).coordinate,null);
  assert.equal(evaluate(id,{...j,stop:x*.9}).coordinate,null);
  near(evaluate(id,{...j,x:0}).geometric,0);
  for(const missing of ['C','F','need']){
    const v=evaluate(id,{...j,[missing]:null});
    assert.equal(v.coordinate,null);assert.equal(v.residual,null);
  }
  for(const t of [1e-5,.2,.6,.95]){
    const g1=g*t;near(m.area(m.inverse(g1)),g1);
  }
  assert.equal(link(id,[]),null);
}
assert.equal(link('M01',[10,10]),null);
assert.equal(link('M02',[12,90]),null);
assert.equal(link('M04',[20,9]),null);
assert.equal(link('M05',[20,20,10]),null);
assert.equal(link('M06',[1,2,2]),null);
assert.equal(link('M08',[20,2.5,3]),null);
assert.equal(link('M12',[20,1,100]),null);
const evalAt=(id,p,x,need=1)=>evaluate(id,{p,x,C:1,F:1000,need});
near(evalAt('M03',[12],20).geometric,36*pi);
near(evalAt('M05',[20,0,90],90).geometric,100*pi);
near(evalAt('M05',[20,0,90],1,10).coordinate,0);
const rib=link('M05',[20,10,0]);
near(rib.area(30),100*(Math.sqrt(3)/2-pi/6));
near(rib.area(90),100*(pi/3-Math.sqrt(3)/4));
near(rib.inverse(rib.area(30)),30);
near(evalAt('M08',[20,3,2],5).geometric,3*pi);
near(evalAt('M10',[20,6],5).geometric,9*pi);
near(evalAt('M11',[8],8).geometric,16*pi);
assert.equal(evalAt('M11',[8],9).geometric,null);
assert.equal(evalAt('M09',[100],101).geometric,null);
assert.equal(evalAt('M12',[80,10,23],12).overlap,true);
near(evalAt('M12',[0,0,20],12).geometric,0);
// Study 08's Mode I example and an independent, hypothetical flat disc.
const row=demand({mode:0,q:5,h:70,b:0,s:.4}).rows[1];
const x=solve(row,{rho:1051,B:1}).points[1];
const v=evaluate('M03',{p:[24],x:3.5,C:.8,F:400,need:x.need});
near(x.q,500/27);
near(v.coordinate,223.73882344986964/(.8*pi*24));
near(v.effective,.8*84*pi);
assert(v.residual<0);console.log('Study 09 • forward and inverse geometry for 12 mechanisms, bounds and Study 08 link passed.');
