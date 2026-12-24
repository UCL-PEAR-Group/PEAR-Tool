/* PEAR Study 28. Mechanical drive and hydraulic routing are independent.
 * Output shafts, direct TR12×12 and Concept 01. mm, s, rpm, rad/s², mL, L/min.
 * At fixed radius a half-turn moves through 2r. No dynamic adjustment assumed.
 */
const PumpActuator=(()=>{
 const node=typeof module==='object'&&module.exports;
 const O=node?require('./capacity27'):PumpCapacity;
 const C=node?require('./combinations25'):PumpCombinations;
 const B=node?require('./barrel26'):PumpBarrel;
 const pi=Math.PI,lead=12,matched=1-4*pi/15,modes=['I','II','III'];
 const check=(ok,msg)=>{if(!ok)throw new RangeError(msg);};
 // Motion derivatives in normalised time u. Disc angle starts at BDC.
 function phase(u,b){
   if(!b)return {theta:pi*u,w:pi,alpha:0};
   const W=pi/(1-b),v=Math.min(u,1-u),x=pi*v/b;
   const d=v<b?W*(v-b*Math.sin(x)/pi)/2:W*(v-b/2);
   return {theta:u<=.5?d:pi-d,w:v<b?W*(1-Math.cos(x))/2:W,
      alpha:v<b?(u>.5?-1:1)*W*pi*Math.sin(x)/(2*b):0};
 }
 function point(u,b){
   const {theta,w,alpha}=phase(u,b);
   return {theta,w,alpha,z:(1-Math.cos(theta))/2,v:Math.sin(theta)*w/2,
     a:(Math.cos(theta)*w*w+Math.sin(theta)*alpha)/2};
 }
 function accelFactor(b){
   if(!b)return pi*pi/2;
   // The constant-speed coast decelerates from its entry value of z'' to zero.
   // Bracket the maximum of z'' on the initial ramp, then refine the bracket.
   const a=u=>point(u,b).a;
   let peak=0,j=0;
   for(let i=1;i<=64;i++){const val=a(i*b/64);if(val>peak){peak=val;j=i;}}
   let l=Math.max(0,j-1)*b/64,r=Math.min(64,j+1)*b/64;
   for(let k=0;k<60;k++){
     const m=(2*l+r)/3,n=(l+2*r)/3;
     if(a(m)>a(n))r=n;else l=m;
   }
   return Math.max(peak,a((l+r)/2),a(b));
 }
 function profile(kind,p={}){
   const screw=kind==='screw',split=p.split??'all';
   check(screw||kind==='disc','Choose a leadscrew or rotating disc.');
   check(['all','40','50','60'].includes(split),'Select a sizing fraction.');
   const {rpm,alpha,rmin,rmax,edge}=p;
   for(const v of [rpm,alpha])check(v==null||Number.isFinite(v)&&v>0,'Shaft limits must be positive or blank.');
   const b=screw?null:p.ramp??matched;
   if(screw)check(p.stroke==null||Number.isFinite(p.stroke)&&p.stroke>0,'Set positive usable screw travel or leave it blank.');
   if(!screw){
     check(Number.isFinite(b)&&b>=0&&b<=.5,'Set each disc ramp to 0–50% of a move.');
     for(const v of [rmin,rmax,edge])check(v==null||Number.isFinite(v)&&v>=0,'Radius and edge allowances must be non-negative.');
     check(rmax==null||rmax>0&&(rmin==null||rmin<=rmax),'Check the minimum and maximum pin radii.');
   }
   const cv=screw?1.875:pi/(2*(1-b)),ca=screw?10/Math.sqrt(3):accelFactor(b);
   const W=screw?null:pi/(1-b),A=b?W*pi/(2*b):0;
   const missing=[];
   if(rpm==null)missing.push('shaft speed');
   if(alpha==null&&(b||screw))missing.push('shaft acceleration');
   if(screw&&p.stroke==null)missing.push('screw travel');
   if(!screw&&rmin==null)missing.push('inner pin radius');
   if(!screw&&rmax==null)missing.push('outer pin radius');
   // T here is the shortest movement in seconds at 60 bpm. Each constraint
   // retains its dependency on Q, H or their ratio for the inverse search.
   function constraints({K,A:acc,B,by,mode,s,T,hard,low,high,rateLimits}){
     if(screw){
       if(p.stroke!=null)high.push({key:'Screw travel',by,k:p.stroke/K,p:1});
       if(rpm!=null)high.push({key:'Screw rpm',by,k:rpm*lead/(60*B),p:0});
       if(alpha!=null)high.push({key:'Screw acceleration',by,k:alpha*lead/(2*pi*acc),p:-1});
       return;
     }
     if(!b&&(mode===1||s!==.5))hard.push('Uniform rotation needs I or III at 50% · '+by);
     if(rmin!=null)low.push({key:'Pin minimum',by,k:2*rmin/K,p:1});
     if(rmax!=null)high.push({key:'Pin maximum',by,k:2*rmax/K,p:1});
     if(rpm!=null)rateLimits.push({h:rpm*2*pi*T/W,why:'Disc rpm · '+by});
     if(alpha!=null&&A)rateLimits.push({h:60*T*Math.sqrt(alpha/A),why:'Disc acceleration · '+by});
   }
   return {kind,split,screw,b,cv,ca,W,A,edge,rpm,alpha,missing,constraints};
 }
 function demand(law,e,s){
   check([.4,.5,.6].includes(s)&&modes.includes(e.mode)&&e.S>0&&e.h>0,'Check movement fraction, route, stroke and rate.');
   const {S,h}=e,beat=60/h,two=e.mode==='II';
   const t1=s*beat,t2=two?t1:(1-s)*beat,T=Math.min(t1,t2),hold=two?(1-s)*beat:0;
   if(!law.screw&&!law.b&&(s!==.5||two))return {s,why:'Uniform rotation cannot give the requested timing'};
   const v=law.cv*S/T,a=law.ca*S/(T*T),arm=law.screw?lead/(2*pi):S/2;
   const peak=t=>law.screw?60*law.cv*S/(lead*t):30*law.W/(pi*t);
   const ci=law.cv*.06*e.Wc/t2,co=law.cv*.06*e.Wc/t1;
   const ri=e.Wr==null?null:law.cv*.06*e.Wr/t1,ro=e.Wr==null?null:law.cv*.06*e.Wr/t2;
   return {s,why:'',t1,t2,hold,turns:law.screw?S/lead:.5,radius:law.screw?null:S/2,
     mean:law.screw?0:h/(two?2:1),forward:peak(t1),back:(law.screw?-1:1)*peak(t2),
     rpm:peak(T),alpha:law.screw?a*2*pi/lead:law.A/(T*T),v,a,arm,ci,co,ri,ro};
 }
 function stats(law,events,split=law.split){
   const ss=split==='all'?[.4,.5,.6]:[Number(split)/100];
   const rows=events.flatMap(e=>ss.map(s=>({...e,...demand(law,e,s)})));
   const ok=rows.filter(r=>!r.why);
   const worst=k=>ok.reduce((x,y)=>!x||y[k]>x[k]?y:x,null);
   const min=Math.min(...events.map(e=>e.S)),max=Math.max(...events.map(e=>e.S));
   return {rows,min,max,peak:worst('rpm'),angular:worst('alpha'),maxV:worst('v'),maxA:worst('a'),
     inner:law.screw?null:min/2,outer:law.screw?null:max/2,
     minOD:law.screw||law.edge==null?null:max+2*law.edge};
 }
 // Necessary bounds on the two equal ramp fractions for the required rows.
 // Does not include piston acceleration, stroke, layout or the output load.
 function window(x,law,events){
   if(law.screw)return null;
   const split=law.split==='all'?[.4,.5,.6]:[+law.split/100];
   let lo=0,hi=.5,by='Half move';
   const cap=(b,k)=>{if(b<hi){hi=b;by=k;}};
   for(const e of events)for(const s of split){
     const ta=s*60/e.h,tr=e.mode==='II'?ta:(1-s)*60/e.h,T=Math.min(ta,tr);
     if(law.alpha!=null){
       const c=pi*pi/(2*law.alpha*T*T);
       if(c>.25+1e-12)return {empty:true,by:'Shaft acceleration'};
       lo=Math.max(lo,2*c/(1+Math.sqrt(Math.max(0,1-4*c))));
     }
     if(law.rpm!=null)cap(1-30/(T*law.rpm),'Shaft rpm');
     if(x.v!=null)cap(1-pi*e.S/(2*T*x.v),'Piston speed');
     const k=.03*pi;
     [k*e.Wc/tr,k*e.Wc/ta,k*e.Wr/ta,k*e.Wr/tr].forEach((v,i)=>{
       if(v&&x.bounds?.[i]!=null)cap(1-v/x.bounds[i],['CI','CO','RI','RO'][i]);
     });
   }
   return {lo,hi,by,empty:hi<=0||hi<lo-1e-12};
 }
 function trial(x,base,law,scope='all',goal='minimum',count=null){
   const inputs={...x,actuator:law},f=O.frontier(inputs,base,scope),chosen=O.choose(inputs,f,goal,count);
   const requirements=stats(law,base.events);
   const designOD=law.screw||law.edge==null||!chosen.point?null:chosen.point.S+2*law.edge;
   // At fixed H the smallest and largest strokes and every peak considered
   // here are attained at the admitted flow endpoints. Always include mandatory
   // duties, including off-grid values and routes outside the coverage scope.
   let envelope=null;
   if(chosen.point){
     const m=B.fitted(inputs,chosen.design,scope,'all').model;
     const v={min:requirements.min,max:requirements.max,rpm:requirements.peak.rpm,
       alpha:requirements.angular.alpha,v:requirements.maxV.v,a:requirements.maxA.a};
     for(const h of C.rates){
       const row=C.band(m,h);
       if(!row.count)continue;
       for(const o of m.motion){
         v.min=Math.min(v.min,o.K*row.min/h);
         v.max=Math.max(v.max,o.K*row.max/h);
         v.v=Math.max(v.v,o.B*row.max);
         v.a=Math.max(v.a,o.A*row.max*h);
         if(!law.screw){
           const T=o.secondsAt60*60/h;
           v.rpm=Math.max(v.rpm,30*law.W/(pi*T));
           v.alpha=Math.max(v.alpha,law.A/(T*T));
         }
       }
     }
     if(law.screw){v.rpm=v.v*60/lead;v.alpha=v.a*2*pi/lead;}
     envelope=v;
   }
   return {inputs,law,base,f,chosen,requirements,envelope,designOD,ramps:window(x,law,base.events)};
 }
 function test(t,q,h,mode='all',split='all'){
   const {inputs,law,chosen}=t;
   if(!chosen.point)return [];
   const commandSplit=split==='all'?law.split:split;
   const events=O.request(inputs,chosen,q,h,mode,commandSplit);
   return events.map(e=>{
     const req=stats(law,[e],commandSplit);
     const forward=Math.max(...req.rows.map(r=>r.forward??0));
     const back=(law.screw?-1:1)*Math.max(...req.rows.map(r=>Math.abs(r.back??0)));
     return {...e,forward,back,rows:req.rows.map(r=>({...r,why:e.why||r.why})),peak:req.peak,angular:req.angular};
   });
 }
 return {profile,phase,point,trial,test,demand,stats,lead,matched};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpActuator;
