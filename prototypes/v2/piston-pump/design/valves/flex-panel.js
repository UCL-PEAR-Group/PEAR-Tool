/* One geometry per face and build. Joint provides the common dimensions.
 * Reference q is a comparison load and never reads the joint preload field. */
function ValveFlexView({eb,btn,field,input,table,fmt,notice,csv}){
 const F=ValveFlex17;
 const own={t:'Stock (mm)',thick:'Thicker stock (mm)',gDepth:'Groove cut (mm)',inner:'Inner strip r (mm)',outer:'Outer strip r (mm)',k:'Shear factor',
    portR:'Port radius (mm)',portDeg:'Port angle (°)',hole:'Valve bore Ø (mm)',recess:'Recess Ø (mm)',cut:'Recess cut (mm)',boss:'Boss Ø (mm)',rise:'Boss height (mm)'};
 const join={E:'E (MPa)',nu:'Poisson ratio',phi:'Bolt start (°)',pcd:'PCD (mm)',hole:'Bolt hole Ø (mm)',plate:'Plate OD (mm)',bore:'Bore (mm)',od:'Tube OD (mm)',gOD:'Groove OD (mm)',width:'Groove width (mm)'};
 const key=k=>k+'17';
 const keys=new Set([...Object.keys(own).map(key),'ref17']);
 const valid=(k,v)=>keys.has(k)&&typeof v==='string'&&v.length<=380&&
   (k==='ref17'||v===''||v.trim()!==''&&Number.isFinite(+v));
 const num=s=>s==null||!String(s).trim()?null:Number(s);
 function panel(v,demo,face){
   const form=Object.entries(own).map(([k,label])=>field(label,
      input('joint.'+key(k),v[key(k)]||'',label,'number').replace('min="0"',''))).join('');
   return `<div class="row"><h3>Plate bending · S09</h3><span class="push"></span>${btn('back15','← Joint inputs')+btn('seat16','Seal uniformity')+btn('held18','Cylinder &amp; FEA')+btn('demo15',demo?'Return to my data':'Worked example',demo)+btn('export15','Results · CSV')}</div>
    <div class="row">${btn('cap15','Cap face',face==='cap')+btn('rear15','Rod face',face==='rear')}<span class="fine">Local exterior view · two diametrically opposite ports</span></div>
    ${demo?notice('Worked geometry · 8 and 10 mm stock, Ø16 through, Ø22 × 3 recess, Ø28 × 2 integral boss. This example uses identical strips on both faces. Rod gland effects remain open.'):
    `<details open><summary>1 · Machined geometry and strip model</summary>
    <p>Use the Joint page for material, groove width and OD, bore, barrel, bolt circle, starting angle and plate dimensions. Use the actual machined diameters here. The two opposed ports must share one radius and size.</p>
    ${field('Drawing, dimensions, material and strip basis',input('joint.ref17',v.ref17||'','Drawing and modelling basis'))}
    <div class="three">${form}</div><p>Take all angles anticlockwise from +x. The inner strip edge must clear the rod gland. Enter the groove cut independently of seated height. Keep stock thickness separate from the net disc thickness under Joint.</p></details>`}
    <div id="flexResults17"></div>`;
 }
 function refresh(v,demo,face,save,fit){
   if(!demo&&v.route19==='gasket'){
     const message='This reference needs an O-ring groove and two lands. Flat gasket selected. Use Joint → Static seal.';
     if(save)return csv('Gasket_review_'+face,[['Plate bending',face,message]]);
     const node=document.getElementById('flexResults17');
     ValvePlots.purge(node);node.innerHTML=notice(message,true);
     return;
   }
   const el=document.getElementById('flexResults17');
   const out=[['Study 17 · S09',save,face,demo?'Constructed example':'Trial only','No hardware release'],
     ['Load N/mm',1,'Measure','Largest mean across pitches in µm'],['Basis',demo?'Constructed':v.ref17],['Joint',demo?'Study 15':v.ref]];
   ValvePlots.purge(el);
   const j=demo?ValveJoint.demo(face):v,x={},missing=[],warn=[];
   for(const [k,b] of Object.entries(join)){
     const n=num(j[k]);out.push(['Joint',b,n]);
     if(n==null)missing.push(b);
     x[k==='hole'?'boltHole':k]=n;
   }
   x.gOuter=x.gOD/2;x.gInner=x.gOuter-x.width;
   delete x.width;delete x.gOD;
   for(const [k,b] of Object.entries(own)){
     x[k]=demo?F.demo[k]:num(v[key(k)]);out.push(['Section',b,x[k]]);
     if(x[k]==null)missing.push(b);
   }
   const finish=()=>csv('Plate_bending_17_'+face,out);
   if(!demo&&!v.ref17?.trim())warn.push('Record the drawing, material and strip basis.');
   let z;
   try{
     if(missing.length)throw Error('Still needed · '+missing.join(', '));
     z=F.compare(x);
   }catch(e){
     out.push(['Unresolved',e.message]);
     if(save)return finish();
     el.innerHTML=notice(e.message,true);return;
   }
   if(face==='rear'){
     if(num(j.rod)>2*x.inner)warn.push('The excluded rod extends into the comparison strip. Revise the inner radius.');
     warn.push('Check the full gland and its removal path separately. This model omits the central gland.');
   }
   if(!demo){
     const source=fit?.[face+'Axis'];
     if(source){
       const a=source.split(',').map(Number);
       const mod=(v,n)=>Math.abs(v-n*Math.round(v/n));
       if(a.length!==4||!a.every(Number.isFinite)||Math.abs(x.portR-a[1])>1e-6||
         Math.abs(x.portR-a[2])>1e-6||mod(a[0]-x.portDeg,180)>1e-6||mod(a[3]-180,360)>1e-6)
         warn.push('Check the S08 port axes. This comparison assumes equal, opposed ports at the entered centres.');
       out.push(['S08 axes',source]);
     }else warn.push('Verify the centre positions against the S08 drawing.');
   }
   if(z.bossGap<=0)warn.push('The dry boss projects over the groove. Check the local load path.');
   const columns=['Section','Bolts','Free µm','Change','Restrained µm','Change'];
   const pct=a=>(a.ratio>1?'+':'')+fmt(100*(a.ratio-1),1)+'%';
   const shown=z.rows.filter(a=>a.key!=='narrow').map(a=>[a.label,a.n,fmt(a.pinned.mean,4),pct(a.pinned),fmt(a.fixed.mean,4),pct(a.fixed)]);
   const controls=z.rows.filter(a=>a.key==='narrow');
   const sectionRows=z.rows.filter(a=>a.n===6&&a.key!=='narrow').map(a=>[a.label,fmt(a.A),fmt(a.z),fmt(a.I,1),fmt(a.Z,1)]);
   const match=q=>q==null?'outside interval':fmt(q,2)+' mm';
   out.push(['Recess to bore edge mm',z.landGap,'Recess to groove mm',z.grooveGap,'Boss projection to groove mm',z.bossGap],
    ['Matching stock mm','Free',z.equivalent.pinned,'Restrained',z.equivalent.fixed],
    ['Reference radius mm',z.r,'Comparison force N',z.ringLoad,'Both bosses cm³',z.bossVolume],
    ['Section','Bolts','Pitch','Start deg','End deg','Length mm','Free µm','Free shear µm','Restrained µm','Restrained shear µm','Left moment N mm','Right moment N mm']);
   for(const a of z.rows)for(const s of a.rows)out.push([a.label,a.n,a.rows.indexOf(s)+1,s.start,s.end,a.L,s.pinned.mean,s.pinned.shear,s.fixed.mean,s.fixed.shear,s.fixed.left,s.fixed.right]);
   out.push(['Section','A mm²','Centroid mm','I mm⁴','Z mm³'],...sectionRows,
    ['6 bolt angle deg','Free µm','Restrained µm'],...z.rotation.map(v=>[v.phi,v.pinned.mean,v.fixed.mean]),
    ['Local angle deg','Through I mm⁴','Recessed I mm⁴','Thicker I mm⁴','Boss I mm⁴'],...z.curve,...warn.map(t=>['Review',t]));
   if(save)return finish();
   el.innerHTML=`${warn.map(t=>notice(t,true)).join('')}
    <h3>Largest mean deflection between adjacent screws</h3>
    <p>Compare free and restrained end rotations under the same 1 N/mm line load. Each change uses six bolts and recessed ${fmt(x.t,2)} mm stock as its reference. Negative change means less bending and shear movement.</p>
    ${table(columns,shown)}
    <p>To match eight bolts at ${fmt(x.t,2)} mm, the equivalent six-bolt stock is ${match(z.equivalent.pinned)} with free rotation and ${match(z.equivalent.fixed)} with restrained rotation. Search limited to the original stock through twice that thickness.</p>
    ${notice('These pitch averages compare flexibility only. They cannot be applied to the seal limits or interpreted as required stock thickness.')}
    <h3>Net section through the valves</h3>
    ${ValvePlots.host('flex17')}
    ${table(['Section at port','Area mm²','Centroid mm','I mm⁴','Z mm³'],sectionRows)}
    <p>I controls bending stiffness for a fixed modulus. At a given moment, nominal extreme stress varies as 1/Z. The centroid is measured from the wet face. Notch stresses are excluded.</p>
    <p>The recess ends ${fmt(z.landGap)} mm before the bore edge and ${fmt(z.grooveGap)} mm before the groove. The two bosses add ${fmt(z.bossVolume,3)} cm³. Recheck tool access with the larger diameter and new height.</p>
    <h3>Sensitivity to the first screw angle</h3>
    ${table(['Six · recessed','Free µm','Restrained µm'],z.rotation.map(a=>[fmt(a.phi,1)+'°',fmt(a.pinned.mean,4),fmt(a.fixed.mean,4)]))}
    <p>These local rotations do not move the saved screws. Recheck common axes and tool clearance on both ends in Seal uniformity.</p>
    <details><summary>Assumptions and narrow strip comparison</summary>
    ${table(['Bearing band only','Free µm','Restrained µm'],controls.map(a=>[a.n+' bolts',fmt(a.pinned.mean,4),fmt(a.fixed.mean,4)]))}
    <p>The narrow strip keeps the groove and omits all valve and boss features. The wide strip assumes the ligaments bend together. Neither includes radial prying, discrete bearing, preload, barrel distortion or a rod gland.</p>
    ${table(['Model input','Value'],[...Object.entries(own).map(([k,b])=>[b,fmt(x[k],4)]),...Object.entries(join).map(([k,b])=>[b,fmt(num(j[k]),4)])])}</details>
    ${notice('S09 remains open. Verify bolt tensions, local surface movement and leakage at each end.') }`;
   ValvePlots.draw('flex17',z.curve);
 }
 return {panel,refresh,valid};
}
