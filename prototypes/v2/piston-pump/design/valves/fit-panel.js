/* Study 14. Keep the independent worked example out of all installed records. */
function ValveFitView({eb,btn,field,select,input,table,fmt,notice,csv,data}){
 const F=ValveFit,bands=data.seals,keys=Object.keys(bands.cases),sides=['cap','rear'],labels=['Cap face','Rod face'];
 const channels=['CI','CO','RI','RO'];
 const numeric=['rod',...channels,'L','t','cc','cr','ic','ir','use','travel','X','Y','Z','under','over'];
 const free=['ref','bores','cap','rear','capObs','rearObs','capAxis','rearAxis'];
 const show=(v,n=3)=>v===Infinity?'open':Number.isFinite(v)?fmt(v,n):'—';
 const band=(l,h,n=3)=>l==null||h==null?'—':l>h?'Empty':show(l,n)+' – '+show(h,n);
 const label=k=>bands.cases[k]?.label||'Other route · custom deviations';
 function valid(k,v){
   if(typeof v!=='string'||v.length>(free.includes(k)&&!['ref','bores'].includes(k)?12000:380))return false;
   if(k==='cond')return ['',...keys,'manual'].includes(v);
   return free.includes(k)||numeric.includes(k)&&(v===''||v.trim()!==''&&Number.isFinite(+v)&&+v>=0);
 }
 const example=cond=>({...F.demo(),cond,bores:'70, 71.2, 76, 77.85'});
 function inputs(v,demo,condition){
   if(demo)return example(condition);
   const x={...v};
   for(const k of numeric)x[k]=v[k]?.trim()?Number(v[k]):null;
   x.bounds=channels.map(k=>x[k]);return x;
 }
 function panel(state,v,demo,condition,set,previous){
   const x=inputs(v,demo,condition);
   const entry=(k,name)=>{
     let e=input('fit.'+k,v[k]||'',name,numeric.includes(k)?'number':'text');
     return field(name,e);
   };
   const area=(k,t,n)=>field(t,`<textarea spellcheck="false" maxlength="12000" rows="${n}" data-vkey="fit.${k}">${eb(v[k])}</textarea>`);
   const cases=demo?keys:['',...keys,'manual'];
   const chooser=field('Seal and bore allowances',select('fit.cond',x.cond||'',cases,cases.map(k=>k?label(k):'Select a condition'),'Seal and bore allowances'));
   const start=`<div class="row"><h3>Faceplate fit · S08</h3><span class="push"></span>
     ${btn('page2','← Port duty',false,'link')+btn('joint15','Joint →')+btn('demo14',demo?'Return to my data':'Worked example',demo)+btn('export14','Results · CSV')}</div>`;
   const mechanisms=`<details><summary>What to measure · all twelve mechanisms</summary>
     <p>Read each example with its mechanism source sheet. Enter worst installed envelopes from a controlled drawing. Keep the two-position selector excluded from this routing.</p>
     ${table(['Mechanism','Wet opening and movement','Outer envelope','Potential conflict and action','Source sheet'],data.interfaces.map((m,i)=>[
       '<b>'+eb(m.id)+'</b> '+eb(data.specs[i].name),eb(m.wet),eb(m.outer),eb(m.conflict),eb(m.evidence)]))}</details>`;
   const intro=demo?notice('Synthetic Mode II · 7 L/min at 70 beats/min, 40% ejection. The example is independent of your settings. The fourth bore is an added test. The upper figures use 76 mm. No part has qualified.'):
     notice('Keep a fixed rod OD while testing new cylinder IDs. Start with the valve pair and the installed hydraulic limits. Supply both plates for the four-port V2 build. Measurements below never populate the eligibility gates.');
   const face=(k,i)=>`<details><summary>${labels[i]} · ${channels[2*i]} / ${channels[2*i+1]} &nbsp; ${eb(set.ports[2*i].id||'—')} / ${eb(set.ports[2*i+1].id||'—')}</summary>
     <p>One row at every change of section, from the wet opening to the outer service space. Use worst occupied diameters and usable radii. Count manufacturing and assembly allowances once.</p>
     <p><b>Depth name, usable radius, inlet OD, outlet OD, centre OD, inlet web, outlet web, inlet edge, outlet edge, pair gap</b></p>
     <p>Use bore for the cylinder edge. Centre OD 0 means no obstruction and requires both webs to be 0. Example row in mm &nbsp; Wet,bore,16,16,22,3,3,3,3,4</p>
     ${area(k,'Depths · comma or tab separated, no header',3)}
     ${entry(k+'Axis','Inlet angle in degrees, or inlet angle, inlet radius, outlet radius, angle between ports')}
     <p>Angles run counterclockwise from +x, measured looking at the declared face. With one angle the model locates opposed ports. With four values it checks the specified pair. The last angle turns from inlet to outlet.</p>
     ${area(k+'Obs','Exclusions · name, depth name, x, y, diameter, extra gap',3)}
     <p>Use one circle per obstacle and affected depth. Example &nbsp; Site 1,Outer,38,0,10,1. Enter none for a confirmed clear layer set. Blank leaves the off-axis check open.</p></details>`;
   const settings=demo?`<div class="twocol">${chooser}<p>Trial IDs in mm at 37 °C<br><b>70 · 71.2 · 76 · 77.85</b></p></div>
     <details><summary>Worked input dimensions and limits</summary>
       <p>Fixed rod 8 mm. Peak capacities CI, CO, RI and RO are 33, 33, 32.7 and 32.7 L/min. Use 16 mm wet cuts, 22 mm outside, 44 mm service radius, 3 mm edge and 4 mm between ports. Rod gland OD 22 mm and web 3 mm at both depths. The cap centre is clear.</p>
       <p>Study 14 adds six 10 mm outer exclusions at 38 mm radius, spaced every 60° from +x, each with a further 1 mm gap. Port angle 30°. These are geometric probes only. Use inside length 60 mm, thickness 16.05 mm, 2 mm basic end gaps, 3 / 4 mm inward sweeps, utilisation 0.90 and 32 mm drive travel. Drained envelope 500 × 350 × 300 mm.</p></details>`:
     `${entry('ref','Run, drawing revisions, fluid, tolerance stack and source of bounds')}
       <div class="twocol">${entry('rod','Fixed rod OD (mm)')+entry('bores','Trial IDs at 37 °C (mm) · separate with commas')}</div>
       <div class="twocol">${chooser}${x.cond==='manual'?'<div class="twocol">'+entry('under','Max ID below nominal (mm)')+entry('over','Max above (mm)')+'</div>':'<p>The supplied ring bands apply to the PEEK plunger and 17-4 PH expansion trial only. Other materials require their own fit study.</p>'}</div>
       <details><summary>Whole-pulse bounds · fixed rod, ideal Mode II</summary>
        <p>Use bounds in L/min verified over every proposed diameter and at the current duty. A single measurement at one ID cannot establish this range. Leave unsupported limits blank. Geometry remains available outside Mode II.</p>
        ${previous?.trace?.trim()?'<p>Port duty reference · '+eb(previous.trace)+'<br>'+channels.map((p,i)=>p+' '+eb(previous.values[i][0]||'—')).join(' · ')+' L/min. Recheck applicability before entering a fixed bound.</p>':''}
        <div class="twocol">${channels.map(k=>entry(k,k+' (L/min)')).join('')}</div></details>
       ${sides.map(face).join('')}
       <details><summary>Valve intrusion, travel and module size</summary>
        <p>Use lower available dimensions and upper occupied dimensions. Basic gaps include required stop clearance but exclude the additional inward valve envelope. All lengths in mm. Use utilisation strictly between zero and one.</p>
        <div class="twocol">${[['L','Minimum inside length'],['t','Maximum plunger thickness'],['cc','Cap basic end gap'],['cr','Rod basic end gap'],['ic','Cap inward envelope'],['ir','Rod inward envelope'],['use','Allowable utilisation'],['travel','Maximum usable drive travel']].map(a=>entry(...a)).join('')}</div>
        <p>Drained module including retained fittings and supports. Use maximum orthogonal dimensions.</p><div class="three">${['X','Y','Z'].map(k=>entry(k,k+' (mm)')).join('')}</div></details>`;
   return start+intro+mechanisms+settings+'<div id="fitSummary14" aria-live="polite"></div><div id="fitDetails14"></div>';
 }
 function refresh(state,v,demo,condition,pick,save){
   const a=demo?F.sample:state,x=inputs(v,demo,condition),el=document.getElementById('fitSummary14'),detail=document.getElementById('fitDetails14');
   if(!el||!detail)return;
   let z;
   try{z=F.screen(a,x,bands);}
   catch(err){
     el.innerHTML=notice(err.message,true);ValvePlots.purge(detail);detail.innerHTML='';return;
   }
   const {ax,box,hyd,minima,trials,ringRows,faces}=z;
   const c=bands.cases[x.cond],chosen=trials[pick]||trials[0];
   if(save){
     const out=[['Study 14',save,'Conditional geometry only'],['Duty','Mode',a.mode+1,'L/min',a.q,'beats/min',a.h,'moving fraction',a.s,'etaC',a.etaC,'etaR',a.etaR],
       ['Source',x.ref],['Seal study',c?.label||x.cond,bands.source.sha256],['Open',...z.missing],['Conflict',...z.conflicts]];
     for(const [k,t] of Object.entries(x))if(k!=='key')out.push(['Inputs · mm, ° and L/min',k,Array.isArray(t)?t.join(','):t]);
     for(const k of sides)out.push([k,'Concentric minimum mm',faces[k]?.radial.Dmin,'Layout minimum mm',minima[k]?.min,minima[k]?.hard]);
     out.push(['Hydraulic window mm',hyd.state,hyd.lower,hyd.upper],['Travel allowance mm',ax?.available,'Axial bore minimum mm',ax?.min,'Envelope L',box]);
     if(!z.conflicts.length)out.push(['Bounds from supplied inputs · nominal mm',z.lo0,z.hi0===Infinity?'open':z.hi0]);
     out.push(['Trial ID mm','Min ID mm','Max ID mm','Stroke mm','Condition','Seal candidates','Cap ri','Cap ro','Cap reserve','Rear ri','Rear ro','Rear reserve']);
     for(const t of trials)out.push([t.id,t.min,t.max,t.stroke,t.status,t.matched.join(' '),...sides.flatMap(k=>{const w=t[k]?.witness;return [w?.ri,w?.ro,w?.reserve];})]);
     out.push(['Ring ID','Lower mm','Upper mm','Range excludes endpoints']);
     for(const t of ringRows)out.push([t.id,t.lo,t.hi,'Provisional']);
     if(demo){
       out.push(['77.85 mm sensitivity','Ring ID ±mm','Effective diameter ±µm','Offset µm','Root min mm','Root max mm','Min squeeze % at G=72.115','Max squeeze % at G=72.115']);
       for(const v of data.fitSensitivity)out.push([v.label,v.dID,1000*v.t,1000*v.offset,...(v['roots_0.1um']||[null,null]),v['72.115'].squeeze_min_pct,v['72.115'].squeeze_max_pct]);
     }
     return csv('Faceplate_fit_14',out);
   }
   const trialRows=trials.map((t,i)=>[btn('fitPick14_'+i,show(t.id),t===chosen,'link'),band(t.min,t.max,4),show(t.stroke),t.matched.map(eb).join(', ')||'—',eb(t.status)]);
   const scope=z.conflicts.length?notice(z.conflicts.join(' · '),true):'';
   const limits=hyd.state==='window'?band(hyd.lower,hyd.upper):hyd.state==='rodless'?'Any positive ID':hyd.state==='empty'?'Empty':'Open';
   const desc=c?'Seal trial · '+eb(c.label)+' · '+c.temps.join(', ')+' °C · diameter half-tolerances ±'+show(c.tD*1000,0)+' µm · offset '+show(c.e*1000,0)+' µm · free volume change '+c.vols.map(v=>100*v+'%').join(' and ')+'.':'';
   const partial=z.missing.length?notice('Open · '+z.missing.join(' · ')):'';
   const cards=[['Cap minimum',show(minima.cap?.min)+' mm'],['Rod minimum',show(minima.rear?.min)+' mm'],['Hydraulic ID · actual mm',limits],
     ['Nominal ID · 37 °C (mm)',z.conflicts.length?'Conflict':band(z.lo0,z.hi0)]];
   el.innerHTML=`<h3>Limits from the supplied inputs</h3><div class="caseScale">${cards.map(([n,value])=>'<div>'+n+'<b>'+value+'</b></div>').join('')}</div>
     ${scope+partial}<p>${desc} Bore tolerances are applied once. An open input can further restrict the displayed range.</p>
     ${trials.length?table(['Trial ID mm','Actual range mm','Longest stroke mm','Ring in overlap','Screen'],trialRows)+'<p>Choose an ID to inspect both faces. Conditional means only that the entered checks overlap.</p>':notice('Enter one or more nominal IDs to inspect port centres and seal matches.')}
     ${demo?'<p>The 76 mm trial loses its seal interval in the original cold start case. Check 77.85 mm with the other conditions. A shared bore alone cannot prove a shared plunger drawing.</p>':''}`;
   const sensitivity=demo?`<details id="sensitivity14"><summary>77.85 mm · when swelling and looser tolerances coincide</summary>
     <p>Fixed sensitivity example, independent of the condition above. Use 23, 36, 37 and 38 °C, with both 0 and +2% free ring volume, ORAR00232 and a 100 µm trial radial gap limit. The nominal land OD is 77.769 mm. With the original 72.125 mm groove root, all four rows below miss the squeeze interval.</p>
     <p>Change the root to 72.115 mm. Each row changes one allowance from the combined case. The last column uses this revised root and the trial 12–21% squeeze range.</p>
     ${table(['Change','Ring ID ±mm','Diameters ±µm','Offset µm','Root interval mm','Squeeze %'],data.fitSensitivity.map(row=>[
       eb(row.label),row.dID,1000*row.t,1000*row.offset,row['roots_0.1um']?band(...row['roots_0.1um'],4):'No overlap',
       band(row['72.115'].squeeze_min_pct,row['72.115'].squeeze_max_pct,2)]))}
     <p>Diameter allowances cover the bore, land and root. A 0.1 µm calculation step is independent of workshop accuracy. The tighter ring ID is a sensitivity only. Confirm compound, drag and leakage. The minimum running gap still needs a practical reserve.</p></details>`:'';
   const stations=sides.map((k,j)=>{
     const w=chosen?.[k],r=w?.r||faces[k]?.radial,g=w?.witness;
     if(!r)return [labels[j],'—','—','—','—','—'];
     return [labels[j],band(r.Li,r.Ui,4),band(r.Lo,r.Uo,4),show(r.P),g?show(g.ri,4)+' / '+show(g.ro,4):w?'Conflict':'—',show(g?.reserve,4)];
   });
   const views=sides.filter(k=>chosen?.[k]?.r);
   const extra=sides.map((k,j)=>{
     const r=chosen?.[k]?.r,w=chosen?.[k];if(!r)return '';
     const interval=a=>a?.map(p=>band(...p)).join(' or ')||'—';
     return '<details><summary>'+labels[j]+' · layer limits and exclusions</summary>'+
       table(['Depth','Inlet mm','Outlet mm','Min axis spacing mm'],r.depths.map(d=>[eb(d.name),band(d.Li,d.Ui,4),band(d.Lo,d.Uo,4),show(d.P)]))+
       '<p>Active lower-bound terms · '+(r.governing.join(', ')||'fixed conflict')+'. '+eb(w.reason||w.limiting||'')+'</p>'+
       (w.allowedI?'<p>Inlet after exclusions · '+interval(w.allowedI)+' mm<br>Outlet after exclusions · '+interval(w.allowedO)+' mm. Also enforce the pair spacing.</p>':'')+'</details>';
   }).join('');
   const nominal=c&&!z.conflicts.length?`<details><summary>${ringRows.length} provisional ring intervals from 30 sizes</summary><p>Each interval allows a fresh land and groove. Treat endpoints as unresolved. Obtain a new fit calculation for acrylic or another bore material.</p>
     ${table(['Ring','Free ID × section mm','Seal only mm','After entered limits mm'],ringRows.map(r=>{const b=bands.rings.find(t=>t.id===r.id);return [eb(r.id),b.ID+' × '+b.c,band(...r.pair,4),band(r.lo,r.hi,4)];}))}</details>`:'';
   const orient=demo&&chosen?F.at({...faces.rear,phi:0},chosen.min):null;
   ValvePlots.purge(detail);
   detail.innerHTML=`<h3>${chosen?'Port centres at trial '+show(chosen.id)+' mm':'Port centres'}</h3>
    ${table(['Plate','Inlet radius mm','Outlet radius mm','Min spacing mm','Trial radii mm','Reserve mm'],stations)}
    <p>Ranges refer to the smallest operating bore, before off-axis exclusions. Empty bars indicate a conflict or a zero-width range. Review the layer values below. The proposed radii use the specified orientation and exclusions. Reserve is the smallest extra gap for that pair.</p>
    ${views.length?'<div class="twocol">'+views.map(k=>ValvePlots.host(k+'14')).join('')+'</div>':''}
    ${orient?notice('Rod face at 0° · '+(orient.fit?'possible':'conflict')+'. At 30° · '+(chosen.rear.fit?'possible':'conflict')+'. Bolt sites are illustrative.'):''}
    ${extra+nominal+sensitivity}
    <h3>Stroke and packaging</h3>
    ${table(['Utilisation limit mm','Centred limit mm','Available mm','Minimum ID mm','Drained box L'],[[show(ax?.util),show(ax?.centred),show(ax?.available),show(ax?.min),show(box)]])}
    ${notice('S08 stays open. Check actual drawings, tool motion, hose bends, removal, seal evidence, hardware spacing and assembled tolerances. S09 covers joint strength and tightening torque.')}`;
   for(const k of views)ValvePlots.radii(k+'14',chosen[k].r);
 }
 return {valid,refresh,panel};
}
