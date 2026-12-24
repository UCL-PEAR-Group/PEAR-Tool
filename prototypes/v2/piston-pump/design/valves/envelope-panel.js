/* Separate multi-duty assumptions from single-duty measured or S08 pulse data. */
function PumpEnvelopeView({eb,btn,field,input,table,fmt,notice,csv}){
 const E=PumpEnvelope,P=ValveDuty.ports,letters=['I','II','III','Common'];
 const names=['diam24','len24','travel24','floor24','v24','a24','ec24','er24',...P.map(k=>k+'24')];
 const keys=[...names,'basis24','ids24','cases24'];
 const valid=(k,v)=>keys.includes(k)&&typeof v==='string'&&v.length<=(k==='cases24'?4500:380)&&
    (!names.includes(k)||v===''||v.trim()!==''&&Number.isFinite(+v)&&+v>=0);
 const num=v=>v?.trim()?Number(v):null;
 const lines=rows=>rows.map(r=>[r.q,r.h,r.s].join(', ')).join('\n');
 const eg=E.example();
 function demo(){return {diam24:'8',ids24:eg.bores.join(', '),cases24:lines(eg.cases),len24:'60',travel24:'32',
   basis24:'Study 14 geometry and assumed pulse bounds extended to all probes',ec24:'1',er24:'1',
   ...Object.fromEntries(P.map((k,i)=>[k+'24',String(eg.bounds[i])]))};}
 const defaults=(a,f,d)=>d?{}:{diam24:f.rod,ec24:String(a.etaC),er24:String(a.etaR),len24:f.L,travel24:f.travel,
   ids24:a.D?String(a.D):'',cases24:lines([a])};
 function panel(a,f,d){
   const values={...defaults(a,f,d),...f};
   const entry=(k,t)=>field(t,input('env.'+k,values[k]??'',t,names.includes(k)?'number':'text'));
   return `<details id="design24"><summary>Study 24 · Size the pump from flow and pulse rate</summary>
   <div class="row"><b>${d?'Editable example · separate from saved data':'My duty set · saved with this build and viewer case'}</b><span class="push"></span>
   ${btn('demo24',d?'Return to my inputs':'Try Study 14 example',d)+btn('export24','Envelope · CSV')}</div>
   <p>${d?'The test uses 5/70 as reference, 7/40 for travel, 7/180 for acceleration and 2/180 for short travel. Each uses 40%, 50% and 60% movement. Edit any field here. Returning discards the example.':'Start with the current flow, rate, split and delivery ratios. Enter one row per candidate combination. Add cases with the button below. Review each load and waveform separately.'} All three modes share one working ID. Top cards refer to the single viewer case.</p>
   <div class="twocol"><div>${field('Flow (L/min), rate (bpm), move fraction',`<textarea rows="5" maxlength="4500" data-vkey="env.cases24">${eb(values.cases24)}</textarea>`)}
   ${btn('probes24','Append four design probes at all three splits',false,'link')}</div>
   <div>${entry('diam24','Fixed rod OD (mm)')+entry('ids24','Trial working IDs (mm) · comma separated')}</div></div>
   <details><summary>Delivery, travel and installed flow limits</summary>
   <p>${d?'The example reuses both Study 14 layouts, the plunger, end gaps and 90% utilisation.':'Both face layouts, plunger, end gaps and utilisation come from Faceplates in this case. Study 24 overrides stay here.'} Enter values valid across all rows and IDs. Blank limits stay open. Use full-pulse bounds for the installed path.</p>
   ${entry('basis24','Trace set, conditions and evidence for shared limits')}
   <div class="four">${entry('ec24','Cap ratio (0–1)')+entry('er24','Rear ratio (0–1)')+entry('len24','Inside length (mm)')+entry('travel24','Drive travel (mm)')+
   P.map(k=>entry(k+'24',k+' (L/min)')).join('')}</div>
   <div class="three">${entry('floor24','Smallest sweep (mm)')+entry('v24','Speed limit (mm/s)')+entry('a24','Accel. limit (mm/s²)')}</div></details>
   <div id="results24" aria-live="polite"></div>
   <p>Check signed flow, phase, intended reversal and pressure at the chosen circuit planes. Review alternating beat volume in II and provide make-up in III. Retain a separate allowance for uncertainty, tolerances and load. No result sets eligibility.</p>
   </details>`;
 }
 function refresh(a,f,d,save){
   const target=document.getElementById('results24');if(!target)return;
   try{
     const y={...defaults(a,f,d),...f},base=d?eg:f;
     const cases=(y.cases24||'').split(/\r?\n/).filter(r=>r.trim()).map(row=>{
       const parts=row.split(/[,\t]/).map(num);
       if(parts.length!==3)throw Error('Use three columns per row.');
       return {q:parts[0],h:parts[1],s:parts[2]};
     });
     const bores=(y.ids24||'').trim()?y.ids24.trim().split(/[,\s]+/).map(Number):[];
     if(bores.length>60)throw Error('Use up to 60 trial IDs.');
     const x={...base,cases,bores,rod:num(y.diam24),L:num(y.len24),travel:num(y.travel24),
       bounds:P.map(k=>num(y[k+'24'])),etaC:num(y.ec24),etaR:num(y.er24),v:num(y.v24),a:num(y.a24),floor:num(y.floor24)};
     if(!d)for(const k of ['t','cc','cr','ic','ir','use'])x[k]=num(f[k]);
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
   }catch(e){target.innerHTML=notice(eb(e.message),true);}
 }
 return {demo,valid,panel,refresh,probes:lines(E.probes)};
}
