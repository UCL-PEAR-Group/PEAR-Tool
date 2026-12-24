/* M66CE-24. pump.pdf §§2.21, 2.46–47 and Study 13. Rigid transmission.
 * Smooth moving intervals only. No time integration, hold model or controller.
 * Public inputs in mm, kg, s, kPa gauge, kg mm², N, N m, rad/s, A and V.
 */
const PumpMotor29=(()=>{
 const node=typeof module==='object'&&module.exports;
 const screw=node?require('./screw29'):PumpScrew29,disc=node?require('./disc29'):PumpDisc29;
 const pi=Math.PI,Jm=21.4e-6,R=7.8,L=.005,Ke=10.3*60/(2000*pi),Kts=[.090,.098];
 const check=(ok,s)=>{if(!ok)throw new RangeError(s);};
 const demo={pc:13,pr:1,pcBack:1,prBack:13,drag:8,mass:.5,rot:.003,limitI:1.5,limitU:22,
   screwJ:5.28,ratio:1,blank:.10,outer:52,inner:0,pin:.10,weight:.10,offsetRatio:1,extraJ:0};
 function data(kind,row,p){
   const direct=kind==='screw';
   check(direct||kind==='disc','Choose one of the two drives.');
   check(!row.why&&['I','II','III'].includes(row.mode)&&row.D>row.rod&&row.rod>0,'Check duty and geometry.');
   const g=direct?1:p.ratio;
   for(const k of ['mass','drag','rot'])check(Number.isFinite(p[k])&&p[k]>=0,'Enter moving mass, slide drag and rotary drag.');
   check([p.pc,p.pcBack].every(Number.isFinite)&&(row.mode==='I'||[p.pr,p.prBack].every(Number.isFinite)),'Enter pressures for both moves.');
   for(const v of [p.limitI,p.limitU])check(v==null||Number.isFinite(v)&&v>0,'Enter positive comparison limits or leave open.');
   let j=p.screwJ;
   if(!direct){
     check(Number.isFinite(g)&&g>=1,'Enter a reduction ratio of at least one.');
     check([p.extraJ,p.offsetRatio].every(v=>Number.isFinite(v)&&v>=0),'Enter other output inertia and counterweight ratio.');
     const radius=row.S/2,offset=p.offsetRatio*radius;
     check(radius<=p.outer&&(!p.weight||offset<=p.outer),'Pin or counterweight centre exceeds the disc radius.');
     j=disc.inertia({mass:p.blank,outer:p.outer,inner:p.inner,pin:p.pin,radius,weight:p.weight,offset})+p.extraJ;
   }
   check(Number.isFinite(j)&&j>=0,'Enter the output inertia excluding the rotor.');
   const Ac=pi*row.D**2/4,Ar=row.mode==='I'?0:Ac-pi*row.rod**2/4;
   return {row,p,direct,g,J:j*1e-6,Ac,Ar};
 }
 // Derivatives on one smooth branch. At the ramp/coast boundary evaluate both
 // one-sided limits. Pressure and loss magnitudes are constant within each move.
 function terms(d,u,back=false,ramp=null){
   const {row,p,direct,J,Ac,Ar}=d,sgn=back?-1:1;
   const {z,v,a,omega,alpha,arm}=(direct?screw:disc).sample(row,u,back);
   const pc=back?p.pcBack:p.pc,pr=row.mode==='I'?0:back?p.prBack:p.pr;
   const hyd=(Ac*pc-Ar*pr)/1000,force=hyd+sgn*p.drag+p.mass*a/1000;
   let dk=0,jerk,beta;
   if(direct){
     jerk=screw.jerk(row,u,back)/1000;
     beta=jerk/arm;
   }else{
     const {b,S}=row,T=back?row.t2:row.t1,t=Math.min(u,1-u);
     const c=(S/2-z)/1000;
     dk=c*omega;
     beta=b&&(ramp??(t<b))?pi**3*Math.cos(pi*t/b)/(2*b*b*(1-b)*T**3):0;
     jerk=-arm*omega**3+3*c*omega*alpha+arm*beta;
   }
   // Load-side torque A and rotor contribution g B. Positive gear ratio g.
   const A=arm*force+J*alpha+(direct?sgn:1)*p.rot,B=Jm*alpha;
   const Ad=dk*force+arm*p.mass*jerk+J*beta,Bd=Jm*beta;
   return {u,back,ramp,z,v,a,omega,alpha,arm,hyd,force,jerk,beta,A,B,Ad,Bd};
 }
 function electrical(t,g,Kt){
   const M=t.A/g+t.B*g,I=M/Kt,di=(t.Ad/g+t.Bd*g)/Kt,speed=t.omega*g;
   const U=R*I+L*di+Ke*speed;
   return {Kt,speed,rpm:speed*30/pi,M,I,di,U,P:M*speed,terminal:U*I};
 }
 // |a/g + b g| <= allowed. Roots avoid cancellation near a = 0.
 function band(a,b,allowed){
   check(Number.isFinite(allowed)&&allowed>0,'A positive magnitude is required.');
   const disc=allowed*allowed-4*a*b;
   if(disc < -1e-12*allowed*allowed)return null;
   const w=allowed+Math.sqrt(Math.max(0,disc));
   return {lo:2*Math.abs(a)/w,hi:b===0?Infinity:w/(2*Math.abs(b))};
 }
 function points(row,direct,n){
   const b=row.b;
   const segments=direct||!b?[[0,1,false]]:[[0,b,true],[b,1-b,false],[1-b,1,true]];
   const out=[];
   for(const [l,r,ramp] of segments){
     if(l===r)continue;
     for(let i=0;i<=n;i++)out.push([i===n?r:l+(r-l)*i/n,ramp]);
   }
   if(direct)for(const u of [(3-Math.sqrt(3))/6,(3+Math.sqrt(3))/6])out.push([u,false]);
   return out;
 }
 const columns='case_id,source,drive,mode,D_mm,d_mm,Q_lpm,H_bpm,s,back,u,pc_kPa,pr_kPa,S_mm,z_mm,v_mm_s,a_mm_s2,mass_kg,drag_N,Fh_N,Fdrive_N,k_mm,omega_rad_s,alpha_rad_s2,Jout_kg_mm2,rot_Nm,Tout_Nm,g,Tmotor_Nm,criterion'.split(',');
 // Keep forces, motion and shaft loads from the SAME instant. Record separate
 // peaks for each direction of each duty. Never impose a shaft load at the rod.
 function exportCases(out,z,source){
   for(const {d,t,criterion} of z.events){
     const {row:r,p,g,direct,J}=d,back=t.back;
     out.push(['P29_'+String(out.length).padStart(5,'0'),source,z.kind,r.mode,r.D,r.rod,r.q,r.h,r.s,
       Number(back),t.u,back?p.pcBack:p.pc,r.mode==='I'?0:back?p.prBack:p.pr,
       r.S,t.z,t.v,t.a,p.mass,p.drag,t.hyd,t.force,t.arm*1000,t.omega,t.alpha,J*1e6,
       (direct&&back?-1:1)*p.rot,t.A,g,t.A/g+t.B*g,criterion]);
   }
 }
 function screen(kind,rows,p,n=64){
   check(rows.length>0&&Number.isInteger(n)&&n>=4&&n%2===0,'Supply duties and an even interval count.');
   const direct=kind==='screw',g=direct?1:p.ratio;
   const cases=Kts.map(Kt=>({Kt,I:0,U:0,rpm:0,M:0}));
   const open=p.limitI==null||p.limitU==null;
   let lo=1,hi=direct?1:Infinity,conflict='',peak=0,cert=null,maxJ=0;
   let vlo=lo,vhi=hi;
   const demands=[],events=[];
   function apply(a,b,v,name){
     if(v==null)return;
     const interval=band(a,b,v);
     if(name.startsWith('Voltage')){
       if(!interval)vhi=0;
       else{vlo=Math.max(vlo,interval.lo);vhi=Math.min(vhi,interval.hi);}
     }
     if(conflict)return;
     if(interval){lo=Math.max(lo,interval.lo);hi=Math.min(hi,interval.hi);}
     if(!interval||lo>hi+1e-11)conflict=name;
   }
   for(const row of rows){
     const d=data(kind,row,p),pts=points(row,direct,n);
     maxJ=Math.max(maxJ,d.J);
     for(const back of [false,true]){
       const peaks={};
       for(const [u,ramp] of pts){
       const t=terms(d,u,back,ramp);
       for(const [criterion,k] of [['thrust','force'],['output_torque','A'],['piston_accel','a']]){
         if(!peaks[k]||Math.abs(t[k])>Math.abs(peaks[k].t[k]))peaks[k]={d,t,criterion};
       }
       const name=row.q+'/'+row.h+' '+row.mode+' '+Math.round(100*row.s)+'% '+(back?'return':'advance');
       // At a specified phase this exact lower bound already excludes all
       // ratios if the current budget is too small. It is not a cycle optimum.
       if(!direct&&t.A*t.B>0){
         const floor=2*Math.sqrt(t.A*t.B);
         if(floor>peak){peak=floor;cert={name,u,floor,g:Math.sqrt(t.A/t.B),A:t.A,B:t.B};}
       }
       if(!direct)demands.push(t.A,t.B);
       for(const c of cases){
         const k=c.Kt,e=electrical(t,g,k);
         check([e.M,e.I,e.U,e.rpm].every(Number.isFinite),'Check motor inputs and movement times.');
         for(const v of ['M','I','U','rpm'])if(!c[v+'at']||Math.abs(e[v])>c[v]){
           c[v]=Math.abs(e[v]);c[v+'at']={...t,...e,name};
         }
         if(p.limitI!=null)apply(t.A,t.B,k*p.limitI,'Current · '+name);
         apply((R*t.A+L*t.Ad)/k,(R*t.B+L*t.Bd)/k+Ke*t.omega,p.limitU,'Voltage · '+name);
       }
       }
       events.push(...Object.values(peaks));
     }
   }
   const blocked=cases.some(c=>p.limitI!=null&&c.I>p.limitI+1e-10||p.limitU!=null&&c.U>p.limitU+1e-10);
   // Minimise the larger peak armature demand subject to both voltage cases.
   // Both hypotheses share the same electromagnetic torque. A lower Kt always
   // increases |i|. The bisection intersects closed intervals, including g=1.
   let best=null;
   if(vlo<=vhi){
     if(direct)best={ratio:1,current:Math.max(...cases.map(c=>c.I))};
     else{
       const k=Math.min(...Kts);
       let left=0,right=0,ratio=vlo;
       for(let j=0;j<demands.length;j+=2)
         right=Math.max(right,Math.abs(demands[j]/vlo+demands[j+1]*vlo));
       const finiteMaximum=Number.isFinite(vhi);
       if(!finiteMaximum&&demands.every((v,i)=>i%2===0||v===0)){
         // Uniform rotation and no speed or voltage ceiling: only an infimum.
         best=right===0?{ratio:1,current:0}:null;
       }else{
         for(let i=0;i<40&&right>1e-12;i++){
           const mid=(left+right)/2;
           let l=vlo,h=vhi;
           for(let j=0;j<demands.length&&l<=h;j+=2){
             const z=band(demands[j],demands[j+1],mid);
             if(!z){h=0;break;}
             l=Math.max(l,z.lo);h=Math.min(h,z.hi);
           }
           if(l<=h){right=mid;ratio=l;}else left=mid;
         }
         best={ratio,current:right/k};
       }
     }
   }
   return {kind,g,cases,lo,hi,conflict,open,blocked,cert,best,vlo,vhi,maxJ:maxJ*1e6,events};
 }
 return {data,terms,electrical,band,screen,columns,exportCases,Kts,R,L,Ke,Jm,demo};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpMotor29;
