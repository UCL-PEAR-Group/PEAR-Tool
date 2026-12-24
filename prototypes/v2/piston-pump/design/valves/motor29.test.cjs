const assert=require('node:assert/strict');
const M=require('./motor29'),V=require('./drive'),A=require('./actuator28'),B=require('./barrel26'),E=require('./envelope24');
const x={...E.example(),cc:5,cr:6,ic:0,ir:0},p=M.demo;
const near=(a,b,t=1e-8)=>assert.ok(Math.abs(a-b)<=t*Math.max(1,Math.abs(b)),a+' vs '+b);
function rows(kind,pairs,D=80,s=.4){
 const law=A.profile(kind);
 return B.size(x,D,B.read(pairs)).events.filter(e=>e.mode==='II').map(e=>({...e,...A.demand(law,e,s),D,rod:8,b:law.b}));
}
// Direct-drive regression to the original signed event model.
const screw=rows('screw','7,70',60)[0],ds=M.data('screw',screw,p);
for(let j=0;j<6;j++){
 const back=j>2,u=[(3-Math.sqrt(3))/6,.5,(3+Math.sqrt(3))/6][j%3];
 const v=V.solve(V.sample,V.example,V.trial(j),j);
 const state=M.terms(ds,u,back),z=M.electrical(state,1,.09);
 near(state.hyd,v.hyd);near(z.M,v.torque);near(z.U,v.voltage);near(z.I,v.current);
 near(z.P,v.power);near(z.terminal,v.electric);
}
near(M.Ke*1600*2*Math.PI/60+1.3*M.R,26.62);
const disc=rows('disc','5,70')[0],dd=M.data('disc',disc,p);
for(const d of [dd,ds])for(const g of [1,5])for(const back of [true,false]){
 const T=back?d.row.t2:d.row.t1;
 for(const u of [.07,.15,.25,.5,.7,.88,.99]){
   const dt=1e-6;
   const m=M.terms(d,u,back),e=M.electrical(m,g,.098);
   const left=M.electrical(M.terms(d,u-dt,back),g,.098);
   const right=M.electrical(M.terms(d,u+dt,back),g,.098);
   near(e.di,(right.I-left.I)/(2*dt*T),5e-7);
   near(e.P,m.A*m.omega+M.Jm*g*g*m.alpha*m.omega);
   near(e.U,e.I*M.R+e.speed*M.Ke+M.L*e.di);
 }
}
const test=(kind,lines,params=p,n=64)=>M.screen(kind,rows(kind,lines),params,n);
const mid=test('disc','5,70',p,512);
near(mid.cases[0].I,5.458002,5e-6);near(mid.cases[0].U,43.649246,6e-6);
near(mid.cases[1].I,5.012451,5e-6);near(mid.cases[1].U,40.173861,6e-6);
assert.ok(mid.blocked&&!mid.conflict);
near(mid.lo,3.63867,.00002);near(mid.hi,16.3423995,.00001);
const geared=test('disc','5,70',{...p,ratio:5},512);
assert.ok(!geared.blocked);near(geared.cases[0].I,1.091600,6e-6);
near(geared.cases[0].U,13.893631,6e-6);
for(const g of [mid.lo,mid.hi,mid.best.ratio]){
 const z=test('disc','5,70',{...p,ratio:g},512);
 assert.ok(!z.blocked);assert.ok(z.cases[0].I>=mid.best.current-1e-8);
}
assert.ok(test('disc','5,70',{...p,ratio:mid.lo*.999},512).blocked);
assert.ok(test('disc','5,70',{...p,ratio:mid.hi*1.001},512).blocked);
const set='5,70\n7,50\n2,180';
const fast=test('disc',set);
assert.ok(fast.conflict&&fast.best===null);
const direct=test('screw',set);
assert.ok(direct.conflict&&direct.cases[0].I>1.5&&direct.cases[1].I<1.5);
const early=M.terms(M.data('disc',rows('disc','2,180')[0],p),disc.b/2);
near(2*Math.sqrt(early.A*early.B),.22274912);
assert.ok(2*Math.sqrt(early.A*early.B)>p.limitI*.098);
for(const k of ['screw','disc'])for(const duty of ['5,70','7,50','2,180']){
 const coarse=test(k,duty),fine=test(k,duty,p,1024);
 for(const i of [0,1])for(const key of ['I','U']){
   near(coarse.cases[i][key],fine.cases[i][key],.001);
 }
}
for(const a of [-3,0,.3,1,4])for(const b of [-1,0,.1,1,2])for(const lim of [.2,1,2,5]){
 const r=M.band(a,b,lim);
 for(const g of [.3,1,2,4,10,100]){
   assert.equal(Boolean(r&&g>=r.lo-1e-10&&g<=r.hi+1e-10),Math.abs(a/g+b*g)<=lim+1e-10);
 }
}
assert.ok(test('screw','5,70',{...p,limitI:null}).open);
assert.throws(()=>test('disc','5,70',{...p,ratio:.5}));
assert.throws(()=>test('disc','5,70',{...p,pc:null}));
assert.throws(()=>test('screw','5,70',{...p,screwJ:null}));
assert.throws(()=>test('disc','5,70',{...p,outer:5}));
console.log('Study 29 · torque, armature, ratio, signed power, reference events and refinement passed');
