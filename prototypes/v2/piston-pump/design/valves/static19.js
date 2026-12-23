/* Study 19 | Specification of one cylinder-to-faceplate seal.
 * No loads inferred from geometry alone. One set of conditions at a time.
 * Keep the joint preload, event ring reaction and assembly effort distinct. */
const StaticSeal19=(()=>{
 const common={route19:'Seal construction',media19:'Fluid, temperature range, conditioning and dwell'};
 const ring={sealPart:'O-ring · compound, hardness, ID × section, part reference',
   sealBasis:'Compression curve, applicable squeeze, source and uncertainty',
   lineClose19:'Assembly line force (N/mm)'};
 const gasket={sheetPart19:'Gasket · material, thickness, profile and part reference',
   sheetBasis19:'Stress source, leakage criterion, conditions and uncertainty',
   area19:'Effective loaded area (mm²)',initial19:'Min seating stress (MPa)',
   service19:'Min service stress (MPa)',maximum19:'Max assembly stress (MPa)'};
 const evidence={...common,...ring,...gasket};
 const texts=['route19','media19','sealPart','sealBasis','sheetPart19','sheetBasis19'];
 const active=v=>({...common,...(v.route19==='gasket'?gasket:v.route19==='ring'?ring:
   {sealPart:ring.sealPart,sealBasis:ring.sealBasis})});
 const given=v=>v!=null&&String(v).trim()!=='';
 const rows=v=>{
   const ringMode=v.route19==='ring',sheet=v.route19==='gasket';
   const pending=[],errors=[],loads=[];
   if(!ringMode&&!sheet)return {pending:['Choose a construction for this end.'],errors,loads};
   const ask=(k,name)=>{
     if(!given(v[k])){pending.push(name);return null;}
     const n=Number(v[k]);
     if(!(n>0&&Number.isFinite(n))){errors.push(name+' must be positive.');return null;}
     return n;
   };
   const add=(label,f)=>{
     if(!(Number.isFinite(f)&&f>0))errors.push('Check units and magnitudes.');
     else loads.push([label,f]);
   };
   if(!given(v.ref))pending.push('Drawing and load cases');
   if(!given(v.media19))pending.push('Service conditions');
   if(!given(sheet?v.sheetPart19:v.sealPart))pending.push('Part and material');
   if(!given(sheet?v.sheetBasis19:v.sealBasis))pending.push('Applicable data and limits');
   if(ringMode){
     const od=ask('gOD','Groove OD'),w=ask('width','Groove width');
     const line=ask('lineClose19','Assembly force per length');
     if(od&&w){
       if(od<=2*w||(given(v.bore)&&od-2*w<=+v.bore)||(given(v.od)&&od>=+v.od))errors.push('Check both lands around the groove.');
       else{
         // Study 16 reference uses the same width and OD, at one dimension case.
         const length=Math.PI*(od-w);
         if(line)add('Ring force at closure',length*line);
         if(given(v.line16)&&given(v.test16)){
           const valid=String(v.cases||'').split(/\r?\n/).some(s=>s.split(/[,\t]/)[0].trim()===v.test16);
           if(!valid)pending.push('Match the Study 16 event to the current load cases');
           else if(+v.line16===0)loads.push(['Additional reaction at '+v.test16,0]);
           else add('Additional reaction at '+v.test16,length*Number(v.line16));
         }else pending.push('Service event and line reaction in Seal uniformity');
       }
     }
     if(!['sMin','sMax','cLo','cHi','hLo','hHi','minWidth','fill'].every(k=>given(v[k])))pending.push('Gland and squeeze limits in section 5');
   }else{
     const area=ask('area19','Effective area'),lo=ask('initial19','Minimum seating stress'),
       run=ask('service19','Minimum service stress'),hi=ask('maximum19','Maximum assembly stress');
     if(lo&&hi&&lo>=hi)errors.push('No positive assembly stress interval. Check the stated limits.');
     if(area){
       if(lo)add('Minimum at assembly',area*lo);
       if(hi)add('Maximum at assembly',area*hi);
       if(run)add('Minimum retained in service',area*run);
     }
   }
   // Preserve partial inputs. Do not present inconsistent limits as usable forces.
   return {pending,errors,loads:errors.length?[]:loads};
 };
 function summary(v){
   const result=rows(v);
   const parts=Object.entries(active(v)).filter(([k])=>given(v[k])).map(([k,t])=>t+' = '+v[k]);
   if(v.route19==='ring'){
     for(const [key,label] of [['gOD','Groove OD mm'],['width','Groove width mm'],['test16','Event'],['line16','Net reaction N/mm']])
       if(given(v[key]))parts.push(label+' = '+v[key]);
   }
   for(const [label,n] of result.loads)parts.push(label+' (N/face, provisional) = '+n.toPrecision(6));
   if(result.pending.length)parts.push('Open · '+result.pending.join(', '));
   if(result.errors.length)parts.push('Check · '+result.errors.join(' '));
   return parts.join(' | ');
 }
 return {evidence,texts,active,rows,summary};
})();
if(typeof module==='object'&&module.exports)module.exports=StaticSeal19;
