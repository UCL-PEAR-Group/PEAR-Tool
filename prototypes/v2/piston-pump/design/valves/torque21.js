/* Study 21. One uniform setting per physical bolt group. Assemble at zero
 * differential. Local service bounds are already factored in Study 15.
 * Intersect necessary conditions only. No shared-stack equilibrium solution. */
const Torque21=(()=>{
 const H=typeof Fastener20==='undefined'?require('./fastener20.js'):Fastener20;
 const fields={
   close21:'Minimum to close per bolt (N)',basis21:'Source for local closure, retained clamp and joint ceiling',
   method21:'Torque basis',dialErr21:'Total torque error ± fraction',
   runLo21:'Min running torque (N·m)',runHi21:'Max running torque (N·m)'};
 const methods={net:'Effective torque after compensation',dial:'Total wrench torque'};
 const finite=Number.isFinite;
 const wider=(hi,lo)=>hi-lo>32*Number.EPSILON*Math.max(Math.abs(hi),Math.abs(lo));
 const calibration=mode=>mode==='dial'?['dialErr21','runLo21','runHi21']:['err'];
 function bounds(lo,hi,x){
   const {d,kLo,kHi,method21:m}=x;
   if(![lo,hi].every(finite)||lo<=0||!wider(hi,lo))throw Error('No positive preload interval.');
   if(!Object.hasOwn(methods,m))throw Error('Choose the measured torque basis.');
   if(![d,kLo,kHi].every(finite)||d<=0||kLo<=0||kHi<kLo)throw Error('Check diameter and ordered positive K bounds.');
   const total=m==='dial',rLo=total?x.runLo21:0,rHi=total?x.runHi21:0;
   if(![rLo,rHi].every(finite)||rLo<0||rHi<rLo)throw Error('Enter both ordered running torque bounds.');
   // Highest running torque consumes the most available clamp-generating torque.
   const A=kHi*(d/1000)*lo+rHi,B=kLo*(d/1000)*hi+rLo;
   if(!finite(A+B)||!(A>0&&B>0))throw Error('Check torque units and scale.');
   const limit=wider(B,A)?(B-A)/(B+A):null,u=total?x.dialErr21:x.err;
   if(u==null)return {limit};
   if(!finite(u)||u<0||u>=1)throw Error('Use a fractional uncertainty from 0 to below 1.');
   const lower=A/(1-u),upper=B/(1+u),width=1000*(upper-lower);
   if(![lower,upper,width].every(finite))throw Error('Torque outside numerical range.');
   return {limit,lower,upper,width,positive:wider(upper,lower)};
 }
 // Records contain parsed joint values (x), Study 15 (r) and Study 19 (s).
 function review(current,other){
   const shared=current.x.path20==='shared'||other?.x.path20==='shared';
   const ends=shared?[current,other].filter(Boolean).sort((a,b)=>a.face.localeCompare(b.face)):[current];
   const open=[],checks=[],conflicts=[],ranges=[],result={open,checks,conflicts,ranges,shared,status:'Open'};
   const [a,b]=ends.map(e=>e.x);
   if(shared){
     if(!b){open.push('Supply both records for shared ties.');return result;}
     open.push(...H.shared(a,b));
     if([a.phi,b.phi,a.n].every(finite)){
       const pitch=360/a.n,phase=(a.phi%360)+(b.phi%360)-180;
       if(Math.abs(phase-pitch*Math.round(phase/pitch))>=1e-7)open.push('Align the mirrored bolt positions.');
     }
   }else if(!['local','blind'].includes(a.path20))open.push('Select retention in section 3.');
   for(const {face,x,r,s,error} of ends){
     const label=face==='cap'?'Cap':'Rod',need=t=>open.push(label+' · '+t);
     if(x.route19!=='ring'){
       need(x.route19==='gasket'?'Gasket contact and sharing deferred.':'Select the static seal in section 4.');
       continue;
     }
     if(error){need(error);continue;}
     const force=s.loads.find(([key])=>key==='Ring force at closure')?.[1];
     if(s.errors.length)need(s.errors.join(' '));
     else if(!finite(force))need('Supply groove and assembly line force in sections 4 and 5.');
     if(!finite(x.close21)||x.close21<=0)need('Justify a positive closure floor per bolt.');
     else if(finite(force)&&finite(x.n)&&wider(force,x.n*x.close21))need('Closure floor cannot supply the whole ring force.');
     if(!x.basis21?.trim())need('Record the source for both local clamp limits and the ceiling.');
     if(!r?.envelope){need('Complete the layout, loads and service clamp bounds.');continue;}
     const h=H.assess(x);
     const blocks=[...new Set([...r.conflicts.filter(t=>!t.includes('torque')&&!t.includes('preload interval')),...h.errors])];
     if(blocks.length)conflicts.push(label+' · '+blocks.join(', '));
     const issues=[...new Set([...s.pending,...h.open,...r.missing.filter(t=>t!=='Torque calibration')])];
     if(issues.length)checks.push(label+' · '+issues.join(', '));
     if(finite(x.close21)&&x.close21>0)ranges.push({label:label+' · closure',lo:x.close21,hi:x.capacity,reason:'assembly'});
     for(const {name,limits,b} of r.rows){
       const relief=x.Chi*b.compression>x.seat+(1-x.Clo)*b.q;
       ranges.push({label:label+' · '+name,lo:limits.fMin,hi:limits.fMax,reason:relief?'bolt unloading':'retained clamp'});
     }
   }
   if(shared&&ends.every(e=>e.r?.envelope)){
     const names=e=>JSON.stringify(e.r.rows.map(z=>z.name).sort());
     if(names(ends[0])!==names(ends[1]))open.push('Match simultaneous case labels on both faces.');
   }
   if(open.length)return result;
   const low=ranges.reduce((v,w)=>w.lo>v.lo?w:v),high=ranges.reduce((v,w)=>w.hi<v.hi?w:v);
   Object.assign(result,{low,high});
   if(!wider(high.hi,low.lo)){result.status='No preload overlap';return result;}
   // A single calibration on either end is sufficient for a shared group.
   const source=ends.find(e=>e.x.method21)||ends[0],ref=source.x;
   if(shared&&a.method21&&b.method21&&['method21',...calibration(a.method21)].some(k=>a[k]!==b[k])){
     open.push('Reconcile the shared tightening method and calibration.');return result;
   }
   result.method=methods[ref.method21];
   if(result.method){
     result.source=source.face==='cap'?'Cap':'Rod';
     result.calibration=Object.fromEntries(['d','kLo','kHi',...calibration(ref.method21)].map(k=>[k,ref[k]]));
   }
   try{result.t= bounds(low.lo,high.hi,ref);}
   catch(e){open.push(e.message);return result;}
   const t=result.t;
   if(t.limit===null)result.status='No torque overlap even at zero error';
   else if(t.positive==null)open.push('Enter uncertainty for the selected method.');
   else if(!t.positive)result.status='No torque overlap';
   else result.status=conflicts.length?'Joint conflict · arithmetic overlap only':'Conditional overlap';
   return result;
 }
 return {bounds,review,fields,methods};
})();
if(typeof module==='object'&&module.exports)module.exports=Torque21;
