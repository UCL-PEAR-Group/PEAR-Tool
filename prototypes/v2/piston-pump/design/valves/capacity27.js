/* Study 27. PEAR pump.pdf G1.4–11, G1.32–35, F2.4, F2.17–24, F2.30–32.
 * D/d, plunger coordinates and strokes in mm. Net mL/beat, Q in L/min, H in bpm.
 * The independent command grid adds flexibility. Required duties are never traded away.
 */
const PumpCapacity=(()=>{
 const node=typeof module==='object'&&module.exports;
 const B=node?require('./barrel26'):PumpBarrel,C=node?require('./combinations25'):PumpCombinations;
 const names=['I','II','III'];
 const check=(ok,why)=>{if(!ok)throw new RangeError(why);};
 const eps=1e-10;
 // Order is independent of bore for constant delivery ratios. Group exact ties in Q/H.
 const grid=C.rates.flatMap(h=>Array.from({length:51},(_,j)=>({h,tick:j+20})))
   .sort((a,b)=>a.tick*b.h-b.tick*a.h);
 const worstK=m=>Math.max(...m.motion.map(v=>v.K));
 function reason(m,q,h){
   if(m.hard.length)return m.hard[0];
   if(m.limit&&h>m.limit.h+eps)return m.limit.why;
   for(const t of m.low)if(q+eps<t.k*h)return t.key+' · '+t.by;
   for(const t of m.high)if(q>t.k*h**t.p+eps)return t.key+' · '+t.by;
   return '';
 }
 function scoped(cfg,mode){
   return {...cfg,ms:mode==='all'?[0,1,2]:[names.indexOf(mode)]};
 }
 // The stock length is never used. With L unknown the only travel ceiling is the
 // entered mechanical limit. The fitted design is independently rechecked below.
 function frontier(x,base,scope='all'){
   const D=base.D;
   check(base.L>0,'Specify plunger thickness, gaps and utilisation before optimising.');
   check(['all',...names].includes(scope),'Choose the coverage modes.');
   const cfg=C.setup({...x,L:null},'all','all');
   const solo=Object.fromEntries(names.map(mode=>[mode,C.model(scoped(cfg,mode),D)]));
   const model=C.model(scoped(cfg,scope),D);
   const K=worstK(model);
   const missing=cfg.missing.filter(k=>!['Axial geometry','Usable stroke'].includes(k));
   const problem=base.events.find(e=>reason(solo[e.mode],e.q,e.h));
   if(problem){
     const e=problem;
     return {D,base,scope,missing,points:[],conflict:e.mode+' · '+e.q+'/'+e.h+' · '+reason(solo[e.mode],e.q,e.h)};
   }
   const bands=C.rates.map(h=>C.band(model,h));
   const points=[];
   function add(S,n){
     const {L}=B.dimensions(S,x);
     const cap=Math.PI*D*D*S/4000,net=1000*S/K;
     points.push({L,S,cap,net,n});
   }
   // Minimal length for at least k admissible grid points is the kth stroke
   // threshold, raised to the largest compulsory stroke. Cover ties together.
   let count=0,S=base.S;
   for(const {h,tick} of grid){
     const row=bands[h-40];
     if(!row.count||tick/10<row.min||tick/10>row.max)continue;
     const need=K*tick/(10*h);
     if(need>S+eps){add(S,count);S=need;}
     count++;
   }
   add(S,count);
   return {D,base,scope,missing,points,conflict:''};
 }
 function choose(x,f,goal='minimum',atLeast=null){
   check(['minimum','target','maximum'].includes(goal),'Choose an optimisation goal.');
   if(goal==='target')check(Number.isInteger(atLeast)&&atLeast>=1&&atLeast<=C.N,'Enter a minimum count from 1 to '+C.N+'.');
   const first=f.points[0],last=f.points.at(-1);
   const p=goal==='maximum'?last:goal==='minimum'?first:f.points.find(v=>v.n>=atLeast);
   if(!p)return {why:f.conflict||'Only '+last.n+' pairs inside entered limits',point:null};
   const design={D:f.D,L:p.L,S:p.S};
   const {model}=B.fitted(x,design,f.scope,'all');
   const total=C.rates.reduce((n,h)=>n+C.band(model,h).count,0);
   check(total===p.n,'Forward coverage check failed. Review dimensions and bounds.');
   const lower=x.cr+x.t/2,upper=p.L-x.cc-x.t/2;
   const cfg=C.setup({...x,L:p.L,ic:0,ir:0},'all','all');
   const models=names.map(m=>C.model(scoped(cfg,m),f.D));
   const out={point:p,design,lower,upper,models,cfg,why:''};
   check(f.base.events.every(e=>!reason(models[names.indexOf(e.mode)],e.q,e.h)),'Required duty differs after fitting.');
   return out;
 }
 // The plunger mid-plane is measured from the inner rod-side faceplate.
 // Fixed limits remain invariant when the request changes. The reference is L/2.
 function placement(x,selected,e,split='all'){
   const {point:p,lower,upper,models,cfg,design}=selected;
   check(p&&names.includes(e.mode),'No usable trial or mode.');
   check(['all','40','50','60'].includes(split),'Invalid movement fraction.');
   const m=split==='all'?models[names.indexOf(e.mode)]:C.model({...scoped(cfg,e.mode),ss:[+split/100]},design.D);
   const S=e.S,centre=p.L/2,bdc=centre-S/2,tdc=centre+S/2;
   const why=reason(m,e.q,e.h)||(bdc<lower-eps||tdc>upper+eps||S>p.S+eps?'Travel':'');
   const row={...e,why,share:S/p.S,use:S/(upper-lower)};
   if(why)return {...row,bdc:null,tdc:null};
   return {...row,bdc,tdc,spareRod:bdc-lower,spareCap:upper-tdc,
     centreMin:lower+S/2,centreMax:upper-S/2};
 }
 function request(x,selected,q,h,mode='all',split='all'){
   check(Number.isInteger(h)&&h>=40&&h<=180&&Number.isFinite(q)&&q>=2&&q<=7&&Math.abs(10*q-Math.round(q*10))<eps,
     'Use 2–7 L/min in 0.1 steps and a whole rate from 40 to 180 bpm.');
   const events=B.size(x,selected.design.D,[{q,h,mode:mode==='all'?'ALL':mode}]).events;
   return events.map(e=>placement(x,selected,e,split));
 }
 return {frontier,choose,placement,request};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpCapacity;
