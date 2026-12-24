/* Study 15 • Independent cap and rod records. Never import example values into a build. */
function ValveJointView({eb,btn,field,input,table,fmt,notice,csv,select},brief){
 const J=ValveJoint, H=Fastener20, T=Torque21, free=[...Material23.texts,'method21','basis21','ref','layer','part','mates','quality','cases','ports',...StaticSeal19.texts,...H.texts];
 const groups=[
  ['Pressure boundary and simultaneous loads',
   'Use signed inside minus outside pressure at this face. Include all load factors, uncertainties and dynamic allowances once. Take +z outwards, +x right and +y up looking at the exterior. Exclude the rod only where its pressure reaction bypasses this joint. Keep both free bodies separate.',
   {ref:'Source, case, stack revision and temperature',bore:'Bore ID (mm)',od:'Barrel OD (mm)',seal:'Pressure diameter (mm)',rod:'Excluded OD (mm)',cases:'Label, kPa, axial N, Mx N m, My N m'}],
  ['Fastener pattern and valve access',
   'Use worst occupied diameters with allowances counted once. Include location errors once. The protected circle includes the barrel and seal. Use one line per coexisting circular obstruction at tool depth, including valve service space. To link a fixed S08 layout, enter the exact depth name, extra clearance and smallest actual ID. The handler then rechecks both port centres. Leave all three blank for manual coordinates alone.',
   {n:'Bolt count',pcd:'Pitch circle Ø (mm)',phi:'First bolt angle (°)',hole:'Through-hole Ø (mm)',web:'Required web (mm)',inner:'Protected Ø (mm)',plate:'Plate OD (mm)',tool:'Tool envelope Ø (mm)',washer:'Bearing OD (mm)',layer:'S08 depth name (optional)',gap:'S08 extra gap (mm)',actual:'S08 minimum ID (mm)',ports:'Manual or additional ports · x, y, occupied Ø, extra gap (mm)'}],
  ['Retained preload and torque scatter',
   'Use per-bolt design bounds for the full duty. The load share C includes load introduction. Try a lower share of zero for a loss-of-contact check. Effective torque excludes prevailing torque. Enter fractions for C and tool error, for example 0.05 for 5%. Leave unsupported evidence blank.',
   {seat:'Residual clamp per bolt (N)',capacity:'Axial ceiling per bolt (N)',loss:'Preload loss (N)',gain:'Preload gain (N)',Clo:'Lower C',Chi:'Upper C',kLo:'Minimum K',kHi:'Maximum K',err:'Torque error ± fraction',tSet:'Trial effective torque (N m)',...T.fields}],
  ['Pressure-only disc and tube',
   'Use net thickness and the assumed continuous support radius. Neither solid-disc result is a bound on a drilled plate. Both models omit clamp bending, creep and local contact. The long-tube hoop stress omits end effects and instability under suction.',
   {a:'Unsupported radius (mm)',t:'Net thickness (mm)',E:'Modulus (MPa)',nu:'Poisson ratio',wLimit:'Centre limit (mm)',sLimit:'Bending limit (MPa)',...Material23.fields}],
  ['Static seal and seating data',
   'Cylinder to faceplate only. The moving rod and valve connections have separate seals.',
   StaticSeal19.evidence],
  ['O-ring gland and local movement',
   'Use conditioned section and closed gland extremes. Enter positive opening and closure magnitudes at the seal, including uncertainty. Check free volume, fillets, swell and ring stretch separately. Land widths assume the stated groove OD. Repeat at both OD extremes.',
   {cLo:'Min section (mm)',cHi:'Max section (mm)',hLo:'Min depth (mm)',hHi:'Max depth (mm)',sMin:'Min squeeze (%)',sMax:'Max squeeze (%)',gOD:'Groove OD (mm)',width:'Max width (mm)',minWidth:'Min width (mm)',fill:'Max fill (%)',opening:'Local opening (mm)',closure:'Local closure (mm)'}],
  ['Purchased fasteners and fit',
   'Use supplier drawings and ratings. Lengths apply to a headed through-bolt from its bearing face to nut entry, with threaded reach net of run-out. Include washers and full stack tolerances. Check grip extremes, projection, thread stripping, bearing, shear, bending, tightening torsion, cycling and tool removal separately.',
   {part:'Part, drawing, grade, material and finish',mates:'Nut, washers, mating material and treatment',quality:'Proof, fatigue, friction, preload and calibration sources',d:'Thread Ø (mm)',pitch:'Pitch (mm)',length:'Bearing face to tip (mm)',thread:'Full external thread span (mm)',grip:'Grip to mating entry (mm)',engage:'Required full overlap (mm)',As:'Tensile stress area (mm²)',Sp:'Proof stress (MPa)',...H.fields}]
 ];
 const names=Object.assign({},...groups.map(g=>g[2]));
 function valid(k,v){
   if(k==='method21')return typeof v==='string'&&(v===''||Object.hasOwn(T.methods,v));
   if(k==='path20')return typeof v==='string'&&(v===''||Object.hasOwn(H.paths,v));
   if(k==='route19')return ['','ring','gasket'].includes(v);
   if(!Object.hasOwn(names,k)||typeof v!=='string'||v.length>(['ports','cases'].includes(k)?12000:380))return false;
   return free.includes(k)||v===''||v.trim()!==''&&Number.isFinite(+v)&&(+v>=0||['nu','phi','cte23'].includes(k));
 }
 const show=(v,n=3)=>Number.isFinite(v)?fmt(v,n):'—';
 const um=v=>Number.isFinite(v)?show(1000*v,2):'—';
 const width=z=>z?.tMin!=null&&z.tMax!=null?1000*(z.tMax-z.tMin):null;
 const vars=(v,demo,face)=>{
   if(demo)return J.demo(face);
   const x=Object.fromEntries(Object.keys(names).map(k=>[k,free.includes(k)?v[k]||'':v[k]?.trim()?Number(v[k]):null]));
   for(const k of v.method21==='dial'?['err','tSet']:['runLo21','runHi21','dialErr21'])delete x[k];
   if(x.path20!=='blind')delete x.stop20;
   const chosen=StaticSeal19.active(v);
   for(const k of Object.keys(StaticSeal19.evidence))if(!(k in chosen))delete x[k];
   if(v.route19==='gasket'){
     for(const k of Object.keys(groups[5][2]))delete x[k];
     for(const k of ['seat','tSet','Clo','Chi','loss','gain','err','kLo','kHi',...Object.keys(T.fields)])delete x[k];
   }
   return x;
 };
 function panel(v,demo,face,fit){
   const x=vars(v,demo,face);
   const entry=(k,name)=>{
     if(k==='method21')return field(name,select('joint.method21',v[k]||'',['',...Object.keys(T.methods)],['Choose a method',...Object.values(T.methods)],name));
     if(k==='path20')return field(name,select('joint.path20',v[k]||'',['',...Object.keys(H.paths)],['Choose a load path',...Object.values(H.paths)],name));
     if(k==='route19')return field(name,select('joint.route19',v[k]||'',['','ring','gasket'],['Choose a construction','Axial O-ring with hard stops','Flat gasket'],name));
     if(['ports','cases'].includes(k))return field(name,`<textarea maxlength="12000" rows="3" data-vkey="joint.${k}" spellcheck="false">${eb(v[k])}</textarea>`);
     let box=input('joint.'+k,v[k]||'',name,free.includes(k)?'text':'number');
     if(['nu','phi','cte23'].includes(k))box=box.replace('min="0"','');
     return field(name,box);
   };
   const order=[0,1,6,4,5,2,3];
   const controls=order.map(j=>groups[j]).map(([title,hint,fields],i)=>{
     if(!demo&&i===2){
       const boxes=keys=>keys.map(k=>entry(k,names[k])).join('');
       const row=keys=>'<div class="three">'+boxes(keys)+'</div>';
       return `<details data-joint-group="3"><summary>3 · Purchased fasteners and fit</summary>
       <p>Use one drawing tolerance case at a time. Start with the bolt and its mate. Section 2 holds the hole, washer and valve access dimensions.</p>
       ${boxes(['path20','part','mates'])}
       ${row(['d','pitch','length'])}
       <details><summary>Thread engagement and passage</summary>
        <p>Measure length from the head bearing face. Grip includes washers up to the nut or tapped face. Count only fully formed thread. Enter zero only for a confirmed zero offset.</p>
        ${row(['grip','thread','tip20','entry20','female20','engage','major20','inside20',...(v.path20==='blind'?['stop20']:[])])}
        ${boxes(['env20'])}
        <p>Check both extremes. Verify run-out, thread class, locking engagement and projection on the drawing. Length bounds assume the same full thread span and tip. Recheck each catalogue length and keep a positive allowance. Blind depth ends at the first obstruction.</p></details>
       <details><summary>Load rating and tightening evidence</summary>
        ${row(['As','Sp','rating20'])}
        ${boxes(['mate20','condition20','quality'])}
        <p>Record the thread and bearing conditions for the torque test. Enter K bounds and tool error in section 6. Proof is a reference only. Keep running torque separate.</p></details>
       <div id="hardware20"></div></details>`;
     }
     if(!demo&&i===3){
       const spec=Object.entries(StaticSeal19.active(v));
       const text=spec.filter(([k])=>free.includes(k)),numeric=spec.filter(([k])=>!free.includes(k));
       const tip=v.route19==='gasket'?'Use the same effective area for all three stresses. Keep bypass loads on hard stops separate.':
         v.route19==='ring'?'Use the assembly force curve at the relevant squeeze. Groove sizes come from section 5. Record service reaction in Seal uniformity.':
         'Select a route to show its inputs. Previous notes are retained. Each end can have its own construction.';
       return `<details data-joint-group="4"><summary>4 · Static seal and seating data</summary>
          <p>${hint}</p>${text.map(a=>entry(...a)).join('')}
          <p>${tip}</p><div class="three">${numeric.map(a=>entry(...a)).join('')}</div>
          <div id="sealSpec19"></div></details>`;
     }
     if(!demo&&v.route19==='gasket'&&(i===4||i===5)){
       const msg=i===4?'The gasket uses the effective area in section 4. O-ring inputs are retained separately.':
         'The local gasket contact and load sharing are unresolved. Prior ring preload and torque are excluded.';
       return `<details data-joint-group="${i+1}"><summary>${i+1} · ${i===4?'Gland inapplicable':'Torque deferred'}</summary><p>${msg}</p></details>`;
     }
     if(!demo&&i===5){
       const boxes=keys=>keys.map(k=>entry(k,names[k])).join('');
       const row=keys=>'<div class="three">'+boxes(keys)+'</div>';
       const dial=v.method21==='dial';
       return `<details data-joint-group="6"><summary>6 · Tightening torque</summary>
         <p>Use one bolt at a time. Give the minimum to seat the plate at zero differential, the residual clamp required in service and a safe ceiling covering both stages. Use local load evidence. The ring force in section 4 checks the total only.</p>
         ${row(['close21','seat','capacity'])}${boxes(['basis21'])}
         <p>Enter preload changes in N and load shares as fractions. Include pressure and thermal effects once. Keep the same case labels for shared ties.</p>
         ${row(['loss','gain','Clo','Chi','kLo','kHi'])}
         <p>Use K for the effective torque of the installed stack. For shared ties, match K on both ends and record the tightening method once on either face. Enter 0.05 for 5% error.</p>
         ${boxes(['method21'])}
         ${dial?'<p>Give total torque uncertainty and both limits on running torque. Enter zero only if confirmed.</p>'+row(['dialErr21','runLo21','runHi21']):
            '<p>Include compensation uncertainty in the effective error. A trial here checks only this face in Study 15.</p>'+row(['err','tSet'])}
         <div id="torque21" aria-live="polite"></div></details>`;
     }
     if(!demo&&i===6){
       const boxes=keys=>keys.map(k=>entry(k,names[k])).join('');
       const row=keys=>'<div class="three">'+boxes(keys)+'</div>';
       return `<details data-joint-group="7"><summary>7 · Materials and thickness</summary>
         <p>Use one grade and service condition per drawing. Supply the limiting properties for the fluid, temperature and exposure in section 4. Check creep, chemical compatibility and manufacturing tolerances separately.</p>
         ${boxes(['plate23','basis23'])}
         ${row(['a','t','wLimit','E','nu','sLimit'])}
         <p>Use the minimum remaining section here. Stock for the machined strip stays under Plate bending. A solid disc is a pressure reference only. The centre limit is separate from gland motion.</p>
         ${row(['bearing23','cte23','head23'])}
         <p>Use the area actually supported beneath the washer and the plate thickness along the bolt axis. Enter the tube identity once. Use Cylinder &amp; FEA for tube and tie properties. Leave unused values blank.</p>
         ${boxes(['tube23'])}
         <div id="material23"></div>
         <p>Before accepting a substitution, revisit the joint ceiling, grip, threads, K range, retained clamp and fluid compatibility. Thermal changes are separate diagnostics. Include each change once.</p></details>`;
     }
     const rows=Object.entries(fields).filter(([k])=>!demo||!Object.hasOwn(T.fields,k)&&!Object.hasOwn(Material23.fields,k));
     const body=demo?table(['Parameter','Constructed value'],rows.map(([k,n])=>[n,eb(x[k]??'Open').replaceAll('\n','<br>')])):
       '<div class="three">'+rows.filter(([k])=>!free.includes(k)).map(a=>entry(...a)).join('')+'</div>'+rows.filter(([k])=>free.includes(k)).map(a=>entry(...a)).join('');
     return `<details data-joint-group="${i+1}"><summary>${i+1} · ${eb(title)}</summary><p>${eb(hint)}</p>${body}${i<2&&!demo?'<p>One row per item. Separate values with commas. Include each zero explicitly.</p>':''}</details>`;
   }).join('');
   const fromFit=fit?.ref||fit?.bores||fit?.[face];
   return `<div class="row"><h3>Faceplate joint · S09</h3><span class="push"></span>${btn('page2','← Port duty',false,'link')+(demo?'':btn('material23','Materials and thickness'))+btn('fit14','Faceplates')+btn('seat16','Seal uniformity')+btn('demo15',demo?'Return to my data':'Worked example',demo)+btn('export15','Results · CSV')}</div>
   <div class="row">${btn('cap15','Cap face',face==='cap')+btn('rear15','Rod face',face==='rear')}<span class="fine">Separate records · local loads on one end</span></div>
   ${demo?'':`<div class="row"><h3>Joint design brief</h3><span class="push"></span>${btn('brief15','Both faces · CSV')}</div>
   <p>Keep the drawing and load cases in section 1. Follow either component first. Use the same hardware reference on both faces for shared ties.</p>
   ${table(['Decision','Evidence to collect','What it defines'],brief.slice(1).map(([title,need,goal],i)=>[btn('lane15_'+i,eb(title)),eb(need),eb(goal)]))}
   <p>The seal specifies compression or seating load. Choose a torque only when both faces and the complete stack permit it. Blank entries remain open.</p>`}
   ${demo?notice('Constructed six-bolt example, independent of the left controls. The three PDS pressure cases are provisional. Geometry, moment, material, seat force and torque scatter are illustrative. No hardware is selected.'):
     notice('This worksheet never releases a joint or sets a tightening torque. Each face is saved by build and pump settings. Use the installed stack and simultaneous load cases.')}
   ${!demo&&fromFit?`<details><summary>S08 drawing reference · ${eb(fit.ref)}</summary><p>Trial IDs (mm) · ${eb(fit.bores)}. Rod OD (mm) · ${eb(fit.rod)}. Port axes · ${eb(fit[face+'Axis'])}.</p><p>${eb(fit[face]).replaceAll('\n','<br>')}</p><p>Link a confirmed depth in section 2 or enter the service envelopes manually.</p></details>`:''}
   ${demo?'<details><summary>All worked inputs and assumptions</summary>'+controls+'</details>':controls}
   <div id="jointResults15"></div>`;
 }
 function resolve(v,demo,face,fit,out=[],x=vars(v,demo,face)){
   let r;
   let linked=null;
     if(!demo&&(x.layer.trim()||x.gap!=null||x.actual!=null)){
       if(!x.layer.trim()||!(x.actual>0)||x.gap==null)throw Error('Complete the S08 depth, gap and minimum ID, or leave all three blank.');
       const f=ValveFit.parseFace(fit?.[face],fit?.[face+'Obs'],fit?.[face+'Axis']);
       if(!f?.fixed)throw Error('Supply fixed S08 axes on this face with angle, two radii and included angle.');
       const layer=f.rows.find(a=>a.name===x.layer.trim());
       if(!layer)throw Error('Depth name does not match the S08 face.');
       const {ri,ro,theta,phi}=f.fixed,at=ValveFit.at(f,x.actual);
       const row=(radius,angle,d)=>[radius*Math.cos(angle*Math.PI/180),radius*Math.sin(angle*Math.PI/180),d,x.gap].join(',');
       const added=[row(ri,phi,layer.bi),row(ro,phi+theta,layer.bo)].join('\n');
       x.ports=[added,x.ports].filter(Boolean).join('\n');
       linked={at,declared:f.declared};
       out.push(['Linked S08',fit.ref,fit[face+'Axis'],fit[face],fit[face+'Obs']],['Derived service circles mm',added]);
     }
     r=J.solve(x);
     if(linked){
       if(!linked.at.fit)r.conflicts.push('S08 port axes do not fit at the minimum ID');
       if(!linked.declared)r.missing.push('S08 exclusions');
       if(x.bore!=null&&x.actual>x.bore)r.missing.push('Confirm the ID reference and tolerances');
     }
   return {x,r,linked};
 }
 function showHardware(x,peer,z,out,save){
   const a=H.assess(x,z),flags=[...a.errors,...H.shared(x,peer||{})];
   out.push(['Study 20 · hardware','One case, no release'],...a.values,['Hardware evidence still needed',...a.open],['Hardware review',...flags]);
   const target=document.getElementById('hardware20');
   if(save||!target)return;
   const guide=[
    ['Fit','Full threads and grip → overlap. The head, tool and washer must clear both valves.'],
    ['Load','Tensile area and proof stress → proof force. The mating thread and plate can govern first.'],
    ['Torque','Finish and lubrication → K range. A wider range reduces the available torque window.']];
   const compact=a.values.map(([label,n,u])=>[eb(label),eb(String(+n.toPrecision(6))),eb(u)]);
   target.innerHTML=
      (flags.length?notice(eb(flags.join(' · ')),true):'')+
      (compact.length?table(['This drawing case','Reference','Units'],compact):table(['Decision','What changes it'],guide))+
      (a.open.length?'<p>Open · '+eb(a.open.join(' · '))+'</p>':'')+
      '<p>Per-kN values are conversion factors. The bearing estimate assumes a flat, supported annulus. No torque or allowable load is assigned.</p>';
 }
 function combined(v,face,fit,peer={}){
   function read(raw,id){
     const x=vars(raw,false,id),s=StaticSeal19.rows(raw);
     // Keep S15 trial settings and effective torque diagnostics out of the load envelope.
     try{
       const {r}=resolve(raw,false,id,fit,[],{...x,err:null,tSet:null});
       if(Material23.bearing(x).conflict)r.conflicts.push('Axial ceiling leaves no plate bearing reserve');
       if(fit?.bores&&x.bore!=null&&!fit.bores.trim().split(/[\s,]+/).map(Number).includes(x.bore))r.missing.push('Bore absent from S08 trial list');
       if(id==='rear'&&x.rod>0&&fit?.rod&&Number(fit.rod)!==x.rod)r.conflicts.push('Check excluded diameter against S08 rod OD');
       return {x,s,r,face:id};
     }catch(e){return {x,s,face:id,error:e.message};}
   }
   const shared=v.path20==='shared'||peer.path20==='shared';
   const z=T.review(read(v,face),shared?read(peer,face==='cap'?'rear':'cap'):null);
   const group=shared?'Shared ties · both faces':(face==='cap'?'Cap':'Rod')+' face only';
   const rows=[],t=z.t;
   if(z.low)rows.push(['Lower preload',z.low.lo,'N',z.low.label+' · '+z.low.reason],
      ['Upper preload',z.high.hi,'N',z.high.label+' · ceiling']);
   if(t){
     if(t.limit!=null)rows.push(['Error must stay below',100*t.limit,'%','Zero width at equality']);
     if(t.width!=null)rows.push(['Lower torque bound',t.lower,'N·m',z.method],['Upper torque bound',t.upper,'N·m',z.method],
       ['Signed width',t.width,'mN·m',t.positive?'Arithmetic only':'No positive margin']);
   }
   return {...z,group,rows};
 }
 function showCombined(z,out,save){
   const target=document.getElementById('torque21');
   out.push(['Study 21 · necessary conditions',z.group,z.status,z.method],...z.rows,
     ...Object.entries(z.calibration||{}).map(([k,n])=>['Calibration · '+z.source,names[k],n]),
     ['Joint conflicts',...z.conflicts],
     ['Outstanding inputs',...z.open],['Other checks',...z.checks],
     ['Face and stage','Minimum N','Maximum N','Lower condition'],...z.ranges.map(r=>[r.label,r.lo,r.hi,r.reason]));
   if(!target||save)return;
   const compact=z.rows.map(([k,n,u,v])=>[k,eb(String(+n.toPrecision(6))),u,eb(v)]);
   target.innerHTML=notice(eb(z.group+' · '+z.status),z.status.startsWith('No ')||!!z.conflicts.length)+
    (z.conflicts.length?notice(eb(z.conflicts.join(' / ')),true):'')+
    (z.source&&z.shared?'<p>Calibration from the '+z.source.toLowerCase()+' record · '+eb(z.method)+'</p>':'')+
    (compact.length?table(['Limit','Value','Unit','Basis'],compact):'')+
    (z.open.length?'<p>'+eb(z.open.join(' · '))+'</p>':'')+
    (z.checks.length?'<details><summary>Outstanding evidence</summary><p>'+eb(z.checks.join(' / '))+'</p></details>':'')+
    (z.shared?'<p>Confirm one service tension per tie, support reactions and local contact in the coupled model.</p>':'')+
    '<p>Bounds require positive margin. No setting is authorised. Check compression, bearing, strength and retention separately.</p>';
 }
 function showMaterials(v,peer,save,out){
   const m=Material23.pair(v,peer),a=m.local,b=a.bearing;
   const values=[['Net plate bending rigidity',a.D,'N·mm'],['Mean bearing at axial ceiling',b.demand,'MPa'],
      ['Mean bearing load limit',b.limit,'N per bolt']];
   if(m.shared)values.push(['Differential expansion',m.free_um,'µm'],['Thermal change only',m.shift_N,'N per tie']);
   const checks=[...a.flags,...m.flags],open=[...a.open,...m.open];
   const cols=['Edge','E needed MPa','Stress MPa','Motion t mm','Stress t mm','Min t mm','Governs'];
   const rows=a.edges.map(r=>[r.edge,r.Emin,r.stress,r.tW,r.tS,r.tMin,r.governs]);
   out.push(['Study 23 · materials',a.grade,m.tube,a.basis],['Peak pressure row',a.event?.name,a.event?.p_kPa,'kPa'],
     ...values,cols,...rows,['Open evidence',...open],['Material conflicts',...checks]);
   const el=document.getElementById('material23');
   if(!el||save)return;
   const num=y=>typeof y==='string'?eb(y):Number.isFinite(y)?String(+y.toPrecision(5)):'—';
   const current=values.filter(r=>Number.isFinite(r[1]));
   el.innerHTML=(checks.length?notice(eb(checks.join(' ')),true):'')+
     (rows.length?'<h3>Pressure only · '+eb(a.event.name)+'</h3>'+table(cols,rows.map(r=>r.map(num)))+
       '<p>At the entered net thickness and Poisson ratio, compare the required modulus and bending stress with the grade data. Minimum thickness requires both limits. Neither ideal support represents the drilled face.</p>':'')+
     (current.length?table(['Property','Value','Unit'],current.map(r=>r.map(num))):'')+
     (m.shift_N!=null?'<p>Uniform heating of a seated stack with equal tie response. Positive change increases tension. No pressure or settlement term is included.</p>':'')+
     (open.length?'<p>Open · '+eb(open.join(' · '))+'</p>':'');
 }
 function refresh(v,demo,face,save,fit,peer){
   const x=vars(v,demo,face),el=document.getElementById('jointResults15');
   const out=[['Study 15',save,face,demo?'Constructed':'Unverified','S09 open · no tightening instruction'],...Object.entries(names).filter(([k])=>Object.hasOwn(x,k)).map(([k,n])=>['Input',n,x[k]])];
   if(!demo){
     showMaterials(v,peer,save,out);
     showCombined(combined(v,face,fit,peer),out,save);
     const s=StaticSeal19.rows(v);
     out.push(['Study 19 · preparation',StaticSeal19.summary(v)]);
     const target=document.getElementById('sealSpec19');
     if(!save&&target)target.innerHTML=
       (s.errors.length?notice(eb(s.errors.join(' ')),true):'')+
       (s.loads.length?table(['Current face · provisional','Force (N)'],s.loads.map(([name,n])=>[eb(name),eb(n.toPrecision(5))])):'')+
       (s.pending.length?'<p>Open · '+eb(s.pending.join(' · '))+'</p>':'')+
       (v.route19?notice('Whole-face forces only. Check local contact before assigning residual clamp per bolt. No torque is set.'):'');
   }
   let r,linked;
   try{({r,linked}=resolve(v,demo,face,fit,out,x));}
   catch(e){
     if(!demo)showHardware(x,peer,null,out,save);
     if(save)return csv('Joint_15_'+face,[...out,['Input error',e.message]]);
     ValvePlots.purge(el);el.innerHTML=notice(e.message,true);return;
   }
   if(!demo&&x.method21==='dial')r.missing=r.missing.filter(t=>t!=='Torque calibration');
   const {rows,pattern:b,packing:g,envelope:z}=r;
   if(!demo)showHardware(x,peer,z,out,save);
   if(!demo&&v.route19==='gasket'){
     r.missing=r.missing.filter(label=>!['Static face seal','Clamp inputs','Torque calibration'].includes(label));
     r.missing.push('Flat gasket load distribution and assembly torque');
   }
   if(!demo&&fit?.bores&&x.bore!=null&&!fit.bores.trim().split(/[\s,]+/).map(Number).includes(x.bore))r.missing.push('Bore absent from S08 trial list');
   if(!demo&&face==='rear'&&x.rod>0&&fit?.rod&&Number(fit.rod)!==x.rod)r.conflicts.push('Check excluded diameter against S08 rod OD');
   const links=rows.map(a=>[eb(a.name),show(a.p),show(a.thrust),show(a.b?.q),show(a.limits?.tMin,5),show(a.limits?.tMax,5),show(width(a.limits))]);
   const discs=rows.filter(a=>a.plate).flatMap(a=>[['Clamped',a.plate.clamped],['Simple',a.plate.simple]].map(([label,u])=>{
     const flag=(x.wLimit!=null&&u.w>x.wLimit)||(x.sLimit!=null&&u.stress>x.sLimit);
     return [eb(a.name),label,um(u.w),show(u.stress),show(u.tW),show(u.tS),flag?'Exceeds':x.wLimit==null||x.sLimit==null?'Open':'Within'];
   }));
   const sites=b?b.stations.map((s,j)=>[s.i,show(s.angle,1),show(s.x),show(s.y),show(s.toolGap),...rows.map(a=>show(a.b.stations[j].signed))]):[];
   const extra=demo?J.sensitivity(face):[];
   if(save){
     out.push(['Open',...r.missing],['Conflicts',...r.conflicts],['Load','p kPa','Thrust N','Total N','Peak sector N','Compression N','Hoop MPa','Min preload N','Max preload N','Min torque N m','Max torque N m','Width mN m']);
     for(const a of rows){
       out.push([a.name,a.p,a.thrust,a.b?.total,a.b?.q,a.b?.compression,a.hoop,a.limits?.fMin,a.limits?.fMax,a.limits?.tMin,a.limits?.tMax,width(a.limits)]);
       if(a.plate)for(const key of ['clamped','simple'])out.push(['Plate',a.name,key,'Centre mm',a.plate[key].w,'Bending MPa',a.plate[key].stress,'tW mm',a.plate[key].tW,'tS mm',a.plate[key].tS]);
     }
     out.push(['Station','Angle deg','x mm','y mm','Tool margin mm',...rows.map(a=>a.name+' sector N')],...sites);
     for(const [label,h] of [['Geometry mm',b],['Seal mm or %',g],['Land mm',r.lands],['Envelope N or N m',z],['Trial N',z?.trial]])
       for(const [k,m] of Object.entries(h||{}))if(typeof m!=='object')out.push([label,k,m]);
     out.push(['Axial proof N',r.proofN]);
     if(extra.length)out.push(['Count','Seat N','Peak N','Combined min preload N','Width mN m','Tool margin mm'],...extra.map(a=>[a.n,a.seat,a.q,a.total,a.width,a.gap]));
     return csv('Joint_15_'+face,out);
   }
   const cards=[['Max sector tension',z?show(z.q,2)+' N':'—'],['Preload per bolt',z?z.preloadWindow?show(z.fMin,1)+' – '+show(z.fMax,1)+' N':'Empty':'—'],
     ['Torque width',width(z)==null?'—':show(width(z))+' mN m'],['Local effective torque',z?.hasTorque?z.window?'Conditional':'Conflict':x.method21==='dial'?'See §6':'Open']];
   const plot=z?.curve?.length>1;
   ValvePlots.purge(el);
   el.innerHTML=`${demo?'':'<h3>One face · service loads only</h3><p>These local limits exclude initial closure and the other end. Use section 6 for the complete group.</p>'}<div class="caseScale">${cards.map(([k,y])=>'<div>'+k+'<b>'+y+'</b></div>').join('')}</div>
   ${linked?notice('Linked S08 depth · '+x.layer+'. Fixed centres checked at '+show(x.actual)+' mm. Service circles now include both ports.'):''}
   ${r.conflicts.length?notice(r.conflicts.join(' · '),true):''}
   ${rows.length?table(['Case','kPa','Thrust N','Peak N','Lower N m','Upper N m','Width mN m'],links):'<p>Enter simultaneous pressure and load rows to start. Geometry and seal checks work independently.</p>'}
   ${z?`<p>Largest separating demand · <b>${eb(z.governing)}</b>. Maximum compressive sector demand ${show(z.compression)} N. Required initial tension ≥ ${show(z.fMin)} N and ≤ ${show(z.fMax)} N per bolt, with positive margin still required.</p>
   ${z.hasTorque?`<p>Effective setting requires a lower bound of ${show(z.tMin,5)} N m and an upper bound of ${show(z.tMax,5)} N m. ${z.window?'Check local motion and tightening repeatability.':'There is no common setting with positive margin.'} ${z.kRatioMax!=null?'Kmax/Kmin must be below '+show(z.kRatioMax,4)+' at this tool error.':''}</p>`:''}
   ${z.trial?notice('Trial effective setting · initial '+show(z.trial.fLo)+' to '+show(z.trial.fHi)+' N. Lower and upper margins '+show(z.trial.seatMargin)+' and '+show(z.trial.boltMargin)+' N.',!z.trial.inside):''}
   ${plot?ValvePlots.host('joint15')+'<p>The dotted line marks the current peak demand. The required minimum must stay below the permitted maximum. All other inputs stay fixed.</p>':''}`:''}
   ${extra.length?`<details><summary>Does increasing the bolt count help?</summary>
     <p>Hold total residual seating demand at 2400 N, then divide it across the stations. Keep the same circle, loads, tool, per-bolt loss, gain and axial capacity. This comparison does not establish equal sharing in the real joint.</p>
     ${table(['Bolts','Seat per bolt N','Peak per bolt N','Total min preload N','Width mN m','Tool to port mm'],extra.map(a=>[a.n,a.seat,show(a.q),show(a.total,1),show(a.width),show(a.gap,2)]))}
     <p>The eight-bolt example has more tightening margin but less valve access and higher total minimum clamp load. Recalculate local bending and barrel deformation for each pattern.</p></details>`:''}
   ${b?`<h3>Circle and access</h3>
    ${table(['PCD limits mm','Inner web mm','Outer web mm','Between holes mm','Pad margin mm','Tool to port mm'],[[show(b.pcdMin)+' – '+show(b.pcdMax),show(b.inside),show(b.outside),show(b.neighbour),show(b.padMargin),show(b.toolGap)]])}
    <p>PCD limits cover the three hole webs only. If the tool must fit between the protected OD and plate rim at the same depth, its radial margin is <b>${show(b.confined)} mm</b>. ${b.confined<0?'Confirm free overhang or revise the access geometry.':''} Tool to neighbouring bearing margin ${show(b.nearPad)} mm.</p>
    <details><summary>Signed sector loads and centres</summary>${table(['Bolt','Angle °','x mm','y mm','Tool mm',...rows.map(a=>eb(a.name)+' N')],sites)}
    <p>Positive loads separate. Negative loads compress. The model assumes equal sector stiffness and a rigid seated plate. After local lift, the force distribution needs a contact model.</p></details>`:''}
   ${discs.length?`<h3>Solid plate references</h3>
    ${table(['Case','Edge','Centre µm','Peak MPa','t by motion mm','t by stress mm','Trial limits'],discs)}
    <p>Thickness / radius = ${show(x.t/x.a)}. Check thin-plate and small-displacement assumptions. Use local relative motion at the ring for the seal check.</p>`:''}
   ${rows.some(a=>a.hoop!=null)?table(['Barrel · signed differential','Inside hoop stress MPa'],rows.map(a=>[eb(a.name),show(a.hoop,4)])):''}
   ${g?`<h3>Static seal allowances</h3>${table(['Opening µm','Closure by squeeze µm','Fill at min depth %','Closure by fill µm','Combined closure µm'],[[um(g.open),um(g.close),show(g.fillPct,2),um(g.fillClose),um(g.jointClose)]])}
    <p>Remaining opening margin ${um(g.openLeft)} µm. Remaining closure margin ${um(x.closure==null?null:(g.jointClose??g.close)-x.closure)} µm. Rectangular fill uses equal circumferences and zero fillets. Recalculate the true conditioned volumes.</p>`:''}
   ${r.lands?'<p>Inner and outer radial lands · '+show(r.lands.inside)+' and '+show(r.lands.outside)+' mm. Verify mating support through all depths.</p>':''}
   ${r.proofN!=null?'<p>Nominal tensile proof force '+show(r.proofN,1)+' N. Use a separately justified design ceiling.</p>':''}
   ${r.missing.length?notice('Open · '+r.missing.join(' · ')):''}
   <p>S09 remains open. Verify proof, shear, threads, fatigue, clamp retention, barrel strain and leakage on the actual assembly. The example gives no test pressure or tightening instruction.</p>`;
   if(plot)ValvePlots.draw('joint15',z.curve,[z.q]);
 }
 // Export references from the active build only. This form never sets a torque.
 function designBrief(build,cap,rear,fit){
   const rows=brief.map(r=>r.slice());
   const parts=[['n','pcd','phi','hole','washer','tool','capacity',...Object.keys(groups[6][2])],[],['ref','kLo','kHi','err',...Object.keys(T.fields)]];
   for(const [j,face] of [cap,rear].entries()){
     rows[0][3+j]+=' · '+build;
     parts.forEach((keys,i)=>{
       if(i===1){
         rows[i+1][3+j]=StaticSeal19.summary(face);
         if(face.route19!=='gasket'&&face.seat?.trim())rows[i+1][3+j]+=' | '+names.seat+' = '+face.seat;
         return;
       }
       const active=vars(face,false,j?'rear':'cap');
       const pieces=keys.filter(k=>Object.hasOwn(active,k)&&face[k]?.trim()&&(k!=='stop20'||face.path20==='blind')).map(k=>names[k]+' = '+face[k]);
       if(i===0&&pieces.length){
          const x=vars(face,false,j?'rear':'cap');
          let z=null;
          try{z=J.solve(x).envelope;}catch{pieces.push('Check joint inputs');}
          const a=H.assess(x,z);
          pieces.push(...a.values.map(([label,value,unit])=>label+' = '+(+value.toPrecision(6))+' '+unit));
          if(a.open.length)pieces.push('Open · '+a.open.join(', '));
          pieces.push(...a.errors,...H.shared(cap,rear));
       }
       if(i===2){
          const z=combined(face,j?'rear':'cap',fit,j?cap:rear);
          pieces.push(z.group,z.status,...z.rows.map(([k,n,u,v])=>k+' = '+(+n.toPrecision(7))+' '+u+' · '+v),...z.open,...z.conflicts,...z.checks);
       }
       rows[i+1][3+j]=pieces.join(' | ');
     });
   }
   return csv('Joint_brief_'+build,rows);
 }
 return {valid,panel,refresh,resolve,combined,designBrief};
}
