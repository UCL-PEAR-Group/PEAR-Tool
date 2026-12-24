/* S09 · Study 16. Tension at one event, separate from tightening settings.
 * Fixed local angular order follows the Joint page. Never pool opposite heads. */
function ValveSeatView({eb,btn,field,input,select,table,fmt,notice,csv},read){
 const C=ValveContact,J=ValveJoint;
 const names={control22:'Comparison basis',id22:'Design ID and revision',protocol22:'Common duty and preload protocol ID',extra22:'Extra local probe angles (°)',ref16:'Run, source, reference gap and uncertainty basis',test16:'Joint load row',line16:'Net ring reaction (N/mm)',tol16:'Tension bound ± (N)',forces16:'Loaded bolt tensions in local order (N)',raw16:'Angle (°), signed opening (µm)',U16:'Motion bound ± (µm)',slope16:'Slope limit (µm/°)',spread16:'Allowed range (µm)'};
 const valid=(k,v)=>k==='control22'?['','equal','installed'].includes(v):Object.hasOwn(names,k)&&typeof v==='string'&&v.length<=(['forces16','raw16'].includes(k)?12000:380)&&
   (['ref16','test16','forces16','raw16','extra22','id22','protocol22'].includes(k)||v===''||v.trim()!==''&&Number.isFinite(+v)&&+v>=0);
 const f=(v,n=2)=>Number.isFinite(v)?fmt(v,n):'—';
 const num=v=>v==null||v===''?null:Number(v);
 function panel(v,demo,face){
   const row=k=>field(names[k],['raw16','forces16'].includes(k)?
     `<textarea data-vkey="joint.${k}" maxlength="12000" spellcheck="false" rows="${k==='raw16'?4:2}">${eb(v[k])}</textarea>`:
     input('joint.'+k,v[k]||'',names[k],['ref16','extra22','id22','protocol22'].includes(k)?'text':'number'));
   let options=[];
   try{options=J.read(v.cases,5,'cases').map(z=>z.name);}catch{}
   const choices=field(names.test16,select('joint.test16',v.test16||'',['',...options],['Select one event',...options],names.test16));
   return `<div class="row"><h3>Seal uniformity · S09</h3><span class="push"></span>${btn('back15','← Joint inputs')+btn('bend17','Plate bending')+btn('demo15',demo?'Return to my data':'Worked example',demo)+btn('export15','Results · CSV')}</div>
    <div class="row">${btn('cap15','Cap face',face==='cap')+btn('rear15','Rod face',face==='rear')}<span class="fine">Viewed from outside · +x right · +y up</span></div>
    ${demo?notice('Constructed 300 mmHg example · 3,000 N total in service. Both faces have local valve axes at 30° and 210°. Each end is a separate illustration. All force patterns and motion readings are hypothetical.'):
    `<p>Use Joint inputs for the two face drawings and load cases. Use one simultaneous event here. Save a study before replacing an event. Use the reference and allowances from that drawing.</p>
    <details ${v.route19==='gasket'?'hidden':'open'}><summary>1 · Forces at this event</summary>
    ${row('ref16')}<div class="three">${choices+row('line16')+row('tol16')}</div>${row('forces16')}
    <p>Start at this face’s first bolt, then move anticlockwise. Separate values with commas. Enter actual tensions under load, including relaxation. Do not reapply the preload loss or load fraction. Use the additional ring reaction at the declared squeeze, excluding any thrust already included.</p></details>
    <details><summary>2 · Relative motion at the static seal</summary>
    <p>One point per line. Opening is positive, closure negative. Record beside each bolt, at midpoints and near valves. Leave slope blank unless independently bounded over the whole circle. Limits are taken from the Joint seal section. Use µm here.</p>
    ${row('raw16')}<div class="three">${row('U16')+row('slope16')+row('spread16')}</div></details>
    <details id="prep22" ${v.route19==='gasket'?'hidden':''}><summary>3 · Compare faceplates with FEA</summary>
    <p>Use one drawing revision per design. Choose the same event name on both ends. The probe list includes bolts, midpoints and the directions of service envelopes. Add angles beside recesses and changes of section on each face.</p>
    ${row('extra22')}
    ${face==='cap'?'<div class="three">'+row('id22')+row('protocol22')+field(names.control22,select('joint.control22',v.control22||'',['','equal','installed'],['Choose the controlled quantity','Same total service tension','Installed preload policy'],names.control22))+'</div><p>Keep the same protocol for matched designs. Record supports, pressure history, temperature, datum and load policy in that protocol. Save the study before switching designs.</p>'+btn('plan22','Both faces · FEA plan')+'<p id="planStatus22" role="status"></p>':'<p>Use the cap record to name the design and export both ends.</p>'}
    <p>Use the Study 22 guide with the JSON plan. The comparison stays separate from valve scoring.</p></details>`}
    <div id="seatResults16"></div>`;
 }
 function refresh(v,demo,face,save,fit,peer){
   if(!demo&&v.route19==='gasket'){
     const message='This reference needs an O-ring groove and two lands. Flat gasket selected. Use Joint → Static seal.';
     if(save)return csv('Gasket_review_'+face,[['Seal uniformity',face,message]]);
     const node=document.getElementById('seatResults16');
     ValvePlots.purge(node);node.innerHTML=notice(message,true);
     return;
   }
   const status=document.getElementById('planStatus22');if(status&&!save)status.textContent='';
   const el=document.getElementById('seatResults16'),issues=[],other=face==='cap'?'rear':'cap';
   const y=demo?{test16:'300 mmHg',line16:2400/(85.25*Math.PI),tol16:0,forces16:'500,500,500,500,500,500',
     raw16:[0,15,0,18,0,10,0,14,0,12,0,13].map((a,j)=>[30*j,a].join(',')).join('\n'),U16:3,slope16:.8}:v;
   const out=[['Study 16 · S09',save,face,demo?'Constructed':'Unverified','No release'],...Object.keys(names).map(k=>[names[k],y[k]])];
   let a,b,z,land,clocks=[],lines=[],motion=null,chart=[],currentGap=null;
   try{a=read(v,demo,face,fit,out);}catch(e){issues.push('Joint inputs · '+e.message);}
   try{b=read(peer,demo,other,fit,[]);}catch(e){issues.push('Other face · '+e.message);}
   if(a){
     const {x,r}=a;
     if(!demo&&!y.ref16?.trim())issues.push('Add the event reference and uncertainty basis.');
     if(r.conflicts.length)issues.push('Joint conflicts · '+r.conflicts.join(' · '));
     const t=r.rows.find(e=>e.name===y.test16);
     out.push(['Joint reference',x.ref],['Joint row',t?.name,t?.p,t?.external,t?.mx,t?.my],['PCD mm',x.pcd,'Count',x.n,'Angle deg',x.phi],['Land and bore mm',x.bore,x.od,x.gOD,x.width],['Pressure and exclusion mm',x.seal,x.rod]);
     if(!t?.b)issues.push('Complete the bolt pattern and select one simultaneous Joint case.');
     try{
       const forces=C.parse(y.forces16);
       if(t?.b&&forces.length&&num(y.line16)!=null){
         const args={...x,total:t.b.total,mx:t.mx,my:t.my,forces,U:num(y.tol16),line:num(y.line16)};
         land=Land22.solve(args);z=land.contact;
         out.push(['Study 22 · loaded support lands',land.valid?'Full contact reference':'Redistribution · diagnostic only'],
           ['Sector','From deg','To deg','Band','Area mm²','R N','Mean MPa','Minimum MPa','Min angle deg','Lower R N','X N mm','Y N mm']);
         for(const s of land.sectors)for(const k of ['inner','outer','both']){
           const g=k==='both'?s:s[k];
           out.push([s.i,s.start,s.end,k,g.area,g.R,g.mean,g.min,g.minAngle,g.lower,g.X,g.Y]);
         }
         out.push(['Balance residuals N, N mm, N mm',land.residual.R,land.residual.X,land.residual.Y]);
         const demand=[z];
         if(demo)for(const d of [25,50])demand.push(C.solve({...args,forces:[500,500-d,500-d,500,500+d,500+d]}));
         lines=demand.map((w,j)=>[demo?['Equal','Shift 25 N','Shift 50 N'][j]:'Entered',f(w.sum,1),f(w.min,4),f(w.max,4),f(w.lowAngle,1),w.contact]);
         chart=z.curve.map((r,i)=>[r[0],r[1],...(demo?demand.slice(1).map(h=>h.curve[i][1]):r.slice(2))]);
         out.push(['Pattern','Sum N','Min MPa','Max MPa','Minimum angle deg','Land reference'],...lines,
          ['Balance N','Ring',z.ring,'Equal threshold',z.equalThreshold,'Force per bolt at threshold',z.perBolt],
          ['Min with tension uncertainty MPa',z.lower,'Worst angle deg',z.worstDeg],
          ['Angle deg','Outer land MPa',...(demo?['Shift 25 N','Shift 50 N']:['Lower MPa','Upper MPa'])],...chart);
         if(x.capacity!=null&&forces.some(q=>q+(args.U||0)>=x.capacity))issues.push('A loaded bolt reaches the stated axial ceiling.');
       }else if(t?.b)issues.push('Enter a line reaction and the tension of every bolt to evaluate contact.');
     }catch(e){issues.push(e.message);}
     try{
       const g=r.packing;
       const open=g?.open!=null?1000*g.open:null,close=g?.jointClose!=null?1000*g.jointClose:null;
       motion=ValveSealMap.solve({data:y.raw16,U:y.U16,slope:y.slope16,spread:y.spread16,open,close});
       issues.push(...motion.conflicts);
       out.push(['Seal motion µm','Open limit',open,'Closure limit',close,'Largest gap deg',motion.gap]);
       for(const [k,w] of [['Sampled',motion.sample],['Full bound',motion.full]])if(w)out.push([k,'Min µm',w.lo,'Max µm',w.hi,'Range µm',w.span,'Open reserve µm',w.openLeft,'Closure reserve µm',w.closeLeft,'Spread reserve µm',w.spreadLeft]);
     }catch(e){issues.push(e.message);}
     try{
       if(!b||!b.x.ports?.trim()||!x.ports?.trim())throw Error('Add coexisting port envelopes on both faces to compare the common pattern.');
       const cap=face==='cap'?x:b.x,rear=face==='cap'?b.x:x;
       if(!cap.pcd||cap.pcd!==rear.pcd||!cap.tool||!rear.tool)throw Error('Common comparison needs one shared PCD and a tool diameter on each face.');
       if(!Number.isInteger(cap.n)||!Number.isInteger(rear.n))throw Error('Enter a bolt count on each face.');
       const opts={pcd:x.pcd,tool:Math.max(x.tool,b.x.tool),cap:J.read(cap.ports,4,'ports'),rear:J.read(rear.ports,4,'ports')};
       if(cap.n===rear.n&&cap.phi!=null&&rear.phi!=null){
         const pitch=360/cap.n,diff=cap.phi+rear.phi-180;
         if(Math.abs(diff-pitch*Math.round(diff/pitch))<1e-7){
           currentGap=ValveClock.at({...opts,n:cap.n},cap.phi);
           if(currentGap<=0)issues.push('Current tool clearance has no reserve.');
         }else issues.push('The entered circles do not share physical axes after rear reflection.');
       }else issues.push('Shared ties require matching counts and clocking.');
       out.push(['Shared PCD mm',x.pcd,'Common tool OD mm',opts.tool,'Current gap mm',currentGap],['Cap envelopes',cap.ports],['Rear envelopes',rear.ports]);
       for(const n of [...new Set([4,6,8,cap.n,rear.n])].sort((a,b)=>a-b)){
         const info=ValveClock.solve({...opts,n});
         const diam=x.gOD-x.width;
         clocks.push([n,f(info.step,1),f(info.phi,2),f(info.rearPhi,2),x.gOD&&x.width&&diam>0?f(Math.PI*diam/n):'—',f(info.margin,3)]);
       }
       out.push(['Count','Pitch deg','Cap deg','Rear deg','Arc mm','Tool margin mm'],...clocks);
     }catch(e){issues.push(e.message);}
   }
   if(save)return csv('Seal_map_16_'+face,[...out,...issues.map(m=>['Review',m])]);
   ValvePlots.purge(el);
   const ms=motion,cols=['Bolts','Step °','Cap start °','Rear match °','Seal arc mm','Tool gap mm'];
   const reserve=w=>w?.ok==null?'Open':w.ok?'Within inputs':'Review';
   el.innerHTML=`${clocks.length?`<h3>Common bolt circle · both ends</h3>
      ${table(cols,clocks)}
      <p>Each row maximises the smallest tool-to-port clearance using the larger tool OD. Rear angles reflect x. Current common clearance · ${f(currentGap,3)} mm. Recheck webs, access at every depth and loads if you change the pattern.</p>`:''}
    ${z?`<h3>Contact around the support lands</h3>
      ${table(['Pattern','Total N','Min MPa','Max MPa','Min at °','Land contact'],lines)}
      <h3>Local clamping force · Study 22</h3>
      <p>Each sector runs from midpoint to midpoint around one bolt. Positive force compresses the solid supports on either side of the groove. Compare mean pressure across different bolt counts.</p>
      ${!land.valid?notice('Full contact is lost in this reference. Signed values below are diagnostic only.',true):land.robust===false?notice('Tension uncertainty can unload a land. Review redistribution.',true):''}
      ${table(['Bolt','Centre °','Inner N','Outer N','Total N','Lower total N','Mean MPa','Min MPa'],land.sectors.map(s=>[s.i,f(s.angle),f(s.inner.R),f(s.outer.R),f(s.R),f(s.lower),f(s.mean,4),f(s.min,4)]))}
      <p>The bounds on individual sectors can require different bolt loads. Never add the lower totals. The model excludes local flexibility and cannot demonstrate a leak-free seal.</p>
      ${ValvePlots.host(demo?'demo16':'contact16')}
      <p>Outer edge of the two supporting lands. A negative value contradicts full contact. Local plate bending and leakage remain unresolved even with a positive minimum.</p>
      ${demo?'<p>All three trials start at 500 N per bolt. Reduce bolts 2 and 3 by the shift and add the same amount to 5 and 6. The opposite pair of changes keeps the total at 3,000 N. The 2,400 N ring reaction is a sensitivity assumption.</p>':''}
      <p>Ring reaction ${f(z.ring,1)} N over ${f(z.length)} mm. With equal loaded tensions, zero reserve occurs at ${f(z.equalThreshold,1)} N total or ${f(z.perBolt,1)} N each. Minimum with stated tension uncertainty ${f(z.lower,4)} MPa. These are forces in service. Tightening limits remain under Joint.</p>`:''}
    <h3>Movement around the seal</h3>
    ${ms?.count?`<p>${ms.count} locations · largest angular gap ${f(ms.gap,1)}°. Measured or trial span ${f(ms.span)} µm. Positive opening limit ${f(ms.open)} µm, closure magnitude limit ${f(ms.close)} µm.</p>
      ${table(['Scope','Low µm','High µm','Range µm','Open left µm','Close left µm','Motion check'],[['Samples',ms.sample],['Whole circle',ms.full]].map(([n,w])=>[n,f(w?.lo),f(w?.hi),f(w?.span),f(w?.openLeft),f(w?.closeLeft),reserve(w)]))}
      ${ms.spread==null?'<p>Uniformity tolerance remains open. Compare the range with an agreed allowable variation.</p>':'<p>Allowed range '+f(ms.spread)+' µm · remaining across the circle '+f(ms.full?.spreadLeft)+' µm.</p>'}
      ${ms.betweenUnknown?notice('Between stations unresolved. Supply uncertainty and an independent slope bound or obtain denser coverage.'):''}
      ${demo?'<p>Illustration only · 12 readings at 30° steps from 0°. The readings in µm are 0, 15, 0, 18, 0, 10, 0, 14, 0, 12, 0, 13. Assume ±3 µm and 0.8 µm/°. These values are independent of the force plot.</p>':''}`:'<p>Record relative motion at each bolt, each midpoint and next to each valve connection.</p>'}
    ${issues.map(t=>notice(t,true)).join('')}
    ${notice('S09 remains open. Distinguish the barrel seal, valve seats, fittings and rod gland during leakage checks. No torque or pressure is approved here.')}`;
   if(z)ValvePlots.draw(demo?'demo16':'contact16',chart);
 }
 return {panel,refresh,valid};
}
