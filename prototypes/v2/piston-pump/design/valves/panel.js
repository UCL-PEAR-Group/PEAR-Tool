/* Offline PEAR valve workspace. All measurements are keyed to the case and the installed configuration. */
const ValveWorkspace = (() => {
 const host=$('valveWorkspace'), data=JSON.parse($('valveData').textContent);
 const {specs,sections,review,plan,patterns}=data, {ports,demand}=ValveDuty, R=ValveReview;
 const slots=['A17','A18','A19','A20'], portNames=['Cap inlet','Cap outlet','Rear inlet','Rear outlet'];
 const pages=['Specifications','Morphology','Port duty','Matrix','Project'];
 const stages=['Discover','Define','Develop','Deliver'];
 const phases=['Survey mechanisms and record counterexamples.','Agree the common requirements and pressure planes.','Combine port functions and check inconsistent choices.','Characterise builds, verify the full pack and compare eligible alternatives.'];
 const fluids=['Unspecified','No solid tracers','Solid tracers'];
 const statuses=['Not started','In progress','Blocked','Done'],zones=['To do','Rolling','Urgent'];
 const fmt=(n,d=2)=>Number.isFinite(n)?n.toFixed(d):'—';
 const eb=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
 const labels=specs.map(v=>v.id+' · '+v.name), full=['',...specs.map(v=>v.id)];
 const source=(v,i,title)=>`<a target="_blank" rel="noreferrer noopener" href="${eb(v.sources[i-1].url)}">${eb(title||'['+i+']')} ↗</a>`;
 const btn=(cmd,txt,on=false,cl='')=>`<button type="button" class="${on?'active ':''}${cl}" data-v="${cmd}">${txt}</button>`;
 const list=a=>'<ul>'+a.map(k=>'<li>'+eb(k)+'</li>').join('')+'</ul>';
 const select=(k,value,options,names=options,label=k)=>`<select data-vkey="${k}" aria-label="${eb(label)}">${options.map((x,i)=>`<option value="${eb(x)}" ${x===value?'selected':''}>${eb(names[i])}</option>`).join('')}</select>`;
 const input=(k,v,label,typ='text')=>`<input type="${typ}" ${typ==='number'?'min="0" step="any"':''} maxlength="380" data-vkey="${k}" aria-label="${eb(label)}" placeholder="${eb(label)}" value="${eb(v)}">`;
 const field=(k,html)=>'<label>'+eb(k)+html+'</label>';
 const table=(ths,rows)=>`<div class="tableBox"><table><thead><tr>${ths.map(t=>'<th>'+t+'</th>').join('')}</tr></thead><tbody>${rows.map(r=>'<tr>'+r.map(t=>'<td>'+t+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`;
 const pill=(t,fail=false)=>`<span class="pill ${fail?'bad':''}">${eb(t)}</span>`;
 const notice=(s,fail=false)=>`<div class="note ${fail?'bad':''}">${eb(s)}</div>`;
 const spec=id=>specs.find(v=>v.id===id);
 const group=()=>({sets:slots.map(R.blank),tasks:plan.map(t=>({...t}))});
 let pending=null,work=group(), page=0, index=0, slot=0, overview=false, sub=0, stage=1, message='';
 const current=()=>work.sets[slot];
 function stamp() {
   const params=exportCase(state).settings;
   delete params.t; // Moving the clock is not a new duty.
   return R.key(current(),params);
 }
 const record=()=>current().records.find(r=>r.key===stamp());
 const setup=()=>R.assess(current(),state,specs);
 const slotNav=()=>`<div class="row"><div class="choices">${slots.map((id,i)=>btn('slot'+i,id,slot===i)).join('')}</div>
     <strong>${eb(current().name||'Untitled build')}</strong>${pill(setup().label,setup().fail.length)}
     <span class="push"></span>${btn('page1','Edit build') + btn('page3','Review gates')}</div>`;
 function overviewHTML(){
   return `<h3>Published evidence across the twelve mechanisms</h3>
   <p>Each column preserves the supplier’s definition. A reverse sealing threshold, forward opening differential and operating limit answer different questions. Select an ID to check conditions and sources. Dashes mean evidence is unavailable for the named example.</p>`+
   table(['Mechanism','Primary example','Geometry or interface','Opening or sealing','Flow or test point'],
   specs.map((m,i)=>[btn('select'+i,eb(m.id+' · '+m.name),false,'link'),eb(m.reference),...m.index.map(j=>{
     if(!j)return '—';let v=m.facts[j-1];
     return `<b>${eb(v.field)}</b><br>${eb(v.value)} ${source(m,v.source)}`;
   })]));
 }
 function profiles(){
   const v=specs[index];
   const top=`<div class="row"><div class="choices">${btn('atlas','Mechanism sheets',!overview)}${btn('overview','All 12',overview)}</div>
     <span class="push"></span>${btn('download','Export facts · CSV')}</div>`;
   if(overview)return top+overviewHTML();
   const menu=specs.map((u,i)=> ([0,9,11].includes(i)?'<small>'+u.family+'</small>':'')+
     btn('select'+i,'<span>'+u.id+'</span>'+eb(u.name),i===index)).join('');
   return top+`<div class="catalog"><nav aria-label="Mechanisms">${menu}</nav><article>
    <div class="row"><h2>${v.id} &nbsp; ${eb(v.name)}</h2><span class="push"></span>${pill(index===11?'Architecture excluded':'Research only',index===11)}</div>
    <div class="detail"><figure><img src="data:image/png;base64,${sections[v.id]}" alt="${eb(v.illustration)}">
      <figcaption>Orange shows the moving part. Teal shows flow. ${index===8?'End view.':index===11?'Two routes.':'Section view.'} Schematic only.</figcaption></figure>
      <div><small>Operating principle</small><p>${eb(v.principle)}</p></div></div>
    <h3>${eb(v.example)}</h3><p>${eb(v.context)}</p>
    ${table(['Property','Reported value','Basis and applicability','Ref.'],v.facts.map(k=>[eb(k.field),'<b>'+eb(k.value)+'</b>',eb(k.condition),source(v,k.source)]))}
    <h3>Installation and limits</h3>
    ${table(['Design question','Implication for PEAR'],[['Mounting',v.mount],['Failure hypothesis',v.risk],['Mitigation to test',v.mitigation],['Discriminating test',v.test]].map(([x,y])=>[x,eb(y)]))}
    <div class="twocol"><section><h3>Variables to record</h3>${list(v.variables)}</section><section><h3>Missing evidence</h3>${list(v.gaps)}</section></div>
    <h3>Source records</h3>
    ${v.sources.map((s,i)=>`<p>${source(v,i+1,'['+(i+1)+'] '+s.title)}<br>${eb(s.locator)}</p>`).join('')}
    ${notice('Catalogue and research observations retain their source conditions. No PEAR uncertainty or supplier tolerance is implied where it is missing.')}
    ${btn('page1','Build a configuration →',false,'primary')}</article></div>`;
 }
 function morph(){
   const set=current(), a=setup();
   return `<div class="row"><div class="choices">${slots.map((id,i)=>btn('slot'+i,id,i===slot)).join('')}</div>
     ${pill(a.label,a.fail.length)}<span class="push"></span>${btn('row','Export Assembly row')+btn('page2','Check duty →',false,'primary')}</div>
    <h3>Combine the four port functions</h3>
    <p>Choose a mechanism independently for each physical port. Use the named example to apply its mounting limits. Switch to your own part for a different design. The same assembly must cover all three modes.</p>
    ${set.ports.every(p=>!p.id&&!p.part&&!p.sample&&p.form==='Unspecified'&&p.location==='Unspecified')&&!set.name&&!set.revision&&!set.records.length&&set.control==='Unspecified'? `<details><summary>Try a study pattern in this empty slot</summary>
    <p>These examples vary the hydraulic functions. No hardware, dimensions, make-up source or score is approved. The last pattern demonstrates an exclusion.</p>
    ${table(['Apply','CI / CO / RI / RO','Question to investigate'],patterns.map((p,i)=>[btn('pattern'+i,eb(p.title),false,'link'),p.ids.join(' / '),eb(p.description)]))}</details>`:''}
    <div class="twocol">${field('Assembly name',input('name',set.name,'Assembly name'))}${field('Build ID and revision',input('revision',set.revision,'Drawing / revision'))}</div>
    ${table(['Port','Moving element','Evidence basis','Interface','Location'],set.ports.map((p,i)=>{
       const v=spec(p.id), key='port.'+i+'.';
       return ['<b>'+ports[i]+'</b><br>'+portNames[i],
        select(key+'id',p.id,full,['Select…',...labels],ports[i]+' mechanism')+(v?btn('select'+specs.indexOf(v),'Read '+v.id,false,'link'):''),
        select(key+'sample',p.sample?'1':'0',['0','1'],['Own design','Named example'],ports[i]+' basis')+
        (p.sample?'<div class="fine">'+eb(v?.reference||'Select an element')+'</div>':input(key+'part',p.part,ports[i]+' part and rev')),
        select(key+'form',p.form,R.forms,R.forms,ports[i]+' interface'),select(key+'location',p.location,R.locations,R.locations,ports[i]+' location')];
    }))}
    <div class="three">${field('Control',select('control',set.control,R.control))}${field('Mode III make-up',select('source',set.source,R.sources))}${field('Suspended solids',select('fluid',set.fluid,fluids))}</div>
    <h3>Cross-consistency review</h3>
    ${a.fail.map(t=>notice(t,true)).join('')||notice('No explicit conflict found in the implemented checks. Review all 16 requirements before comparing.')}
    ${list([...a.open,...a.notes])}
    <details><summary>What these checks cover</summary><p>Checks cover the shared selector, powered control, pinch interface, direct transfer, common bore and selected manufacturer restrictions. No inference about remaining option pairs is made. Validate the actual installation, all depths, both faces and the pressure history. Switching the mechanism resets the affected part and evidence basis.</p></details>`;
 }
 function dutyPanel(d) {
    const set=current(),rec=record(),saved=set.records.length;
    return slotNav()+`<h3>Physical port demand · ${modes[state.mode]}</h3>
      <p>CI and CO stay on the cap. RI and RO stay at the rod. Stage labels follow the hoses. Swept volumes use the current delivery ratios. These are geometric requirements under the viewer’s quintic law.</p>
      ${table(['Physical port','Stage','Element','Move','Swept mL','Window ms','Move mean L/min','Peak L/min'],d.rows.map((v,i)=>
       [ports[i],v?.stage||'—',eb(spec(set.ports[i].id)?.name||'—'),v?.phase||'Vented',fmt(v?.ml),fmt(v?.ms,1),fmt(v?.mean),'<b>'+fmt(v?.peak)+'</b>']))}
      ${d.tr?notice('The cap needs '+fmt(d.deficit,3)+' mL more than the rear displaces per return. The transfer rows describe chamber demand. Actual branch flows depend on make-up location and phasing. Direct transfer alone cannot replace a positive deficit.',d.deficit>0):d.two?notice('Each move is followed by a '+fmt(d.hold,1)+' ms hold. Check through-flow even when the plunger is stationary.'):notice('The rear is vented. Verify filling over the return interval, including any assistance.')}
      <h3>Installed pulse and pressure checks</h3>
      <p>Enter capacity for the full prescribed pulse from F2.688. At peak plunger speed enter the coincident forward loss and available upper differential at the same taps. Use non-negative magnitudes. A catalogue flow range or Kv cannot supply the pulse bound.</p>
      ${saved&&!rec?notice(saved+' other case record(s) retained. This duty or build has changed. Re-enter the data or restore the earlier settings.',true):''}
      ${field('Case, installed drawing, fluid, planes and trace revision',input('trace',rec?.trace||'','Source and duty ID'))}
      ${table(['Port','Pulse bound L/min','Loss kPa','Available kPa','Flow left L/min','Head left kPa'],d.rows.flatMap((v,i)=>!v?[]:[[ports[i], ...['Bound','Loss','Available'].map((name,j)=>input('datum.'+i+'.'+j,rec?.values[i][j]??'',ports[i]+' '+name,'number')),'<strong id="flow'+i+'"></strong>','<strong id="head'+i+'"></strong>']]))}
      <div id="forces"></div>
      <details><summary>Equation basis and limitations</summary>
      <p>PEAR §2.56 for review, F2.682–686, 688, 692, 699–700. One beat is 60,000 / rate in ms. Parallel travel accounts for two beats. Each peak equals 15/8 times its move mean. Demand in L/min equals 60 × mL / ms for the mean. The whole-pulse capacity is the smallest permitted forward flow divided by the simultaneous positive fraction of the target peak over the pulse.</p>
      <p>For each sweep, sum face area in mm² times the matching loss in kPa and divide by 1,000 for N. Use the annular rear area on a wet rear. The resistance here is a diagnostic. Adding it again to a drive load based on measured chamber pressures would double-count the losses. Recheck the entire trace, suction floor, other modes and uncertainty separately.</p></details>`;
 }
 function showMargins(){
    const rec=record(),d=demand(state),linked=!!rec?.trace.trim(),losses=[];
    d.rows.forEach((v,i)=>{
      const a=linked?rec.values[i].map(k=>k===''?null:Number(k)):[null,null,null];
      losses.push(a[1]);
      if(!v)return;
      const m=ValveDuty.margins(v,...a);
      for(const [k,x] of [['flow',m.flow],['head',m.pressure]]) {
        const el=$(k+i);el.textContent=fmt(x);el.className=x<0?'negative':'';
      }
    });
    $('forces').innerHTML=linked?notice('Valve resistance at the common speed peak · advance '+fmt(ValveDuty.resistance(state,losses,true))+' N · return '+fmt(ValveDuty.resistance(state,losses,false))+' N. A negative margin flags a shortfall. A positive value cannot certify a build.') : notice('Add the trace reference to display margins. Blank entries remain unknown. A force also needs the cylinder ID and all simultaneous wet-face losses.');
 }
 function matrix(){
    return `<div class="row"><div class="choices">${btn('checks','16 requirements',sub===0)}${btn('criteria','10 criteria',sub===1)}</div><span class="push"></span>${btn('matrixcsv','Export basis · CSV')}</div>
     <h3>Entry to the selection matrix</h3>
     ${table(['Row','Build','CI / CO / RI / RO','Screen','Evidence'],work.sets.map((s,i)=>{
       const a=R.assess(s,state,specs);
       return [btn('go'+i,slots[i],false,'link'),eb(s.name||'—'),s.ports.map(p=>p.id||'—').join(' / '),pill(a.label,!!a.fail.length),eb(a.fail[0]||a.open[0]||'Enter the signed record in Evidence.')];
     }))}
     <p>Use Assembly C:L of PEAR_Valve_Eligibility.xlsx for A17–A20. Each row represents an installed build. Record the limiting port, case, phase, units, uncertainty, source, key and reviewer in Evidence. Recheck the entire duty pack at each revision. The workbook controls eligibility and requires two distinct eligible sets before comparison. This viewer does not set passes.</p>
     ${sub?'<h3>Measure each consequence once</h3><p>Original pump hierarchy from PEAR funding bid, Table B.1. Assign no weights until the team agrees limits, reference levels, trade-offs and overlap. No mechanism has a score.</p>'+
       table(['Criterion','Reason and checks','Proposed measure','Interpretation'],review.criteria.map(([id,name,,checks,why,measure,overlap])=>['<b>'+id+' · '+eb(name)+'</b>',eb(why)+'<br>'+eb(checks),eb(measure),eb(overlap)])):
       '<h3>Mandatory checks across compatible cases</h3>'+review.gates.map(([id,area,title,measure,rule,basis])=>`<details><summary>${id} &nbsp; ${eb(title)} <span>· ${eb(area)}</span></summary><p>${eb(measure)}</p><p><b>Acceptance</b> &nbsp; ${eb(rule)}</p><small>${eb(basis)}</small></details>`).join('')}`;
 }
 function project(){
   const cards=work.tasks.map((t,i)=>t.stage!==stage?'':`<article class="task">
     <div class="row"><small>${t.id} &nbsp; ${eb(t.category)}</small><span class="push"></span>${pill(t.status,t.status==='Blocked')}</div>
     <h3>${eb(t.title)}</h3><p><b>Dependency</b> &nbsp; ${eb(t.dependency)}</p><p><b>Next action</b> &nbsp; ${eb(t.action)}</p><p><b>Done when</b> &nbsp; ${eb(t.done)}</p>
     <div class="four">${field('Zone',select('task.'+i+'.zone',t.zone,zones,zones,t.id+' zone'))}${field('Status',select('task.'+i+'.status',t.status,statuses,statuses,t.id+' status'))}
       ${field('Owner',input('task.'+i+'.owner',t.owner,t.id+' owner'))}${field('Due or review',input('task.'+i+'.date',t.date,t.id+' review date','date'))}</div>
       ${field('Evidence, output link or blocker',input('task.'+i+'.evidence',t.evidence,t.id+' supporting record'))}
       ${t.status==='Done'&&!t.evidence.trim()?notice('Add an output reference to support completion.',true):''}
       ${t.zone!=='To do'&&!t.date?notice('Set a review date for rolling work or a due date for urgent work. Record the reason for urgency.'):''}
    </article>`).join('');
   return `<div class="row"><h3>Valve work plan</h3><span class="push"></span>${btn('tasks','Export tasks · CSV')}</div>
    <svg class="pathmap" viewBox="0 0 860 66" role="img" aria-label="Double Diamond. Expand the evidence, narrow the requirements, expand the concepts, narrow to verified builds.">
      <path d="M5 33L211 4L415 33L211 62Z" fill="#e0f4f0" stroke="#88c5bd"/><path d="M415 33L643 4L854 33L643 62Z" fill="#e7eff8" stroke="#9ab9d3"/>
      <path d="M211 4V62 M643 4V62" stroke="#8eafbf" stroke-dasharray="3 4"/>
      <g font-family="Inter, Arial" font-size="12" font-weight="700" fill="#173e50" text-anchor="middle"><text x="129" y="37">Evidence</text><text x="288" y="37">Requirements</text><text x="550" y="37">Concepts</text><text x="732" y="37">Verification</text></g></svg>
    <div class="diamonds">${stages.map((k,i)=>btn('stage'+i,'<b>'+k+'</b><span>'+work.tasks.filter(t=>t.stage===i&&t.status==='Done'&&t.evidence.trim()).length+' / '+work.tasks.filter(t=>t.stage===i).length+' recorded</span>',stage===i)).join('')}</div>
    <div class="row"><p>${eb(phases[stage])}</p><span class="push"></span>${btn('page'+[0,3,1,2][stage],['Inspect sheets','Read criteria','Form builds','Review duty'][stage]+' →',false,'link')}</div>
    ${cards}
    <p>Use Download study before closing. The board is a local proposal with no external task updates. Return to a previous stage if a requirement, carrier or calibration changes.</p>
    <p>Adapted from the <a href="https://www.designcouncil.org.uk/resources/the-double-diamond/" target="_blank" rel="noopener noreferrer">Design Council Double Diamond</a> (CC BY 4.0) and <a href="https://www.swemorph.com/amg/pdf/amg-4-2-2015.pdf" target="_blank" rel="noopener noreferrer">Ritchey (2015), cross-consistency assessment</a>. The option pair checks here are selective.</p>`;
 }
 function renderPanel(restore=false){
    const scroll=host.querySelector('.scroll')?.scrollTop||0;
    const a=state,d=demand(a),title=['Mechanisms','Builds','Duty','Eligibility','Plan'][page];
    const cards=[['Peak demand',fmt(d.peak)+' L/min'],['Travel',d.travel==null?'Set ID':fmt(d.travel)+' mm'],['Common passage',a.db==null?'Set bore':fmt(a.db)+' mm'],[d.tr?'Deficit':d.two?'Each hold':'Fill window',d.tr?fmt(d.deficit)+' mL':fmt(d.two?d.hold:d.rows[0].ms,1)+' ms']];
    host.innerHTML=`<div class="bar row"><h2>Valve study</h2><span class="push"></span>
      <span class="fine">Local draft</span>${btn('load','Open study')}${btn('save','Download study',false,'primary')}<input type="file" hidden id="studyFile" accept=".json"></div>
      <div class="band">${cards.map(([k,v])=>`<div>${k}<b>${v}</b></div>`).join('')}</div>
      <nav class="row tabs" aria-label="Valve study">${pages.map((n,i)=>btn('page'+i,n,i===page)).join('')}</nav>
      <div role="status" id="vstatus">${eb(message)}</div>
      <div class="scroll" tabindex="0" aria-label="${title}">${[profiles,morph,dutyPanel,matrix,project][page](d)}</div>
      <div class="vfoot">§2.56 · Static demand only &nbsp; / &nbsp; Download the study before leaving. Spreadsheet case files contain pump settings only.</div>`;
    if(page===2)showMargins();
    if(restore)host.querySelector('.scroll').scrollTop=scroll;
 }
 function sync(){
    host.hidden=state.view!==5;
    if(!host.hidden)renderPanel(true);
 }
 function csv(name,rows){
    const safe=x=>{
      const t=String(x??'');
      return '"'+(/^[\s]*[=+@-]/.test(t)&&typeof x!=='number'?"'":'')+t.replace(/"/g,'""')+'"';
    };
    saveBlob('\ufeff'+rows.map(row=>row.map(safe).join(',')).join('\r\n')+'\r\n','PEAR_'+name+'.csv','text/csv;charset=utf-8');
 }
 function tell(t){message=t;$('vstatus').textContent=t;}
 function share(cmd){
    if(cmd==='cancelOpen'){pending=null;tell('Draft retained.');return;}
    if(cmd==='replace'){
       try {loadStudy(pending);}catch(err){tell('Study unchanged. '+err.message);}
       pending=null;return;
    }
    if(cmd==='load'){$('studyFile').click();return;}
    if(cmd==='save'){
      const file={format:'PEAR-valves-1',catalogue:'2026-12-20.1',time:new Date().toISOString(),
        pump:exportCase(state),slot,index,page,stage,sub,overview,work};
      saveBlob(JSON.stringify(file,null,2),'PEAR_Valves_'+slots[slot]+'.json','application/json');return;
    }
    if(cmd==='download')return csv('Valve_facts',[['ID','Mechanism','Examples','Field','Value','Condition','Source','Locator','URL','Applies to','Mounting','Risk','Mitigation','Test','Open questions'],
      ...specs.flatMap(m=>m.facts.map(f=>{const s=m.sources[f.source-1];return [m.id,m.name,m.example,f.field,f.value,f.condition,s.title,s.locator,s.url,m.context,m.mount,m.risk,m.mitigation,m.test,m.gaps.join(' | ')];}))]);
    if(cmd==='row'){
       const s=current(), result=setup();
       if(result.fail.length || result.open.length) return tell('Resolve the listed configuration checks before transferring a row.');
       const name=s.name+' · '+s.ports.map(p=>p.sample?spec(p.id).reference:p.part).join(' / ');
       csv('Assembly_'+slots[slot]+'_C'+(24+slot)+'_L'+(24+slot),[[name,...s.ports.map(p=>p.id),state.db,state.D,state.b*state.D,s.source,s.revision]]);
       return tell('Paste the ten cells as values into Assembly C'+(24+slot)+':L'+(24+slot)+'. Keep the matching study JSON with the drawing. No gates have passed.');
    }
    if(cmd==='tasks')return csv('Valve_tasks',[['ID','Stage','Title','Category','Zone','Status','Owner','Due or review','Dependency','Action','Done when','Output'],...work.tasks.map(t=>[t.id,stages[t.stage],t.title,t.category,t.zone,t.status,t.owner,t.date,t.dependency,t.action,t.done,t.evidence])]);
    if(cmd==='matrixcsv')return csv(sub?'Valve_criteria':'Valve_requirements',sub?[['ID','Criterion','Group','Checks','Rationale','Measure','Direction and overlap'],...review.criteria]:[['ID','Category','Required outcome','Measure','Acceptance','Basis'],...review.gates]);
 }
 function loadStudy(file){
    const check=ok=>{if(!ok)throw Error('Choose a complete PEAR valve study for this catalogue revision.');};
    const string=v=>typeof v==='string'&&v.length<=380;
    const at=(v,n)=>Number.isInteger(v)&&v>=0&&v<n;
    check(file.format==='PEAR-valves-1'&&file.catalogue==='2026-12-20.1'&&at(file.index,12)&&at(file.slot,4)&&at(file.page,5)&&at(file.stage,4)&&at(file.sub,2)&&typeof file.overview==='boolean');
    const pump=importCase(file.pump), fresh=group();
    check(file.work.sets.length===4 && file.work.tasks.length===plan.length);
    file.work.sets.forEach((s,i)=>{
      check(string(s.name)&&string(s.revision)&&R.control.includes(s.control)&&R.sources.includes(s.source)&&fluids.includes(s.fluid)&&Array.isArray(s.ports)&&s.ports.length===4&&Array.isArray(s.records));
      s.ports.forEach(p=>check(full.includes(p.id)&&typeof p.sample==='boolean'&&R.forms.includes(p.form)&&R.locations.includes(p.location)&&string(p.part)));
      s.records.forEach(r=>check(typeof r.key==='string'&&string(r.trace)&&Array.isArray(r.values)&&r.values.length===4&&r.values.every(row=>Array.isArray(row)&&row.length===3&&row.every(x=>string(x)&&(x===''||Number.isFinite(Number(x))&&Number(x)>=0)))));
      fresh.sets[i]=s;
    });
    file.work.tasks.forEach((t,i)=>{
      check(t.id===plan[i].id && zones.includes(t.zone)&&statuses.includes(t.status)&&[t.owner,t.date,t.evidence].every(string));
      for (const k of ['zone','status','owner','date','evidence'])fresh.tasks[i][k]=t[k];
    });
    demand(pump);
    state={...pump,view:5};work=fresh;slot=file.slot;index=file.index;page=file.page;stage=file.stage;sub=file.sub;overview=file.overview;
    message='Study restored. The calculations use the saved pump settings.';refresh();
 }
 host.addEventListener('click',e=>{
    const el=e.target.closest('[data-v]');if(!el)return;
    const cmd=el.dataset.v;const n=Number(cmd.match(/\d+$/)?.[0]);message='';
    if(cmd.startsWith('page')) page=n;
    else if(cmd.startsWith('select')){index=n;page=0;overview=false;}
    else if(cmd.startsWith('pattern')) {
       const set=current(), pattern=patterns[n];
       set.name=pattern.title;set.control=pattern.control;
       set.ports.forEach((p,i)=>{p.id=pattern.ids[i];p.sample=true;p.form=spec(p.id).mountForm;p.location='On plate';});
       message='Example only. Change any port below. Record the actual part and drawing before transfer.';
    }
    else if(cmd.startsWith('go')){slot=n;page=1;}
    else if(cmd.startsWith('slot'))slot=n;
    else if(cmd.startsWith('stage'))stage=n;
    else if(cmd==='overview'||cmd==='atlas')overview=cmd==='overview';
    else if(cmd==='checks'||cmd==='criteria')sub=Number(cmd==='criteria');
    else return share(cmd);
    renderPanel();
    host.querySelector('[data-v="'+cmd+'"]')?.focus({preventScroll:true});
 });
 function edit(el){
    const [key,i,k]=el.dataset.vkey.split('.'),v=el.value;
    const s=current();
    if(key==='task'){work.tasks[i][k]=v;return;}
    if(key==='port'){
       const p=s.ports[i];p[k]=k==='sample'?v==='1':v;
       if(k==='id'){p.part='';p.sample=false;p.form='Unspecified';}
       if(k==='sample'&&p.sample)p.form=spec(p.id)?.mountForm||'Unspecified';
       return;
    }
    if(key==='datum'||key==='trace'){
       let rec=record();
       if(!rec){rec={key:stamp(),trace:'',values:ports.map(()=>['','',''])};s.records.push(rec);}
       if(key==='trace')rec.trace=v;
       else {
         const ok=el.validity.valid&&v.trim()!==''&&Number.isFinite(Number(v))&&Number(v)>=0;
         rec.values[i][k]=ok?v:'';
         el.setAttribute('aria-invalid',el.validity.valid?'false':'true');
       }
       showMargins();return;
    }
    s[key]=v;
 }
 host.addEventListener('input',e=>{
   if(e.target.tagName==='INPUT'&&e.target.dataset.vkey)edit(e.target);
 });
 host.addEventListener('change',async e=>{
    const el=e.target;
    if(el.id==='studyFile'){
       if(!el.files.length)return;
       try{
         if(el.files[0].size>8000000)throw Error('Choose a study file below 8 MB.');
         pending=JSON.parse(await el.files[0].text());
         $('vstatus').innerHTML='Replace this local draft with the selected file? '+btn('replace','Open file')+' '+btn('cancelOpen','Keep draft');
       }catch(err){tell('Study unchanged. '+err.message);}
       finally{el.value='';}
       return;
    }
    if(!el.dataset.vkey)return;
    edit(el);
    if(el.tagName==='SELECT'){
       renderPanel(true);host.querySelector('[data-vkey="'+el.dataset.vkey+'"]')?.focus({preventScroll:true});
    } else if(page===1||page===4){
       // Update labels without replacing a pending button or the next field on blur.
       if(page===4){
         const task=work.tasks[Number(el.dataset.vkey.split('.')[1])];
         const completed=work.tasks.filter(t=>t.stage===stage&&t.status==='Done'&&t.evidence.trim()).length;
         host.querySelector('.diamonds .active span').textContent=completed+' / '+work.tasks.filter(t=>t.stage===stage).length+' recorded';
         const info=el.closest('.task').querySelectorAll('.note');
         if(task.date && task.evidence.trim()) info.forEach(n=>n.remove());
       }
       if(page===1){
         const a=setup();const badge=host.querySelector('.scroll .pill');badge.textContent=a.label;badge.classList.toggle('bad',!!a.fail.length);
         const ul=host.querySelector('.scroll ul');if(ul)ul.innerHTML=[...a.open,...a.notes].map(t=>'<li>'+eb(t)+'</li>').join('');
       }
    }
 });
 return {sync};
})();
