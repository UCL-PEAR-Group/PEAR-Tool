'use strict';
const assert=require('node:assert/strict');
const {ring,demo,compare}=require('./flex17.js');
const near=(a,b,tol=2e-10)=>{assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=tol*Math.max(1,Math.abs(b)),a+' vs '+b);checks++;};
let checks=0;
for(const n of [4,6,8,12])for(const k of [.6,5/6,1])for(const r of [30,42.625,90]){
  const E=70000,nu=.30,G=E/(2+2*nu),A=125,I=420;
  const z=ring({at:()=>({A,I}),breaks:[0,5,107,360]},n,-20,r,E,nu,k),L=z.L;
  near(L,2*Math.PI*r/n);
  for(const row of z.rows){
    for(const [b,h] of [[row.pinned,120],[row.fixed,720]]){
      near(b.bending,1000*L**4/(h*E*I));
      near(b.shear,1000*L**2/(12*k*G*A));
      near(b.leftN,L/2);near(b.rightN,L/2);
    }
    near(row.fixed.left,-L*L/12);near(row.fixed.right,-L*L/12);
  }
}
const sample=compare(demo);
near(sample.landGap,1); near(sample.grooveGap,3.25);near(sample.bossGap,.25);
near(sample.bossVolume,.3*Math.PI);
const mirrored=compare({...demo,portDeg:150,phi:180});
const spun=compare({...demo,portDeg:413,phi:23});
const soft=compare({...demo,E:35000});
for(const [i,z] of sample.rows.entries()){
  assert.ok(z.pinned.mean>=z.fixed.mean);
  for(const k of ['fixed','pinned']){
    near(z[k].mean,mirrored.rows[i][k].mean);
    near(z[k].mean,spun.rows[i][k].mean);
    near(2*z[k].mean,soft.rows[i][k].mean);
    near(z[k].mean,Math.max(...z.rows.map(r=>r[k].mean)));
    for(const [j,bay] of z.rows.entries()){
      const m=bay[k];
      near(m.leftN+m.rightN,z.L);
      near(m.leftN*z.L-z.L**2/2,m.right-m.left);
      near(m.mean,m.bending+m.shear);
      near(m.mean,z.rows[(j+z.n/2)%z.n][k].mean);
      const ref=mirrored.rows[i].rows[z.n-1-j][k];
      near(m.left,ref.right);near(m.right,ref.left);
    }
  }
}
for(const key of ['pinned','fixed']){
  const target=sample.rows[3][key].mean,v=sample.equivalent[key];
  assert.ok(v>demo.t&&v<2*demo.t);
  assert.ok(compare({...demo,thick:v}).rows[4][key].mean<=target);
  assert.ok(compare({...demo,thick:v-1e-5}).rows[4][key].mean>target);
  near(v,soft.equivalent[key]);
}
const at30=sample.rotation[2],base=sample.rows[2];
assert.ok(at30.pinned.mean<base.pinned.mean&&at30.fixed.mean>base.fixed.mean);
assert.ok(sample.rows[6].Z<base.Z&&sample.rows[6].I>base.I);
for(const k of Object.keys(demo))for(const v of [null,undefined,'1',NaN])assert.throws(()=>compare({...demo,[k]:v}),RangeError);
for(const changes of [{nu:.5},{nu:-1},{thick:7},{k:0},{k:1.1},{pcd:109},{plate:110},{bore:74},{rise:0},{E:0},{od:89},{cut:8}])
  assert.throws(()=>compare({...demo,...changes}),RangeError);
// Optional cross-check against flex_check.py output. Require every pitch.
if(process.argv[2]){
  const data=require('fs').readFileSync(process.argv[2],'utf8').trim().split(/\r?\n/);
  const labels=data.shift().split(','),seen=new Set();
  for(const line of data){
    const values=line.split(','),v=Object.fromEntries(labels.map((k,i)=>[k,values[i]]));
    const row=sample.rows.find(r=>r.key===v.design&&r.n===+v.n).rows[v.pitch-1];
    seen.add([v.design,v.n,v.pitch].join('-'));
    for(const k of ['fixed','pinned']){
      near(row[k].mean,+v[k+'_um']);
      near(row[k].shear,+v[k+'_shear_um']);
    }
    near(row.fixed.left,+v.Ml_Nmm,1e-8);near(row.fixed.right,+v.Mr_Nmm,1e-8);
  }
  assert.equal(seen.size,70);
  console.log('Verified all 70 pitch records against Python.');
}
console.log('Study 17 · '+checks+' flexibility comparisons plus symmetry, stiffness, conservation and input checks passed.');
