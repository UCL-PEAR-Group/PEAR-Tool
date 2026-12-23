/* Study 18 uses one free cylinder, then a hypothetical symmetric stack.
 * Never pool unequal chambers or auto-approve a drawing from a reference. */
function ValveStackView({eb,btn,field,input,table,fmt,notice,csv}){
 const F=ValveStack18;
 const stack={L:'Tube length (mm)',E:'Tube E (MPa)',nu:'Tube Poisson ratio',alpha:'Tube α (µm/m K)',plateSum:'Total plate grip (mm)',alphaPlate:'Plate α (µm/m K)',Et:'Tie E (MPa)',At:'Area per tie (mm²)',alphaTie:'Tie α (µm/m K)',dt:'Common rise (K)',pressure:'Bore pressure (kPa)',base:'Initial total tension (N)',loss:'Common set (µm)',ring:'One ring reaction (N)',moment:'Moment per end (N m)',extra:'Extra compliance (µm/kN)'};
 const local={D:'Loaded bore Ø (mm)',land:'Plunger land Ø (mm)',root:'Groove root Ø (mm)',cLo:'Min effective section (mm)',cHi:'Max effective section (mm)',form:'Residual radial bound (µm)',dx1:'Station 1 · x offset (µm)',dy1:'Station 1 · y offset (µm)',span:'Plane spacing (mm)',dx2:'Station 2 · x offset (µm)',dy2:'Station 2 · y offset (µm)'};
 const link={bore:'Bore ID',od:'Tube OD',seal:'Pressure Ø',width:'Groove width',gOD:'Groove OD',capacity:'Ceiling per tie (N)'};
 const key=k=>'bar18_'+k;
 const valid=(k,v)=>typeof v==='string'&&v.length<=380&&(k==='ref18'||
   k.startsWith('bar18_')&&Object.hasOwn({...stack,...local},k.slice(6))&&(v===''||v.trim()!==''&&Number.isFinite(+v)));
 const controls=(fields,v)=>Object.entries(fields).map(([k,label])=>field(label,
   input('joint.'+key(k),v[key(k)]||'',label,'number').replace('min="0"',''))).join('');
 function panel(v,demo,face){
   return `<div class="row"><h3>Cylinder &amp; FEA · S09</h3><span class="push"></span>${btn('back15','← Joint inputs')+btn('bend17','Plate bending')+btn('demo15',demo?'Return to my data':'Worked example',demo)+btn('export15','Results · CSV')}</div>
   <div class="row">${btn('cap15','Cap record',face==='cap')+btn('rear15','Rod record',face==='rear')}<span class="fine">Each record defines a separate symmetric comparison.</span></div>
   ${notice('Use the free tube to verify the solver. The held stack compares equal end loads on a closed cylinder. It excludes rod thrust, differential chamber pressures and mounts.')}
   ${demo?notice('Illustrative inputs · 20 to 37 °C, 40 kPa gauge, 3,000 N initial total. The 900 N ceiling is a trial value. No hardware rating or measured relaxation is implied.'):
   `<details ${v.route19==='gasket'?'hidden':'open'}><summary>1 · Uniformly heated stack</summary>
   <p>Use Joint for bore, tube OD, pressure diameter, groove OD and width in mm and per-tie ceiling in N. Enter tube and tie properties here. All ties act in parallel. Extra compliance applies to the complete tie path.</p>
   ${field('Drawing, temperature, material and load basis',input('joint.ref18',v.ref18||'','Stack reference'))}
   <div class="three">${controls(stack,v)}</div></details>
   <details><summary>2 · Loaded seal and alignment inputs</summary>
   <p>Supply dimensions from one loaded state common to two ring stations. Include thermal growth once. Offsets are plunger centre minus bore centre. Form bounds exclude offset. Leave blank for incomplete evidence.</p>
   <div class="three">${controls(local,v)}</div></details>`}
   <div id="stackResults18"></div>`;
 }
 function refresh(v,demo,face,save){
   const el=document.getElementById('stackResults18'),J=demo?ValveJoint.demo(face):v;
   const out=[['Study 18',face,save,demo?'Trial':'Unverified',demo?'Constructed':v.ref18]];
   const num=s=>s==null||!String(s).trim()?null:Number(s);
   const from=(fields,data)=>Object.fromEntries(Object.entries(fields).map(([k,label])=>{
     const n=demo?data?.[k]:num(v[key(k)]);out.push([label,n]);return [k,n];
   }));
   const isSheet=!demo&&v.route19==='gasket';
   const x=isSheet?{}:from(stack,F.demo),messages=[];
   if(!isSheet)for(const [k,label] of Object.entries(link)){
      x[k]=num(J[k]);out.push(['Joint',label,x[k]]);
   }
   if(!demo&&!v.ref18?.trim())messages.push('Record the reference and uncertainty basis.');
   ValvePlots.purge(el);
   let z,body='';
   const f=(n,t=1)=>fmt(n,t);
   try{
     if(isSheet)throw Error('Flat gasket selected. The held stack needs an O-ring and lands. The independent tube and plunger checks remain available.');
     z=F.compare(x);
     const [a,b]=z.layouts;
     out.push(['Moment allowance N',z.m,'Free mismatch µm',1000*b.mismatch],
       ['Count','Equivalent k N/mm','Initial lower N','Initial upper N','Cold-pressure set at first unload µm','Temperature rise to ceiling K']);
     for(const d of z.layouts)out.push([d.n,d.k,d.lo,d.hi,d.threshold,d.limit]);
     out.push(['Ties','Case','p kPa','Rise K','Set µm','Tie total N','Mean N/tie','Wall compression N','Face reaction N','Land reserve N','Ceiling reserve N','Bore change µm','Length change µm','Screen']);
     const result=r=>!r.seated?'Contact model ends':r.permitted?'Inside trial limits':'Above ceiling';
     for(const d of z.layouts)for(const r of d.rows)out.push([d.n,r.id,r.pk,r.theta,r.set,r.T,r.each,r.C,r.Q,r.margin,r.upper,
       r.response?1000*r.response.dD:null,r.response?1000*r.response.dL:null,result(r)]);
     body+=`<h3>Does one initial tension cover every case?</h3>
     ${table(['Ties','Stiffness N/µm','Lower N','Upper N','Overlap','Set to unload µm'],z.layouts.map(d=>[d.n,f(d.k/1000,2),f(d.lo),f(d.hi),d.lo<d.hi?'Open interval':'None',f(d.threshold,2)]))}
     <p>The bounds apply to total initial tension. Set to unload uses the entered initial force at cold pressure. Non-positive means no reserve. Growth mismatch at the warm end is ${f(1000*b.mismatch,2)} µm.</p>
     ${ValvePlots.host('held18')}
     <p>Before settlement, with equal tension and constant stiffness. Beyond loss of contact or a ceiling, a continuation only flags a conflict.</p>
     ${z.layouts.map(d=>`<details ${d.n===8?'open':''}><summary>${d.n} ties · separate load cases</summary>
     ${table(['Case','N/tie','Wall N','Land reserve N','ΔID µm','Check'],d.rows.map(r=>[r.id,f(r.each),f(r.C),f(r.margin),r.seated?f(r.response.dD*1000,2):'—',result(r)]))}
     </details>`).join('')}
     <p>The moment allowance is ${f(z.m,2)} N. Set is a prescribed shortening sensitivity. No elapsed time or creep coefficient is inferred. Each case assumes a seated start.</p>`;
     if(z.layouts.some(d=>d.headroom<=0))messages.push('The entered initial load conflicts with at least one trial case. No torque or pressure release.');
   }catch(e){messages.push(e.message);}
   const y=from(local,{D:76.01414663855,root:70,land:75.9,cLo:3.53,cHi:3.53,form:0,dx1:0,dy1:0,dx2:15,dy2:0,span:16});
   if(Object.values(y).some(t=>t!=null)){
     try{
       const q=F.alignment(y);
       out.push(['Relative offset slope mrad',q.tilt],['Station','Offset µm','Min clearance µm','Max gap µm','Squeeze low %','Squeeze high %']);
       q.rows.forEach((r,i)=>out.push([i+1,r.e,1000*r.clear,1000*r.gap,r.lo,r.hi]));
       body+=`<h3>Two ring stations · loaded dimensions</h3><p>Relative centreline slope ${f(q.tilt,4)} mrad. ${demo?'Cold eight-tie trial with a 15 µm shift over 16 mm.':'This calculation uses the supplied loaded sizes directly.'}</p>
       ${table(['Station','Offset µm','Min clearance µm','Max gap µm','Min squeeze %','Max squeeze %'],q.rows.map((r,i)=>[i+1,f(r.e),f(1000*r.clear,2),f(1000*r.gap,2),f(r.lo,2),f(r.hi,2)]))}
       <p>Measure breakaway and running drag with the conditioned seals. Friction remains open.</p>`;
       if(q.rows.some(r=>r.clear<=0||r.lo<=0))messages.push('Check land interference or loss of squeeze.');
     }catch(e){messages.push(e.message);}
   }
   const refs=F.reference();
   out.push(['Fixed verification cases independent of entered stack'],['Case','Wall N','p MPa','Rise K','U1 inner mm','U1 outer mm','U2 top mm','RF2 N']);
   for(const r of refs)out.push([r.id,r.C,r.p,r.dt,r.inner.u,r.outer.u,r.dL,r.C]);
   if(save)return csv('Cylinder_18_'+face,[...out,...messages.map(m=>['Review',m])]);
   el.innerHTML=messages.map(t=>notice(t,true)).join('')+body+`<h3>Free cylinder · fixed Abaqus targets</h3>
   <p>Ø76/96 × 100 mm, E = 3,000 MPa, ν = 0.35, α = 70 µm/(m K). These analytical targets always use the original benchmark dimensions.</p>
   ${table(['Case','Wall N','Bore kPa','Rise K','ΔID µm','ΔL µm'],refs.map(r=>[r.id,r.C,1000*r.p,r.dt,f(1000*r.dD,3),f(1000*r.dL,3)]))}
   <p>Compare twice U1 at INNER_MID with ΔID and U2 at TOP_MID with ΔL. Use the 4, 8 and 16 element radial meshes. Verify separate loads before checking X = A + P + T.</p>
   ${demo?`<details><summary>Worked assumptions</summary>${table(['Input','Trial'],[...Object.entries({...stack,...link}).map(([k,b])=>[b,x[k]]),...Object.entries(local).map(([k,b])=>[b,f(y[k],5)])])}</details>`:''}
   ${notice('No FE results are imported into this view. Check actual preload, barrel form, rod alignment and leakage independently.')}`;
   if(z)ValvePlots.draw('held18',z.curve);
 }
 return {valid,panel,refresh};
}
