/* Separate multi-duty assumptions from single-duty measured or S08 pulse data. */
function PumpEnvelopeView({eb,btn,field,input,table,fmt,notice,csv,select}){
 const E=PumpEnvelope,P=ValveDuty.ports,letters=['I','II','III','Common'];
 const C=PumpCombinations,modeOptions=['all','I','II','III'],splitOptions=['all','40','50','60'];
 const names=['q25','h25','diam24','len24','travel24','floor24','v24','a24','ec24','er24',...P.map(k=>k+'24')];
 const keys=[...names,'mode25','split25','basis24','ids24','cases24'];
 const valid=(k,v)=>keys.includes(k)&&typeof v==='string'&&v.length<=(k==='cases24'?4500:380)&&
    (k!=='mode25'||modeOptions.includes(v))&&(k!=='split25'||splitOptions.includes(v))&&
    (!names.includes(k)||v===''||v.trim()!==''&&Number.isFinite(+v)&&+v>=0);
 const num=v=>v?.trim()?Number(v):null;
 const lines=rows=>rows.map(r=>[r.q,r.h,r.s].join(', ')).join('\n');
 const eg=E.example();
 function demo(){return {h25:'40',q25:'7',mode25:'all',split25:'all',diam24:'8',ids24:'76, 80, 84, 87',cases24:lines(eg.cases),len24:'60',travel24:'32',
   basis24:'Study 14 geometry and assumed pulse bounds extended to all probes',ec24:'1',er24:'1',
   ...Object.fromEntries(P.map((k,i)=>[k+'24',String(eg.bounds[i])]))};}
 const defaults=(a,f,d)=>d?{}:{h25:String(a.h),q25:String(a.q),mode25:'all',split25:'all',diam24:f.rod,ec24:String(a.etaC),er24:String(a.etaR),len24:f.L,travel24:f.travel,
   ids24:a.D?String(a.D):'',cases24:lines([a])};
 function panel(a,f,d){
   const values={...defaults(a,f,d),...f};
   const entry=(k,t)=>{
     const el=input('env.'+k,values[k]??'',t,names.includes(k)?'number':'text');
     return field(t,k==='q25'||k==='h25'?el.replace('step="any"',k==='q25'?'step="0.1"':'step="1"'):el);
   };
   return `<details id="design24"><summary>Study 25 · Flow and heart-rate combinations</summary>
   <div class="row"><b>${d?'Editable Study 14 example · hypothetical limits':'My trial geometry · saved with this build and viewer case'}</b><span class="push"></span>
   ${btn('demo24',d?'Return to my inputs':'Try Study 14 example',d)+btn('export25','Combinations · CSV')}</div>
   <p>Check a pair or read the range in either direction. Each pair is independent. Missing limits stay open. ${d?'The example starts at the optional long stroke. Returning discards example edits.':'Use limits applicable across the rates and flows you compare.'} The top cards describe the single viewer case.</p>
   <div class="four">${entry('q25','Flow (L/min)')+entry('h25','Heart rate (bpm)')+
    field('Operating mode',select('env.mode25',values.mode25,modeOptions,['All three','I · Single','II · Parallel','III · Transfer'],'Operating mode'))+
    field('Move fraction',select('env.split25',values.split25,splitOptions,['All three','40%','50%','60%'],'Move fraction'))}</div>
   <div class="twocol">${entry('diam24','Fixed rod OD (mm)')+entry('ids24','Working IDs (mm) · comma separated')}</div>
   <details><summary>Delivery, travel and installed flow limits</summary>
   <p>${d?'The example reuses both Study 14 layouts, the plunger, end gaps and 90% utilisation.':'Both face layouts, plunger, end gaps and utilisation come from Faceplates in this case. Trial overrides stay here.'} Enter values valid across all rows and IDs. Blank limits stay open. Use full-pulse bounds for the installed path.</p>
   ${entry('basis24','Trace set, conditions and evidence for shared limits')}
   <div class="four">${entry('ec24','Cap ratio (0–1)')+entry('er24','Rear ratio (0–1)')+entry('len24','Inside length (mm)')+entry('travel24','Drive travel (mm)')+
   P.map(k=>entry(k+'24',k+' (L/min)')).join('')}</div>
   <div class="three">${entry('floor24','Smallest sweep (mm)')+entry('v24','Speed limit (mm/s)')+entry('a24','Accel. limit (mm/s²)')}</div></details>
   <div id="results25" aria-live="polite"></div>
   <details><summary>Study 24 · Require selected pairs together</summary>
   <p>This separate sizing calculation requires every row below in all three modes, with each row’s own move fraction. Include 7 L/min at 40 bpm only for a long-stroke comparison. Editing these rows leaves the combinations above unchanged.</p>
   ${field('Flow (L/min), rate (bpm), move fraction',`<textarea rows="5" maxlength="4500" data-vkey="env.cases24">${eb(values.cases24)}</textarea>`)}
   <div class="row">${btn('probes24','Append four design probes at all three splits',false,'link')}<span class="push"></span>${btn('export24','Envelope · CSV')}</div>
   <div id="results24" aria-live="polite"></div></details>
   <p>Check signed flow, phase, intended reversal and pressure at the chosen circuit planes. Review alternating beat volume in II and provide make-up in III. Retain a separate allowance for uncertainty, tolerances and load. No result sets eligibility.</p>
   </details>`;
 }
 function map(x,y,save,d){
   const target=document.getElementById('results25');
   try{
     const config=C.setup(x,y.mode25,y.split25),q=num(y.q25),h=num(y.h25);
     if(!x.bores.length)throw Error('Enter one or more working IDs to see flow and rate combinations.');
     if(!config.z.fixed.length&&!config.z.hard.length&&!Object.values(config.z.limits).some(v=>v!=null)&&!x.bounds.some((v,i)=>v!=null&&(i<2||config.mode!=='I')))
       throw Error('Add a travel or drive limit, a face layout or a relevant installed pulse bound. The full target range alone gives no evidence of capability.');
     const models=x.bores.map(D=>C.model(config,D));
     const results=models.map(m=>C.query(m,q,h));
     const span=w=>!w?'None':w.first===w.last?String(w.first):w.first+'–'+w.last;
     const range=r=>r.count===0?'None':r.count===1?fmt(r.min,1):fmt(r.min,1)+'–'+fmt(r.max,1);
     const header=['ID mm','L/min at '+h+' bpm','bpm at '+q+' L/min','bpm for 2–7 L/min','Pairs / '+C.N,'Requested pair'];
     const rows=results.map((o,i)=>[fmt(models[i].D,2),range(o.row),span(o.request),span(o.full),String(o.total),
       o.why?'<span class="pill bad">'+eb(o.why)+'</span>':'<b>Within limits entered</b>']);
     const open=config.missing.concat(y.basis24?.trim()?[]:['Source of shared limits']);
     target.innerHTML=(open.length?'<p class="fine"><b>Partial screen</b> · Open inputs · '+open.join(', ')+'.</p>':'')+table(header,rows)+
       '<p>Requested net delivery · <b>'+fmt(1000*q/h,2)+' mL/beat</b>. Whole rates from 40 to 180 bpm and flow commands from 2 to 7 L/min in 0.1 steps. Ranges round inwards. All three means the shared range across the selected configurations.</p>'+
       notice((d?'Illustration only. ':'')+'Loaded capability, pressure and waveform remain unverified. Pair counts describe control settings, with no weighting or score.')+
       '<details><summary>Stroke needed for this pair and limiting conditions</summary>'+
       table(['ID mm','Min sweep mm','Max sweep mm','Lower flow limit','Upper flow limit'],results.map((o,i)=>
       [fmt(models[i].D,2),fmt(o.minStroke,3),fmt(o.maxStroke,3),eb(o.row.lower||o.why),eb(o.row.upper||o.why)]))+
       '<p>One governing condition is shown for each edge. The 2 and 7 L/min labels indicate the target range. Required sweeps are mathematical demands even where a limit prevents operation. Both plates remain installed.</p></details>';
     if(save)csv('Combinations_25_'+save,[
       ['Study 25',save,d?'Synthetic limits':'Trial limits','Loaded performance unverified'],['Source',y.basis24],
       ['Mode',y.mode25,'Movement %',y.split25,'Shared hardware, both faceplates'],['Requested Q (L/min)',q,'Requested H (bpm)',h],
       ['Open',...open],['Lengths in mm. Speed in mm/s. Acceleration in mm/s². Ratios dimensionless.'],
       ...['rod','L','travel','t','cc','cr','ic','ir','use','etaC','etaR','floor','v','a','cap','rear','capObs','rearObs','capAxis','rearAxis'].map(k=>[k,x[k]]),
       ['Usable mm',config.z.limits.stroke],['Installed L/min',...P],['Bounds',...x.bounds],
       [...header,'Min stroke mm','Max stroke mm'],...rows.map((row,i)=>[...row.slice(0,-1),results[i].why||'Within limits entered',results[i].minStroke,results[i].maxStroke]),
       ['ID mm','bpm','Continuous lower bound L/min','Continuous upper bound L/min','First command L/min','Last command L/min','Command count','Lower cause','Upper cause','Conflict'],
       ...models.flatMap(m=>C.rates.map(H=>{const r=C.band(m,H);return [m.D,H,r.lo,r.hi,r.min,r.max,r.count,r.lower,r.upper,r.reason];}))]);
   }catch(e){target.innerHTML=notice(eb(e.message),true);}
 }
 function refresh(a,f,d,save,save25=null){
   const target=document.getElementById('results24');if(!target)return;
   const target25=document.getElementById('results25');
   target25.innerHTML='';
   try{
     const y={...defaults(a,f,d),...f},base=d?eg:f;
     const bores=(y.ids24||'').trim()?y.ids24.trim().split(/[,\s]+/).map(Number):[];
     if(bores.length>60)throw Error('Use up to 60 trial IDs.');
     const x={...base,bores,rod:num(y.diam24),L:num(y.len24),travel:num(y.travel24),
       bounds:P.map(k=>num(y[k+'24'])),etaC:num(y.ec24),etaR:num(y.er24),v:num(y.v24),a:num(y.a24),floor:num(y.floor24)};
     if(!d)for(const k of ['t','cc','cr','ic','ir','use'])x[k]=num(f[k]);
     map(x,y,save25,d);
     x.cases=(y.cases24||'').split(/\r?\n/).filter(r=>r.trim()).map(row=>{
       const parts=row.split(/[,\t]/).map(num);
       if(parts.length!==3)throw Error('Use three columns per row.');
       return {q:parts[0],h:parts[1],s:parts[2]};
     });
     const cases=x.cases;
     const r=E.solve(x),j=r.joint,opt=r.optimum,vol=cases.map(k=>1000*k.q/k.h);
     const edges=j.edges.map(o=>[o.name,o.side,fmt(o.v,3),o.at]);
     const windows=[...r.parts,j].map((w,i)=>[letters[i],w.status==='empty'?'Empty':w.status==='boundary'?'Boundary only':fmt(w.lo,3)+' – '+(w.hi===Infinity?'open':fmt(w.hi,3))]);
     const desc=windows.map(([k,v])=>k+' · '+v).join('    /    ');
     const header=['ID mm','Sweep mm','Max mL/beat¹','Peak mm/s','Peak m/s²','Cap N/kPa','Cap L/min','Rear L/min','Screen'];
     const rows=r.trials.map(o=>[fmt(o.D,2),fmt(o.min,3)+' – '+fmt(o.max,3),fmt(o.volumeMax,1),fmt(o.v),fmt(o.a/1000,3),fmt(o.area,3),fmt(Math.max(...o.peaks.slice(0,2)),4),fmt(Math.max(...o.peaks.slice(2)),4),
       j.status==='empty'||o.D<j.lo||o.D>j.hi?'Outside':o.D===j.lo||o.D===j.hi?'Boundary':'Inside*']);
     const message='Working ID (mm) · '+desc;
     target.innerHTML=notice(message,j.status==='empty'||j.status==='boundary')+
       '<p>'+cases.length+' rows × 3 modes · '+fmt(Math.min(...vol))+' – '+fmt(Math.max(...vol))+' mL/beat · usable stroke '+fmt(r.limits.stroke,3)+' mm.</p>'+
       (j.hard.length?notice(j.hard[0]+(j.hard.length>1?' · '+(j.hard.length-1)+' more in CSV':''),true):'')+
       (opt?notice('Largest common demand increase under entered upper limits · '+fmt((opt.factor-1)*100,4)+'% near '+fmt(opt.lo,3)+' mm'+(opt.hi-opt.lo>.001?' to '+fmt(opt.hi,3)+' mm':'')+'. This is an arithmetic limit at fixed rates and splits.'): '')+
       (rows.length?table(header,rows):'')+
       '<p>¹ Travel alone sets this mean volume limit across the three modes. Multiply by rate and divide by 1,000 for L/min. * Inside the entered constraints only. The rod OD is a strict lower limit. Peak columns report the largest value across all rows and moves.</p>'+
       '<details><summary>Binding limits and governing cases</summary>'+table(['Constraint','ID bound','mm','One governing mode · flow/rate · split'],edges)+
       '<p>At each ID the smallest sweep tests controllability. Increasing ID reduces peak speed and increases cap thrust per kPa. The command assumes a quintic move and Mode II holds after each move.</p></details>'+
       (r.missing.length||!y.basis24?.trim()?notice('Open · '+[...r.missing,...(!y.basis24?.trim()?['Source of limits']:[])].join(', ')): '');
     if(save)csv('Envelope_24_'+save,[
       ['Study 24',save,d?'Editable synthetic trial':'Design probes',y.basis24],['Actual ID screen only. Check pressure and waveform separately.'],
       ...['rod','L','travel','t','cc','cr','ic','ir','use','etaC','etaR','floor','v','a','cap','rear','capObs','rearObs','capAxis','rearAxis'].map(k=>[k,x[k]]),
       ['Installed L/min',...P],['Bounds',...x.bounds],['Q L/min','H bpm','Move fraction'],...cases.map(o=>[o.q,o.h,o.s]),
       ['Open',...r.missing],['Available mm',r.limits.stroke],['Mode','Working ID mm'],...windows,...j.hard.map(s=>['Conflict',s]),
       ['Condition','Side','mm','Governing case'],...j.edges.map(o=>[o.name,o.side,o.v,o.at]),
       ['Common multiplier',opt?.factor,'At ID mm',opt?.lo,opt?.hi],header,...rows,
       ['ID mm','Min mm','Max mm','v mm/s','a mm/s²','Cap N/kPa','CI L/min','CO L/min','RI L/min','RO L/min','II alternating fraction','III max make-up mL','Travel-only max mL/beat'],
       ...r.trials.map(o=>[o.D,o.min,o.max,o.v,o.a,o.area,...o.peaks,o.alt,o.makeup,o.volumeMax])]);
   }catch(e){target.innerHTML=notice(eb(e.message),true);if(!target25.innerHTML)target25.innerHTML=target.innerHTML;}
 }
 return {demo,valid,panel,refresh,probes:lines(E.probes)};
}
