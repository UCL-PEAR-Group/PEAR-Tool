/* Study 24. Inverse design at fixed rod OD, before component selection.
 * No interpolation between requested duties, no time integration, no qualification.
 * SI-derived units here are mm, s, mL, L/min and N/kPa. */
const PumpEnvelope=(()=>{
 const node=typeof module==='object'&&module.exports;
 const duty=node?require('./duty.js'):ValveDuty,fit=node?require('./fit.js'):ValveFit;
 const modes=['I','II','III'], splits=[.4,.5,.6], ports=duty.ports;
 const probes=[[5,70],[7,40],[7,180],[2,180]].flatMap(([q,h])=>splits.map(s=>({q,h,s})));
 const positive=v=>Number.isFinite(v)&&v>0;
 const need=(ok,why)=>{if(!ok)throw new RangeError(why);};
 function example(){return {...fit.demo(),etaC:1,etaR:1,bores:[70,76,84,87,90,96],cases:probes};}
 function prepare(x){
   const {rod:d,etaC:c=1,etaR:e=1,cases,bounds=[null,null,null,null]}=x;
   need(positive(d),'Enter a positive fixed rod OD in mm.');
   need([c,e].every(v=>positive(v)&&v<=1),'Delivery ratios must be above 0 and at most 1.');
   need(Array.isArray(cases)&&cases.length&&cases.length<=120&&cases.every(({q,h,s})=>
     positive(q)&&positive(h)&&positive(s)&&s<1),'Enter up to 120 positive flow, rate and move fraction rows. Use fractions below 1.');
   need(Array.isArray(bounds)&&bounds.length===4&&bounds.every(v=>v==null||(Number.isFinite(v)&&v>=0)),'Invalid installed bounds.');
   const missing=[],hard=[],fixed=[];
   for(const [key,label] of [['cap','Cap'],['rear','Rod']]){
     const face=fit.parseFace(x[key],x[key+'Obs'],x[key+'Axis']);
     if(!face){missing.push(label+' depths');continue;}
     if(!face.declared)missing.push(label+' off-axis review');
     if(!face.rows.some(r=>r.R!==null))missing.push(label+' outer envelope');
     if(key==='rear'){
       if(face.rows.some(r=>r.g!==null&&r.g<d))hard.push('Central exclusion smaller than rod');
       if(face.rows.some(r=>r.g===null)||!face.rows.some(r=>r.g>d))missing.push('Rod gland clearance');
     }
     const z=fit.minimum(face);
     if(z.hard)hard.push(label+' · '+z.hard);
     else fixed.push([z.min,label+' layout']);
   }
   const ax=fit.axial({...cases[0],mode:0,etaC:c,etaR:e},d,x);
   if(!ax)missing.push('Axial geometry');
   if(x.travel==null)missing.push('Drive travel');
   const limits={stroke:ax?.available??x.travel,v:x.v,a:x.a,floor:x.floor};
   for(const [k,v] of Object.entries(limits)){
     if(v==null)missing.push(({v:'Peak speed',a:'Peak acceleration',floor:'Smallest controllable sweep'})[k]||'Usable stroke');
     else if(!positive(v))hard.push('No positive '+k+' allowance');
   }
   for(const [i,k] of ports.entries())if(bounds[i]==null)missing.push(k+' bound');
   const rows=[];
   for(const {q,h,s} of cases)for(let mode=0;mode<3;mode++){
     const T=60*(mode===1?s:Math.min(s,1-s))/h;
     // S = n / (E D² - F d²). r = 1 - d²/D². Denominator per D² is c + F r.
     const M=mode===1?2:1,F=mode===1?e:0,n=4e6*q*M/(Math.PI*h);
     const p=ports.map((k,i)=>mode===0&&i>=2?null:1.875*q*M/(mode===1||i===1||i===2?s:1-s));
     rows.push({q,h,s,mode,T,n,F,p,label:modes[mode]+' · '+q+'/'+h+' · '+ +(100*s).toFixed(3)+'%'});
   }
   return {x,d,c,e,rows,missing,hard,fixed,limits,bounds};
 }
 function interval(z,rows=z.rows,scale=1){
   // Require every upper demand to tolerate 'scale' times its target.
   // Smallest controllable travel is always checked at the original low duty.
   const {d,c,limits:l,bounds}=z,hard=new Set(z.hard),lower=new Map(z.fixed.map(([v,k])=>[k,{v,at:''}])),upper=new Map();
   function put(map,k,v,at){
     const prev=map.get(k);
     if(!prev||(map===lower?v>prev.v:v<prev.v))map.set(k,{v,at});
   }
   put(lower,'Rod OD',d,'strict');
   for(const {n,F,p,T,label} of rows){
     const inv=(stroke,factor=scale)=>Math.sqrt((n*factor/stroke+F*d*d)/(c+F));
     if(positive(l.stroke))put(lower,'Usable stroke',inv(l.stroke),label);
     if(positive(l.v))put(lower,'Speed',inv(l.v*T/1.875),label);
     if(positive(l.a))put(lower,'Acceleration',inv(l.a*T*T*Math.sqrt(3)/10),label);
     if(positive(l.floor))put(upper,'Control floor',inv(l.floor,1),label);
     for(let i=0;i<4;i++){
       if(p[i]==null||bounds[i]==null)continue;
       // p_i * scale * (1 or r) <= bound_i * (c + F*r).
       // Invert a linear inequality in r on (0,1), then D=d/sqrt(1-r).
       const k=ports[i],C=bounds[i],A=(i>=2?p[i]*scale:0)-C*F,B=C*c-(i<2?p[i]*scale:0);
       if(A===0){if(B<0)hard.add(k+' exceeds capacity at every ID · '+label);continue;}
       const r=B/A;
       if(A<0){
         if(r>=1)hard.add(k+' needs infinite or impossible ID · '+label);
         else if(r>0)put(lower,k,d/Math.sqrt(1-r),label);
       }else if(r<=0)hard.add(k+' has no positive annular area · '+label);
       else if(r<1)put(upper,k,d/Math.sqrt(1-r),label);
     }
   }
   const lo=Math.max(...Array.from(lower.values(),o=>o.v)),hi=Math.min(Infinity,...Array.from(upper.values(),o=>o.v));
   const edges=[...lower,...upper].map(([name,{v,at}])=>({name,v,at,side:lower.has(name)?'min':'max'}));
   const status=hard.size||lo>hi?'empty':lo===hi?'boundary':Number.isFinite(hi)?'bounded':'open';
   return {status,lo,hi,edges,hard:[...hard]};
 }
 function evaluate(z,D){
   const {d,c,e}=z;
   need(positive(D)&&D>d,'Every trial ID must exceed the fixed rod OD.');
   const swept=z.limits.stroke,areaEff=Math.min(c*D*D,(c*D*D+e*(D*D-d*d))/2);
   const volumeMax=positive(swept)?Math.PI*areaEff*swept/4000:null;
   const out={D,volumeMax,area:Math.PI*D*D/4000,min:Infinity,max:0,v:0,a:0,peaks:[0,0,0,0],makeup:0,alt:0};
   for(const {q,h,s,mode,T} of z.rows){
     const y=duty.demand({q,h,s,mode,D,b:d/D,etaC:c,etaR:e});
     out.min=Math.min(out.min,y.travel);out.max=Math.max(out.max,y.travel);
     out.v=Math.max(out.v,1.875*y.travel/T);out.a=Math.max(out.a,10*y.travel/(Math.sqrt(3)*T*T));
     out.makeup=Math.max(out.makeup,y.deficit);
     if(y.two)out.alt=Math.abs(c*y.cap-e*y.rear)/(c*y.cap+e*y.rear);
     y.rows.forEach((r,i)=>{if(r)out.peaks[i]=Math.max(out.peaks[i],r.peak);});
   }
   return out;
 }
 function solve(x){
   const z=prepare(x),joint=interval(z),parts=modes.map((m,i)=>interval(z,z.rows.filter(o=>o.mode===i)));
   const trials=(x.bores||[]).map(D=>evaluate(z,D));
   const nonempty=w=>w.status==='bounded'||w.status==='open';
   // Maximise the common upper-demand multiplier. With a fixed control floor,
   // successive feasible intervals are nested. A finite cap limit bounds the search.
   let optimum=null;
   if(nonempty(joint)&&z.bounds.every(positive)&&positive(z.limits.stroke)){
     let left=1,right=2;
     while(right<1e12&&nonempty(interval(z,z.rows,right)))right*=2;
     if(!nonempty(interval(z,z.rows,right))){
       for(let i=0;i<54;i++){
         const mid=(left+right)/2;
         if(nonempty(interval(z,z.rows,mid)))left=mid;else right=mid;
       }
       const w=interval(z,z.rows,left);
       optimum={factor:left,lo:w.lo,hi:w.hi};
     }
   }
   return {joint,parts,missing:z.missing,limits:z.limits,trials,optimum};
 }
 return {example,probes,prepare,interval,evaluate,solve};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpEnvelope;
