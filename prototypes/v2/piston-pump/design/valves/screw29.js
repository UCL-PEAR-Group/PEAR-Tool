/* PEAR Study 29 · Decision 16 and pump.pdf F2.157–161, F2.169–170, F2.214.
 * Rigid direct drive. The plunger coordinate is relative to the commanded BDC.
 * Durations are for moving sweeps only. A stationary hold is a separate state.
 */
const PumpScrew29=(()=>{
 const A=typeof module==='object'&&module.exports?require('./actuator28'):PumpActuator;
 // Fixed positive dz/dtheta, m/rad. On return both shaft and travel reverse.
 const arm=A.lead/(1000*2*Math.PI);
 function duration(row,u,back){
   const T=back?row?.t2:row?.t1;
   if(!Number.isFinite(row?.S)||row.S<=0||!Number.isFinite(T)||T<=0)
     throw new RangeError('Use a positive stroke in mm and a positive move duration in seconds.');
   if(!Number.isFinite(u)||u<0||u>1)
     throw new RangeError('Use a normalised move time between 0 and 1.');
   return T;
 }
 function sample(row,u,back=false){
   const T=duration(row,u,back),S=row.S;
   // Use G(1-u) = 1-G(u) to keep the near-BDC displacement well conditioned.
   const x=Math.min(u,1-u),g=x**3*(10+x*(6*x-15));
   const nearCap=back?u<.5:u>.5;
   const z=S*(nearCap?1-g:g);
   const y=u*(1-u),signed=back?-S:S;
   const v=y===0?0:30*signed*y*y/T;
   const a=y===0||u===.5?0:60*signed*y*(1-2*u)/(T*T);
   return {z,v,a,omega:v/(1000*arm),alpha:a/(1000*arm),arm};
 }
 // Signed mm/s³ within the moving polynomial. Endpoints give one-sided limits.
 function jerk(row,u,back=false){
   const T=duration(row,u,back);
   return (back?-1:1)*60*row.S*(1-6*u*(1-u))/(T**3);
 }
 return {sample,jerk,arm};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpScrew29;
