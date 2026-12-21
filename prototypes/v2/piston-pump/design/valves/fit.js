/* S08. All lengths in mm. Use physical ports CI CO RI RO.
 * The interval is an intersection of necessary conditions. No score or automatic release. */
const ValveFit=(()=>{
 const node=typeof module==='object'&&module.exports;
 const R=node?require('./radial.js'):ValveRadial,O=node?require('./obstacles.js'):ValveObstacles;
 const D=node?require('./duty.js'):ValveDuty,H=node?require('./hydraulics.js'):ValveHydraulics;
 const f=Number.isFinite,pos=x=>f(x)&&x>0,nn=x=>f(x)&&x>=0;
 const need=(ok,why)=>{if(!ok)throw new RangeError(why);};
 const sides=['cap','rear'];
 // The application accepts the archive's row order with a depth name prefixed.
 // g=0 denotes ABSENT in that convention, converted to null at the solver boundary.
 function lines(text,max){
   const a=(text||'').split(/\r?\n/).filter(s=>s.trim()).map(s=>s.split(/[,\t]/).map(t=>t.trim()));
   need(a.length<=max,'Too many rows. Maximum '+max+'.');return a;
 }
 function number(s){
   need(typeof s==='string'&&/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(s)&&f(+s),'Enter complete decimal values. Use a point for decimals.');
   return +s;
 }
 function parseFace(text,blocks,layout){
   const rows=lines(text,24).map(a=>{
     need(a.length===10&&a[0],'Each depth requires a name and nine fields.');
     const [name,r]=a,[bi,bo,g,wi,wo,ei,eo,s]=a.slice(2).map(number);
     need(g!==0||wi===0&&wo===0,'Set centre webs to zero when the centre is clear.');
     return {name,R:/^(bore|null)$/i.test(r)?null:number(r),bi,bo,g:g===0?null:g,wi,wo,ei,eo,s};
   });
   if(!rows.length)return null;
   need(rows.some(r=>r.R===null),'Include the bore-limited opening.');
   need(new Set(rows.map(r=>r.name)).size===rows.length,'Depth names must be unique on this face.');
   const specified=!!blocks?.trim();
   const obs=/^none$/i.test(blocks?.trim())?[]:lines(blocks,80).map(a=>{
     need(a.length===6&&a[0],'Each exclusion requires a name, depth, x, y, diameter and gap.');
     const layer=rows.findIndex(r=>r.name===a[1]),[x,y,d,gap]=a.slice(2).map(number);
     need(layer>=0,'An exclusion has no matching depth.');return {name:a[0],layer,x,y,d,gap};
   });
   const coords=lines(layout,1)[0]?.map(number)||[];
   need([0,1,4].includes(coords.length),'Enter the inlet angle or the angle and both radii and included angle.');
   const [phi=0,ri,ro,theta]=coords,fixed=coords.length===4?{phi,ri,ro,theta}:null;
   const face={rows,obs,phi,fixed,declared:specified&&(!obs.length||coords.length>0)};
   need(!obs.length||coords.length>0,'Enter an inlet angle with off-axis exclusions.');
   const r=R.solve(rows);
   O.solve(rows,r,obs,phi);
   if(fixed)O.check(rows,r,obs,fixed);
   return {...face,radial:r};
 }
 function at(face,bore){
   const {rows,obs,phi,fixed}=face;
   const r=R.solve(rows,bore);
   if(fixed){
     const z=O.check(rows,r,obs,fixed);
     return {r,...z,witness:z.fit?{...fixed,reserve:z.reserve}:null};
   }
   return {r,...O.solve(rows,r,obs,phi)};
 }
 // Holding the exclusions and the orientations fixed makes feasibility monotone in ID.
 // At 'top' every bore edge is redundant or lies beyond every finite exclusion.
 function minimum(face){
   if(!face)return null;
   const {radial:r,obs,fixed,rows}=face;
   if(r.hard.length)return {hard:r.hard.join(', '),min:null};
   const low=r.Dmin;
   if(at(face,low).fit)return {min:low};
   const beyond=Math.max(r.Li,r.Lo,r.P,fixed?.ri||0,fixed?.ro||0,
     ...obs.map(o=>Math.hypot(o.x,o.y)+.5*(o.d+Math.max(rows[o.layer].bi,rows[o.layer].bo))+o.gap));
   let l=low,h=2*(Math.max(r.mi,r.mo)+beyond+1);
   if(!at(face,h).fit)return {hard:fixed?'Fixed centres conflict':'No opposed pair at this angle for any ID',min:null};
   for(let n=0;n<56;n++){
     const m=(l+h)/2;if(m===l||m===h)break;
     if(at(face,m).fit)h=m;else l=m;
   }
   return {min:h};
 }
 function axial(a,d,x){
   const {L,t,cc,cr,ic,ir,use,travel}=x;
   if(![L,t].every(pos)||![cc,cr,ic,ir].every(nn)||!pos(use)||use>=1)return null;
   const cap=cc+ic,rear=cr+ir,util=use*(L-t-cap-rear),centred=L-t-2*Math.max(cap,rear);
   const available=Math.min(centred,util,nn(travel)?travel:Infinity);
   const out={cap,rear,util,centred,available,drive:nn(travel)};
   if(!pos(available)||!nn(d))return out;
   const {mode,q,h,etaC=1,etaR=1}=a;
   const A=4000000*q/(Math.PI*h*available);
   out.min=Math.sqrt(mode===1?(2*A+etaR*d*d)/(etaC+etaR):A/etaC);
   return out;
 }
 function flow(a,d,bounds){
   if(a.mode!==1||(a.etaC??1)!==1||(a.etaR??1)!==1)return {state:'outside'};
   if(!nn(d))return {state:'unknown'};
   // Only D*b enters the existing inverse relation. Set a reference even before ID is chosen.
   return H.boreWindow({...a,D:d?2*d:1,b:d ? .5 : 0},bounds);
 }
 function range(caseName,bands,opts){
   if(caseName==='manual'){
     if(!nn(opts.under)||!nn(opts.over))return null;
     return {minB:1,maxB:1,down:opts.under,up:opts.over};
   }
   const c=bands.cases[caseName];if(!c?.temps)return null;
   const beta=c.temps.map(T=>1+(T-bands.assumptions.reference)*bands.assumptions.ab*1e-6);
   return {minB:Math.min(...beta),maxB:Math.max(...beta),down:c.tD,up:c.tD};
 }
 function screen(a,x,bands){
   const d=x.rod,cond=x.cond,faces={},minima={},missing=[],conflicts=[];
   const band=range(cond,bands,x),boreMinima=[];
   if(!x.ref?.trim())missing.push('Case and evidence reference');
   if(!nn(d))missing.push('Fixed rod OD');
   if(!band)missing.push('Operating bore tolerances or seal case');
   if(cond==='manual')missing.push('Independent seal fit for this material and tolerance');
   for(const k of sides){
     const name=k==='rear'?'Rod':'Cap';
     try{
       const face=faces[k]=parseFace(x[k],x[k+'Obs'],x[k+'Axis']);
       if(!face){missing.push(name+' depths');continue;}
       if(!face.declared)missing.push(name+' off-axis review');
       if(!face.rows.some(r=>r.R!==null))missing.push(name+' outer envelope');
       if(k==='rear'&&d>0){
         if(!face.rows.some(r=>r.g!==null&&r.g>d))missing.push('Rod gland exclusion');
         if(face.rows.some(r=>r.g===null))missing.push('Confirm the rod exclusion at each rear depth');
         if(face.rows.some(r=>r.g!==null&&r.g<d))conflicts.push('Specified central exclusion is smaller than the rod');
       }
       const result=minima[k]=minimum(face);
       if(result.hard)conflicts.push(name+' · '+result.hard);
       else boreMinima.push(result.min);
     }catch(e){throw new RangeError(name+' face · '+e.message);}
   }
   const shapeMin=Math.max(0,...boreMinima),ax=axial(a,d,x);
   if(!ax)missing.push('Axial dimensions and utilisation');
   else if(ax.available<=0)conflicts.push('No usable travel');
   if(!ax?.drive)missing.push('Available drive travel');
   const box=[x.X,x.Y,x.Z].every(pos)?x.X*x.Y*x.Z/1e6:null;
   if(box===null)missing.push('Drained module envelope');
   else if(box>64)conflicts.push('Drained envelope exceeds 64 L');
   const hyd=flow(a,d,x.bounds);
   if(hyd.state==='empty')conflicts.push('No shared hydraulic interval');
   if(hyd.state==='outside')missing.push('Hydraulic inversion requires Mode II with unit delivery ratios');
   if(hyd.state==='unknown')missing.push('Four installed whole-pulse bounds');
   const low=Math.max(shapeMin,nn(d)?d:0,hyd.lower??0,ax?.min??0),hi=hyd.upper??Infinity;
   if(low>=hi)conflicts.push(low===hi?'Only boundary contact for ID':'Incompatible diameter bounds');
   const lo0=band?(low+band.down)/band.minB:null,hi0=band?(hi-band.up)/band.maxB:null;
   if(band&&lo0>=hi0&&low<hi)conflicts.push('No interior after bore allowances');
   const ringRows=cond==='manual'||!band||conflicts.length?[]:bands.rings.flatMap(r=>{
     const pair=r[cond];if(!pair)return [];
     const left=Math.max(lo0,pair[0]),right=Math.min(hi0,pair[1]);
     return left<right?[{id:r.id,lo:left,hi:right,pair}]:[];
   });
   const trials=[];
   if(x.bores?.trim()){
     const ids=x.bores.trim().split(/[,\s]+/).map(number);
     need(ids.length<=60&&ids.every(pos),'Enter up to 60 positive nominal IDs.');
     for(const id of [...new Set(ids)]){
       const min=band?id*band.minB-band.down:null,max=band?id*band.maxB+band.up:null;
       const cap=pos(min)&&faces.cap?at(faces.cap,min):null,rear=pos(min)&&faces.rear?at(faces.rear,min):null;
       const matched=ringRows.filter(v=>id>v.lo&&id<v.hi).map(r=>r.id);
       const rawSeal=bands.rings.filter(r=>Array.isArray(r[cond])&&id>r[cond][0]&&id<r[cond][1]).map(r=>r.id);
       const stroke=nn(d)&&min>d?D.demand({...a,b:d/min,D:min}).travel:null;
       const why=[];
       if(band&&min<=0)why.push('Bore range');
       if(nn(d)&&band&&min<=d)why.push('Rod');
       if(cap?.fit===false)why.push('Cap plate');
       if(rear?.fit===false)why.push('Rod plate');
       if(ax&&pos(stroke)&&stroke>ax.available)why.push('Stroke');
       if(hyd.state==='window'&&band&&(min<hyd.lower||hi<max))why.push(min<hyd.lower?'Cap flow':'Rear flow');
       if(cond!=='manual'&&band&&!rawSeal.length)why.push('No interior seal match');
       if(band&&(id===lo0||id===hi0))why.push('Boundary review');
       const status=why.length?why.join(' · '):conflicts.length?'Case conflict':!band||missing.length?'Open inputs':'Conditional';
       trials.push({id,min,max,cap,rear,matched,rawSeal,stroke,status});
     }
   }
   return {faces,minima,shapeMin,ax,box,hyd,low,hi,lo0,hi0,band,ringRows,trials,missing,conflicts};
 }
 // Two independent additions to the project's synthetic.json. These are dimensional
 // probes, never a bolt selection, tube drawing or stock assertion.
 const sample={mode:1,q:7,h:70,s:.4,b:8/76,D:76,etaC:1,etaR:1};
 function demo(){
   const holes=Array.from({length:6},(_,i)=>{
     const angle=i*Math.PI/3;
     return ['Site '+(i+1),'Outer',+(38*Math.cos(angle)).toFixed(10),+(38*Math.sin(angle)).toFixed(10),10,1].join(',');
   }).join('\n');
   return {ref:'Synthetic bore example plus access and travel checks',cond:'warm',rod:8,bores:'70, 71.2, 76',
     bounds:[33,33,32.7,32.7],cap:'Wet,bore,16,16,0,0,0,3,3,4\nOuter,44,22,22,0,0,0,3,3,4',
     rear:'Wet,bore,16,16,22,3,3,3,3,4\nOuter,44,22,22,22,3,3,3,3,4',
     capAxis:'30',rearAxis:'30',capObs:holes,rearObs:holes,
     L:60,t:16.05,cc:2,cr:2,ic:3,ir:4,use:.90,travel:32,X:500,Y:350,Z:300};
 }
 return {sample,demo,parseFace,at,minimum,axial,flow,screen,range};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveFit;
