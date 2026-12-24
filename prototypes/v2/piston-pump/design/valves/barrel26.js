/* PEAR pump.pdf pp. 9, 15–22. Design the travel from a set of paired duties.
 * Internal length is measured between inner plate planes. D,d,S,L in mm.
 * Check a supplied length separately. Never feed the test pair back into sizing.
 */
const PumpBarrel=(()=>{
 const node=typeof module==='object'&&module.exports;
 const U=node?require('./duty.js'):ValveDuty,C=node?require('./combinations25.js'):PumpCombinations;
 const modes=['I','II','III'];
 const need=(ok,why)=>{if(!ok)throw new RangeError(why);};
 const pos=x=>Number.isFinite(x)&&x>0;
 function read(text){
   const lines=text.split(/\r?\n/).filter(s=>s.trim());
   need(lines.length>0&&lines.length<=120,'Enter one to 120 sizing rows.');
   return lines.map((line,index)=>{
     const fields=line.split(/[,\t]/).map(k=>k.trim()),[Q,H,route='ALL']=fields;
     const q=Number(Q),h=Number(H),mode=route.toUpperCase();
     need(fields.length>=2&&fields.length<=3&&pos(q)&&pos(h)&&['ALL',...modes].includes(mode),
       'Row '+(index+1)+' needs positive flow, rate and optionally I, II, III or all.');
     return {q,h,mode};
   });
 }
 function dimensions(S,{t,cc,cr,use}){
   need(pos(S),'Travel must be positive.');
   need(t==null||pos(t),'Enter a positive plunger thickness.');
   need([cc,cr].every(a=>a==null||Number.isFinite(a)&&a>=0),'Enter non-negative end gaps.');
   need(use==null||pos(use)&&use<1,'Use a travel utilisation above 0 and below 1, or leave blank.');
   const known=[t,cc,cr].every(Number.isFinite);
   // F2.19, F2.20, F2.22, F2.24. Gaps already include the wet-side protrusions.
   const geom=known?t+cc+cr+S:null,centred=known?t+2*Math.max(cc,cr)+S:null;
   const reserve=known&&use!=null?t+cc+cr+S/use:null;
   const L=reserve==null?null:Math.max(centred,reserve);
   const gap=L==null?null:(L-t-S)/2;
   return {geom,centred,reserve,L,gap,limit:L==null?'Open':reserve>centred?'Reserve':reserve<centred?'Centring':'Both'};
 }
 function size(x,D,cases){
   const {rod:d,etaC:c,etaR:r}=x;
   need(pos(D)&&pos(d)&&D>d,'Enter working IDs above a positive physical rod OD.');
   need([c,r].every(v=>pos(v)&&v<=1),'Enter cap and rod delivery ratios above 0 and at most 1.');
   need(Array.isArray(cases)&&cases.length,'Declare the sizing duties separately from the test point.');
   const events=[];
   for(const {q,h,mode} of cases){
     need(pos(q)&&pos(h)&&['ALL',...modes].includes(mode),'Invalid sizing duty.');
     for(const i of mode==='ALL'?[0,1,2]:[modes.indexOf(mode)]){
       // Timing cancels from volume, so the neutral fraction here sets no motion rule.
       const g=U.demand({mode:i,q,h,s:.5,D,b:d/D,etaC:c,etaR:r});
       const net=(c*g.cap+(i===1?r*g.rear:0))/(i===1?2:1);
       events.push({q,h,mode:modes[i],V:1000*q/h,S:g.travel,net,Wc:g.cap,Wr:i?g.rear:null,deficit:g.deficit});
     }
   }
   const critical=events.reduce((a,b)=>a.S>=b.S?a:b),S=critical.S;
   const lengths=dimensions(S,x);
   return {D,S,events,critical,...lengths,driveDelta:x.travel==null?null:x.travel-S,
     conditional:events.some(o=>o.mode==='III')};
 }
 // Use the same fitted length for every operating-point query on a given trial.
 // A drive or port limit can flag a shortfall but cannot shorten the requirement.
 function fitted(x,trial,mode='all',split='all'){
   need(pos(trial.L),'Confirm end geometry and the utilisation ceiling before testing the calculated length.');
   const config=C.setup({...x,L:trial.L,ic:0,ir:0},mode,split);
   return {config,model:C.model(config,trial.D)};
 }
 return {read,dimensions,size,fitted};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpBarrel;
