const assert=require('node:assert/strict');
const R=require('./radial.js'),O=require('./obstacles.js');
const layer={name:'Wet',R:null,g:null,bi:4,bo:4,ei:0,eo:0,wi:0,wo:0,s:0};
const rows=[layer],r=R.solve(rows,44);
const bolt={name:'A',layer:0,x:8,y:0,d:4,gap:0};
const run=(obs=[],phi=0)=>O.solve(rows,r,obs,phi);
let checks=0;
function near(a,b,eps=1e-10){
  checks++;assert.ok(Number.isFinite(a)&&Math.abs(a-b)<eps,a+' vs '+b);
}
function bands(list,target){
  assert.equal(list.length,target.length);
  list.forEach(([l,h],i)=>{near(l,target[i][0]);near(h,target[i][1]);});
}
function savedWitness(g,layers,rad,obstacles){
  assert.equal(g.fit,true);
  const t=O.check(layers,rad,obstacles,g.witness);
  assert.equal(t.fit,true);near(t.reserve,g.witness.reserve);
  assert.ok(g.allowedI.some(([a,b])=>g.witness.ri>=a-1e-10&&g.witness.ri<=b+1e-10));
  assert.ok(g.allowedO.some(([a,b])=>g.witness.ro>=a-1e-10&&g.witness.ro<=b+1e-10));
}
let z=run();
assert.equal(z.fit,true);bands(z.allowedI,[[0,20]]);bands(z.allowedO,[[0,20]]);
near(z.witness.reserve,r.witness.reserve);near(z.witness.ri,r.witness.ri);
assert.equal(O.check(rows,r,[],z.witness).obstacleMargin,null);
z=run([bolt]);savedWitness(z,rows,r,[bolt]);
bands(z.allowedI,[[0,4],[12,20]]);bands(z.allowedO,[[0,20]]);near(z.witness.reserve,4);
const fixed={ri:4,ro:5,phi:0};
let f=O.check(rows,r,[bolt],fixed);
assert.equal(f.fit,true);near(f.obstacleMargin,0);near(f.reserve,0);
f=O.check(rows,r,[bolt],{...fixed,ri:4.000001});
assert.equal(f.fit,false);assert.equal(f.limiting,'Inlet vs obstacle 1');near(f.reserve,-.000001);
f=O.check(rows,r,[bolt],{...fixed,ri:10,theta:0,ro:2});
assert.equal(f.fit,false);near(f.distance,8);
f=O.check(rows,r,[],{...fixed,theta:90,ro:3});
assert.equal(f.fit,true);near(f.distance,5);
assert.equal(O.check(rows,r,[],{...fixed,theta:0}).fit,false);
f=O.check(rows,r,[{...bolt,x:0,y:8}],{...fixed,theta:90,ro:8});
assert.equal(f.fit,false);assert.equal(f.limiting,'Outlet vs obstacle 1');near(f.reserve,-4);
// A disc tangent to the ray removes no radii. A 3–4–5 triangle cuts out (4,12).
bands(run([{...bolt,y:4}]).allowedI,[[0,20]]);
bands(run([{...bolt,y:3,gap:1}]).allowedI,[[0,4],[12,20]]);
bands(run([{...bolt,y:3,d:6}]).allowedI,[[0,4],[12,20]]);
bands(run([{...bolt,y:4.1}]).allowedI,[[0,20]]);
// Adjacent open exclusions preserve their shared tangent. A point can be the only solution.
const double=[bolt,{...bolt,x:16}];
z=run(double);bands(z.allowedI,[[0,4],[12,12],[20,20]]);near(z.witness.reserve,2);
bands(run(double.slice().reverse()).allowedI,z.allowedI);
bands(run([bolt,{...bolt,x:12}]).allowedI,[[0,4],[16,20]]);
bands(run([bolt,bolt]).allowedI,[[0,4],[12,20]]);
const point=[{...bolt,x:4,d:12},{...bolt,x:18,d:8}];
z=run(point);bands(z.allowedI,[[12,12]]);near(z.witness.reserve,0);savedWitness(z,rows,r,point);
assert.equal(run([{...point[0],gap:.00001},point[1]]).fit,false);
assert.equal(run([{...bolt,x:10,d:20}]).witness,null);
bands(run([{...bolt,x:10,d:16}]).allowedI,[[0,0],[20,20]]);
bands(run([{...bolt,x:4,y:3,gap:1}]).allowedI,[[0,0],[8,20]]);
bands(run([{...bolt,x:0}]).allowedI,[[4,20]]);
bands(run([{...bolt,x:0}]).allowedO,[[4,20]]);
// A larger angle can remove an interference, without making claims about other orientations.
bands(run([bolt],90).allowedI,[[0,20]]);
bands(run([bolt],180).allowedO,[[0,4],[12,20]]);
bands(run([bolt],-180).allowedO,[[0,4],[12,20]]);
bands(run([bolt],360).allowedI,[[0,4],[12,20]]);
for(const phi of [0,17,45,-47,90,108,180,240,270,300,359]){
  const t=phi*Math.PI/180;
  const angled=[{...bolt,x:8*Math.cos(t)-3*Math.sin(t),y:8*Math.sin(t)+3*Math.cos(t),gap:1}];
  z=run(angled,phi);bands(z.allowedI,[[0,4],[12,20]]);savedWitness(z,rows,r,angled);
  near(z.witness.reserve,64/17); // (12−reserve)² + 9 = (5+reserve)²
}
// Each obstacle uses port envelopes at its own depth. P=31 means all radii below 11 are ruled out.
const layers=[layer,{...layer,name:'Outside',R:25,bi:10,bo:8,eo:1,s:22}],r2=R.solve(layers,44);
near(r2.P,31);
bands(O.solve(layers,r2,[bolt],0).allowedI,[[12,20]]);
bands(O.solve(layers,r2,[{...bolt,layer:1}],0).allowedI,[[15,20]]);
bands(O.solve(layers,r2,[{...bolt,layer:1}],180).allowedO,[[14,20]]);
const cut=[{...bolt,x:20}];
z=O.solve(layers,r2,cut,0);bands(z.allowedI,[[11,16]]);bands(z.allowedO,[[15,20]]);
near(z.witness.reserve,5/3);savedWitness(z,layers,r2,cut);
assert.equal(O.check(layers,r2,cut,{ri:11,ro:15,phi:0}).fit,false);
assert.equal(O.solve(layers,r2,[...cut,{...bolt,x:-20,gap:2}],0).fit,false);
assert.equal(O.solve(rows,R.solve(rows,7),[],0).fit,false);
assert.equal(O.solve(rows,R.solve(rows),[],0).fit,null);
assert.equal(O.check(rows,R.solve(rows),[],fixed),null);
assert.throws(()=>run([bolt],null),RangeError);
for(const bad of [{layer:-1},{layer:.5},{layer:1},{x:NaN},{x:null},{d:0},{gap:-1},{gap:undefined},{name:''}])
  assert.throws(()=>run([{...bolt,...bad}]),RangeError);
for(const bad of [{ri:null},{ro:-1},{phi:Infinity},{theta:361}]){
  assert.throws(()=>O.check(rows,r,[bolt],{...fixed,...bad}),RangeError);
}
console.log('Study 14 · '+checks+' distance and interval comparisons plus contact, orientation, pair and missing-input guards passed.');
