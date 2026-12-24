/* Separate multi-duty assumptions from single-duty measured or S08 pulse data. */
function PumpEnvelopeView({eb,btn,field,input,table,fmt,notice,csv,select}){
 const drive28=PumpActuatorView({btn,field,select,input,table,fmt,notice,csv,eb});
 const cap27=PumpCapacityView({btn,field,select,input,table,fmt,notice,csv,eb});
 const E=PumpEnvelope,P=ValveDuty.ports,letters=['I','II','III','Common'];
 const C=PumpCombinations,modeOptions=['all','I','II','III'],splitOptions=['all','40','50','60'];
 const names=['t26','cap26','rear26','use26','q25','h25','diam24','len24','travel24','floor24','v24','a24','ec24','er24',...P.map(k=>k+'24')];
 const keys=[...names,'mode25','split25','basis24','ids24','cases24','duties26'];
 const valid=(k,v)=>drive28.valid(k,v)||cap27.valid(k,v)||keys.includes(k)&&typeof v==='string'&&v.length<=(['cases24','duties26'].includes(k)?4500:380)&&
    (k!=='mode25'||modeOptions.includes(v))&&(k!=='split25'||splitOptions.includes(v))&&
    (!names.includes(k)||v===''||v.trim()!==''&&Number.isFinite(+v)&&+v>=0);
 const num=v=>v?.trim()?Number(v):null;
 const lines=rows=>rows.map(r=>[r.q,r.h,r.s].join(', ')).join('\n');
 const eg=E.example();
 function demo(){return {...drive28.motor.trial(),t26:String(eg.t),cap26:String(eg.cc+eg.ic),rear26:String(eg.cr+eg.ir),use26:String(eg.use),
   duties26:'5, 70\n7, 50\n2, 180',h25:'70',q25:'5',mode25:'II',split25:'all',diam24:'8',ids24:'76, 80, 84, 87',cases24:lines(eg.cases),len24:'60',travel24:'32',
   basis24:'Study 14 geometry and assumed pulse bounds extended to all probes',ec24:'1',er24:'1',
   ...Object.fromEntries(P.map((k,i)=>[k+'24',String(eg.bounds[i])]))};}
 const gap=(basic,extra,fallback)=>num(basic)!=null&&num(extra)!=null?String(num(basic)+num(extra)):
    (num(basic)==null&&num(extra)==null?String(fallback??''):'');
 const defaults=(a,f,d)=>d?{}:{t26:f.t||String(a.thick??''),cap26:gap(f.cc,f.ic,a.gT),rear26:gap(f.cr,f.ir,a.gB),
   use26:f.use||'',duties26:a.q+', '+a.h,h25:String(a.h),q25:String(a.q),mode25:'all',split25:'all',diam24:f.rod,ec24:String(a.etaC),er24:String(a.etaR),len24:f.L,travel24:f.travel,
   ids24:a.D?String(a.D):'',cases24:lines([a])};
 function panel(a,f,d){
   const values={...defaults(a,f,d),...f};
   const entry=(k,t)=>{
     const el=input('env.'+k,values[k]??'',t,names.includes(k)?'number':'text');
     return field(t,k==='q25'||k==='h25'?el.replace('step="any"',k==='q25'?'step="0.1"':'step="1"'):el);
   };
   return `<details id="design24"><summary>Study 29 · Motor demand for both actuators</summary>
   <div class="row"><b>${d?'Editable example · illustrative inputs':'Trial bores · no length lock'}</b><span class="push"></span>
   ${btn('demo24',d?'Return to my inputs':'Try worked example',d)+btn('export28','Actuators · CSV')}</div>
   <p>Use a candidate bore for each valve layout. The sizing rows set the minimum travel. Add capacity for more combinations below. ${d?'These example duties and dimensions are editable. Returning discards example edits.':'The first row starts from the viewer. Add compatible duties under the same delivery assumptions.'}</p>
   <div class="twocol"><div>
   ${field('Sizing rows · L/min, bpm, optional mode',`<textarea rows="3" maxlength="4500" data-vkey="env.duties26">${eb(values.duties26)}</textarea>`)}
   <p class="fine">Use I, II or III as a third entry. Omit for all modes. Keep each flow paired with its rate.</p></div>
   <div>${entry('ids24','Trial working IDs (mm) · comma separated')+entry('diam24','Rod OD for this comparison (mm)')}</div></div>
   <div class="four">${entry('t26','Plunger (mm)')+entry('cap26','Cap gap (mm)')+entry('rear26','Rod gap (mm)')+entry('use26','Utilisation (0–1)')}</div>
   <p class="fine">Include inward projections once in each minimum gap. Check thickness and gaps again if the bore changes the assembly. A blank utilisation leaves the reserve open.</p>
   <details><summary>Delivery ratios, drive and installed valve limits</summary>
   <p>${d?'Study 14 example. Valve and drive limits are hypothetical.':'The current Faceplates record supplies both layouts. Sizing overrides stay here.'} Use values valid for the cases and IDs compared. Separate different loads into their own trials. Blank limits stay open.</p>
   ${entry('basis24','Load cases, geometry revisions and source of shared limits')}
   <div class="three">${entry('ec24','Cap ratio (0–1)')+entry('er24','Rear ratio (0–1)')+entry('travel24','Shared travel (mm)')}</div>
   <div class="four">${P.map(k=>entry(k+'24',k+' (L/min)')).join('')}</div>
   <div class="three">${entry('floor24','Smallest sweep (mm)')+entry('v24','Speed limit (mm/s)')+entry('a24','Accel. limit (mm/s²)')}</div></details>
   ${cap27.controls(values)}
   ${drive28.controls(values)}
   <h3>Test a pair on the calculated barrels</h3>
   <p>Changing this request leaves each calculated length unchanged. Use the sizing rows above to change the design target. Top cards describe the viewer’s single case.</p>
   <div class="four">${entry('q25','Flow (L/min)')+entry('h25','Heart rate (bpm)')+
    field('Operating mode',select('env.mode25',values.mode25,modeOptions,['All three','I · Single','II · Parallel','III · Transfer'],'Operating mode'))+
    field('Move fraction',select('env.split25',values.split25,splitOptions,['Design splits','40%','50%','60%'],'Move fraction'))}</div>
   <div id="output28" aria-live="polite"></div>
   <h3>Study 30 · Export a motion case</h3>
   <p>Select one test command for the local C++ model. The export retains the calculated barrel and the smaller operating stroke when applicable. It requires both delivery ratios to be 1.</p>
   <div class="row" id="case30"></div>
   <p class="fine">Ideal displacement only. Mode III needs make-up flow. Check electrical demand separately below. Keep the full study alongside this file. See simulation/README.md in the checkout for the CAD and verification steps.</p>
   ${drive28.motor.controls(values)}
   <details><summary>Study 27 · Reference capacity with quintic piston motion</summary>
   <div class="row">${btn('export27','Capacity · CSV')}</div>
   <p>Reference uses all three sizing splits without the Study 28 shaft or pin limits. The default test split here is all three.</p>
   <div id="capacity27" aria-live="polite"></div>
   <div id="motion27" aria-live="polite"></div></details>
   <details><summary>Study 26 · Minimum length for the required duties only</summary>
   <div class="row">${btn('export26','Sizing · CSV')}</div>
   <p>The original length calculation and test below use only the sizing rows. Additional coverage from Study 27 is excluded.</p>
   <div id="results26" aria-live="polite"></div>
   <div id="derived26" aria-live="polite"></div></details>
   <details><summary>Study 25 · Compare an existing cylinder separately</summary>
   <p>Check the same request and limits with a supplied inside length and the original Faceplates geometry. This length and the original plunger and gap settings apply only to Studies 24 and 25.</p>
   <div class="row">${entry('len24','Supplied inside length (mm)')+btn('export25','Existing cylinder · CSV')}</div>
   <div id="results25" aria-live="polite"></div>
   <details><summary>Study 24 · Require selected pairs together</summary>
   <p>This separate sizing calculation requires every row below in all three modes, with each row’s own move fraction. Include 7 L/min at 40 bpm only for a long-stroke comparison. Editing these rows leaves the combinations above unchanged.</p>
   ${field('Flow (L/min), rate (bpm), move fraction',`<textarea rows="5" maxlength="4500" data-vkey="env.cases24">${eb(values.cases24)}</textarea>`)}
   <div class="row">${btn('probes24','Append four design probes at all three splits',false,'link')}<span class="push"></span>${btn('export24','Envelope · CSV')}</div>
   <div id="results24" aria-live="polite"></div></details></details>
   <p>Check signed flow, phase, intended reversal and pressure at the chosen circuit planes. Review alternating beat volume in II and provide make-up in III. Retain a separate allowance for uncertainty, tolerances and load. No result sets eligibility.</p>
   </details>`;
 }
 function sizeBarrels(x,y,save,d,save27,save28,save29){
   const target=document.getElementById('results26'),derived=document.getElementById('derived26');
   const B=PumpBarrel;
   try{
     const cases=B.read(y.duties26);
     const trial={...x,t:num(y.t26),cc:num(y.cap26),cr:num(y.rear26),ic:0,ir:0,use:num(y.use26),L:null};
     if(!x.bores.length)throw Error('Enter trial working IDs in mm. The cylinder length is calculated.');
     const designs=x.bores.map(D=>B.size(trial,D,cases));
     const peak=Math.max(...cases.map(k=>1000*k.q/k.h));
     const binding=k=>k.mode+' · '+k.q+' / '+k.h;
     const lengthKnown=designs.every(o=>o.L!=null);
     const tableRows=designs.map(o=>[fmt(o.D,2),binding(o.critical),fmt(o.S,3),fmt(o.geom,3),fmt(o.reserve,3),
       fmt(o.centred,3),'<b>'+fmt(o.L,3)+'</b>',o.driveDelta<0?'<span class="pill bad">'+fmt(-o.driveDelta,3)+' short</span>':fmt(o.driveDelta,3)]);
     target.innerHTML='<p><b>'+fmt(peak,2)+' mL/beat</b> largest mean volume · one governing pair per bore · mm</p>'+
       table(['ID','Mode · L/min / bpm','Stroke','Geometric','Reserve','Centred','Inside length','Drive spare'],tableRows)+
       '<p class="fine">Inside length is the larger of the reserve and centred lengths. It spans the inner faceplate planes. Drive spare is the available drive travel less the required stroke. A dash means unknown.</p>'+
       (lengthKnown?'':notice('Enter plunger thickness, both total minimum gaps and a utilisation ceiling to complete sizing. Neither stock length nor drive travel fills a blank.'))+
       (designs[0].conditional?'<p class="fine">Mode III assumes complete replenishment. Its rod-side transfer needs additional liquid each cycle.</p>':'')+
       '<details><summary>Volume balance and calculation references</summary>'+
       table(['ID mm','Mode · L/min / bpm','Net mL/beat','Cap sweep mL','Rear sweep mL','III make-up mL','Stroke mm'],
         designs.flatMap(o=>o.events.map(e=>[fmt(o.D,2),binding(e),fmt(e.V),fmt(e.Wc),fmt(e.Wr),fmt(e.mode==='III'?e.deficit:null,3),fmt(e.S,3)])))+
       '<p>PEAR pump.pdf pp. 9, 15–20 and 22. Use F2.4 for volume, F2.10–16 and F2.31–32 for stroke, F2.17–20 for the largest case and reserve, F2.22–24 for placement. Test the available travel separately under F2.468, p. 161.</p></details>';
     const output=[['Study 26',save,d?'Illustration':'Trial',y.basis24],['All lengths in mm','Inner faceplate separation','Allowances include inward projections once'],
       ['Source','pump.pdf pp. 9, 15–20, 22, 161','Decision 05 and 06','No loaded acceptance'],
       ...['rod','t','cc','cr','use','etaC','etaR','travel','floor','v','a','cap','rear','capObs','rearObs','capAxis','rearAxis'].map(k=>[k,trial[k]]),
       ['Installed bounds L/min',...P],['Bounds',...trial.bounds],
       ['ID','Governing mode','Q L/min','H bpm','Stroke','Geometric','Reserve','Centred','Inside length','Governing check','End gap at max stroke','Drive spare','III conditional'],
       ...designs.map(o=>[o.D,o.critical.mode,o.critical.q,o.critical.h,o.S,o.geom,o.reserve,o.centred,o.L,o.limit,o.gap,o.driveDelta,o.conditional]),
       ['ID','Mode','Q L/min','H bpm','Net mL/beat','Cap mL','Rear mL','III geometric make-up mL','Stroke'],
       ...designs.flatMap(o=>o.events.map(e=>[o.D,e.mode,e.q,e.h,e.V,e.Wc,e.Wr,e.mode==='III'?e.deficit:null,e.S]))];
     if(lengthKnown){
       drive28.run(trial,designs,y,save28,d,save29);
       cap27.run(trial,designs,y,save27,d);
       map(trial,y,null,d,designs,save?output:null);
     }else document.getElementById('capacity27').innerHTML=notice('Enter the plunger thickness, both gaps and utilisation to calculate capacity. Study 26 below shows the available stroke calculations.');
     if(save)csv('Sizing_26_'+save,output);
   }catch(e){target.innerHTML=notice(eb(e.message),true);derived.innerHTML='';}
 }
 function map(x,y,save,d,designs=null,output=null){
   const target=document.getElementById(designs?'derived26':'results25');
   try{
     const fitted=designs?.map(o=>PumpBarrel.fitted(x,o,y.mode25,y.split25));
     const config=fitted?.[0]?.config??C.setup(x,y.mode25,y.split25),q=num(y.q25),h=num(y.h25);
     if(!x.bores.length)throw Error('Enter one or more working IDs to see flow and rate combinations.');
     if(!config.z.fixed.length&&!config.z.hard.length&&!Object.values(config.z.limits).some(v=>v!=null)&&!x.bounds.some((v,i)=>v!=null&&(i<2||config.mode!=='I')))
       throw Error('Add a travel or drive limit, a face layout or a relevant installed pulse bound. The full target range alone gives no evidence of capability.');
     const models=fitted?fitted.map(o=>o.model):x.bores.map(D=>C.model(config,D));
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
     if(output)output.push(['Map for each calculated inside length',y.mode25,y.split25,'Open',...open],
       ['ID','Inside length','Test Q L/min','Test H bpm','First Q','Last Q','Pairs','Test conflict'],
       ...results.map((o,i)=>[models[i].D,designs[i].L,q,h,o.row.min,o.row.max,o.total,o.why]),
       ['ID','Inside length','bpm','First Q','Last Q','Count','Lower cause','Upper cause','Conflict'],
       ...models.flatMap((m,i)=>C.rates.map(H=>{const r=C.band(m,H);return [m.D,designs[i].L,H,r.min,r.max,r.count,r.lower,r.upper,r.reason];})));
     if(save)csv('Combinations_25_'+save,[
       ['Study 25',save,d?'Synthetic limits':'Trial limits','Loaded performance unverified'],['Source',y.basis24],
       ['Mode',y.mode25,'Movement %',y.split25,'Shared hardware, both faceplates'],['Requested Q (L/min)',q,'Requested H (bpm)',h],
       ['Open',...open],['Lengths in mm. Speed in mm/s. Acceleration in mm/s². Ratios dimensionless.'],
       ...['rod','L','travel','t','cc','cr','ic','ir','use','etaC','etaR','floor','v','a','cap','rear','capObs','rearObs','capAxis','rearAxis'].map(k=>[k,x[k]]),
       ['Usable mm',config.z.limits.stroke],['Installed L/min',...P],['Bounds',...x.bounds],
       [...header,'Min stroke mm','Max stroke mm'],...rows.map((row,i)=>[...row.slice(0,-1),results[i].why||'Within limits entered',results[i].minStroke,results[i].maxStroke]),
       ['ID mm','bpm','Continuous lower bound L/min','Continuous upper bound L/min','First command L/min','Last command L/min','Command count','Lower cause','Upper cause','Conflict'],
       ...models.flatMap(m=>C.rates.map(H=>{const r=C.band(m,H);return [m.D,H,r.lo,r.hi,r.min,r.max,r.count,r.lower,r.upper,r.reason];}))]);
   }catch(e){if(output)output.push(['Map unavailable',e.message]);target.innerHTML=notice(eb(e.message),true);}
 }
 function refresh(a,f,d,save,save25=null,save26=null,save27=null,save28=null,save29=null){
   drive28.clear();
   cap27.clear();
   const target=document.getElementById('results24');if(!target)return;
   const target25=document.getElementById('results25');
   target25.innerHTML='';
   const target26=document.getElementById('results26');
   target26.innerHTML='';document.getElementById('derived26').innerHTML='';
   try{
     const y={...defaults(a,f,d),...f},base=d?eg:f;
     const bores=(y.ids24||'').trim()?y.ids24.trim().split(/[,\s]+/).map(Number):[];
     if(bores.length>60)throw Error('Use up to 60 trial IDs.');
     const x={...base,bores,rod:num(y.diam24),L:num(y.len24),travel:num(y.travel24),
       bounds:P.map(k=>num(y[k+'24'])),etaC:num(y.ec24),etaR:num(y.er24),v:num(y.v24),a:num(y.a24),floor:num(y.floor24)};
     if(!d)for(const k of ['t','cc','cr','ic','ir','use'])x[k]=num(f[k]);
     sizeBarrels(x,y,save26,d,save27,save28,save29);
     if(!document.getElementById('capacity27').innerHTML)document.getElementById('capacity27').innerHTML=target26.innerHTML;
     if(!document.getElementById('sizing28').innerHTML)document.getElementById('sizing28').innerHTML=document.getElementById('capacity27').innerHTML;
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
   }catch(e){target.innerHTML=notice(eb(e.message),true);if(!document.getElementById('sizing28').innerHTML)document.getElementById('sizing28').innerHTML=target.innerHTML;if(!target25.innerHTML)target25.innerHTML=target.innerHTML;if(!target26.innerHTML)target26.innerHTML=target.innerHTML;if(!document.getElementById('capacity27').innerHTML)document.getElementById('capacity27').innerHTML=target.innerHTML;}
 }
 return {demo,valid,panel,refresh,probes:lines(E.probes)};
}
