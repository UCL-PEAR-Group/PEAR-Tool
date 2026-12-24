const assert=require('node:assert/strict');
const M=require('./screw29'),A=require('./actuator28'),B=require('./barrel26'),D=require('./drive');
const near=(a,b,tol=1e-10)=>assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=tol*Math.max(1,Math.abs(b)),a+' vs '+b);
const x={rod:8,etaC:1,etaR:1,cc:5,cr:6,t:16.05,use:.9};
const law=A.profile('screw'),tau=2*Math.PI;
near(M.arm,.012/tau);
for(const [q,h] of [[5,70],[7,50],[2,180],[7,180]]){
 const base=B.size(x,80,B.read(q+','+h));
 for(const e of base.events)for(const s of [.4,.5,.6]){
   const row={...e,...A.demand(law,e,s)};
   const original={D:80,b:.1,gear:1,lead:12,mode:['I','II','III'].indexOf(e.mode),q,h,s,etaC:1,etaR:1};
   // Study 13 has its own SI implementation and computes time from the duty.
   for(let n=0;n<6;n++){
     const old=D.motion(original,n),back=n>=3,y=M.sample(row,old.u,back);
     near(y.v/1000,old.v);near(y.a/1000,old.acc);
     near(y.omega,old.w);near(y.alpha,old.acc/old.k);near(y.arm,old.k);
     near(M.jerk(row,old.u,back)/1000,old.jerk);
     if(n%3===1)near(y.omega*60/tau,back?row.back:row.forward);
   }
   for(const back of [false,true]){
     const T=back?row.t2:row.t1;
     const first=M.sample(row,0,back),last=M.sample(row,1,back);
     near(first.z,back?e.S:0);near(last.z,back?0:e.S);
     for(const y of [first,last])for(const k of ['v','a','omega','alpha'])assert.equal(y[k],0);
     near(M.jerk(row,0,back),(back?-60:60)*e.S/T**3);
     near(M.jerk(row,.5,back),(back?30:-30)*e.S/T**3);
     near(M.sample(row,.5,back).z,e.S/2);
     // Three-point Gauss integration is exact for the quartic speed.
     const abscissa=Math.sqrt(3/5)/2;
     const angle=T*[.5-abscissa,.5,.5+abscissa].reduce((sum,u,i)=>
       sum+[5,8,5][i]*M.sample(row,u,back).omega/18,0);
     near(angle/tau,(back?-1:1)*e.S/12);
     for(const u of [.17,.41,.57,.83]){
       const y=M.sample(row,u,back),du=1e-5,l=M.sample(row,u-du,back),r=M.sample(row,u+du,back);
       near((r.z-l.z)/(2*du*T),y.v,2e-8);
       near((r.v-l.v)/(2*du*T),y.a,2e-8);
       near((r.a-l.a)/(2*du*T),M.jerk(row,u,back),2e-8);
       // Ideal axial and rotary powers, and reflected translational energy.
       const F=31.4,m=.5;
       near(F*y.v/1000,(F*y.arm)*y.omega);
       near(m*(y.v/1000)**2/2,(m*y.arm**2)*y.omega**2/2);
     }
   }
 }
}
for(const fn of [M.sample,M.jerk]){
 for(const u of [-.01,1.001,null,NaN])assert.throws(()=>fn({S:1,t1:1},u),RangeError);
 for(const invalid of [0,-1,null,Infinity,NaN]){
   assert.throws(()=>fn({S:invalid,t1:1},.5),RangeError);
   assert.throws(()=>fn({S:1,t1:invalid},.5),RangeError);
   assert.throws(()=>fn({S:1,t1:1,t2:invalid},.5,true),RangeError);
 }
}
console.log('Study 29 · signed direct screw motion, SI cross-check, jerk, work and inertia verified');
