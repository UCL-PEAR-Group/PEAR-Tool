/* The motor analysis uses the accepted mechanical commands and one hydraulic
 * route per load case. Never combine the limits of different gear ratios. */
function PumpMotorView({btn,field,select,input,table,fmt,notice,csv,eb}){
 const M=PumpMotor29;
 const keys=Object.keys(M.demo);
 const modes=['test','required'],prefix='motor29_';
 const valid=(k,v)=>typeof v==='string'&&v.length<=180&&(
   k==='set29'?modes.includes(v):
   k.startsWith(prefix)&&keys.includes(k.slice(prefix.length))&&(v===''||
     v.trim()!==''&&Number.isFinite(+v)&&(v>=0||k.startsWith(prefix+'p')&&k!==prefix+'pin')));
 const trial=()=>Object.fromEntries(keys.map(k=>[prefix+k,String(M.demo[k])]));
 function controls(y){
   const entry=(k,name)=>{
     let el=input('env.'+prefix+k,y[prefix+k]??'','Open','number');
     if(k.startsWith('pc')||k.startsWith('pr'))el=el.replace('min="0"','');
     return field(name,el);
   };
   return `<h3>Study 29 · McLennan M66CE-24</h3>
   <div class="row">${field('Check at the selected hydraulic mode',select('env.set29',y.set29||'test',modes,
     ['Test pair','Required rows together'],'Motor evaluation set'))}<span class="push"></span>${btn('export29','Motor · CSV')+btn('fea29','FEA events · CSV')}</div>
   <p>Use one hydraulic mode above. Required rows use the sizing timing. Both motor constants are checked at the same ratio. The disc ratio is motor turns per disc turn. The leadscrew stays direct.</p>
   <details><summary>Motor inputs · matched loads, inertia and electrical bounds</summary>
   <p>Gauge pressures in kPa at the chambers, constant during each move for this comparison. Mode I vents the rear. Moving losses refer to the output shaft and the linear stage. No port loss is added twice.</p>
   <div class="four">${entry('pc','Advance cap')+entry('pr','Advance rod')+entry('pcBack','Return cap')+entry('prBack','Return rod')}</div>
   <div class="three">${entry('mass','Moving mass (kg)')+entry('drag','Sliding drag (N)')+entry('rot','Rotary drag (N m)')+
      entry('limitI','Armature bound ±A')+entry('limitU','Terminal bound ±V')+entry('screwJ','Screw + coupling (kg mm²)')}</div>
   <p>Rotor inertia of 21.4 kg mm² is added once. Blank electrical bounds stay open. The 5 A supply rating cannot set an armature limit.</p>
   <h4>Disc and ideal transmission</h4>
   <div class="four">${entry('ratio','Motor / disc ratio')+entry('blank','Disc mass (kg)')+entry('outer','Outer radius (mm)')+entry('inner','Hole radius (mm)')+
     entry('pin','Pin carrier (kg)')+entry('weight','Counterweight (kg)')+entry('offsetRatio','Weight radius / pin radius')+entry('extraJ','Other output J (kg mm²)')}</div>
   <p>Uniform annulus and two point masses. Inertia changes with the pin setting. Include additional output inertia explicitly. Verify hub clearance and balance separately.</p></details>
   <div id="result29" aria-live="polite"></div>
   <p class="fine">FEA events export the largest absolute thrust, piston acceleration and output torque in each direction at the entered ratio, even for electrical conflicts. Each row is a simultaneous demand for preparation only. Verify all cases before applying loads.</p>
   <details><summary>Motor equations and assumptions</summary>
   ${PumpMotorEquations}
   <p>Use SI units. k is the signed motion arm, σ the direction of plunger motion and g the ideal speed ratio. Jₒ excludes the rotor. The electrical balance uses 7.8 Ω, 5 mH and 10.3 V per 1,000 rpm. RS and McLennan give 0.090 and 0.098 N m/A. Speed and current are signed.</p>
   <p>The test uses 64 intervals per smooth piece, both directions, one-sided jerk at joins and exact acceleration extrema for the screw. It excludes holds, transitions between loads, heating, gearbox losses and bridge behaviour. The results leave the Study 28 kinematic counts unchanged.</p>
   <p>See pump.pdf pp. 80–83, 180, 190, <a href="https://www.mclennan.co.uk/datasheet/1455" target="_blank" rel="noopener">McLennan pp. 2–3</a> and <a href="https://assets.rs-online.com/v1699570667/Datasheets/b1ad4f8336c9928790964b76da0d18ae.pdf" target="_blank" rel="noopener">RS V10751 p. 2</a>.</p></details>`;
 }
 function run(y,list,save,d,basis){
   const view=document.getElementById('result29'),set=y.set29||'test',mode=y.mode25;
   const p=Object.fromEntries(keys.map(k=>[k,y[prefix+k]?.trim()?Number(y[prefix+k]):null]));
   const fea=[M.columns];
   const msg=[],results=[],events=[],rows=[],raw=[['Study 29',save?.name,d?'Synthetic trial':'Entered trial','Smooth moves only','M66CE-24','Motor turns per output turn'],
    ['Scope',set,mode,'Required timing',y.timing28||'all','Test timing',y.split25||'all'],
    ['Conditions',basis],['Motor','R ohm',M.R,'L H',M.L,'Ke V s/rad',M.Ke,'Jrotor kg m²',M.Jm],
    ['Units','mm, s, kg, kg mm², kPa gauge, N, N m, A, V, rad/s, rad/s², L/min, beats/min'],
    ...keys.map(k=>[k,p[k]])];
   if(!['I','II','III'].includes(mode)){view.innerHTML=notice('Choose one hydraulic mode under Test a pair for a matched motor comparison.');return;}
   for(const {t,req} of list){
     const kind=t.law.kind,label=t.law.screw?'Screw':'Disc',D=t.base.D;
     const source=set==='required'?t.requirements.rows:req.flatMap(e=>e.rows);
     const duties=source.filter(e=>e.mode===mode).map(e=>({...e,D,rod:t.inputs.rod,b:t.law.b}));
     if(!duties.length||duties.some(e=>e.why)){msg.push(label+' '+D+' mm · '+(duties.find(e=>e.why)?.why||'No matching rows'));continue;}
     try{
       const z=M.screen(kind,duties,p),[rs,mc]=z.cases;
       const status=z.blocked?'Outside':z.open?'Open':'Inside';
       const gear=z.conflict?'None':z.open?'Open':t.law.screw?'1 only':fmt(z.lo,3)+'–'+(Number.isFinite(z.hi)?fmt(z.hi,3):'∞');
       results.push([fmt(D),label,fmt(z.g,2),fmt(rs.M,4),fmt(rs.I,3)+' / '+fmt(mc.I,3),
         fmt(rs.U,2)+' / '+fmt(mc.U,2),'<span class="pill '+(z.blocked?'bad':'')+'">'+status+'</span>',gear]);
       rows.push([fmt(D),label,fmt(z.maxJ,2),fmt(z.best?.ratio,3),fmt(z.best?.current,3),fmt(rs.rpm,1),eb(rs.Iat.name)]);
       if(save){
         if(save.fea)M.exportCases(fea,z,d?'demo':'trial');
         raw.push(['Result',D,label,'Trial g',z.g,'Peak output inertia kg mm²',z.maxJ,'Range',gear,'Status',status,
           'Ratio conflict',z.conflict,'Best g',z.best?.ratio,'Min peak A',z.best?.current]);
         for(const e of duties)raw.push(['Duty',D,label,e.mode,'Rod mm',e.rod,'Q',e.q,'H',e.h,'s',e.s,'S mm',e.S,'Disc b',e.b,'t1 s',e.t1,'t2 s',e.t2]);
         for(const c of z.cases)for(const key of ['I','U','rpm']){
           const e=c[key+'at'];
           events.push([D,label,c.Kt,key,e.name,e.u,e.ramp,e.z,e.v,e.a,e.hyd,e.force,e.arm,e.omega,e.alpha,e.rpm,e.M,e.I,e.di,e.U,e.P,e.terminal]);
         }
       }
     }catch(e){msg.push(label+' '+D+' mm · '+e.message);}
   }
   const warnings=[...new Set(msg)];
   view.innerHTML=(d?notice('Illustration only. Study 13 loads and bounds are applied to both drives. Disc mass and balance are trial assumptions. No current setting is authorised.'):'')+
     (results.length?table(['ID mm','Drive','Ratio','Peak N m','A · RS / McL','V · RS / McL','Trial','Common g'],results)+
       '<p>Peak magnitudes at the entered ratio. Torque is electromagnetic. Inside means only that the sampled moving states meet the two electrical bounds. Common g requires both motor cases to share a fixed ratio for this set.</p>'+
       '<details><summary>Minimum peak current and governing case</summary>'+
       table(['ID mm','Drive','Max Jₒ kg mm²','Best g','Min peak A','Trial rpm','Trial current case Q / H'],rows)+
       '<p>Best g minimises the larger peak current subject to any entered terminal bound. Compare the resulting demand with the current bound. A dash means no finite optimum or a voltage conflict. Trial rpm and the current case refer to the entered ratio.</p></details>':
       notice('No motor result. Check mechanical conflicts above, the selected route and motor inputs.',true))+
     (warnings.length?notice(warnings.join(' / '),true):'');
   if(save?.fea&&fea.length>1)csv('FEA_Events_29_'+save.name,fea);
   else if(save&&!save.fea&&results.length)csv('Motor_29_'+save.name,raw.concat([['Warnings',...warnings],['ID','Drive','Kt N m/A','Peak','Duty and phase','Move fraction elapsed','Ramp branch','z from BDC mm','v mm/s','a mm/s²','Fh N','F N','Arm m/rad','Output rad/s','Output rad/s²','Motor rpm','Motor N m','A','A/s','V','Electromagnetic W','Terminal W']],events));
 }
 return {valid,controls,run,trial};
}
