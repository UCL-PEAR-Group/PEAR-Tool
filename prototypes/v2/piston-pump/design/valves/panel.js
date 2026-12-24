/* Offline PEAR valve workspace. All measurements are keyed to the case and the installed configuration. */
const ValveWorkspace = (() => {
 const host=$('valveWorkspace'), data=JSON.parse($('valveData').textContent);
 const {specs,sections,review,plan,patterns,catalogue,leads}=data, {ports,demand}=ValveDuty, R=ValveReview;
 const slots=['A17','A18','A19','A20'], portNames=['Cap inlet','Cap outlet','Rear inlet','Rear outlet'];
 const pages=['Mechanisms','Morphology','Port duty','Eligibility','Project','Procurement'];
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
 const summaries=ValveMatrices.summarise(catalogue);
 const subset=id=>summaries.filter(g=>g.id===id);
 const decimal=x=>x==null?'—':String(+x.toFixed(6));
 const basis=g=>g.study?'Study groups':'Catalogue';
 const rowState=id=>id==='M12'?'Excluded for present routing':'Open';
 const range=g=>g.conflict?'Conflict':g.n===1?'Single value':decimal(g.lo)+'–'+decimal(g.hi);
 const product=id=>catalogue.products.find(p=>p.id===id);
 const link=(url,text)=>`<a href="${eb(url)}" target="_blank" rel="noopener noreferrer">${eb(text)} ↗</a>`;
 // The original design matrix and the hydraulic evidence share mechanism IDs.
 // Neither view reads supplier offers or writes into the measured pulse fields.
 const hydro=data.hydraulics, matched=ValveHydraulics.summaries(hydro);
 const byMechanism=id=>hydro.mechanisms.find(m=>m.id===id);
 const detailButton=(m,title)=>btn('hydRec'+specs.indexOf(spec(m.id)),eb(title||m.id+' · '+m.name),false,'link');
 const groupKey=g=>'G'+String(matched.indexOf(g)+1).padStart(2,'0');
 const studyRows=hydro.mechanisms.flatMap(m=>m.records.map(r=>({...r,id:m.id})));
 const sourceDesign=r=>{const v=product(r.part);return v?r.part+' · '+v.manufacturer+' '+v.part:r.part;};
 const qualifier=m=>m.id==='M12'?pill('Excluded here',true):'';
 let hydroView='';
 function hydroMatrix(){
   return `<div class="row"><h3>Hydraulic comparison</h3><span class="push"></span>
      ${pill(studyRows.length+' records')}${btn('hMeans',matched.length+' matched groups →',false,'link')}</div>
    <p>Select a mechanism for sources and its next test. The columns cover different experimental conditions. A missing measurement stays open. Two-position selection cannot isolate both routes during dwell.</p>
    <div class="hydCompare">${table(['Mechanism','Opening','Forward loss','Closure','Reverse flow'],hydro.mechanisms.map(m=>[
       detailButton(m)+'<br>'+qualifier(m),...['opening','loss','closure','reverse'].map(k=>eb(m[k]))]))}</div>
    <div class="row"><h3>What to measure on the pump</h3><span class="push"></span>${btn('accept','Hydraulic acceptance →',false,'link')}</div>
    <p>Synchronise actuator position, signed flow, independent lift or seat contact, and pressure on both sides of the installed valve. Record the carrier, port, orientation, fluid, temperature, viscosity and density. Include each adaptor once.</p>
    ${table(['Quantity','Measurement and interpretation'],[
       ['Opening','For a passive element record first motion and first useful flow separately. Define the flow threshold and noise floor before measuring. A powered valve needs command-to-flow timing.'],
       ['Forward loss','Plot upstream minus downstream pressure against flow on both rising and falling strokes. Compare at equal flow and note local acceleration. Keep catalogue coefficients separate.'],
       ['Closure','Use synchronised flow and contact traces. Retain the signed offset between zero flow and final seating, and record any rebound. State the timing resolution.'],
       ['Reverse flow','Integrate only the negative part of signed flow in magnitude. Separate return during closure from leakage after seating. With flow in L/min and time in ms, divide the area by 60 for mL. Report total return only if seating cannot be located.']
     ])}
    <p>Measurement basis adapted from ${link('https://vivitrolabs.com/wp-content/uploads/2014/03/Pulse-Duplicator-Manual.pdf#page=101','ViVitro PD-002 manual')} for the distinction between closing and leakage volumes. Document the event definition and repeatability for PEAR. Reserve independent conditions for validation.</p>
    ${btn('page2','Check installed port duty →',false,'primary')}`;
 }
 function hydroMeans(){
    return `<h3>Matched hydraulic means</h3>
    <p>Each design or cohort contributes once to the stated measure. The range spans the observed values. Select a reference to see its source and limitations. Keep repeated Study 04 data out of the count of new observations.</p>
    <div class="hydMeans">${table(['Group','Measure','Shared basis and limits','Mean','Range','n','Records'],matched.map(g=>[
      '<b>'+groupKey(g)+'</b><br>'+eb(g.id),eb(g.measure)+'<br><span class="fine">'+eb(g.unit)+'</span>',eb(g.basis),
      '<strong>'+decimal(+g.mean.toFixed(3))+'</strong>',decimal(g.lo)+'–'+decimal(g.hi),String(g.n),detailButton(g,g.refs.join(' · '))]))}</div>
    ${notice('M08 opening ranges remain separate. Their endpoints do not describe a distribution. M12 is excluded for this routing. Catalogue ratings and laboratory analogues do not establish PEAR pulse capacity.')}
    ${btn('hyd','All 12 mechanisms')}`;
 }
 function hydroRecord(m){
    const ms=matched.filter(g=>g.id===m.id);
    return `<article class="hydRecord"><div class="row"><h3>${eb(m.id+' · '+m.name)}</h3>${qualifier(m)}
     <span class="push"></span>${btn('hyd','All 12')+btn('select'+index,'View section →',false,'link')}</div>
     ${notice('Next liquid test · '+m.next)}
     ${ms.length?table(['Group','Measure','Mean','n','Evidence and limits'],ms.map(g=>[
       groupKey(g),eb(g.measure),'<b>'+decimal(+g.mean.toFixed(3))+' '+eb(g.unit)+'</b>',String(g.n),g.refs.join(' · ')+'<br>'+eb(g.basis)])):
       '<p>No matched point estimate retained. Inspect each operating condition below.</p>'}
     <h3>Source measurements and limits</h3>
     ${table(['Reference','Quantity','Reported value','Conditions and applicability'],m.records.map(r=>[
       '<b>'+eb(r.ref)+'</b><br>'+eb(r.metric),'<b>'+eb(r.quantity)+'</b><br>'+eb(sourceDesign(r)),
       '<strong>'+eb(r.value)+(r.unit==='—'?'':' '+eb(r.unit))+'</strong>',
       eb(r.conditions)+'<br>'+eb(r.caution)+'<br>'+link(r.url,r.source)]))}
     <div class="row">${btn('hyd','All 12 mechanisms')}${btn('hMeans','All matched means')}<span class="push"></span>${btn('page2','Check port duty →',false,'primary')}</div>
     </article>`;
 }
 function hydroCsv(means){
    if(means)return csv('Hydraulic_means',[['Group','ID','Mechanism','Measure','Unit','Conditions','Distinct n','Minimum','Mean','Maximum','Refs'],
     ...matched.map(g=>[groupKey(g),g.id,spec(g.id).name,g.measure,g.unit,g.basis,g.n,g.lo,decimal(g.mean),g.hi,g.refs.join(' | ')])]);
    return csv('Hydraulic_evidence',[['Ref','ID','Mechanism','Aspect','Design or cohort','Quantity','Value','Unit','Conditions','Limit','Source','URL','Mean group'],
      ...studyRows.map(r=>[r.ref,r.id,spec(r.id).name,r.metric,sourceDesign(r),r.quantity,r.value,r.unit,r.conditions,r.caution,r.source,r.url,
       matched.filter(g=>g.refs.includes(r.ref)).map(groupKey).join(' | ')])]);
 }
 function windowNote(bounds){
   if(state.mode!==1)return '';
   const x=ValveHydraulics.boreWindow(state,bounds);
   let note='';
   if(x.state==='outside')note='This inverse check requires both delivery ratios at 100%.';
   if(x.state==='unknown')note='Enter the current cylinder ID, trace reference and all four whole-pulse bounds to calculate a conditional interval. Use the rod ratio for this case.';
   if(x.state==='empty')note='The two face limits have no shared ID under the stated assumptions.';
   if(x.state==='rodless')note='At zero rod diameter each face requires the same flow. No further ID limit follows in this analytical case.';
   if(x.state==='window')note='Fixed rod OD '+fmt(x.rod,3)+' mm. Cap limit '+fmt(x.cap,3)+' L/min. Rear limit '+fmt(x.rear,3)+' L/min. Approximate interval in mm · '+
      fmt(x.lower,2)+(x.lowerOpen?' < ID':' ≤ ID')+(x.upper===null?' (no hydraulic upper bound)':' ≤ '+fmt(x.upper,2))+'.';
   return '<h3>Mode II · conditional cylinder ID</h3>'+notice(note,x.state==='empty')+
     '<p>F2.689–691 hold the four capacities and current rod OD fixed. At unit delivery a larger ID eases cap demand and increases rear demand. Recalculate pressures and fit for every candidate. Displayed limits are rounded. No pulse imbalance tolerance is assumed.</p>';
 }
 function overviewHTML(){
   const means=summaries.filter(g=>g.mean!=null);
   return `<div class="row"><h3>Mechanism design matrix</h3><span class="push"></span>
    ${pill(means.length+' means across '+new Set(means.map(g=>g.id)).size+' mechanisms')}${btn('basis','C1–C10 →',false,'link')}</div>
    <p>Compare rows only for the same measure and duty. The Study 04 measures below count distinct designs or groups once. Open Hydraulics for updated evidence. A dash means the sample is too small or disputed. Open a mechanism to inspect its evidence.</p>
    <div class="mechanisms">${table(['Mechanism','<div class="metricRow"><span>Measure and conditions</span><span>Mean</span><span>Range</span><span>n</span></div>','Screen'],
      specs.map((m,i)=>{
        const groups=subset(m.id);
        return [btn('select'+i,eb(m.id+' · '+m.name),false,'link')+'<br><span class="fine">'+(groups.some(g=>g.study)?'Study groups':'Catalogue')+'</span>',
           '<div class="metricStack">'+groups.map(g=>`<div class="metricRow"><span><b>${eb(g.metric)}</b><br><span class="fine">${eb(g.group)}</span></span><strong>${decimal(g.mean)}</strong><span>${range(g)}</span><span>${g.n}</span></div>`).join('')+'</div>',
           pill(rowState(m.id),m.id==='M12')];
      }))}</div>
    <p>Use source sheets for single observations and limits. M09 averages two published group means. The study used eight prototypes per group. Check pulse performance, plate fit and eligibility on the exact installation before assigning any score.</p>`;
 }
 function evidence(id){
   return `<h3>Observations behind the matrix</h3>
    ${table(['Measure','Value','Conditions','Design or cohort','Source'],catalogue.observations.filter(o=>product(o.product).mechanism===id).map(o=>{
      const p=product(o.product);
      return [eb(o.metric),decimal(o.value),eb(o.group),eb(p.id+' · '+p.manufacturer+' '+p.part)+'<br><span class="fine">'+eb(p.scope)+'</span>',link(p.url,p.id)+'<br>'+eb(o.source)];
    }))}
    <p>Each source retains its own specimen, installation and test conditions. Open Procurement for offers on the commercial designs.</p>`;
 }
 const purchasable=catalogue.products.filter(p=>!p.study&&p.mechanism!=='M12');
 const routes=['Unknown','Pending','Approved','Not approved'], taxes=['','VAT included','VAT excluded'];
 const newOffer=()=>({product:'',seller:'',sku:'',url:'',note:'',quote:'',route:routes[0],date:'',lead:'',qty:'',pack:'',price:'',delivery:'',vat:''});
 const money=x=>x===null?'—':'£'+x.toFixed(2);
 const offerText=p=>p.id+' · '+p.manufacturer+' '+p.part;
 const numericKeys=['qty','pack','price','delivery','lead'];
 const reviewOffer=o=>{
   if(!o.product)return 'Check design';
   if(!o.quote.trim())return 'Unverified lead';
   if(!o.seller.trim()||!o.sku.trim()||!o.note.trim()||!o.date||!o.lead.trim()||ValveMatrices.amounts(o).total===null)return 'Incomplete';
   if(work.offers.filter(t=>t.quote.trim().toLowerCase()===o.quote.trim().toLowerCase()).length>1)return 'Repeated ID';
   return o.route==='Approved'?'Review terms':o.route==='Not approved'?'Route blocked':'Check approval';
 };
 let activeOffer=-1, partsView=false;
 function partLimits(p){
    const flags={P14:'Manual prohibits adjacent pump mounting.',P10:'Resolve the inlet filter unit discrepancy.',P02:'Resolve the catalogue flow discrepancy.',P13:'Resolve the catalogue flow discrepancy.'};
    return eb(p.scope)+(flags[p.id]?'<br>'+btn('hydRec'+specs.indexOf(spec(p.mechanism)),flags[p.id],false,'link'):'');
 }
 function procurement(){
   const top=`<div class="row"><div class="choices">${btn('offers','Supplier matrix',!partsView)}${btn('parts','Exact products',partsView)}</div>
    <span class="push"></span>${btn('offerCsv','Export offers · CSV')}${btn('addOffer','+ Add offer',false,'primary')}</div>`;
   if(partsView)return top+`<h3>Commercial designs by mechanism</h3>
    <p>Check the drawing, material, installation and pulse limits for each exact part. Study specimens and the excluded rotary routing have no purchase row.</p>
    ${table(['Mechanism','Manufacturer and variant','Check before enquiry','Supplier'],purchasable.map(p=>[
      btn('select'+specs.indexOf(spec(p.mechanism)),eb(p.mechanism+' · '+spec(p.mechanism).name),false,'link'),link(p.url,p.id)+'<br>'+eb(p.manufacturer)+'<br><b>'+eb(p.part)+'</b>',partLimits(p),btn('enquire'+p.id.slice(1),'Add offer')]))}`;
   const o=work.offers[activeOffer], p=o&&product(o.product);
   if(o){
     const key='offer.'+activeOffer+'.';
     const cell=(k,label,kind='text')=>field(label,input(key+k,o[k],label,kind));
     return top+`<div class="row"><h3>Supplier record ${activeOffer+1}</h3><span class="push"></span>${btn('offers','Return to matrix')}</div>
      <p>Edits stay in your local study. Use a new row for another seller or revised quotation.</p>
      ${field('Technical record',select(key+'product',o.product,['',...purchasable.map(t=>t.id)],['Choose an exact product',...purchasable.map(offerText)],'Technical record'))}
      ${p?'<p>'+link(p.url,p.mechanism+' · Drawing or data')+' &nbsp; '+partLimits(p)+'</p>':''}
      <div class="four">${cell('seller','Supplier')+cell('sku','Seller SKU')+cell('quote','Quote ID')+cell('date','Quote date','date')}
      ${cell('qty','Units needed','number')+cell('pack','Units per pack','number')+cell('price','Pack price (£)','number')+cell('delivery','Delivery (£)','number')}
      ${field('VAT basis',select(key+'vat',o.vat,taxes,['Unspecified',...taxes.slice(1)],'VAT basis'))+cell('lead','Lead (working days)','number')+field('UCL route',select(key+'route',o.route,routes,routes,'UCL route'))}
      <div class="quoteOutput" id="quoteResult" aria-live="polite">${offerResult(o)}</div></div>
      ${cell('note','Variant, terms and approval evidence')+cell('url','Supplier URL or quote reference')}
      <p>Use whole units. Enter 0 only for confirmed free delivery. Use the same VAT basis for both amounts. Confirm pack size, minimum quantity and validity with the supplier.</p>
      <div class="row">${btn('offers','Return to matrix',false,'primary')}${btn('copyOffer','Another supplier for this product')}<span class="push"></span>${btn('discard','Remove offer')}</div>`;
   }
   return top+`<h3>Supplier enquiries and quotes</h3>
    <p>One row per supplier offer. Listings are leads only. Confirm the exact part and UCL route. Compare the same quantity, currency and tax basis. Offers never change a mechanism mean.</p>
    ${table(['Design','Supplier / SKU','Quote','Order','Cost','Lead¹','Review',''],work.offers.map((o,i)=>{
       const p=product(o.product), a=ValveMatrices.amounts(o);
       const listing=/^https:\/\//i.test(o.url)?link(o.url,'Listing'):eb(o.url);
       return [p?eb(p.mechanism+' / '+p.id)+'<br><b>'+eb(p.part)+'</b>':'—',
         eb(o.seller||'—')+'<br>'+eb(o.sku)+' '+listing,eb(o.quote||'—')+'<br>'+eb(o.date),
         a.packs===null?'—':a.packs+' packs<br>'+a.units+' units',money(a.total)+'<br>'+eb(o.vat),
         eb(o.lead||'—'),pill(reviewOffer(o),o.route==='Not approved'||reviewOffer(o)==='Repeated ID')+'<br><span class="fine">UCL · '+eb(o.route)+'</span>',
         btn('editOffer'+i,'Edit')];
    }))}
    <p class="fine">¹ Working days from order. A dash indicates missing data.</p>
    <h3>Checks and evidence</h3>
    ${work.offers.map((o,i)=>o.note?'<p>'+btn('editOffer'+i,eb((o.product||'Draft')+' / '+(o.seller||'Supplier')),false,'link')+' &nbsp; '+eb(o.note)+'</p>':'').join('')}
    <p>Costs cover packs and delivery only. Recheck fittings, carriers, testing, machining and installation separately. Download the study to keep changes.</p>`;
 }
 function offerResult(o){
    const a=ValveMatrices.amounts(o);
    return '<b>'+money(a.total)+'</b> · '+(a.packs==null?'Set pack size':a.packs+' packs / '+a.units+' units')+'<br>'+eb(reviewOffer(o));
 }
 function offerCSV(){
   csv('Valve_offers',[['Quote ID','Design ID','Mechanism','Supplier','Seller SKU','UCL route','Lead time (working days)','Quote date','Evidence','Units needed','Units per pack','Pack price (GBP)','Delivery (GBP)','VAT basis','Packs','Units bought','Order cost (GBP)','Review','Manufacturer','Variant','Supplier link','Data link'],
     ...work.offers.map(o=>{
       const p=product(o.product),a=ValveMatrices.amounts(o);
       return [o.quote,o.product,p?.mechanism,o.seller,o.sku,o.route,o.lead,o.date,o.note,o.qty,o.pack,o.price,o.delivery,o.vat,a.packs,a.units,a.total,reviewOffer(o),p?.manufacturer,p?.part,o.url,p?.url];
     })]);
 }
 const group=()=>({trials:[],motion:[],signals:[],waves:[],drives:[],fits:[],joints:[],sets:slots.map(R.blank),offers:leads.map(o=>({...newOffer(),...o})),tasks:plan.map(t=>({...t}))});
 let pending=null,work=group(), page=0, index=0, slot=0, overview=true, sub=0, stage=1, message='';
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
 function profiles(){
   const v=specs[index];
   const top=`<div class="row"><div class="choices">
      ${btn('overview','Design matrix',overview&&!hydroView)}${btn('hyd','Hydraulics',['hyd','detail'].includes(hydroView))}${btn('hMeans','Hydraulic means',hydroView==='hMeans')}${btn('atlas','Source sheets',!overview)}</div>
     <span class="push"></span>${hydroView?btn(hydroView==='hMeans'?'hAvgCsv':'hRawCsv',hydroView==='hMeans'?'Means · CSV':'Evidence · CSV'):overview?btn('means','Export means · CSV'):btn('download','Export facts · CSV')}</div>`;
   if(hydroView==='hyd')return top+hydroMatrix();
   if(hydroView==='hMeans')return top+hydroMeans();
   if(hydroView==='detail')return top+hydroRecord(byMechanism(v.id));
   if(overview)return top+overviewHTML();
   const menu=specs.map((u,i)=> ([0,9,11].includes(i)?'<small>'+u.family+'</small>':'')+
     btn('select'+i,'<span>'+u.id+'</span>'+eb(u.name),i===index)).join('');
   return top+`<div class="catalog"><nav aria-label="Mechanisms">${menu}</nav><article>
    <div class="row"><h2>${v.id} &nbsp; ${eb(v.name)}</h2><span class="push"></span>${pill(index===11?'Architecture excluded':'Research only',index===11)}</div>
    <div class="detail"><figure><img src="data:image/png;base64,${sections[v.id]}" alt="${eb(v.illustration)}">
      <figcaption>Orange shows the moving part. Teal shows flow. ${index===8?'End view.':index===11?'Two routes.':'Section view.'} Schematic only.</figcaption></figure>
      <div><small>Operating principle</small><p>${eb(v.principle)}</p></div></div>
    ${btn('hydRec'+index,'Hydraulic evidence and next test →',false,'primary')} ${btn('jump9_'+index,'Opening model →')}
    ${evidence(v.id)}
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
 // Proposed S04 worksheet. This cannot populate the installed evidence fields.
 const O8=ValveOpening;
 let openingView=false,openingPort=1;
 const opKeys=['B','A','R','p0','p1','p2','p3','p4'];
 const opFields=['opRef','rho8',...ports.flatMap(id=>opKeys.map(k=>id+k))];
 const opActive=i=>O8.applicable(state.mode,i);
 function openingChart(x){
   // These curves are the closed-form reference and a straight upper bound.
   // Interpolation below draws the polynomial only. No sampled extrema are used.
   const X=u=>39+412*u,Y=f=>146-112*f;
   const curve=Array.from({length:101},(_,i)=>X(i/100)+','+Y(O8.shape(i/100))).join(' ');
   const teal='#00766f',rust='#aa4a16',ink='#35586b';
   const known=Number.isFinite(x.S)&&Number.isFinite(x.C);
   const slope=x.S*x.T/x.Q, top=Math.min(x.C/x.Q,1.16,slope);
   const turn=slope>0?top/slope:0;
   const label=(u,t)=>'<text x="'+X(u)+'" y="164" text-anchor="middle">'+t+'</text>';
   const ramp=known?`<polyline points="39,146 ${X(turn)},${Y(top)} ${top>=1.16?X(turn):451},${Y(top)}" fill="none" stroke="${rust}" stroke-dasharray="6 3" stroke-width="2.3"/>`:'';
   return `<svg role="img" aria-label="Reference flow as a fraction of peak against elapsed move time. The rising marker, one-third and peak are highlighted." viewBox="0 0 472 185">
     <g font-family="Inter,Arial" fill="${ink}" font-size="11.6">
     <text x="7" y="13">Fraction of peak</text>
     <path d="M39 34 H451 M39 90 H451 M39 146 H451" stroke="#d2dfe8" fill="none"/>
     <text x="15" y="38">1</text><text x="9" y="94">0.5</text><text x="15" y="149">0</text>
     <polyline points="${curve}" stroke="${teal}" stroke-width="2.7" fill="none"/>
     ${ramp}
     ${x.points.slice(0,3).map(p=>`<path d="M${X(p.u)} ${Y(p.q/x.Q)} V146" stroke="${ink}" stroke-dasharray="2 3"/><circle cx="${X(p.u)}" cy="${Y(p.q/x.Q)}" r="3.7" fill="${teal}"/>`).join('')}
     ${label(0,'0')+label(x.points[0].u,'21.1%')+label(1/3,'33.3%')+label(.5,'50%')+label(1,'100%')}
     <text x="235" y="182" text-anchor="middle">Elapsed move time</text></g></svg>
     <div class="opLegend">Solid · ideal flow${known?' &nbsp; &nbsp; Dashed · flow ceiling at uniform head (plot up to 116%)':''}</div>`;
 }
 function openingExample(row){
   // Standalone counterexample on the current geometrical reference. No state changes.
   const p={rho:1051,B:1},A=O8.solve(row,p).areaMin,R=A/(.45*row.ms);
   const x=O8.solve(row,{...p,A,R});
   return `<details id="example8"><summary>Worked example · how peak sizing misses a 6.25% shortfall</summary>
    <div class="opCard"><div>${openingChart(x)}</div><div><small>Illustration only · separate from records</small>
    <p>Use a 1 kPa scale and the 37 °C reference density of 1,051 kg/m³ (F2.106). Size maximum area exactly for this peak. Let the linear ceiling reach that area at 45% of the move.</p>
    <b>${fmt(A,2)} mm² maximum · ${fmt(R,4)} mm²/ms growth</b></div></div>
    ${table(['Checkpoint','Demand L/min','Ceiling L/min','Minimum head kPa'],x.points.slice(0,3).map(z=>[z.name,fmt(z.q,3),fmt(x.C*z.top/A,3),fmt(z.headNeeded,4)]))}
    <p>The rising marker and peak fit, but the one-third bound admits only 93.75% of the flow needed there. At fixed head the growth ceiling would have to increase by at least 6.67%. Increasing maximum area alone leaves the deficit. No example inputs are saved.</p></details>`;
 }
 function openingPanel(d){
   if(!opActive(openingPort))openingPort=1;
   const r=trial()||{},id=ports[openingPort],row=d.rows[openingPort];
   const entry=(k,title,typ='number')=>field(title,input('trial.'+k,r[k]||'',title,typ));
   return `<div class="row"><h3>Pressure and opening · Study 08</h3><span class="push"></span>${btn('demand8','← Installed checks',false,'link')} ${btn('motion9','Mechanism opening →',false,'primary')}</div>
   <div class="row">${ports.map((p,i)=>opActive(i)?btn('port8_'+i,portNames[i],i===openingPort):'').join('')}<span class="push"></span>${pill(id+' · '+row.stage+' · '+row.phase)}</div>
   ${d.tr?notice('Advance only. The return split depends on the make-up path. Resolve that flow before screening the transfer ports.'):''}
   ${state.q===7&&state.h===180?notice('Separate stress case. Compatibility remains open.',true):''}
   <div class="opCard"><div id="graph8"></div><div><small>Ideal through-gap reference</small><h3>${fmt(row.peak,2)} L/min peak · ${fmt(row.ms,2)} ms move</h3>
   <p>The steepest rise is at 21.13%. The required area per elapsed millisecond peaks at one-third under constant head. The area itself peaks halfway through.</p>
   <b>${fmt(row.ms/3,2)} ms &nbsp; · &nbsp; ${fmt(row.peak*64/81,2)} L/min at one-third</b></div></div>
   ${openingExample(row)}
   <p>Use a positive upper bound B on the available differential throughout this move, after line, local and shared drive constraints. A mean inlet pressure or peak-time reading cannot establish B. Use one source revision per build and duty.</p>
   <div class="opRef">${entry('opRef','Calculation or test reference · fluid, load, planes and revision','text')+entry('rho8','Density (kg/m³)')}</div>
   <div class="three">${entry(id+'B','Whole-move B (kPa)')+entry(id+'A','Area ceiling (mm²)')+entry(id+'R','Growth ceiling (mm²/ms)')}</div>
   <p class="fine">Enter density and B to size the effective opening. Supply area and growth only if independently supported or clearly labelled as a trial. Both apply to this port. Effective area must start at zero and stay at or below both ceilings.</p>
   <div id="summary8" aria-live="polite"></div>
   <h3>Local pressure ceilings · ${id}</h3>
   <p>Optional lower ceilings tighten the bound at each instant. Record rising and falling values separately. Zero means no head. Blank leaves only the whole-move bound where available.</p>
   <div class="opInputs">${O8.events.map(([name],i)=>entry(id+'p'+i,name+' (kPa)')).join('')}</div>
   <div id="points8"></div>
   <p>Area ratio is minimum effective area divided by the common reference passage area. Set the physical passage in Dimensions to show it. The equivalent diameter describes an effective area only. Check installed lift, seat, carrier, gland, fasteners and faceplate depth separately.</p>
   <div id="ports8"></div>
   <details><summary>Assumptions, measurements and limits</summary>
   <p>F2.414–423, 433, 440 and 687–691. Each displayed port uses its swept-volume quintic as the prescribed gap demand. Correct measured flow for storage, motion of the element, bypass and return before comparing. An independently verified upper bound can exclude this reference. A surplus gives no approval.</p>
   <p>At positive flow, q ≤ 0.06 √(2000 B / ρ) × min(A, R t) with t in ms. A is the effective area ceiling and R bounds area divided by elapsed time. Published travel time alone cannot establish R. Pre-opening, lift-dependent losses and signed transient pressure require their own model. Check lower and strict isolation bounds, uncertainty and every other instant separately.</p>
   <p>The delay calculation integrates the uniform bound from zero opening, ignoring local restrictions. It only tests volume. The exact ideal curve is positive immediately after departure. Keep pressure and timing evidence in Hydraulic acceptance. Download a study before changing the source. Changing the reference label alone retains the numbers.</p></details>`;
 }
 // Study 09 • mechanism-specific records at one of the five Study 08 instants.
 const M9=ValveMotion,models=data.motion;
 let motionView=false,modelIndex=2,eventIndex=1;
 // Study 10 • effort envelopes and timing budgets at a fixed installation.
 const D10=ValveDynamics;
 const signed10=['qo','qc','seat','safe'];
 const inputs10=['mass','drag','k','pre','release','qo','seat','stick','linked','travel',
   'close','guard','bounce','unc','qc','safe','lag','delay','jitter'];
 const fields9=['ref','C','F','x','stop','p0','p1','p2','effortRef',...inputs10];
 const unit10=id=>D10.angular(id)?'N·mm':'N';
 function force10({m,z,v},y){
   const inputs={};
   if(v.effortRef?.trim())for(const k of inputs10)inputs[k]=v[k]?.trim()?Number(v[k]):null;
   return D10.screen(m.id,eventIndex,y.t,z.coordinate,inputs);
 }
 function form10(){
   const {m,v}=records9()[modelIndex],info=data.dynamics[modelIndex],id=m.id;
   const rot=D10.angular(id),u=unit10(id),d=rot?'°':'mm',rise=eventIndex<=2;
   const entry=(k,name)=>field(name,input('geo.'+k,v[k]||'',name,k==='effortRef'?'text':'number')
     .replace('min="0"',signed10.includes(k)?'':'min="0"'));
   const triple=(...a)=>'<div class="three">'+a.join('')+'</div>';
   const intro=`<h3>${eb(info.title)}</h3><p>${eb(info.basis)} ${link(info.url,info.source)}</p>`;
   if(id==='M12')return intro+notice('Excluded routing · no force or timing result.',true);
   return intro+`<details><summary>How to read the bounds · disc example</summary>
     <p>For a 4.695 mm target at 171.43 ms, assume 10 g wet mass, 0.07 N/mm stiffness, critical damping of 1.6733 N·s/m and an opening drive ceiling of 0.45239 N. Allow motion from time zero. Use the same travel from rest for closure and zero external closing drive.</p>
     <p>The maximum preload is 0.124 N. First contact within 35 ms needs at least 0.087 N. If 5 ms is reserved, the minimum rises to 0.131 N. The bounds no longer overlap. This fixed example supplies no values to the worksheet.</p></details>
     <p>Use only for one repeatable coordinate, starting from rest on each limb, with constant wet inertia, damping and stiffness. Enter a measured or justified upper bound on external effort throughout each move. Positive assists that move. Omit the spring and damper terms represented below.</p>
     ${entry('effortRef','Force and timing reference · include orientation, wet condition, bounds and linkage')}
     ${triple(entry('mass',rot?'Wet inertia (kg·mm²)':'Wet mass (g)'),entry('drag',rot?'Damping (N·mm·s/rad)':'Damping (N·s/m)'),entry('k',rot?'Stiffness (N·mm/rad)':'Stiffness (N/mm)'))}
     <p>Enter zero explicitly where justified. Changing geometry requires a fresh reference and any mapped displacement or command delay. Other force inputs remain for sensitivity checks.</p>
     ${rise?`<h3>Opening from the seat</h3>
       ${triple(entry('qo','Opening effort ceiling ('+u+')'),entry('release','Earliest motion from start (ms)'),entry('pre','Trial preload ('+u+') · optional'))}
       ${triple(entry('seat','Seat drive ceiling ('+u+')'),entry('stick','Breakaway resistance ('+u+')'),
          D10.mapped(id)?entry('linked','Mapped travel to target (mm)'):'')}
       <p>The optional seat pair checks release separately. A pressure ceiling at one instant cannot establish either drive. Use a new time origin for pre-opening.</p>`:
       notice('Falling limb · use the measured return start below. Opening bounds are available at the first three instants.')+entry('pre','Trial preload ('+u+') · optional')}
     <h3>Return from rest to first contact</h3>
     ${triple(entry('qc','Closing effort ceiling ('+u+')'),entry('travel','Return travel ('+d+')'),entry('close','Time until conflict (ms)'))}
     ${triple(entry('guard','Isolation guard (ms)'),entry('bounce','Rebound allowance (ms)'),entry('unc','Timing uncertainty (ms)'))}
     <p>Use a separate return observation. Deduct each allowance once. Verify stable sealing and reverse volume against the installed trace.</p>
     ${rise&&D10.active(id)?`<details><summary>Optional opening command window</summary>
       <p>Use times relative to move start. Include the guard in the earliest safe unseating time. Delays are measured from the command, including the full electrical and mechanical response.</p>
       <div class="twocol">${entry('safe','Earliest safe unseating (ms)')+entry('lag','Minimum unseating delay (ms)')+
         entry('delay','Maximum time to target (ms)')+entry('jitter','Command jitter ± (ms)')}</div></details>`:''}`;
 }
 function result10(row,y){
   const {m,v,z}=row,id=m.id,u=unit10(id),rise=eventIndex<=2,f=force10(row,y);
   if(f.excluded)return '';
   if(!v.effortRef?.trim())return notice('Add the force and timing reference before interpreting any result.');
   if(f.freeOnly)return notice('A free ball requires zero spring rate and preload. Include gravity in the external effort.',true);
   const show=(x,s=u)=>Number.isFinite(x)?(x!==0&&(Math.abs(x)<.001||Math.abs(x)>=1e5)?x.toExponential(3):fmt(x,4))+' '+s:'—';
   let html=`<div class="caseScale"><div>Time to open<b>${show(f.to,'ms')}</b></div>
     <div>Time to contact<b>${show(f.tc,'ms')}</b></div>
     <div>Minimum · return<b>${show(f.lo)}</b></div>
     <div>Maximum · opening<b>${show(f.hi)}</b></div></div>`;
   if(rise&&!(z.coordinate>0))html+=notice('Opening needs a positive, reachable Study 09 coordinate.');
   if(rise&&z.coordinate>0&&D10.mapped(id)&&!f.target)html+=notice('Map the opening to physical travel before testing the force.');
   if(f.to<=0||f.tc<=0)html+=notice('No positive time remains for at least one move.',true);
   if(D10.angular(id)&&Number(v.travel)>90)html+=notice('Use a return angle up to 90° for this geometry.',true);
   if(f.minimum!=null)html+=`<p>Reaching ${show(f.target,D10.angular(id)?'°':'mm')} needs at least ${show(f.minimum)} above preload under these assumptions.</p>`;
   if(f.crack!=null)html+=notice('At release the preload must be strictly below '+show(f.crack)+'.',f.crack<=0);
   if(f.empty===true)html+=notice(id==='M01'?'Zero preload cannot meet the entered bounds.':'No shared non-negative preload under these assumptions.',true);
   else if(f.empty===false)html+=notice('The bounds overlap. This cannot confirm opening, final seating or leakage.'+(f.crack==null?' Seat breakaway remains unchecked.':''));
   else if(f.hi<0||id==='M01'&&f.lo>0)html+=notice('One motion already conflicts with the permitted preload.',true);
   else html+=notice('Blank bounds remain unresolved. Check the units, ranges and missing inputs.');
   const margins=[['Opening',f.openMargin],['Return',f.closeMargin],['Release',f.releaseMargin]].filter(a=>Number.isFinite(a[1]));
   if(margins.length)html+=notice('Trial preload margins · '+margins.map(([a,x])=>a+' '+show(x)).join(' · ')+'. Release must be positive.',
     f.openMargin<0||f.closeMargin<0||f.releaseMargin<=0);
   const a=f.command;
   if(a)html+=notice(a.lo>a.hi?'No opening command can meet both timing bounds.':
     'Nominal command from '+show(a.lo,'ms')+' to '+show(a.hi,'ms')+' relative to move start. Check closure independently.',a.lo>a.hi);
   else if(rise&&D10.active(id)&&['safe','delay','lag','jitter'].some(k=>v[k]))html+=notice('Check command inputs, target and delay order.');
   return html;
 }
 function common9(){
   const r=trial()||{},port=ports[openingPort],p=port+'p'+eventIndex;
   const key=JSON.stringify([trialKey(),port,eventIndex,...['opRef','rho8',port+'B',p].map(k=>r[k]?.trim()||'')]);
   const point=openingResults(demand(state))[openingPort].points[eventIndex];
   return {key,r,port,point};
 }
 function records9(){
   const {key,point}=common9();
   return models.map(m=>{
     const v=work.motion.find(t=>t.key===key&&t.id===m.id)||{};
     const num=k=>v[k]?.trim()?Number(v[k]):null;
     const known=!!v.ref?.trim();
     const z=M9.evaluate(m.id,known?{p:m.params.map((_,i)=>num('p'+i)),x:num('x'),
       C:num('C'),F:num('F'),stop:num('stop'),need:point.need}:{});
     const message=!known?'No geometry reference':point.head===0?'No positive head':z.reason;
     return {v,m,z,message};
   });
 }
 function recordForm9(){
   const {v,m}=records9()[modelIndex];
   const entry=(k,name)=>field(name,input('geo.'+k,v[k]||'',name,k==='ref'?'text':'number'));
   return `<div class="opRef">${entry('ref','Geometry, coefficient and trial or measurement reference')+entry('C','Effective / geometric ratio C')}</div>
   <div class="three">${m.params.map((p,j)=>entry('p'+j,p)).join('')}</div>
   <div class="three">${entry('F','Other fixed free area F (mm²)')+entry('x',m.coord+' ('+m.unit+')')+entry('stop','Optional maximum ('+m.unit+')')}</div>`;
 }
 function demo9(d){
   const y=O8.solve(d.rows[openingPort],{rho:1051,B:1}).points[eventIndex];
   const z=M9.evaluate('M03',{p:[24],C:.8,F:400,x:3.5,need:y.need});
   return `<details id="demo9"><summary>Worked example · 24 mm spring disc at this instant</summary>
     <p>Independent illustration at 1 kPa and 1,051 kg/m³. Use an assumed C of 0.8, fixed free area 400 mm² and lift 3.5 mm. None of these values enter the records.</p>
     <p>Target ${fmt(y.need)} mm² effective. The geometric opening must be at least ${fmt(z.goal)} mm². ${z.coordinate==null?'This exceeds the available passage.':'The disc would need at least '+fmt(z.coordinate,3)+' mm lift.'} The trial lift provides ${fmt(z.effective)} mm² effective. Residual ${fmt(z.residual)} mm².</p></details>`;
 }
 function motionPanel(d){
   if(!opActive(openingPort))openingPort=1;
   const m=models[modelIndex],v=spec(m.id),r=trial()||{},id=ports[openingPort];
   const entry=(k,name,typ='number')=>field(name,input('trial.'+k,r[k]||'',name,typ));
   const opts=O8.events.map((e,j)=>e[0]+' · '+fmt(e[1]*d.rows[openingPort].ms,2)+' ms');
   return `<div class="row"><h3>Mechanism opening · Study 09</h3><span class="push"></span>
     ${btn('open8','← Pressure & opening',false,'link')+btn('show10','Force and timing ↓')+btn('flow11','Reverse flow →',false,'link')+btn('export9','Compare 12 · CSV')}</div>
     <div class="row">${ports.map((p,i)=>opActive(i)?btn('port8_'+i,portNames[i],i===openingPort):'').join('')}
     <span class="push"></span>${pill('Exploration only')}</div>
     ${d.tr?notice('Advance only. The return split is unresolved.'):''}
     ${state.q===7&&state.h===180?notice('Separate stress case. Compatibility remains open.',true):''}
     <div class="twocol">${field('Mechanism to explore',select('model9',m.id,M9.ids,labels,'Mechanism to explore'))+
       field('Point on the move',select('event9',String(eventIndex),opts.map((_,i)=>String(i)),opts,'Point on the move'))}</div>
     <div id="basis9"></div>
     <details id="hydraulic9" ${r.opRef?.trim()?'':'open'}><summary>Pressure inputs shared with Study 08 · ${id}</summary>
     ${entry('opRef','Calculation or test reference · fluid, load, planes and revision','text')}
     <div class="three">${entry('rho8','Density (kg/m³)')+entry(id+'B','Whole-move ceiling (kPa)')+entry(id+'p'+eventIndex,'Local ceiling (kPa)')}</div>
     <p>Enter a positive allowable differential at the selected instant or an upper bound on all instants. The lower of the two applies. Never use the inlet mean as a valve budget. Changing a shared input switches to a separate set of geometry records. Restore the earlier values to recall them.</p></details>
     ${demo9(d)}
     <div class="detail"><figure><img src="data:image/png;base64,${sections[m.id]}" alt="${eb(v.illustration)}">
       <figcaption>Operating schematic · illustrative geometry</figcaption></figure>
       <div><small>${m.id} · ${eb(v.name)}</small><h3>${eb(m.eq)}</h3><p>${eb(m.scope)}</p></div></div>
     ${modelIndex===11?notice('Excluded for present routing. The two stops cannot isolate both routes during a hold. Overlap is a diagnostic only.',true):''}
     <p>${eb(m.action)} &nbsp; ${link(m.url,m.source)}</p>
     <p>Use C for this opening, fluid and installation. F is the smallest other free section including fixed restrictions. Use the seat or port area for F if that is the only fixed section. Leave unknowns blank.</p>
     <div id="geometry9">${recordForm9()}</div>
     <div id="answer9" aria-live="polite"></div>
     <details id="dynamics10"><summary>Force and timing · Study 10</summary>
     <div id="form10">${form10()}</div><h3>Installed preload bounds</h3><div id="result10" aria-live="polite"></div></details>
     <details><summary>Read the result and check the limits</summary><p>The reference area is the smaller of the opening model and F. Multiply it by the matched C to estimate effective area. For the required coordinate hold C fixed locally and invert the model. Recheck the new opening and stop against actual pressure and motion. A positive residual cannot approve a valve.</p>
     <p>The one-third checkpoint tests cumulative effective area growth under the Study 08 assumptions. The most demanding lift or angle may occur elsewhere. Verify the full trace on each limb. Keep motion, hydraulic ratio, clearance and uncertainty records under the same reference. Download before changing a trial.</p></details>
     <div class="row"><h3>Same port and instant · all mechanisms</h3><span class="push"></span>${btn('hydRec'+modelIndex,'Hydraulic evidence →',false,'link')}</div>
     <p>No weights or scores. Compare effective area at equivalent conditions. Each row is an independent proposal. Changing a mechanism here leaves the selected assembly untouched.</p><div id="matrix9"></div>`;
 }
 function showMotion(reset=false){
   const {r,point:y}=common9(),rows=records9(),{m,z,message}=rows[modelIndex];
   if(reset){$('geometry9').innerHTML=recordForm9();$('form10').innerHTML=form10();}
   $('result10').innerHTML=result10(rows[modelIndex],y);
   const cards=a=>'<div class="caseScale">'+a.map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('')+'</div>';
   $('basis9').innerHTML=cards([['Move time',fmt(y.t)+' ms'],['Gap demand',fmt(y.q,3)+' L/min'],
     ['Pressure ceiling',fmt(y.head,4)+' kPa'],['Effective area needed',fmt(y.need)+' mm²']])+
     (y.head===0?notice('No positive flow under this ceiling. Check the available pressure.',true):
      y.need==null?notice('Use the shared pressure inputs below to calculate the target.'): '');
   $('answer9').innerHTML=cards([['Geometric area needed',fmt(z.goal)+' mm²'],['Minimum · '+eb(m.coord),fmt(z.coordinate,4)+' '+m.unit],
     ['Effective area at input',fmt(z.effective)+' mm²'],['Area residual',fmt(z.residual)+' mm²']])+
     notice(message+(z.excluded?' · Routing remains excluded.':''),z.excluded||message==='Below demand'||message.includes('exceeds'));
   $('matrix9').innerHTML=table(['Mechanism','State variable','Minimum','Effective mm²','Residual mm²','Evidence or limit'],
     rows.map(({m,z,message},i)=>[btn('jump9_'+i,m.id+' · '+eb(spec(m.id).name),false,'link'),
       eb(m.coord),fmt(z.coordinate,3)+' '+m.unit,fmt(z.effective),fmt(z.residual),z.excluded?'Excluded routing':message]));
 }
 function exportMotion(){
   const {port,point:y,r}=common9();
   csv('Motion_'+slots[slot]+'_'+port+'_'+eventIndex,[
     ['Build','Revision','Mode','Mean L/min','bpm','Advance fraction','Port','Event','Time ms','Gap L/min','Hydraulic basis','Density kg/m3','Upper kPa','Target effective mm2',
       'ID','Mechanism','Geometric model','Scope','Coordinate','Unit','Geometry basis','Parameters','C','F mm2','Input','Stop','Required geometric mm2','Minimum coordinate',
       'Geometric mm2','Effective mm2','Residual mm2','Condition','Routing','Measurement','Source','URL',
       'Force reference','Effort unit','Travel unit','Wet g or kg mm2','Damping N s/m or N mm s/rad','Rate N/mm or N mm/rad',
       'Preload','Release ms','Opening ceiling','Seat drive','Breakaway','Mapped mm','Return travel','Time to conflict ms','Guard ms','Rebound ms',
       'Uncertainty ms','Closing ceiling','Safe from ms','Min delay ms','Max delay ms','Jitter ms','Opening time ms','Contact budget ms',
       'Min preload','Max preload','Strict release cap','Joint condition','Command lower ms','Command upper ms','Timing source'],
     ...records9().map(row=>{
       const {v,m,z,message}=row,f=force10(row,y);
       return [slots[slot],current().revision,state.mode+1,state.q,state.h,state.s,port,y.name,y.t,y.q,r.opRef,r.rho8,y.head,y.need,
       m.id,spec(m.id).name,m.eq,m.scope,m.coord,m.unit,v.ref,m.params.map((name,i)=>name+' = '+(v['p'+i]||'unknown')).join(' | '),
       v.C,v.F,v.x,v.stop,z.goal,z.coordinate,z.geometric,z.effective,z.residual,message,z.excluded?'Excluded':'Open',m.action,m.source,m.url,
       v.effortRef,unit10(m.id),D10.angular(m.id)?'deg':'mm',...inputs10.map(k=>v[k]?.trim()?Number(v[k]):null),
       f.to,f.tc,f.lo,f.hi,f.crack,f.excluded?'Excluded':f.freeOnly?'Free ball only':f.empty==null?'Unresolved':f.empty?'Conflict':'Overlap only',
       f.command?.lo,f.command?.hi,data.dynamics[models.indexOf(m)].url];
     })]);
 }
 function openingResults(d){
   const r=trial()||{};
   const n=k=>r.opRef?.trim()&&r[k]?.trim()?Number(r[k]):null;
   return ports.map((id,i)=>!opActive(i)?null:O8.solve(d.rows[i],{
      rho:n('rho8'),db:state.db,B:n(id+'B'),A:n(id+'A'),R:n(id+'R'),
      local:O8.events.map((_,j)=>n(id+'p'+j))
   }));
 }
 function showOpening(){
   const r=trial()||{},d=demand(state),results=openingResults(d);
   const n=k=>r.opRef?.trim()&&r[k]?.trim()?Number(r[k]):null;
   const x=results[openingPort],bound=x.cap!=null,short=bound&&x.cap<x.Q*(1-1e-12);
   $('graph8').innerHTML=openingChart(x);
   const info=x.blocked?'A non-positive ceiling prevents positive prescribed flow at that instant.':
     !r.opRef?.trim()?'Add a calculation reference for hydraulic results. Blank values stay unknown.':
     !(n('rho8')>0)?'Enter positive density. PEAR F2.106 uses 1,051 kg/m³ at 37 °C for screening only.':
     !bound?'Add the whole-move pressure, effective area and growth ceilings to bound peak demand.':
     (short?'Reference shortfall':'Upper bound only')+' · '+x.governing+' · '+fmt(x.cap,3)+' L/min against '+fmt(x.Q,3)+' L/min required.';
   $('summary8').innerHTML='<div class="caseScale">'+
     [['Least area ceiling',fmt(x.areaMin)+' mm²'],['Least growth ceiling',fmt(x.riseMin,4)+' mm²/ms'],['Equivalent diameter',fmt(x.eqDiameter)+' mm'],['Least uniform head',fmt(x.pressureMin,4)+' kPa']]
      .map(([key,v])=>'<div>'+key+'<b>'+v+'</b></div>').join('')+'</div>'+notice(info,short||x.blocked)+
      (Number.isFinite(x.volumeDelay)?'<p>Volume alone · '+(x.volumeDelay<0?'short by '+fmt(-x.volumeDelay)+' ms even without delay.':'at most '+fmt(x.volumeDelay)+' ms of initial delay under the uniform bound. Check waveform timing separately.')+'</p>':'');
   $('points8').innerHTML=table(['Instant','Time ms','Flow L/min','Bound kPa','Area needed mm²','Area ratio','Area ceiling mm²','Head needed kPa'],
      x.points.map(p=>[p.name,fmt(p.t),fmt(p.q,3),fmt(p.head,4),fmt(p.need),fmt(p.phi,3),fmt(p.top),fmt(p.headNeeded,4)]));
   $('ports8').innerHTML='<h3>Compare active ports · '+slots[slot]+'</h3>'+
     table(['Port','Peak required L/min','Peak bound L/min','Setting the bound','Volume delay ceiling ms'],
       results.flatMap((v,i)=>v?[[portNames[i],fmt(v.Q,3),fmt(v.cap,3),v.governing||'—',fmt(v.volumeDelay)]]:[]))+
     (d.two?'<p>Exploratory bounds only. Freeze this rod OD and the four hydraulic bounds for the calculation below. Recheck simultaneous pressures and the force budget before using a candidate ID.</p>'+windowNote(results.map(v=>v?.cap)):'');
 }
 const trace11=ValveTraceView({eb,btn,field,select,input,pill,table,fmt,notice,csv});
 let flowView=false,demo11=false;
 const traceRecord=()=>work.signals.find(x=>x.key===trialKey());
 const wave12=ValveWaveView({eb,btn,field,select,input,table,fmt,notice,csv});
 let waveView=false,demo12=false,plane12='PH';
 const waveLog=()=>work.waves.filter(x=>x.key===trialKey());
 const drive13=ValveDriveView({eb,btn,field,select,input,table,fmt,notice,csv});
 let driveView=false,demo13=false,event13=0;
 const driveLog=()=>work.drives.filter(x=>x.key===trialKey());
 const fit14=ValveFitView({eb,btn,field,select,input,table,fmt,notice,csv,data});
 let fitView=false,demo14=false,cond14='warm',pick14=0;
 const fitRecord=()=>work.fits.find(x=>x.key===trialKey());
 const fitUpdate=(save=null)=>fit14.refresh(state,fitRecord()||{},demo14,cond14,pick14,save);
 const joint15=ValveJointView({eb,btn,field,input,table,fmt,notice,csv,select},data.jointBrief);
 const seat16=ValveSeatView({eb,btn,field,input,select,table,fmt,notice,csv},joint15.resolve);
 const flex17=ValveFlexView({eb,btn,field,input,table,fmt,notice,csv});
 const stack18=ValveStackView({eb,btn,field,input,table,fmt,notice,csv});
 let stackView=false;
 let flexView=false;
 const jointPage=()=>stackView?stack18:flexView?flex17:seatView?seat16:joint15;
 const validJoint=(k,v)=>joint15.valid(k,v)||seat16.valid(k,v)||flex17.valid(k,v)||stack18.valid(k,v);
 let seatView=false;
 let jointView=false,demo15=false,face15='cap';
 const jointRecord=()=>work.joints.find(r=>r.key===trialKey()&&r.face===face15);
 const jointUpdate=(save=null)=>jointPage().refresh(jointRecord()||{},demo15,face15,save,fitRecord(),
   work.joints.find(r=>r.key===trialKey()&&r.face!==face15)||{});
 const env24=PumpEnvelopeView({eb,btn,field,input,table,fmt,notice,csv,select});
 let demo24=null;
 const envRecord=()=>demo24||fitRecord()||{};
 const envUpdate=(save=null)=>env24.refresh(state,envRecord(),!!demo24,save);
 function dutyPanel(d) {
    if(jointView)return (demo15?'':slotNav())+jointPage().panel(jointRecord()||{},demo15,face15,fitRecord());
    if(fitView)return (demo14?'':slotNav())+fit14.panel(state,fitRecord()||{},demo14,cond14,current(),record());
    if(driveView)return (demo13?'':slotNav())+drive13.panel(state,driveLog(),event13,demo13);
    if(waveView)return (demo12?'':slotNav())+wave12.panel(state,waveLog(),plane12,demo12);
    if(flowView)return (demo11?'':slotNav())+trace11.panel(state,traceRecord(),demo11);
    if(motionView)return slotNav()+motionPanel(d);
    if(openingView)return slotNav()+openingPanel(d);
    const set=current(),rec=record(),saved=set.records.length;
    return slotNav()+env24.panel(state,envRecord(),!!demo24)+`<div class="row"><h3>Physical port demand · ${modes[state.mode]}</h3><span class="push"></span>${btn('open8','Pressure & opening →',false,'primary')} ${btn('motion9','Mechanism opening →')} ${btn('flow11','Reverse flow →')} ${btn('wave12','Waveforms →')} ${btn('drive13','Drive load →')} ${btn('fit14','Faceplates →')} ${btn('joint15','Joint →')} ${btn('uniform16','Seal uniformity →')} ${btn('flex17','Plate bending →')} ${btn('stack18','Cylinder &amp; FEA →')}</div>
      <p>CI and CO stay on the cap. RI and RO stay at the rod. Stage labels follow the hoses. Swept volumes use the current delivery ratios. These are geometric requirements under the viewer’s quintic law.</p>
      ${table(['Physical port','Stage','Element','Move','Swept mL','Window ms','Move mean L/min','Peak L/min'],d.rows.map((v,i)=>
       [ports[i],v?.stage||'—',eb(spec(set.ports[i].id)?.name||'—'),v?.phase||'Vented',fmt(v?.ml),fmt(v?.ms,1),fmt(v?.mean),'<b>'+fmt(v?.peak)+'</b>']))}
      ${d.tr?notice('The cap needs '+fmt(d.deficit,3)+' mL more than the rear displaces per return. The transfer rows describe chamber demand. Actual branch flows depend on make-up location and phasing. Direct transfer alone cannot replace a positive deficit.',d.deficit>0):d.two?notice('Each move is followed by a '+fmt(d.hold,1)+' ms hold. Check through-flow even when the plunger is stationary.'):notice('The rear is vented. Verify filling over the return interval, including any assistance.')}
      <div class="row"><h3>Installed pulse and pressure checks</h3><span class="push"></span>${btn('accept','Hydraulic acceptance →',false,'link')}</div>
      <p>Enter capacity for the full prescribed pulse from F2.688. At peak plunger speed enter the coincident forward loss and available upper differential at the same taps. Use non-negative magnitudes. A catalogue flow range or Kv cannot supply the pulse bound.</p>
      ${saved&&!rec?notice(saved+' other case record(s) retained. This duty or build has changed. Re-enter the data or restore the earlier settings.',true):''}
      ${field('Case, installed drawing, fluid, planes and trace revision',input('trace',rec?.trace||'','Source and duty ID'))}
      ${table(['Port','Pulse bound L/min','Loss kPa','Available kPa','Flow left L/min','Head left kPa'],d.rows.flatMap((v,i)=>!v?[]:[[ports[i], ...['Bound','Loss','Available'].map((name,j)=>input('datum.'+i+'.'+j,rec?.values[i][j]??'',ports[i]+' '+name,'number')),'<strong id="flow'+i+'"></strong>','<strong id="head'+i+'"></strong>']]))}
      <div id="forces"></div><div id="boreWindow"></div>
      <details><summary>Equation basis and limitations</summary>
      <p>PEAR §2.56 for review, F2.682–686, 688–692, 699–700. One beat is 60,000 / rate in ms. Parallel travel accounts for two beats. Each peak equals 15/8 times its move mean. Demand in L/min equals 60 × mL / ms for the mean. The whole-pulse capacity is the smallest permitted forward flow divided by the simultaneous positive fraction of the target peak over the pulse.</p>
      <p>For each sweep, sum face area in mm² times the matching loss in kPa and divide by 1,000 for N. Use the annular rear area on a wet rear. The resistance here is a diagnostic. Adding it again to a drive load based on measured chamber pressures would double-count the losses. Recheck the entire trace, suction floor, other modes and uncertainty separately.</p></details>`;
 }
 function showMargins(){
    const rec=record(),d=demand(state),linked=!!rec?.trace.trim(),losses=[],bounds=[];
    d.rows.forEach((v,i)=>{
      const a=linked?rec.values[i].map(k=>k===''?null:Number(k)):[null,null,null];
      losses.push(a[1]);bounds.push(a[0]);
      if(!v)return;
      const m=ValveDuty.margins(v,...a);
      for(const [k,x] of [['flow',m.flow],['head',m.pressure]]) {
        const el=$(k+i);el.textContent=fmt(x);el.className=x<0?'negative':'';
      }
    });
    $('boreWindow').innerHTML=windowNote(bounds);
    $('forces').innerHTML=linked?notice('Valve resistance at the common speed peak · advance '+fmt(ValveDuty.resistance(state,losses,true))+' N · return '+fmt(ValveDuty.resistance(state,losses,false))+' N. A negative margin flags a shortfall. A positive value cannot certify a build.') : notice('Add the trace reference to display margins. Blank entries remain unknown. A force also needs the cylinder ID and all simultaneous wet-face losses.');
 }
 // Planning aids only. Do not populate or clear the controlled eligibility workbook.
 const A=ValveAcceptance;
 const L7=ValveLimits;
 const boundsFields=['pin','low','pmin','atm','recover','floorQ','sustained','available','needed','capacity','budget','spent','duration','lag','windowMs','rmse'];
 function limitPanel(control){
   const m=L7.marker(state),pair=L7.pair(state),a=A.scales(state);
   const ideal=m?table(['Ideal Mode I','Marker (L/min)','From start (ms)','Above marker (ms)','Before marker (mL)','Mean still needed (L/min)'],
     [['Cap outlet',m.outlet],['Cap inlet',m.inlet]].map(([port,x])=>[port,...[x.flow,x.time,x.duration,x.pre,x.remaining].map(y=>fmt(y))]))
     :notice('The timing example needs Mode I with 100% cap delivery. Use a measured or approved branch reference for this case.');
   return `<div class="task" id="limits7"><h3>Five open limits · Study 07</h3>
     <p>Explore one case at a time. The reference calculations use the settings at left. Enter the trace or calculation reference above to use the fields. A dash means a missing or invalid input. No result here changes eligibility.</p>
     <details><summary>01 &nbsp; S04 · How much inlet pressure is available?</summary>
       <p>At one instant, correct the inlet entrance pressure for the upstream line. L is the lowest allowed chamber gauge pressure before the local restriction. R bounds the chamber pressure above the local minimum. Use kPa throughout.</p>
       <div class="three">${control('pin','Inlet gauge',true)+control('low','Chamber floor L · gauge',true)+control('recover','Recovery R')}</div>
       <div class="twoCol">${control('pmin','Required local floor · absolute')+control('atm','Atmosphere · absolute')}</div>
       <p aria-live="polite" id="inlet7"></p>
       <p>Repeat through filling at the required flow. Intersect with the other bounds, including isolation, plunger differential and available drive.</p>
       ${pair?notice('On advance with the selected geometry, an extra 1 kPa at the rear inlet uses '+fmt(pair.rearN,3)+' N. If the drive governs, the cap outlet allowance falls by '+fmt(pair.exchange,4)+' kPa. Each extra newton permits '+fmt(pair.equalKPaPerN,4)+' kPa per valve if both drops rise equally.') : ''}
     </details>
     <details><summary>02 &nbsp; S04 · When is opening measurable?</summary>
       <p>A possible timing marker is 4/9 of the prescribed peak on a single ideal quintic. The rise is steepest there. It is useful when absolute flow uncertainty is nearly constant. Always keep the earlier volume.</p>
       ${ideal}
       <p>For the same confirmation duration, find the largest flow sustained by the approved lower envelope over an allowed rising start. Use one marker strictly between the validated floor and that ceiling for all comparable builds.</p>
       <div class="twoCol">${control('floorQ','Quantification floor (L/min)')+control('sustained','Sustained ceiling (L/min)')}</div>
       <p aria-live="polite" id="band7"></p>
     </details>
     <details><summary>03 &nbsp; S05 · How much time can both paths stay shut?</summary>
       <p>Use the final seat, first opposing unseat and uncertainty of their difference in the separation check below. The lower gap estimate excludes any agreed guard. For a separate volume bound, enter the time from final seat to window end and the forward volume still needed after unseating.</p>
       <div class="three">${control('available','Time available (ms)')+control('needed','Still needed (mL)')+control('capacity','Installed ceiling (L/min)')}</div>
       <p aria-live="polite" id="gap7"></p>
       <p>Capacity must be a justified upper bound at this load. Instantaneous full opening is optimistic. Check settling, pressure and waveform deadlines separately. Take the smallest supported gap across paired events.</p>
     </details>
     <details><summary>04 &nbsp; S05 · What seated leakage could the allocation support?</summary>
       <p>Use one direction and one path under a declared head. Deduct transient transfer once. Enter zero explicitly if excluded. For a stop, specify the time left to isolation. Never grant each valve the entire delivery allowance.</p>
       <div class="three">${control('budget','Assigned volume (mL)')+control('spent','Transient used (mL)')+control('duration','Remaining interval (ms)')}</div>
       <p aria-live="polite" id="leak7"></p>
       ${a.holdMs?notice('At 1 mL/min combined over both scheduled holds, transfer would be '+fmt(a.holdMs/30,3)+' µL per mechanical period. Use measured seated times for the real leakage check.') : ''}
     </details>
     <details><summary>05 &nbsp; S06 · How does timing affect the waveform?</summary>
       <p>At ${state.h} bpm, each millisecond of relative pressure–flow delay contributes ${fmt(L7.phase(state.h,1),3)}° at beat frequency. Check absolute trigger timing too. Keep both beats in Mode II.</p>
       <div class="three">${control('lag','Relative lag magnitude (ms)')+control('windowMs','Common window (ms)')+control('rmse','Signed flow RMSE (L/min)')}</div>
       <p aria-live="polite" id="wave7"></p>
       <p>Use the root-mean-square error against the unshifted reference at one plane over that same window. The bound on the difference in reverse volumes cannot verify onset, duration or clinical relevance.</p>
     </details>
   </div>`;
 }
 function boundsPreview(n){
   const out=(id,s)=>{$(id+'7').textContent=s;};
   const x=L7.inlet(n('pin'),n('low'),n('pmin'),n('atm'),n('recover'));
   out('inlet','Local and chamber upper bound · '+fmt(x,4)+' kPa'+(x<0?' · No non-negative drop fits this bound.':''));
   const w=L7.band(n('floorQ'),n('sustained'));
   out('band',w===null?'Marker interval · —':w<=0?'No open interval. Revisit the instrument or reference.':
     'Marker must exceed '+n('floorQ')+' and stay below '+n('sustained')+' L/min. Compare timing separately.');
   const gap=L7.gap(n('next'),n('seated'),n('ut')),last=L7.latest(n('available'),n('needed'),n('capacity'));
   out('gap','Observed gap less uncertainty · '+fmt(gap,3)+' ms. Volume ceiling on gap · '+fmt(last,3)+' ms.'+
     (gap<0?' Separation is unresolved or reversed.':'')+(last<0?' Volume is infeasible even at zero gap.':''));
   const rate=L7.leak(n('budget'),n('spent'),n('duration'));
   out('leak',rate<0?'Transient transfer alone exceeds the allocation.':'Conditional mean ceiling · '+fmt(rate,5)+' mL/min before uncertainty.');
   out('wave','Unwrapped phase magnitude · '+fmt(L7.phase(state.h,n('lag')),3)+'°. Reverse-volume error bound · '+
     fmt(L7.reversal(n('windowMs'),n('rmse')),5)+' mL.');
 }
 const trialFields=[...opFields,...boundsFields,'trace','forward','reverse','uq','seated','next','guard','ut','dpMargin','up','kind'];
 const trialKey=()=>JSON.stringify([slot,stamp()]);
 const trial=()=>work.trials.find(r=>r.key===trialKey());
 function acceptancePanel(){
    const a=A.scales(state),r=trial()||{};
    const control=(k,title,signed=false)=>field(title,input('trial.'+k,r[k]||'',title,'number').replace('min="0"',signed?'':'min="0"'));
    return `<div class="row"><h3>Hydraulic acceptance</h3><span class="push"></span>${pill('For review')}${btn('open8','Pressure & opening',false,'link')}${btn('flow11','Reverse flow',false,'link')} ${btn('wave12','Waveforms',false,'link')} ${btn('page2','Port duty →',false,'link')}</div>
    <p>Review the installed build at each compatible load. Keep the intended reversal in the phantom trace. Supplier and mechanism averages do not set the limits below.</p>
    <div class="caseScale">${[['Target per mechanical period',fmt(a.target,2)+' mL'],['Total ±2% allowance',fmt(a.volumeTolerance,3)+' mL'],['Period · '+a.beats+(a.beats===1?' beat':' beats'),fmt(a.periodMs,2)+' ms'],['Hold after each move',a.holdMs?fmt(a.holdMs,2)+' ms':'No hold']].map(([name,value])=>'<div>'+name+'<b>'+value+'</b></div>').join('')}</div>
    <p class="fine">At ${state.q} L/min and ${state.h} beats/min the external mean has ±${fmt(a.flowTolerance,3)} L/min for error and uncertainty together. A hold is a command interval. Actual seating must be measured.</p>
    ${a.stress?notice('Separate stress case. The combined rate and flow still require compatibility review.',true):''}
    <div class="reviews">${data.acceptance.map((c,i)=>`<details><summary><span>${c.gate}</span> &nbsp; ${eb(c.title)} <span class="checkType">${eb(c.type)}</span></summary>
       <p><b>Measurement</b> &nbsp; ${eb(c.measurement)}</p><p><b>Review rule</b> &nbsp; ${eb(c.decision)}</p><p><b>Evidence needed</b> &nbsp; ${eb(c.open)}</p><small>${eb(c.basis)}</small></details>`).join('')}</div>
    <h3>Check a recorded case · ${slots[slot]}</h3>
    <p>Use one arrangement, load and event reference at a time. Only recorded measurements belong in the three checks below the worksheet. Record the limiting port and phase. Entries follow the build and pump settings in Download study. Archive the study before replacing an event.</p>
    <div class="row">${slots.map((s,i)=>btn('slot'+i,s,i===slot)).join('')} <b>${eb(current().name||'Unnamed build')} · ${eb(current().revision||'No revision')}</b></div>
    ${field('Trace or calculation reference, port, phase, load and method revision',input('trial.trace',r.trace||'','Recorded case'))}
    ${limitPanel(control)}
    <section class="task"><h3>S04 · Limiting pressure margin</h3>
    <p>Enter the smallest applicable signed residual with its own expanded uncertainty. Positive means available margin. Repeat for each bound over the pulse.</p>
    <div class="three">${field('Bound',select('trial.kind',r.kind||'',['','Lower','Upper','Strict'],['Choose a bound','Measured minus lower','Upper minus measured','Measured minus strict floor'],'Pressure bound'))}
    ${control('dpMargin','Signed margin (kPa)',true)+control('up','Margin uncertainty (kPa)')}</div><p id="pressureReview" aria-live="polite"></p></section>
    <section class="task"><h3>S05 · Separation after rebound</h3>
    <p>Use unwrapped times from the same clock. Check seat stability and unintended conduction separately. Leave any unagreed guard blank.</p>
    <div class="four">${control('seated','Final seat (ms)',true)+control('next','Conflict opens (ms)',true)+control('guard','Agreed guard (ms)')+control('ut','Gap uncertainty (ms)')}</div>
    <p id="timeReview" aria-live="polite"></p></section>
    <section class="task"><h3>S03 · External volume balance</h3>
    <p>Use gross volumes in mL per mechanical period at the same external plane. Verify the selected rate and period first. This compares net delivery only. Do not enter a single valve’s return here.</p>
    <div class="three">${control('forward','Forward (mL)')+control('reverse','Reverse magnitude (mL)')+control('uq','Mean uncertainty (L/min)')}</div><p id="flowReview" aria-live="polite"></p></section>
    <p>Inside and outside refer only to the one boundary entered. An uncertainty interval straddling a boundary is inconclusive. Missing measurements, limits or coverage remain open. Report P04 separately as an objective. Only the controlled evidence record can establish eligibility.</p>
    <p class="fine">PEAR PDS-PUMP-001 · P01–P08, OI-06 and Table 15.1. Proposed uncertainty rule informed by ${link('https://www.bipm.org/documents/20126/2071204/JCGM_106_2012_E.pdf/fe9537d2-e7d7-e146-5abb-2649c3450b25#page=30','JCGM 106 §8.3')}.</p>`;
 }
 function preview(){
   const r=trial()||{};
   const n=k=>r.trace?.trim() && r[k]?.trim()?Number(r[k]):null;
   boundsPreview(n);
   const p=r.kind?A.interval(n('dpMargin'),n('up'),r.kind==='Strict'):'Inconclusive';
   const t=A.closure(n('next'),n('seated'),n('guard'),n('ut'));
   const v=A.netFlow(state,n('forward'),n('reverse'),n('uq'));
   const show=(id,status,info)=>{$(id).innerHTML=pill(status,status==='Outside')+' &nbsp; '+eb(info);};
   show('pressureReview',p,r.kind==='Strict'?'The lower end of the uncertainty interval must be strictly positive.':'Inclusive limits permit equality.');
   show('timeReview',t.state,'Separation margin after guard · '+fmt(t.margin,3)+' ms');
   show('flowReview',v.state,'Net mean · '+fmt(v.mean,4)+' L/min'+(v.remaining<0?' · Uncertainty alone exceeds the allowance.':''));
 }
 function acceptanceCSV(){
   const a=A.scales(state);
   csv('Hydraulic_acceptance',[['Check','Subject','Basis','Measurement','Decision rule','Still required','References','Build slot','Revision','Mode','L/min','bpm','Advance fraction','Target mL per period','Total tolerance mL per period','Evidence reference','Reviewer','Disposition'],
    ...data.acceptance.map(c=>[c.gate,c.title,c.type,c.measurement,c.decision,c.open,c.basis,slots[slot],current().revision,state.mode+1,state.q,state.h,state.s,a.target,a.volumeTolerance,'','',''])]);
 }
 function matrix(){
    const top=`<div class="row"><div class="choices">${btn('checks','16 requirements',sub===0)}${btn('accept','Hydraulic acceptance',sub===2)}${btn('criteria','10 criteria',sub===1)}</div><span class="push"></span>${btn('matrixcsv','Export basis · CSV')}</div>`;
    if(sub===2)return top+acceptancePanel();
    return top+`
     <h3>Eligibility of installed configurations</h3>
     ${table(['Row','Build','CI / CO / RI / RO','Screen','Evidence'],work.sets.map((s,i)=>{
       const a=R.assess(s,state,specs);
       return [btn('go'+i,slots[i],false,'link'),eb(s.name||'—'),s.ports.map(p=>p.id||'—').join(' / '),pill(a.label,!!a.fail.length),eb(a.fail[0]||a.open[0]||'Enter the signed record in Evidence.')];
     }))}
     <p>These rows check physical builds. Keep the mechanism comparison under Mechanisms and the commercial comparison under Procurement. Use Assembly C:L of PEAR_Valve_Eligibility.xlsx for A17–A20. Each row represents an installed build. Record the limiting port, case, phase, units, uncertainty, source, key and reviewer in Evidence. Recheck the entire duty pack at each revision. The workbook controls eligibility and requires two distinct eligible sets before scoring. A mechanism comparison also needs distinct eligible mechanisms. This viewer does not set passes.</p>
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
    ValvePlots.purge(host);
    const open24=host.querySelector('#design24')?.open;
    const expand=host.querySelector('#dynamics10')?.open;
    const scroll=host.querySelector('.scroll')?.scrollTop||0;
    const a=page===2&&((fitView&&demo14)||(jointView&&demo15))?ValveFit.sample:page===2&&driveView&&demo13?ValveDrive.sample:state,d=demand(a),title=['Mechanisms','Builds','Duty','Eligibility','Plan','Procurement'][page];
    const cards=[[(a===ValveDrive.sample||a===ValveFit.sample)?'Example peak':'Peak demand',fmt(d.peak)+' L/min'],['Travel',d.travel==null?'Set ID':fmt(d.travel)+' mm'],['Common passage',a.db==null?'Set bore':fmt(a.db)+' mm'],[d.tr?'Deficit':d.two?'Each hold':'Fill window',d.tr?fmt(d.deficit)+' mL':fmt(d.two?d.hold:d.rows[0].ms,1)+' ms']];
    host.innerHTML=`<div class="bar row"><h2>Valve study</h2><span class="push"></span>
      <span class="fine">Local draft</span>${btn('load','Open study')}${btn('save','Download study',false,'primary')}<input type="file" hidden id="studyFile" accept=".json"></div>
      <div class="band">${cards.map(([k,v])=>`<div>${k}<b>${v}</b></div>`).join('')}</div>
      <nav class="row tabs" aria-label="Valve study">${pages.map((n,i)=>btn('page'+i,n,i===page)).join('')}</nav>
      <div role="status" id="vstatus">${eb(message)}</div>
      <div class="scroll" tabindex="0" aria-label="${title}">${[profiles,morph,dutyPanel,matrix,project,procurement][page](d)}</div>
      <div class="vfoot">§2.56 · Analytical checks only &nbsp; / &nbsp; Download the study before leaving. Spreadsheet case files contain pump settings only.</div>`;
    if(page===2){if(jointView)jointUpdate();else if(fitView)fitUpdate();else if(driveView){drive13.refresh(state,driveLog(),event13,demo13);drive13.draw(state,demo13);}else if(waveView)wave12.refresh(state,waveLog(),plane12,demo12);else if(flowView)trace11.refresh(state,traceRecord(),demo11);else if(motionView){showMotion();if(expand)$('dynamics10').open=true;}else if(openingView)showOpening();else {showMargins();envUpdate();if(open24)$('design24').open=true;}}
    if(page===3&&sub===2)preview();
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
      const file={format:'PEAR-valves-3',catalogue:'2026-12-20.3',time:new Date().toISOString(),
        pump:exportCase(state),slot,index,page,stage,sub,overview,hydroView,stackView:page===2&&jointView&&stackView,flexView:page===2&&jointView&&flexView,seatView:page===2&&jointView&&seatView,jointFace:page===2&&jointView?face15:null,fitView:page===2&&fitView,driveEvent:page===2&&driveView?event13:null,wavePlane:page===2&&waveView?plane12:null,flowView:page===2&&flowView,motion:page===2&&motionView?[modelIndex,eventIndex]:null,openingPort:page===2&&(openingView||motionView)?openingPort:null,work};
      const saved=JSON.stringify(file,null,2);
      if(new Blob([saved]).size>8000000){
        tell('This study exceeds 8 MB. Keep each original trace separately and shorten the pasted buffer around the period before saving.');return;
      }
      saveBlob(saved,'PEAR_Valves_'+slots[slot]+'.json','application/json');return;
    }
    if(cmd==='discard'){
       $('vstatus').innerHTML='Remove this offer from the local draft? '+btn('removeOffer','Remove offer')+' '+btn('keepOffer','Keep offer');
       return;
    }
    if(cmd==='keepOffer')return tell('Offer retained.');
    if(cmd==='hAvgCsv'||cmd==='hRawCsv')return hydroCsv(cmd==='hAvgCsv');
    if(cmd==='offerCsv')return offerCSV();
    if(cmd==='means')return csv('Valve_mechanisms',[['ID','Mechanism','Measure and unit','Matched conditions','Distinct n','Minimum','Mean','Maximum','Evidence','Sample','Screen'],
      ...summaries.map(g=>[g.id,spec(g.id).name,g.metric,g.group,g.n,g.mean==null?'':g.lo,g.mean==null?'':decimal(g.mean),g.mean==null?'':g.hi,
       g.conflict?'Conflict':g.n<2?'One design':'Comparable',basis(g),rowState(g.id)])]);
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
    if(cmd==='matrixcsv'&&sub===2)return acceptanceCSV();
    if(cmd==='matrixcsv')return csv(sub?'Valve_criteria':'Valve_requirements',sub?[['ID','Criterion','Group','Checks','Rationale','Measure','Direction and overlap'],...review.criteria]:[['ID','Category','Required outcome','Measure','Acceptance','Basis'],...review.gates]);
 }
 function loadStudy(file){
    const check=ok=>{if(!ok)throw Error('Choose a complete PEAR valve study for this catalogue revision.');};
    const string=v=>typeof v==='string'&&v.length<=380;
    const at=(v,n)=>Number.isInteger(v)&&v>=0&&v<n;
    const legacy=file.format==='PEAR-valves-1'&&file.catalogue==='2026-12-20.1';
    const latest=file.format==='PEAR-valves-3'&&file.catalogue==='2026-12-20.3';
    check((legacy||latest||file.format==='PEAR-valves-2'&&file.catalogue==='2026-12-20.2')&&at(file.index,12)&&at(file.slot,4)&&at(file.page,legacy?5:6)&&at(file.stage,4)&&at(file.sub,latest?3:2)&&typeof file.overview==='boolean');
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
    if(!legacy){
      check(Array.isArray(file.work.offers));
      fresh.offers=file.work.offers.map(o=>{
        const row=newOffer();
        for(const k of Object.keys(row)){check(string(o[k]));row[k]=o[k];}
        check((!o.product||purchasable.some(p=>p.id===o.product))&&taxes.includes(o.vat)&&routes.includes(o.route));
        check(numericKeys.every(k=>o[k]===''||o[k].trim()!=='' && Number.isFinite(+o[k]) && +o[k]>=0));
        check(!o.date||/^\d{4}-\d{2}-\d{2}$/.test(o.date));
        return row;
      });
    }
    if(latest){
       check(Array.isArray(file.work.trials));
       const known=new Set();
       fresh.trials=file.work.trials.map(r=>{
         check(typeof r.key==='string'&&!known.has(r.key));known.add(r.key);
         const x={key:r.key};
         for(const k of trialFields){
           if(r[k]===undefined)continue;
           check(string(r[k]));
           if(k==='kind')check(['','Lower','Upper','Strict'].includes(r[k]));
           else if(k!=='trace'&&k!=='opRef')check(r[k]===''||r[k].trim()!==''&&Number.isFinite(+r[k])&&
             (['seated','next','dpMargin','pin','low'].includes(k)||+r[k]>=0));
           x[k]=r[k];
         }
         return x;
       });
    }
    if(latest&&file.work.joints!==undefined){
      check(Array.isArray(file.work.joints));
      const seen=new Set();
      fresh.joints=file.work.joints.map(r=>{
        check(typeof r.key==='string'&&['cap','rear'].includes(r.face)&&!seen.has(r.key+'|'+r.face));
        seen.add(r.key+'|'+r.face);
        const z={key:r.key,face:r.face};
        for(const [k,v] of Object.entries(r))if(k!=='key'&&k!=='face'){check(validJoint(k,v));z[k]=v;}
        return z;
      });
    }
    check(file.stackView==null||file.stackView===false||file.stackView===true&&file.jointFace!=null&&!file.seatView&&!file.flexView);
    check(file.flexView==null||file.flexView===false||file.flexView===true&&file.jointFace!=null&&!file.seatView);
    check(file.seatView==null||file.seatView===false||file.seatView===true&&file.jointFace!=null);
    check(file.jointFace==null||latest&&['cap','rear'].includes(file.jointFace)&&file.page===2&&!file.fitView&&file.driveEvent==null&&file.wavePlane==null&&!file.flowView&&file.motion==null&&file.openingPort==null);
    if(latest&&file.work.fits!==undefined){
      check(Array.isArray(file.work.fits));
      const seen=new Set();
      fresh.fits=file.work.fits.map(r=>{
        check(typeof r.key==='string'&&!seen.has(r.key));seen.add(r.key);
        const z={key:r.key};
        for(const [k,v] of Object.entries(r))if(k!=='key'){check(fit14.valid(k,v)||env24.valid(k,v));z[k]=v;}
        return z;
      });
    }
    check(file.fitView==null||file.fitView===false||file.fitView===true&&latest&&file.page===2&&file.driveEvent==null&&file.wavePlane==null&&!file.flowView&&file.motion==null&&file.openingPort==null);
    if(latest&&file.work.drives!==undefined){
      check(Array.isArray(file.work.drives));
      const seen=new Set();
      fresh.drives=file.work.drives.map(r=>{
        check(typeof r.key==='string'&&(r.n===-1||at(r.n,10))&&!seen.has(r.key+'|'+r.n));
        seen.add(r.key+'|'+r.n);
        const z={key:r.key,n:r.n};
        for(const [k,v] of Object.entries(r))if(k!=='key'&&k!=='n'){
          check(drive13.validate(k,v,r.n));z[k]=v;
        }
        return z;
      });
    }
    check(file.driveEvent==null||latest&&at(file.driveEvent,10)&&file.page===2&&file.wavePlane==null&&!file.flowView&&file.motion==null&&file.openingPort==null);
    if(latest&&file.work.waves!==undefined){
      check(Array.isArray(file.work.waves));
      const seen=new Set();
      fresh.waves=file.work.waves.map(r=>{
        check(typeof r.key==='string'&&wave12.planes.includes(r.plane)&&!seen.has(r.key+'|'+r.plane));
        seen.add(r.key+'|'+r.plane);
        const z={key:r.key,plane:r.plane};
        for(const k of wave12.fields)if(r[k]!==undefined){check(wave12.validate(k,r[k]));z[k]=r[k];}
        return z;
      });
    }
    check(file.wavePlane==null||latest&&wave12.planes.includes(file.wavePlane)&&file.page===2&&!file.flowView&&file.motion==null&&file.openingPort==null);
    if(latest&&file.work.signals!==undefined){
      check(Array.isArray(file.work.signals));
      const keys=new Set();
      fresh.signals=file.work.signals.map(r=>{
         check(typeof r.key==='string'&&!keys.has(r.key));keys.add(r.key);
         const z={key:r.key};
         for(const k of trace11.names)if(r[k]!==undefined){check(trace11.validate(k,r[k]));z[k]=r[k];}
         return z;
      });
    }
    check(file.flowView==null||file.flowView===false||latest&&file.flowView===true&&file.page===2&&file.motion==null&&file.openingPort==null);
    if(latest&&file.work.motion!==undefined){
      check(Array.isArray(file.work.motion));
      const seen=new Set();
      fresh.motion=file.work.motion.map(r=>{
        check(typeof r.key==='string'&&M9.ids.includes(r.id)&&!seen.has(r.key+'|'+r.id));
        seen.add(r.key+'|'+r.id);
        const z={key:r.key,id:r.id};
        for(const k of fields9)if(r[k]!==undefined){
          check(string(r[k])&&(k==='ref'||k==='effortRef'||r[k]===''||r[k].trim()!==''&&Number.isFinite(+r[k])&&
            (signed10.includes(k)||+r[k]>=0)));
          z[k]=r[k];
        }
        return z;
      });
    }
    if(file.motion!=null)check(latest&&file.page===2&&file.openingPort!=null&&Array.isArray(file.motion)&&
      file.motion.length===2&&at(file.motion[0],12)&&at(file.motion[1],5));
    demand(pump);
    if(file.openingPort!=null)check(at(file.openingPort,4)&&O8.applicable(pump.mode,file.openingPort));
    stackView=file.stackView===true;flexView=file.flexView===true;seatView=file.seatView===true;jointView=file.jointFace!=null;face15=file.jointFace??'cap';demo15=false;
    demo24=null;fitView=file.fitView===true;demo14=false;pick14=0;
    driveView=file.driveEvent!=null;event13=file.driveEvent??0;demo13=false;
    waveView=file.wavePlane!=null;plane12=file.wavePlane||'PH';demo12=false;
    flowView=file.flowView===true;demo11=false;
    motionView=file.motion!=null;
    [modelIndex,eventIndex]=file.motion||[2,1];
    openingView=!motionView&&file.page===2&&file.openingPort!=null;
    openingPort=openingView||motionView?file.openingPort:1;
    activeOffer=-1;partsView=false;
    state={...pump,view:5};work=fresh;slot=file.slot;index=file.index;page=file.page;stage=file.stage;sub=file.sub;overview=file.overview;
    hydroView=overview&&['hyd','hMeans','detail'].includes(file.hydroView)?file.hydroView:'';
    message=legacy?'Study 03 restored with three unverified supplier leads. Download to save this revision.':'Study restored. The calculations use the saved pump settings.';refresh();
 }
 host.addEventListener('click',e=>{
    const el=e.target.closest('[data-v]');if(!el)return;
    const cmd=el.dataset.v;const n=Number(cmd.match(/\d+$/)?.[0]);message='';
    if(cmd==='demo24'){
       demo24=demo24?null:env24.demo();renderPanel(true);$('design24').open=true;return;
    }
    if(cmd==='probes24'){
       const box=host.querySelector('[data-vkey="env.cases24"]');
       const rows=[...new Set((box.value+'\n'+env24.probes).split(/\r?\n/).filter(r=>r.trim()))].join('\n');
       if(rows.length>4500||rows.split('\n').length>120){tell('Too many rows to append.');return;}
       box.value=rows;edit(box);return;
    }
    if(cmd==='export29'||cmd==='fea29'){env24.refresh(state,envRecord(),!!demo24,null,null,null,null,null,{name:demo24?'Example':slots[slot],fea:cmd==='fea29'});return;}
    if(cmd==='export28'){env24.refresh(state,envRecord(),!!demo24,null,null,null,null,demo24?'Example':slots[slot]);return;}
    if(cmd==='export27'){env24.refresh(state,envRecord(),!!demo24,null,null,null,demo24?'Example':slots[slot]);return;}
    if(cmd==='export26'){env24.refresh(state,envRecord(),!!demo24,null,null,demo24?'Example':slots[slot]);return;}
    if(cmd==='export25'){env24.refresh(state,envRecord(),!!demo24,null,demo24?'Example':slots[slot]);return;}
    if(cmd==='export24'){envUpdate(demo24?'Example':slots[slot]);return;}
    if(cmd==='plan22'&&seatView&&!demo15){
       const key=trialKey(),byFace=id=>work.joints.find(r=>r.key===key&&r.face===id)||{};
       const target=document.getElementById('planStatus22');
       try{
         const plan=Plan22.build({cap:byFace('cap'),rear:byFace('rear'),key,build:slots[slot],
           fit:fitRecord(),read:joint15.resolve,torque:joint15.combined});
         saveBlob(JSON.stringify(plan,null,2),'PEAR_22_'+plan.design+'_'+plan.case.replace(/[^a-z0-9_-]/gi,'_').slice(0,60)+'.json','application/json');
         target.textContent='Plan exported · '+plan.design+' · '+plan.case+'. Archive the current study separately.';
       }catch(e){target.textContent=e.message;}
       return;
    }
    if(cmd==='brief15'&&!demo15){
       const byFace=face=>work.joints.find(r=>r.key===trialKey()&&r.face===face)||{};
       joint15.designBrief(slots[slot],byFace('cap'),byFace('rear'),fitRecord());return;
    }
    if((/^lane15_[012]$/.test(cmd)||cmd==='material23')&&!demo15){
       const target=cmd==='material23'?[7]:[[3],[4],[6]][n];
       const groups=host.querySelectorAll('details[data-joint-group]');
       groups.forEach(g=>g.open=target.includes(Number(g.dataset.jointGroup)));
       host.querySelector('[data-joint-group="'+target[0]+'"] summary')?.focus();
       return;
    }
    if(cmd==='export15'){jointUpdate(demo15?'Example':slots[slot]);return;}
    if(cmd==='export14'){fitUpdate(demo14?'Example':slots[slot]);return;}
    if(cmd.startsWith('fitPick14_')){pick14=n;fitUpdate();return;}
    if(cmd==='export13'){
       drive13.refresh(state,driveLog(),event13,demo13,demo13?'Example':slots[slot]);return;
    }
    if(cmd==='export12'){
       wave12.refresh(state,waveLog(),plane12,demo12,demo12?'Example':slots[slot]);return;
    }
    if(cmd==='export11'){
      trace11.refresh(state,traceRecord(),demo11,demo11?'Example':slots[slot]);return;
    }
    if(cmd==='show10'){
       $('dynamics10').open=true;$('dynamics10').scrollIntoView({block:'start'});return;
    }
    if(cmd==='export9')return exportMotion();
    if(cmd.startsWith('page')||['motion9','open8','accept','demand8'].includes(cmd)||cmd.startsWith('jump9_')){flowView=false;demo11=false;waveView=false;demo12=false;}
    if(cmd.startsWith('page')||['motion9','open8','accept','demand8','wave12','flow11'].includes(cmd)||cmd.startsWith('jump9_')){
       driveView=false;demo13=false;
    }
    if(cmd.startsWith('page')||['motion9','open8','accept','demand8','wave12','flow11','drive13'].includes(cmd)||cmd.startsWith('jump9_')){
       fitView=false;demo14=false;
    }
    if(cmd.startsWith('page')||['motion9','open8','accept','demand8','wave12','flow11','drive13','fit14'].includes(cmd)||cmd.startsWith('jump9_')){
       jointView=false;demo15=false;
    }
    if(['joint15','demo15','cap15','rear15','back15','seat16','uniform16','flex17','bend17','stack18','held18'].includes(cmd)){
       page=2;motionView=false;openingView=false;flowView=false;waveView=false;driveView=false;fitView=false;
       demo11=false;demo12=false;demo13=false;demo14=false;jointView=true;
       if(cmd==='demo15')demo15=!demo15;
       if(cmd==='joint15'||cmd==='uniform16'||cmd==='flex17'||cmd==='stack18'){demo15=false;face15='cap';}
       if(!['cap15','rear15','demo15'].includes(cmd)){
         flexView=cmd==='flex17'||cmd==='bend17';
         stackView=cmd==='stack18'||cmd==='held18';
         if(flexView||stackView)seatView=false;
       }
       if(cmd==='joint15'||cmd==='back15')seatView=false;
       if(cmd==='seat16'||cmd==='uniform16')seatView=true;
       if(cmd==='cap15'||cmd==='rear15')face15=cmd==='cap15'?'cap':'rear';
    }
    else if(cmd==='fit14'||cmd==='demo14'){
       page=2;motionView=false;openingView=false;flowView=false;waveView=false;driveView=false;
       demo11=false;demo12=false;demo13=false;fitView=true;demo14=cmd==='demo14'&&!demo14;
       pick14=demo14?2:0;cond14='warm';
    }
    else if(cmd==='drive13'||cmd==='demo13'){
       page=2;motionView=false;openingView=false;flowView=false;waveView=false;demo11=false;demo12=false;
       driveView=true;demo13=cmd==='demo13'&&!demo13;
    }
    else if(cmd==='wave12'||cmd==='demo12'||cmd.startsWith('plane12_')){
       page=2;motionView=false;openingView=false;flowView=false;demo11=false;waveView=true;
       if(cmd.startsWith('plane12_'))plane12=wave12.planes[n];
       demo12=cmd==='demo12'&&!demo12;
    }
    else if(cmd==='flow11'||cmd==='demo11'){
       waveView=false;demo12=false;
       page=2;motionView=false;openingView=false;flowView=true;demo11=cmd==='demo11'&&!demo11;
    }
    else if(cmd==='motion9'||cmd.startsWith('jump9_')){
       if(cmd!=='motion9')modelIndex=n;
       page=2;openingView=false;motionView=true;
    }
    else if(cmd==='open8'){page=2;openingView=true;motionView=false;}
    else if(cmd==='demand8'){openingView=false;}
    else if(cmd.startsWith('port8_'))openingPort=Number(cmd.slice(6));
    else if(cmd.startsWith('page')) {page=n;openingView=false;motionView=false;if(n===0){overview=true;hydroView='';}if(n===5){activeOffer=-1;partsView=false;}}
    else if(cmd==='basis'){page=3;sub=1;}
    else if(cmd==='removeOffer'&&activeOffer>=0){work.offers.splice(activeOffer,1);activeOffer=-1;}
    else if(cmd==='parts'||cmd==='offers'){activeOffer=-1;partsView=cmd==='parts';}
    else if(cmd.startsWith('editOffer'))activeOffer=n;
    else if(cmd==='addOffer'||cmd==='copyOffer'||cmd.startsWith('enquire')){
       const row=newOffer();
       if(cmd.startsWith('enquire'))row.product='P'+String(n).padStart(2,'0');
       if(cmd==='copyOffer')row.product=work.offers[activeOffer].product;
       activeOffer=work.offers.push(row)-1;partsView=false;
    }
    else if(cmd==='hyd'||cmd==='hMeans'){page=0;overview=true;hydroView=cmd;}
    else if(cmd.startsWith('hydRec')){index=n;page=0;overview=true;hydroView='detail';}
    else if(cmd.startsWith('select')){index=n;page=0;overview=false;hydroView='';}
    else if(cmd.startsWith('pattern')) {
       const set=current(), pattern=patterns[n];
       set.name=pattern.title;set.control=pattern.control;
       set.ports.forEach((p,i)=>{p.id=pattern.ids[i];p.sample=true;p.form=spec(p.id).mountForm;p.location='On plate';});
       message='Example only. Change any port below. Record the actual part and drawing before transfer.';
    }
    else if(cmd.startsWith('go')){slot=n;page=1;}
    else if(cmd.startsWith('slot'))slot=n;
    else if(cmd.startsWith('stage'))stage=n;
    else if(cmd==='overview'||cmd==='atlas'){overview=cmd==='overview';hydroView='';}
    else if(cmd==='accept'){page=3;sub=2;}
    else if(cmd==='checks'||cmd==='criteria')sub=Number(cmd==='criteria');
    else return share(cmd);
    renderPanel();
    host.querySelector('[data-v="'+cmd+'"]')?.focus({preventScroll:true});
 });
 function edit(el){
    const [key,i,k]=el.dataset.vkey.split('.'),v=el.value;
    const s=current();
    if(key==='joint'){
       if(!jointView||demo15)return;
       const next=el.validity.valid?v:'';
       if(!validJoint(i,next))return;
       let r=jointRecord();
       if(!r){r={key:trialKey(),face:face15};work.joints.push(r);}
       r[i]=next;jointUpdate();
       return;
    }
    if(key==='env'){
       const next=el.validity.valid?(i==='count27'&&v!==''?String(Number(v)):v):'';
       if(!env24.valid(i,next))return;
       let r=demo24||fitRecord();
       if(!r){r={key:trialKey()};work.fits.push(r);}
       r[i]=next;envUpdate();return;
    }
    if(key==='fit'){
       if(!fitView)return;
       const next=el.validity.valid?v:'';
       if(!fit14.valid(i,next))return;
       if(demo14){if(i==='cond')cond14=next;return;}
       let r=fitRecord();
       if(!r){r={key:trialKey()};work.fits.push(r);}
       r[i]=next;
       if(i==='bores')pick14=0;
       if(i!=='cond')fitUpdate();
       return;
    }
    if(key==='event13'){event13=Number(v);return;}
    if(key==='drv'){
       if(!driveView||demo13)return;
       const n=drive13.keyFor(i,event13),next=el.validity.valid?v:'';
       if(!drive13.validate(i,next,n))return;
       let r=driveLog().find(x=>x.n===n);
       if(!r){r={key:trialKey(),n};work.drives.push(r);}
       r[i]=next;drive13.refresh(state,driveLog(),event13,false);return;
    }
    if(key==='wave'){
       if(!waveView||demo12||!wave12.fields.includes(i))return;
       const next=el.validity.valid?v:'';
       if(!wave12.validate(i,next))return;
       let r=waveLog().find(x=>x.plane===plane12);
       if(!r){r={key:trialKey(),plane:plane12};work.waves.push(r);}
       if(['ref','run','raw'].includes(i)&&r[i]!==next){
          r.quality='';r.adopt='';
          for(const f of ['quality','adopt']){
            const node=host.querySelector('[data-vkey="wave.'+f+'"]');if(node)node.value='';
          }
       }
       r[i]=next;wave12.refresh(state,waveLog(),plane12,false);return;
    }
    if(key==='sig'){
       if(!flowView||demo11||!trace11.names.includes(i))return;
       const next=el.validity.valid?v:'';
       if(!trace11.validate(i,next))return;
       let r=traceRecord();
       if(!r){r={key:trialKey()};work.signals.push(r);}
       r[i]=next;trace11.refresh(state,r,false);return;
    }
    if(key==='model9'){modelIndex=M9.ids.indexOf(v);return;}
    if(key==='event9'){eventIndex=Number(v);return;}
    if(key==='geo'&&fields9.includes(i)){
       const id=models[modelIndex].id,scope=common9().key;
       let z=work.motion.find(row=>row.key===scope&&row.id===id);
       if(!z){z={key:scope,id};work.motion.push(z);}
       const next=el.validity.valid?v:'';
       if(['ref','C','F','stop','p0','p1','p2'].includes(i)&&z[i]!==next&&id!=='M12'){
         for(const k of ['effortRef','linked','delay'])delete z[k];
         $('form10').innerHTML=form10();
       }
       z[i]=next;
       showMotion();return;
    }
    if(key==='trial'&&trialFields.includes(i)){
       let r=trial();
       if(!r){r={key:trialKey()};work.trials.push(r);}
       r[i]=el.validity.valid?v:'';
       if(page===2&&motionView)showMotion(true);else if(page===2&&openingView)showOpening();else preview();return;
    }
    if(key==='offer'){
       if(host.querySelector('[data-v=removeOffer]'))tell('');
       const o=work.offers[i];
       const whole=['qty','pack'].includes(k);
       const invalid=numericKeys.includes(k)&&(!el.validity.valid||whole&&v!==''&&(!Number.isSafeInteger(+v)||+v<1));
       o[k]=invalid?'':v;
       el.setAttribute('aria-invalid',String(invalid));
       $('quoteResult').innerHTML=offerResult(o);
       return;
    }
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
   if(['INPUT','TEXTAREA'].includes(e.target.tagName)&&e.target.dataset.vkey)edit(e.target);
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
       if(el.dataset.vkey.startsWith('env.'))return;
       renderPanel(true);
       if(el.dataset.vkey==='joint.control22'){
         const box=host.querySelector('#prep22');if(box)box.open=true;
       }
       if(el.dataset.vkey==='joint.method21'){
         const spec=host.querySelector('[data-joint-group="6"]');
         if(spec)spec.open=true;
       }
       if(el.dataset.vkey==='joint.path20'){
         const spec=host.querySelector('[data-joint-group="3"]');
         if(spec)spec.open=true;
       }
       if(el.dataset.vkey==='joint.route19'){
         const spec=host.querySelector('[data-joint-group="4"]');
         if(spec)spec.open=true;
       }
       host.querySelector('[data-vkey="'+el.dataset.vkey+'"]')?.focus({preventScroll:true});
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
