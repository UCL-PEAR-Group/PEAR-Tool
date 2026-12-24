/* Study 20 | Purchased hardware, S09. Dimensions in mm, N and MPa.
 * One bearing datum, one face, one tolerance case. No catalogue defaults.
 * Every diagnostic is separate from approval of an installation torque. */
const Fastener20=(()=>{
 const fields={
   path20:'Retention',condition20:'Turned part, finish, lubricant, locking feature and reuse',
   env20:'Head, nut, drive and washer sizes · drawing and tolerances',
   tip20:'Tip to last full thread (mm)',entry20:'Entry to first full thread (mm)',
   female20:'Full internal thread span (mm)',stop20:'Entry to first obstruction (mm)',
   major20:'Max passing diameter (mm)',inside20:'Effective bearing ID (mm)',
   rating20:'Certified bolt proof load (N)',mate20:'Nut proof or thread strength basis, limits and source',
 };
 const paths={shared:'Shared through-bolt',local:'Independent through-bolt',blind:'Independent blind thread'};
 const texts=['path20','condition20','env20','mate20'];
 const has=(x,...k)=>k.every(key=>Number.isFinite(x[key]));
 const nonempty=x=>x!=null&&String(x).trim()!=='';
 function fit(x){
   const errors=[],open=[],z={errors,open};
   const ok=(key,zero=false)=>{
     if(!has(x,key))return false;
     if(x[key]<0||(!zero&&x[key]===0)){errors.push('Check '+key+' dimension.');return false;}
     return true;
   };
   if(!Object.hasOwn(paths,x.path20||''))open.push('Retention type');
   const base=['length','thread','grip','engage'].map(k=>ok(k)).every(Boolean);
   if(!base)open.push('Length, full thread, grip and required overlap');
   if(base){
     z.reach=x.length-x.grip;
     if(z.reach<x.engage||x.thread<x.engage)errors.push('Insufficient length for required engagement.');
     if(x.thread>x.length)errors.push('Full external thread exceeds length.');
   }
   if(x.path20==='blind'){
     if(!ok('stop20'))open.push('Limiting blind depth');
     else if(base){
       z.clear=x.grip+x.stop20-x.length;
       if(z.clear<=0)errors.push('No positive tip clearance at this depth.');
     }
   }
   const complete=ok('tip20',true)&&ok('entry20',true)&&ok('female20');
   if(!complete)open.push('Full thread endpoints');
   // Invert the overlap condition before an under-head length is known.
   // For fixed fully formed span, the shank/run-out must end by internal start.
   if(complete&&['grip','thread','engage'].every(k=>has(x,k)&&x[k]>0)){
     if(Math.min(x.female20,x.thread)<x.engage)errors.push('Full thread span is shorter than required engagement.');
     else{
       z.low=Math.max(x.grip+x.entry20+x.engage,x.thread)+x.tip20;
       z.high=x.grip+x.entry20+x.thread+x.tip20;
       if(x.path20==='blind'&&x.stop20>0){
         z.stop=x.grip+x.stop20;
         if(z.stop<=z.low)errors.push('Blind depth prevents the required engagement.');
       }
     }
   }
   if(base&&complete){
     const first=x.length-x.tip20-x.thread,last=x.length-x.tip20;
     const start=x.grip+x.entry20,end=start+x.female20;
     if(first<0||![first,last,start,end].every(Number.isFinite)){
       errors.push('Check length, tip and external thread span.');return z;
     }
     z.overlap=Math.max(0,Math.min(last,end)-Math.max(first,start));
     z.reserve=z.overlap-x.engage;
     z.runout=start-first;
     if(z.reserve<0&&!errors.some(s=>s.includes('engagement')))errors.push('Insufficient full thread engagement.');
     if(z.runout<0)errors.push('Plain shank or run-out can enter the internal thread.');
     if(x.path20==='blind'&&has(x,'stop20')&&x.entry20>=x.stop20)errors.push('Obstruction at or before full internal thread.');
   }
   return z;
 }
 function assess(x,envelope=null){
   const f=fit(x),open=[...f.open],errors=[...f.errors],values=[];
   const add=(label,value,unit)=>{
     if(value==null)return;
     if(!Number.isFinite(value)){errors.push('Invalid scale for '+label);return;}
     values.push([label,value,unit]);
   };
   add('Min length for reach at fixed thread span',f.low,'mm');
   add('Max length before run-out at this span',f.high,'mm');
   add('Length must also stay below',f.stop,'mm');
   add('Projection beyond grip',f.reach,'mm');
   add('Full thread overlap',f.overlap,'mm');
   add('Reserve over required engagement',f.reserve,'mm');
   add('Run-out clearance at entry',f.runout,'mm');
   add('Tip clearance',f.clear,'mm');
   if(has(x,'hole','major20')){
     if(!(x.major20>0&&x.hole>0))errors.push('Use positive passage diameters.');
     else{
       const c=(x.hole-x.major20)/2;
       add('Radial clearance before positional error',c,'mm');
       if(c<=0)errors.push('No radial clearance.');
     }
   }else open.push('Hole and passing diameters');
   // Only an uninterrupted, flat, fully supported annulus. No local stress estimate.
   if(has(x,'washer','inside20','hole')){
     if(!(x.washer>x.inside20&&x.inside20>=x.hole&&x.hole>0))errors.push('Bearing OD must exceed the effective ID, which must cover the hole.');
     else{
       const area=Math.PI/4*(x.washer-x.inside20)*(x.washer+x.inside20);
       add('Reference bearing area',area,'mm²');
       add('Mean face pressure per kN',1000/area,'MPa/kN');
     }
   }else open.push('Supported bearing footprint');
   if(has(x,'As','Sp')&&x.As>0&&x.Sp>0)add('Nominal proof reference',x.As*x.Sp,'N');
   if(has(x,'rating20')){
     if(x.rating20<=0)errors.push('Use a positive certified proof load.');
     else{
       add('Supplier proof rating',x.rating20,'N');
       if(has(x,'capacity')&&x.capacity>=x.rating20)errors.push('Axial ceiling reaches or exceeds certified bolt proof.');
     }
   }
   if(has(x,'As')&&x.As<=0||has(x,'Sp')&&x.Sp<=0)errors.push('Use positive tensile area and proof stress.');
   if(!has(x,'rating20')&&!has(x,'As','Sp'))open.push('Applicable proof evidence');
   if(has(x,'d','kLo','kHi')){
     if(x.d<=0||x.kLo<=0||x.kHi<x.kLo)errors.push('Check diameter and K range.');
     else{
       add('Low effective torque per kN',x.kLo*x.d,'N·m/kN');
       add('High effective torque per kN',x.kHi*x.d,'N·m/kN');
       add('K spread',x.kHi/x.kLo,'ratio');
     }
   }else open.push('Thread diameter and K bounds');
   if(envelope?.preloadWindow&&envelope.fMin>0&&has(x,'err')&&x.err>=0&&x.err<1){
     const limit=(envelope.fMax/envelope.fMin)*(1-x.err)/(1+x.err);
     add('K spread must be below',limit,'ratio');
     if(limit<=1)errors.push('Tool uncertainty alone closes this preload interval.');
     else if(has(x,'kLo','kHi')&&x.kLo>0&&x.kHi/x.kLo>=limit)errors.push('K spread leaves no positive effective torque interval.');
   }
   if(!has(x,'d','pitch')||x.d<=0||x.pitch<=0)open.push('Nominal diameter and pitch');
   if(!nonempty(x.part)||!nonempty(x.mates)||!nonempty(x.env20))open.push('Hardware drawings');
   if(!nonempty(x.condition20)||!nonempty(x.quality))open.push('Assembly and test evidence');
   if(!nonempty(x.mate20))open.push('Mating capacity');
   return {open,errors,values};
 }
 function shared(a,b){
   if(a.path20!=='shared'&&b.path20!=='shared')return [];
   if(a.path20!=='shared'||b.path20!=='shared')return ['Confirm shared retention at both ends.'];
   const same=['part','n','pcd','d','pitch','length','thread','grip','tip20','entry20','female20','As','Sp','rating20','kLo','kHi'];
   const mismatch=same.filter(k=>nonempty(a[k])&&nonempty(b[k])&&(k==='part'?a[k].trim()!==b[k].trim():+a[k]!==+b[k]));
   const missing=same.filter(k=>nonempty(a[k])!==nonempty(b[k]));
   return [...(mismatch.length?['Conflicting shared tie data · '+mismatch.join(', ')]:[]),
     ...(missing.length?['Confirm missing shared fields · '+missing.join(', ')]:[])];
 }
 return {fit,fields,texts,paths,assess,shared};
})();
if(typeof module==='object'&&module.exports)module.exports=Fastener20;
