'use strict';
const assert=require('node:assert/strict');
const L=require('./land22.js'),C=require('./contact.js');
const pi=Math.PI;
const base=Object.freeze({bore:76,od:96,gOD:90,width:4.75,n:6,phi:0,pcd:110,
  forces:Array(6).fill(500),total:250,mx:0,my:0,line:2400/(85.25*pi),U:0});
const run=x=>L.solve({...base,...x});
let count=0;
const near=(a,b,atol=2e-9)=>{
  assert(Number.isFinite(a)&&Math.abs(a-b)<=atol+Math.abs(b)*2e-12,a+' vs '+b);
  count++;
};
const area=pi*(40.25**2-38**2+48**2-45**2);
const I=pi*(40.25**4-38**4+48**4-45**4)/4;
const m=350/area;
const flat=run({});
assert.deepEqual(flat.contact,C.solve(base));
assert(flat.valid&&flat.robust);
for(const [j,z] of flat.sectors.entries()){
  assert.equal(z.i,j+1);
  near(z.angle,60*j);near(z.start,(330+60*j)%360);near(z.end,30+60*j);
  near(z.area,area/6);near(z.R,350/6);near(z.mean,m);near(z.min,m);
  near(z.inner.R,m*pi*(40.25**2-38**2)/6);near(z.outer.R,m*pi*(48**2-45**2)/6);
  near(z.lower,z.R);assert.equal(z.minAngle,null);assert.equal(z.minRadius,null);
}
for(const U of [null,undefined]){
  const z=run({U});
  assert.equal(z.robust,null);
  for(const v of z.sectors)for(const w of [v,v.inner,v.outer])assert.equal(w.lower,null);
}
// Independent Cartesian integrals over first-quadrant annular sectors.
// u = p0 + ax + by. Mixed moment ∫xy dA = (ro^4 − ri^4)/8.
const a=1100/I,b=-1700/I;
const quarter=run({n:4,phi:45,forces:[750,750,750,750],mx:1.7,my:1.1});
const first=quarter.sectors[0];
near(first.start,0);near(first.end,90);
for(const [lo,hi,z] of [[38,40.25,first.inner],[45,48,first.outer]]){
  const A=pi*(hi**2-lo**2)/4,Q=(hi**3-lo**3)/3,D=hi**4-lo**4;
  near(z.area,A);near(z.R,m*A+(a+b)*Q);near(z.mean,m+(a+b)*Q/A);
  near(z.X,m*Q+a*pi*D/16+b*D/8);near(z.Y,m*Q+b*pi*D/16+a*D/8);
  near(z.min,m+b*hi);near(z.minAngle,90);near(z.minRadius,hi);
}
near(quarter.totals.X,1100);near(quarter.totals.Y,-1700);near(quarter.totals.R,350);
near(first.min,m+b*48);near(first.minAngle,90);
// On the positive side of the pressure plane, the smallest radial edge
// can set the local minimum. On the opposite side it is the outer edge.
const tilted=run({phi:-720,my:2});
near(tilted.sectors[0].min,m+38*2000/I*Math.cos(pi/6));
near(tilted.sectors[0].minRadius,38);near(tilted.sectors[0].outer.minRadius,45);
near(tilted.sectors[3].min,m-48*2000/I);near(tilted.sectors[3].minAngle,180);
const crossing=run({phi:361,my:-1,mx:-.1});
near(crossing.sectors[0].minAngle,360-Math.atan(.1)*180/pi);
near(crossing.sectors[0].min,crossing.contact.min);
// Reconstructed reactions must leave the same axial and moment balance
// at arbitrary local clockings and with unequal in-service bolt forces.
for(const [n,phi] of [[3,-722.5],[5,71],[8,-7],[17,914.29],[360,1.15]]){
  const forces=Array.from({length:n},(_,j)=>500+3*j%23);
  const z=run({n,phi,forces,mx:1.3,my:-2.4,total:-55});
  let R=55-2400,X=-2400,Y=-1300;
  for(const [j,q] of z.sectors.entries()){
    for(const k of ['area','R','X','Y'])near(q[k],q.inner[k]+q.outer[k]);
    near(q.mean,q.R/q.area);
    near(q.min,Math.min(q.inner.min,q.outer.min));
    const th=pi*(phi/180+2*j/n);
    R+=forces[j];X+=55*forces[j]*Math.cos(th);Y+=55*forces[j]*Math.sin(th);
  }
  near(z.totals.R,R);near(z.totals.X,X,5e-8);near(z.totals.Y,Y,5e-8);
  near(Math.min(...z.sectors.map(q=>q.min)),z.contact.min);
  near(z.residual.R,0);near(z.residual.X,0,5e-8);near(z.residual.Y,0,5e-8);
}
// Enumerate every sign vertex of a small tension box to check exact
// integrated force bounds, including opposing signs on inner/outer bands.
for(const n of [3,5,6]){
  const v={n,forces:Array.from({length:n},(_,j)=>1000+7*j),phi:11.5,U:4,mx:-.2,my:.3};
  const z=run(v);
  const vertices=Array.from({length:2**n},(_,k)=>run({...v,U:0,
    forces:v.forces.map((f,i)=>f+((k>>i)&1?1:-1)*v.U)}).sectors);
  for(const [i,q] of z.sectors.entries()){
    near(q.lower,Math.min(...vertices.map(r=>r[i].R)));
    for(const k of ['inner','outer'])near(q[k].lower,Math.min(...vertices.map(r=>r[i][k].R)));
    if(n===3)assert(q.lower>q.inner.lower+q.outer.lower+1e-4);
  }
}
// Nominal lift, incipient lift and loss under uncertainty must be distinct.
const off=run({forces:[500,450,450,500,550,550],mx:1.2});
assert(!off.valid&&!off.robust&&off.sectors.some(q=>q.min<0));
const incipient=run({total:600});
assert(!incipient.valid&&!incipient.robust);
const risk=run({total:300*133.322387415*pi*.045**2,forces:[500,475,475,500,525,525],mx:1.2,U:5});
assert(risk.valid&&!risk.robust);
assert.throws(()=>run({forces:[1,2]}),RangeError);
assert.throws(()=>run({bore:81}),RangeError);
assert.throws(()=>run({U:501}),RangeError);
console.log('Study 22 · '+count+' sector identities, uncertainty extrema and contact guards passed.');
