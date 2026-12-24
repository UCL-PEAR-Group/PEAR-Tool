/* Study 25. Each (Q,H) is an independent request. A trial need not support
 * the entire rectangle. Limits must be valid across the range being screened.
 * Q in L/min, H in beats/min, all lengths in mm and time in seconds. */
const PumpCombinations=(()=>{
 const node=typeof module==='object'&&module.exports;
 const E=node?require('./envelope24.js'):PumpEnvelope;
 const U=node?require('./duty.js'):ValveDuty;
 const modes=['I','II','III'],splits=[.4,.5,.6];
 const rates=Array.from({length:141},(_,i)=>i+40),N=rates.length*51;
 const check=(ok,msg)=>{if(!ok)throw new RangeError(msg);};
 // Only suppress round-off at exact control increments.
 const ceil=x=>Math.ceil(x-1e-10),floor=x=>Math.floor(x+1e-10);
 function setup(x,mode='all',split='all'){
   check(['all','I','II','III'].includes(mode),'Choose a mode or the common range.');
   check(['all','40','50','60'].includes(split),'Choose a movement fraction or all three.');
   if(split==='all'&&x.actuator)split=x.actuator.split;
   const ms=mode==='all'?[0,1,2]:[modes.indexOf(mode)],ss=split==='all'?splits:[+split/100];
   // Independent of every individual probe row, including any incomplete or failed one.
   const z=E.prepare({...x,cases:ss.map(s=>({q:1,h:60,s}))});
   // Both plates are retained on the common hardware even when the rear is dry.
   const missing=z.missing.filter(k=>mode!=='I'||!['RI bound','RO bound'].includes(k));
   return {z,ms,ss,mode,split,missing};
 }
 function model(config,D){
   const {z,ms,ss}=config,{d,c,e,limits:l,bounds}=z;
   check(Number.isFinite(D)&&D>d,'Every working ID must exceed the rod OD.');
   const hard=z.hard.slice();
   for(const [v,k] of z.fixed)if(D<v)hard.push(k+' requires '+v.toFixed(3)+' mm');
   // At Q=1 and H=60, rescale the forward coefficients to S=K Q/H, v=B Q,
   // a=A Q H and port demand=P Q. Each inequality is valid pointwise.
   const low=[],high=[],motion=[],rateLimits=[];
   const law=z.x.actuator;
   const cv=law?.cv??1.875,ca=law?.ca??(10/Math.sqrt(3));
   for(const mode of ms)for(const s of ss){
     const event=U.demand({mode,q:1,h:60,s,D,b:d/D,etaC:c,etaR:e});
     const T=Math.min(...event.rows.filter(Boolean).map(o=>o.ms))/1000;
     const K=event.travel*60,B=cv*event.travel/T,A=ca*event.travel/(T*T*60);
     check([K,A,B].every(n=>Number.isFinite(n)&&n>0),'Check working dimensions and delivery ratios.');
     const by=modes[mode]+' · '+Math.round(100*s)+'%';
     motion.push({K,A,B,by,...(law?{secondsAt60:T}:{})});
     if(law)law.constraints({K,A,B,by,mode,s,T,hard,low,high,rateLimits});
     if(l.floor>0)low.push({k:l.floor/K,p:1,key:'Control floor',by});
     if(l.stroke>0)high.push({k:l.stroke/K,p:1,key:'Travel',by});
     if(l.v>0)high.push({k:l.v/B,p:0,key:'Speed',by});
     if(l.a>0)high.push({k:l.a/A,p:-1,key:'Acceleration',by});
     event.rows.forEach((v,i)=>{
       if(v&&bounds[i]!=null)high.push({k:bounds[i]/(v.peak*(cv/1.875)),p:0,key:U.ports[i],by});
     });
   }
   const limit=rateLimits.sort((a,b)=>a.h-b.h)[0];
   return {D,hard,low,high,motion,missing:config.missing,...(limit?{limit}:{})};
 }
 function band(m,h){
   check(Number.isInteger(h)&&h>=40&&h<=180,'Use a whole heart rate between 40 and 180 bpm.');
   if(m.hard.length)return {h,count:0,reason:m.hard[0]};
   if(m.limit&&h>m.limit.h+1e-10)return {h,count:0,reason:m.limit.why};
   let lo=2,hi=7,lower='2 L/min target',upper='7 L/min target';
   for(const t of m.low)if(t.k*h>lo){lo=t.k*h;lower=t.key+' · '+t.by;}
   for(const t of m.high){
     const v=t.k*h**t.p;
     if(v<hi){hi=v;upper=t.key+' · '+t.by;}
   }
   const start=ceil(lo*10),end=floor(hi*10),count=Math.max(0,end-start+1);
   return {h,lo,hi,lower,upper,min:count?start/10:null,max:count?end/10:null,count,
     reason:count?'':lo>7?lower:hi<2?upper:lower+' / '+upper};
 }
 function range(m,qmin,qmax=qmin){
   check(2<=qmin&&qmin<=qmax&&qmax<=7,'Choose flow in the 2–7 L/min range.');
   if(m.hard.length)return null;
   // All Q from qmin to qmax fit when the low end clears the floor
   // and the high end clears all upper constraints.
   let lo=40,hi=Math.min(180,m.limit?.h??180);
   for(const t of m.low)hi=Math.min(hi,qmin/t.k);
   for(const t of m.high){
     if(t.p===1)lo=Math.max(lo,qmax/t.k);
     else if(t.p===-1)hi=Math.min(hi,t.k/qmax);
     else if(t.k<qmax-1e-11)return null;
   }
   return ceil(lo)>floor(hi)?null:{lo,hi,first:ceil(lo),last:floor(hi)};
 }
 function query(m,q,h){
   check(Number.isFinite(q)&&q>=2&&q<=7&&Math.abs(10*q-Math.round(10*q))<1e-10,'Use 2–7 L/min in 0.1 L/min steps.');
   const row=band(m,h),why=row.reason||(q<row.min?row.lower:q>row.max?row.upper:'');
   const travel=m.motion.map(o=>o.K*q/h);
   return {row,why,request:range(m,q),full:range(m,2,7),
     minStroke:Math.min(...travel),maxStroke:Math.max(...travel),
     total:rates.reduce((n,H)=>n+band(m,H).count,0)};
 }
 return {setup,model,band,range,query,rates,N};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpCombinations;
