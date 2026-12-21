'use strict';
// Study 16. Independent SI checks of the rigid full-contact reference.
// All station forces are hypothetical in-service bolt tensions. Negative
// contact pressure is a contradiction of the model, not tensile capacity.
const assert=require('node:assert/strict');
const C=require('./contact.js');
const pi=Math.PI;
const shift=d=>[500,500-d,500-d,500,500+d,500+d];
const thrust=300*133.322387415*pi*.045**2;
const shape=Object.freeze({bore:76,od:96,gOD:90,width:4.75});
const x=Object.freeze({...shape,pcd:110,n:6,phi:0,mx:1.2,my:0,total:thrust,
  line:2400/(pi*85.25),forces:shift(0),U:0});
const run=v=>C.solve({...x,...v});
const reject=v=>assert.throws(()=>run(v),RangeError);
let checks=0,vertices=0;
const near=(a,b)=>{
  assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=2e-11*Math.max(1,Math.abs(b)),a+' vs '+b);
  checks++;
};
const {sin,cos}=Math;
const polar=a=>a*pi/180;

// Geometry and units. The fourth moment here is diametral, not polar.
const A=pi*(.04025**2-.038**2+.048**2-.045**2);
const I=pi*(.04025**4-.038**4+.048**4-.045**4)/4;
const R=.048,L=pi*.08525;
const g=C.budget(shape);
near(g.area,A*1e6); near(g.I,I*1e12); near(g.outer,R*1e3);
near(g.length,L*1e3); near(g.diameter,85.25); near(thrust,254.44811446367487);
const base=run({});
near(base.ratio,A*R/I/1e3);
near(base.span,1000*L/6);
near(base.equalThreshold,thrust+2400+1.2*A*R/I);
near(base.perBolt,452.4090635489345);
near(base.capacity,(3000-thrust-1.2*A*R/I)/(1000*L));
near(run({line:base.capacity}).min,0);
assert.equal(run({line:base.capacity}).contact,'Redistribution');
assert.equal(run({forces:Array(6).fill(base.perBolt)}).contact,'Redistribution');
assert.equal(run({forces:Array(6).fill(base.perBolt+.01)}).contact,'Positive reference');
assert.equal(run({total:-500,line:0,mx:0}).equalThreshold,0);

// At fixed total tension a transfer from +y to −y changes the first
// moment and the minimum pressure, even though the mean is unchanged.
const mean=(3000-thrust-2400)/A/1e6;
const firstZero=((3000-thrust-2400)*I/(R*A)-1.2)/(2*Math.sqrt(3)*.055);
near(firstZero,29.971385905704725);
for(const [d,minimum,maximum] of [[0,.199735186684713,.283682283907401],
  [25,.033130289506188,.450287181085926],[50,-.133474607672336,.61689207826445]]){
  const z=run({forces:shift(d)});
  near(z.sum,3000); near(z.ring,2400); near(z.mean,mean);
  near(z.lowAngle,90); near(z.worstDeg,90); near(z.lower,minimum);
  near(z.min,minimum); near(z.max,maximum);
  assert.equal(z.contact,d<firstZero?'Positive reference':'Redistribution');
  const M=1.2+2*Math.sqrt(3)*.055*d;
  for(const [angle,p,lo,hi] of z.curve){
    near(p,mean-R*M*sin(polar(angle))/I/1e6);
    near(lo,p); near(hi,p);
  }
}
assert.equal(run({forces:shift(firstZero)}).contact,'Redistribution');
assert.equal(run({forces:shift(firstZero-1e-6)}).contact,'Positive reference');
const risk=run({forces:shift(25),U:5});
near(risk.lower,-.007185550771352245);
assert.ok(risk.min>0&&risk.contact==='At risk');
assert.equal(run({forces:shift(25),U:4}).contact,'Positive reference');

// Angles are anticlockwise from +x, viewed from outside the selected face.
// For a positive applied Mx, first loss occurs at +y. A positive My instead
// unloads −x. Increasing one tension shifts the minimum opposite that bolt.
for(const [mx,my,angle] of [[1,0,90],[-1,0,270],[0,1,180],[0,-1,0],[1,1,135]]){
  const v=run({mx,my});
  near(v.lowAngle,angle);
  near(v.min,mean-R*Math.hypot(mx,my)/I/1e6);
}
const single=run({forces:[530,500,500,500,500,500],phi:-17,mx:0});
near(single.lowAngle,163);
near(run({forces:[500,530,500,500,500,500],phi:343,mx:0}).lowAngle,223);
const flat=run({mx:0,my:0});
assert.equal(flat.lowAngle,null); assert.equal(flat.worstDeg,null);
near(flat.min,mean); near(flat.max,mean);

// Independent oracle: enumerate all 2^n corners of the station force box.
// At each corner the outer-circle pressure is one sine + cosine and its
// minimum is analytical. The finite minimum over corners commutes with
// the minimum over angle. This bypasses the solver's sign-change arcs.
function corner(v,mask){
  let normal=-v.total-v.line*1000*L,tx=v.mx,ty=v.my;
  for(let j=0;j<v.n;j++){
    const a=polar(v.phi+360*j/v.n);
    const force=v.forces[j]+((mask>>j)&1?1:-1)*v.U;
    const arm=force*v.pcd/2000;
    normal+=force;
    tx-=arm*sin(a);
    ty+=arm*cos(a);
  }
  const offset=normal/A/1e6,gradient=R/I/1e6;
  return {
    min:offset-gradient*Math.hypot(tx,ty),
    at:deg=>offset+gradient*(ty*cos(polar(deg))-tx*sin(polar(deg)))
  };
}
function checkCorners(v){
  const z=C.solve(v);
  const all=Array.from({length:2**v.n},(_,i)=>corner(v,i));
  vertices+=all.length;
  near(z.lower,Math.min(...all.map(a=>a.min)));
  assert.ok(z.lower<=z.min+1e-12&&Number.isFinite(z.worstDeg)&&z.worstDeg>=0&&z.worstDeg<360);
  near(z.lower,Math.min(...all.map(a=>a.at(z.worstDeg))));
  for(const [deg,p,lo,hi] of z.curve){
    const points=all.map(a=>a.at(deg));
    near(lo,Math.min(...points));
    near(hi,Math.max(...points));
    near(p,(lo+hi)/2);
  }
}
for(const n of [3,4,5,6,7,8]){
  const forces=Array.from({length:n},(_,j)=>434+((j*17+3*n)%121));
  checkCorners({...x,n,forces,phi:-12.73*n,mx:.37*n,my:-1.73,U:11.3});
}
// Algebraic lever cases below and at the sign-change threshold.
// The small circles exercise a limit of the formula only.
for(const pcd of [20,2/base.ratio,2/base.ratio+1e-7,110]){
  checkCorners({...x,pcd,n:4,forces:[700,710,720,705],phi:51.5,U:13});
}
checkCorners({...x,mx:0,my:0,U:50});
checkCorners({...x,forces:shift(25),U:5});
checkCorners({...x,forces:[5,450,450,510,490,460],U:5,phi:371.25});

// Missing allowance stays unknown. Explicit zero means exact readings.
for(const U of [null,undefined]){
  const z=run({U});
  assert.equal(z.contact,'Uncertainty open');
  assert.equal(z.lower,null); assert.equal(z.worstDeg,null);
  assert.ok(z.curve.every(r=>r[2]===null&&r[3]===null));
  assert.equal(run({U,forces:shift(50)}).contact,'Redistribution');
}
assert.deepEqual(C.parse(' 5,0, 3.1e2\t+4.1 '),[5,0,310,4.1]);
assert.deepEqual(C.parse(' '),[]);
for(const bad of ['1,,2','1,2,','-1,1','0x22','1 2','1e309','1e-999','3 N','2\n1'])assert.throws(()=>C.parse(bad),RangeError);
for(const bad of [
  {bore:80.5},{bore:0},{od:90},{width:0},{width:7},{gOD:NaN},
  {pcd:0},{n:2},{n:361},{n:4.5},{phi:Infinity},{line:-1},{mx:null},{my:NaN},{total:undefined},
  {forces:Array(6)},{forces:[500,500,,500,500,500]},{forces:null},{forces:[]},{forces:[1,2,3,4,5]},{forces:[1,2,3,4,5,-1]},
  {forces:[1,2,3,4,5,Infinity]},{U:-1},{U:501},{U:NaN},{U:''},
  {forces:Array(6).fill(Number.MAX_VALUE)}
])reject(bad);
console.log('Study 16 • '+checks+' contact comparisons across '+vertices+' independent tension vertices plus angular, threshold and input guards passed.');
