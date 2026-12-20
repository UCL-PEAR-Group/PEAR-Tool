/* S07 · fixed-state calculations. Positive travel towards the cap. Direct coupling.
   mm, kPa gauge to exposed rod, s, N, kg, kg mm², N m, V, A. No time stepping. */
const ValveDrive=(()=>{
 const duty=typeof module==='object'&&module.exports?require('./duty.js'):ValveDuty;
 const finite=Number.isFinite, known=(...a)=>a.every(finite), positive=x=>finite(x)&&x>0;
 const nonneg=(...a)=>a.every(x=>finite(x)&&x>=0);
 const tau=2*Math.PI, early=(3-Math.sqrt(3))/6;
 const names=['Advance · accelerating','Advance · peak speed','Advance · slowing',
   'Return · accelerating','Return · peak speed','Return · slowing',
   'Rest after advance','Rest after return','Advance · custom','Return · custom'];
 const signs=[1,1,1,-1,-1,-1,0,0,1,-1];
 const sample={mode:1,D:60,b:8/60,lead:12,gear:1,h:70,s:.4,q:7,etaC:1,etaR:1,mass:.5};
 // Deliberately constructed load case, not data for a purchased motor or valve.
 const example={J:26.68,Kt:.09,Ke:10.3*60/(1000*tau),R:7.8,L:5,ref:'Synthetic arithmetic only'};
 function trial(n){
   const s=signs[n];
   if(!s)return {pc:10,pr:2,Bp:8,Bm:6,hold:.45};
   return {pc:s>0?13:1,pr:s>0?1:13,dc:s>0?3:1,dr:s>0?1:3,
     wet:5,gland:2,guide:1,rot:.003,rate:0,lo:-1.5,hi:1.5,umin:-22,umax:22,
     rail:24,bridge:1.1,valve:.6,other:.5,pct:30};
 }
 function motion(a,n,pct){
   if(!positive(a.D)||a.gear!==1||!positive(a.lead)||!Number.isInteger(n)||!finite(signs[n]))return null;
   const d=duty.demand(a),s=signs[n],k=a.lead/1000/tau,Ac=Math.PI*a.D*a.D/4,Ar=Ac*(1-a.b*a.b);
   const travel=d.travel, speed=112.5*travel/(a.lead*Math.min(d.rows[0].ms,d.rows[1].ms))*1000;
   const room=nonneg(a.length,a.thick,a.gB,a.gT)?a.length-a.thick-2*Math.max(a.gB,a.gT)-travel:null;
   if(!s)return {s,k,Ac,Ar,travel,speed,room,v:0,w:0,rpm:0};
   if(n>=8&&(!positive(pct)||pct>=100))return null;
   const u=n>=8?pct/100:[early,.5,1-early][n%3],T=d.rows[s>0?1:0].ms/1000;
   const h=s*travel/1000, v=h*30*u*u*(1-u)**2/T;
   const acc=h*60*u*(1-u)*(1-2*u)/T**2,jerk=h*60*(1-6*u+6*u*u)/T**3;
   const ms=(s===1?0:d.two?d.beat:d.rows[1].ms)+1000*T*u;
   return {s,k,Ac,Ar,travel,speed,room,u,T,ms,v,acc,jerk,w:v/k,rpm:60*v/(tau*k)};
 }
 // All current entries at the source-side of each branch. Do not infer these from armature amps.
 function supply(x){
   if(!positive(x.rail)||!known(x.bridge)||!nonneg(x.valve,x.other))return null;
   const total=x.bridge+x.valve+x.other;
   return {total,watts:total*x.rail,head:5-total,maxWatts:Math.min(150,5*x.rail),
     outside:x.rail>30||total>5||total*x.rail>150,reverse:total<0,bridgeReturn:x.bridge<0};
 }
 function margin(x,l,h){return known(x,l,h)&&l<=h?Math.min(x-l,h-x):null;}
 function solve(a,c,x,n){
   const b=motion(a,n,x.pct);
   if(!b)return null;
   const {s,k,Ac,Ar,acc,w,jerk}=b,pc=x.pc,pr=a.mode===0?0:x.pr;
   const z={...b,railCheck:supply(x)};
   if(!known(pc,pr))return z;
   z.hyd=(pc*Ac-pr*Ar)/1000;
   z.pressureTorque=k*z.hyd;
   if(!s){
     if(!nonneg(x.Bm,x.Bp))return z;
     z.minHold=(z.hyd-x.Bm)*k;z.maxHold=(z.hyd+x.Bp)*k;
     if(positive(c.Kt)){
       z.minI=z.minHold/c.Kt;z.maxI=z.maxHold/c.Kt;
       if(finite(x.hold))z.rest=x.hold>z.maxI?'Advance threshold exceeded':
         x.hold<z.minI?'Return threshold exceeded':'Static balance possible';
     }
     return z;
   }
   // Pressure taps already include all port effects. This is a partition only.
   if(a.mode===2&&s<0){
     if(finite(x.line))z.series=pr-pc-x.line;
   }else if(nonneg(x.dc)&&(a.mode===0||nonneg(x.dr))){
     z.Fv=(Ac*x.dc+(a.mode===0?0:Ar*x.dr))/1000;
     z.base=s*z.hyd-z.Fv;
   }
   if(!nonneg(a.mass,x.wet,x.gland,x.guide))return z;
   z.slide=s*(x.wet+x.gland+x.guide);
   z.thrust=z.hyd+z.slide+a.mass*acc;
   if(!nonneg(c.J,x.rot))return z;
   const J=c.J*1e-6;
   z.Jeq=J+a.mass*k*k;
   z.inert=z.Jeq*acc/k;
   z.loss=k*z.slide+s*x.rot;
   z.torque=k*z.thrust+s*x.rot+J*acc/k;
   z.power=z.torque*w;
   if(!positive(c.Kt))return z;
   z.current=z.torque/c.Kt;z.iMargin=margin(z.current,x.lo,x.hi);
   if(finite(z.iMargin)){
     const f=i=>(i*c.Kt-z.loss-z.inert)/k;
     const fmin=f(x.lo),fmax=f(x.hi);
     z.hydLo=fmin;z.hydHi=fmax;
     if(finite(z.Fv)){
       z.lower=Math.max(0,Math.min(s*fmin,s*fmax)-z.base);
       z.upper=Math.max(s*fmin,s*fmax)-z.base;
       z.budget=z.upper-z.Fv;
       z.dcMax=1000*z.budget/Ac+x.dc;
       if(a.mode!==0)z.drMax=1000*z.budget/Ar+x.dr;
     }
     if(finite(z.series)){
       const at=F=>((Ac-Ar)*pc-1000*F)/Ar-x.line;
       z.seriesLo=at(fmax);z.seriesHi=at(fmin);
     }
   }
   if(finite(x.rate))z.di=(x.rate+z.Jeq*jerk/k)/c.Kt;
   if(nonneg(c.Ke,c.R,c.L)&&(c.L===0||finite(z.di))){
     z.voltage=c.Ke*w+c.R*z.current+(c.L===0?0:c.L*1e-3*z.di);
     z.uMargin=margin(z.voltage,x.umin,x.umax);
     z.electric=z.voltage*z.current;
   }
   return z;
 }
 // Model comparison for a fixed rod. Assumes equal constant effective areas on both paths.
 function compare(a,D){
   if(!positive(a.D)||a.mode!==1||!positive(D)||D<=a.D*a.b||!positive(a.lead))return null;
   const point=bore=>{
     const b=a.D*a.b/bore,r=1-b*b,t=duty.demand({...a,b,D:bore});
     const cap=t.rows[1].peak,rear=t.rows[2].peak;
     return {D:bore,cap,rear,travel:t.travel,rpm:112.5*t.travel*1000/(a.lead*t.rows[1].ms),
       factor:bore*bore*(cap*cap+r*rear*rear)};
   };
   const p=point(D);
   return {...p,ratio:p.factor/point(a.D).factor};
 }
 return {sample,example,trial,names,signs,motion,supply,solve,compare};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveDrive;
