/* Study 15, S09. One plate free body, force positive out of the chamber.
 * mm, kPa, N, N m, MPa. Input pressures are factored local differentials.
 * Capacity and seat are independent, per-fastener design inputs. No release.
 */
const ValveJoint=(()=>{
 const node=typeof module==='object'&&module.exports;
 const H=node?require('./fastener20.js'):Fastener20;
 const B=node?require('./pattern.js'):ValvePattern;
 const C=node?require('./clamp.js'):ValveClamp;
 const P=node?require('./plate.js'):ValvePlate;
 const finite=Number.isFinite,has=(x,...keys)=>keys.every(k=>finite(x[k]));
 const need=(v,s)=>{if(!v)throw new RangeError(s);};
 const mmHg=.133322387415;
 function demo(face='cap'){
   const x=26*Math.cos(Math.PI/6);
   return {ref:'Constructed loads · PDS p. 5 provisional pressure budget',bore:76,od:96,seal:90,rod:face==='cap'?0:8,
     n:6,pcd:110,phi:0,hole:5.5,tool:16,plate:124,inner:96,web:3,washer:10,
     ports:[[x,13,22,1],[-x,-13,22,1]].map(r=>r.join(',')).join('\n'),
     cases:[200,250,300].map(h=>[h+' mmHg',h*mmHg,0,1.2,0].join(',')).join('\n'),
     a:45,t:4,E:70000,nu:.30,wLimit:.020,sLimit:30,
     cLo:3.43,cHi:3.63,hLo:2.60,hHi:2.68,sMin:20,sMax:30,gOD:90,width:4.75,minWidth:4.75,fill:85,
     seat:400,loss:80,gain:40,capacity:900,Clo:0,Chi:.30,d:5,kLo:.15,kHi:.22,err:.05};
 }
 function read(text,len,label){
   const a=(text||'').split(/\r?\n/).filter(x=>x.trim());
   need(a.length<=100,'Maximum 100 rows for '+label);
   return a.map((v,i)=>{
     const line=v.split(/[,\t]/).map(y=>y.trim());
     const msg='Check '+label+' row '+(i+1)+'. Include every field and write zeros explicitly.';
     need(line.length===len,msg);
     const name=label==='cases'?line.shift():null;
     need(name!==''&&line.every(y=>/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(y)&&finite(+y)),msg);
     const [x,y,d,gap]=line.map(Number);
     if(name!==null)return {name,p:x,external:y,mx:d,my:gap};
     return {x,y,d,gap};
   });
 }
 // Box extremes on the conditioned section and effective closed gland height.
 // Local opening is positive. Keep the negative and positive extremes separate.
 function gland(x){
   const {cLo,cHi,hLo,hHi,sMin,sMax,opening,closure}=x;
   need(cLo>0&&cHi>=cLo&&hLo>0&&hHi>=hLo&&sMin>0&&sMin<sMax&&sMax<100,
     'Check ordered section, gland and percentage limits.');
   const clean=v=>Math.abs(v)<=32*Number.EPSILON*Math.max(cHi,hHi)?0:v;
   const open=clean(cLo*(1-sMin/100)-hHi),close=clean(hLo-cHi*(1-sMax/100));
   need(closure==null||closure<hLo,'Closure must leave a positive gland height.');
   const openLeft=finite(opening)?clean(open-opening):null,closeLeft=finite(closure)?clean(close-closure):null;
   need([opening,closure].every(v=>v==null||finite(v)&&v>=0),'Enter non-negative local excursions.');
   return {open,close,openLeft,closeLeft,
     lo:finite(opening)?100*(1-(hHi+opening)/cLo):null,
     hi:finite(closure)?100*(1-(hLo-closure)/cHi):null};
 }
 function solve(x){
   const events=read(x.cases,5,'cases'),ports=read(x.ports,4,'ports');
   need(new Set(events.map(a=>a.name)).size===events.length,'Use distinct load case labels.');
   const missing=[],conflicts=[];
   const ready=(label,...keys)=>{if(has(x,...keys))return true;missing.push(label);return false;};
   if(has(x,'d','hole'))need(x.d>0,'Check thread diameter.');
   if(!events.length)missing.push('Local loads');
   if(!ports.length)missing.push('Port access');
   if(!x.ref?.trim())missing.push('Load evidence');
   if(!x.part?.trim()||!x.mates?.trim())missing.push('Purchased stack');
   const area=ready('Pressure diameter and exclusion','seal','rod');
   if(area)need(x.seal>x.rod&&x.rod>=0,'Pressure diameter must exceed the non-negative excluded OD.');
   const tube=ready('Barrel','bore','od');
   if(tube)need(x.od>x.bore&&x.bore>0,'Barrel OD must exceed a positive bore.');
   if(tube&&area&&(x.seal<x.bore||x.seal>x.od||x.rod>=x.bore))conflicts.push('Review pressure area against this barrel');
   const layout=ready('Bolt pattern','n','pcd','phi','hole','tool','plate','inner','web')&&area;
   const pattern=layout?B.solve({...x,ports,p:0,external:0,mx:0,my:0}):null;
   if(pattern){
     pattern.confined=Math.min((x.plate-x.pcd-x.tool)/2,(x.pcd-x.inner-x.tool)/2);
     if(pattern.webMargin<0)conflicts.push('Insufficient hole ligament');
     if(pattern.toolGap!==null&&pattern.toolGap<0)conflicts.push('Tool interferes with a port');
     if(tube&&x.inner<x.od)conflicts.push('Include barrel OD in protected diameter');
     if(finite(x.d)&&x.d>=x.hole)conflicts.push('No through clearance at nominal thread OD');
     if(finite(x.washer)){
       need(x.washer>x.hole,'Bearing OD must exceed clearance hole.');
       pattern.padMargin=Math.min((x.plate-x.pcd-x.washer)/2,(x.pcd-x.inner-x.washer)/2,
                                  x.pcd*Math.sin(Math.PI/x.n)-x.washer);
       if(pattern.padMargin<0)conflicts.push('Bearing footprint crosses reserved boundary');
       pattern.nearPad=x.pcd*Math.sin(Math.PI/x.n)-(x.washer+x.tool)/2;
       if(pattern.nearPad<0)conflicts.push('Tool overlaps adjacent bearing envelope');
       if(x.tool<x.washer)conflicts.push('Service envelope smaller than bearing OD');
     }else missing.push('Bearing footprint');
   }
   const disc=ready('Solid disc reference','a','t','E','nu');
   if(!has(x,'wLimit','sLimit'))missing.push('Disc limits');
   const packing=ready('Static face seal','cLo','cHi','hLo','hHi','sMin','sMax')?gland(x):null;
   if(packing){
     if(!has(x,'opening','closure'))missing.push('Local face motion');
     if((packing.openLeft??packing.open)<=0||(packing.closeLeft??packing.close)<=0)conflicts.push('No positive squeeze reserve');
   }
   // Rectangular equal-circumference reference. Use minimum width for fill,
   // maximum width for the inner land. Real volume needs radii and stretch.
   if(packing&&ready('Fill reference','minWidth','fill')){
     need(x.minWidth>0&&x.fill>0&&x.fill<100,'Check the minimum groove width and fill ceiling.');
     if(finite(x.width))need(x.width>=x.minWidth,'The maximum groove width cannot be below the minimum.');
     const height=Math.PI*x.cHi**2/(4*x.minWidth);
     packing.fillPct=100*height/x.hLo;
     packing.fillClose=x.hLo-100*height/x.fill;
     packing.jointClose=Math.min(packing.close,packing.fillClose);
     if(packing.fillClose-(x.closure??0)<=32*Number.EPSILON*x.hLo)conflicts.push('No positive rectangular fill reserve');
   }
   let lands=null;
   if(ready('Static gland position','gOD','width')&&tube){
     need(x.gOD>2*x.width&&x.width>0,'Check face groove width and OD.');
     lands={inside:(x.gOD-2*x.width-x.bore)/2,outside:(x.od-x.gOD)/2};
     if(Math.min(lands.inside,lands.outside)<=0)conflicts.push('Groove leaves no continuous land');
   }
   const clamp=ready('Clamp inputs','seat','capacity','loss','gain','Clo','Chi');
   const torque=ready('Torque calibration','d','kLo','kHi','err');
   const proof=ready('Fastener rating','As','Sp');
   let proofN=null;
   if(proof){
     need(x.As>0&&x.Sp>0&&finite(x.As*x.Sp),'Check tensile area and proof stress.');
     proofN=x.As*x.Sp;
     if(x.capacity>=proofN)conflicts.push('Axial ceiling reaches or exceeds proof');
   }
   if(!has(x,'pitch','length','grip','engage','thread'))missing.push('Fastener lengths');
   else{
     need([x.pitch,x.length,x.grip,x.engage,x.thread].every(v=>v>0)&&x.thread<=x.length,'Check metric thread and grip dimensions.');
     const spans=H.fit(x);
     missing.push(...spans.open);
     conflicts.push(...spans.errors);
   }
   if(finite(x.rating20)&&x.capacity>=x.rating20)conflicts.push('Axial ceiling reaches or exceeds supplier bolt proof');
   if(has(x,'major20','hole')&&x.major20>=x.hole)conflicts.push('No clearance for the passing diameter');
   const rows=events.map(e=>{
     const b=layout?B.solve({...x,...e,ports}):null;
     const thrust=area?e.p*Math.PI*(x.seal-x.rod)*(x.seal+x.rod)/4000:null;
     const plate=disc?P.solve({...x,p:Math.abs(e.p)}):null;
     // Lamé cylinder, differential pressure, exterior as zero gauge.
     const hoop=tube?e.p/1000*(x.od**2+x.bore**2)/(x.od**2-x.bore**2):null;
     need([thrust,hoop].every(y=>y===null||finite(y)),'Load outside numerical range.');
     return {...e,b,thrust,plate,hoop};
   });
   let envelope=null;
   if(rows.length&&layout&&clamp){
     const q=Math.max(...rows.map(r=>r.b.q)),compression=Math.max(...rows.map(r=>r.b.compression));
     // If a sector is compressed, the bolt still needs positive tension.
     // Enforce this lower bound separately from residual seating.
     const unload=x.Chi*compression;
     function calc(q,relief=unload){
       const seat=Math.max(x.seat,relief-(1-x.Clo)*q);
       return C.solve({...x,q,seat,...(torque?{kLo:x.kLo,kHi:x.kHi}:{d:null,kLo:null,kHi:null,err:null,tSet:null})});
     }
     need(x.seat>=0,'Use non-negative seating force.');
     const r=calc(q);
     envelope={...r,q,compression,unload,governing:rows.find(t=>t.b.q===q).name};
     if(!r.preloadWindow)conflicts.push('No common preload interval');
     else if(torque&&!r.window)conflicts.push('No common effective torque interval');
     if(r.trial&&!r.trial.inside)conflicts.push('Trial effective torque lacks margin');
     for(const row of rows)row.limits=calc(row.b.q,x.Chi*row.b.compression);
     if(torque&&r.fMin>0&&r.fMax>0){
       envelope.kRatioMax=(r.fMax/r.fMin)*(1-x.err)/(1+x.err);
     }
     // At fixed loss/gain, force capacity and K limits, tightening is
     // feasible only within the intersection for all simultaneous rows.
     if(torque&&r.fMax>0){
       const right=Math.max(q*1.25,r.qMax||0,1);
       envelope.curve=Array.from({length:61},(_,i)=>{
         const at=i*right/60,u=calc(at);
         return [at,u.tMin,u.tMax];
       }).filter(row=>row[1]!=null);
     }
     if(unload>x.seat){
       envelope.qMax=null;
       if(envelope.trial)envelope.trial.lowerMargin=envelope.trial.seatMargin;
     } // inverse for separation alone is inapplicable
   }
   return {rows,pattern,lands,proofN,packing,envelope,missing,conflicts};
 }
 // Isolate the effect of bolt count at constant total seating force.
 // The per-bolt gain/loss, K interval, axial ceiling and circle stay fixed.
 // Do not scale installed evidence to a different pattern.
 function sensitivity(face='cap'){
   const u=demo(face);
   return [4,6,8].map(n=>{
     const r=solve({...u,n,seat:u.n*u.seat/n}), z=r.envelope;
     return {n,seat:u.n*u.seat/n,q:z.q,fMin:z.fMin,fMax:z.fMax,
       width:1000*(z.tMax-z.tMin),gap:r.pattern.toolGap,total:n*z.fMin};
   });
 }
 return {demo,read,solve,gland,mmHg,sensitivity};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveJoint;
