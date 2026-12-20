/* Study 13 · numerical fields belong to one configuration and one occurrence.
   Common inputs are shared within that case. Keep the worked example isolated. */
function ValveDriveView({eb,btn,field,select,input,table,fmt,notice,csv}){
 const D=ValveDrive,known=Number.isFinite;
 const shared={ref:'Source, run, geometry, friction and motor revision',J:'Rotary inertia (kg mm²)',Kt:'Torque constant (N m/A)',
   Ke:'Back EMF (V s/rad)',R:'Winding R (Ω)',L:'Inductance (mH)',alt:'Second ID (mm)'};
 const local={pct:'Elapsed move (%)',pc:'Cap gauge (kPa)',pr:'Rear gauge (kPa)',dc:'Cap port drop (kPa)',dr:'Rear port drop (kPa)',
   line:'Transfer line loss (kPa)',wet:'Plunger drag (N)',gland:'Rod gland (N)',guide:'All guide drag (N)',
   rot:'Rotary losses (N m)',rate:'Load torque rate (N m/s)',lo:'Min armature (A)',hi:'Max armature (A)',
   umin:'Min terminal (V)',umax:'Max terminal (V)',Bp:'Advance threshold (N)',Bm:'Return threshold (N)',hold:'Stationary current (A)',
   rail:'Supply (V)',bridge:'Bridge input (A)',valve:'Valve inputs (A)',other:'Other loads (A)'};
 const signed=['pc','pr','line','rate','lo','hi','umin','umax','hold','bridge'];
 const scope=k=>Object.prototype.hasOwnProperty.call(shared,k)?-1:Object.prototype.hasOwnProperty.call(local,k)?1:null;
 const keyFor=(k,n)=>scope(k)===-1?-1:n;
 const labels={...shared,...local};
 const units={Ac:'mm²',Ar:'mm²',travel:'mm',k:'m/rad',s:'sign',v:'m/s',w:'rad/s',rpm:'rev/min',speed:'rev/min',
   ms:'ms',T:'s',u:'fraction',room:'mm',acc:'m/s²',jerk:'m/s³',hyd:'N',pressureTorque:'N m',
   minHold:'N m',maxHold:'N m',minI:'A',maxI:'A',Fv:'N',base:'N',slide:'N',thrust:'N',Jeq:'kg m²',
   inert:'N m',loss:'N m',torque:'N m',power:'W',current:'A',iMargin:'A',hydLo:'N',hydHi:'N',
   lower:'N',upper:'N',budget:'N',dcMax:'kPa',drMax:'kPa',series:'kPa',seriesLo:'kPa',seriesHi:'kPa',
   di:'A/s',voltage:'V',uMargin:'V',electric:'W',total:'A',watts:'W',head:'A',maxWatts:'W',
   D:'mm',lead:'mm/rev',mass:'kg',q:'L/min',h:'beats/min',length:'mm',thick:'mm',gB:'mm',gT:'mm'};
 const named=k=>units[k]?k+' ('+units[k]+')':k;
 const show=(v,d=3)=>!known(v)?'—':v!==0&&Math.abs(v)<.5*10**(-d)?v.toExponential(2):fmt(v,d);
 const events=D.names.map((_,i)=>i);
 const panelId=id=>document.getElementById(id);
 function validate(k,v,n){
   if(!Object.prototype.hasOwnProperty.call(labels,k)||n!==keyFor(k,n)||typeof v!=='string'||v.length>380)return false;
   return k==='ref'||v===''||v.trim()!==''&&known(+v)&&(signed.includes(k)||+v>=0);
 }
 const raw=(log,n)=>log.find(r=>r.n===n)||{};
 function values(log,n,demo){
   if(demo)return n<0?{...D.example,alt:80}:D.trial(n);
   const r=raw(log,n),v={};
   for(const k of Object.keys(n<0?shared:local))
     if(r[k]!=null&&r[k]!=='')v[k]=k==='ref'?r[k]:Number(r[k]);
   return v;
 }
 function panel(state,log,n,demo){
   const a=demo?D.sample:state,s=D.signs[n],tr=a.mode===2&&s<0;
   const box=k=>{
     const value=demo?values(log,keyFor(k,n),demo)[k]:raw(log,keyFor(k,n))[k];
     let el=input('drv.'+k,value??'',labels[k],k==='ref'?'text':'number');
     if(signed.includes(k))el=el.replace('min="0"','');
     return field(labels[k],demo?el.replace('<input','<input readonly'):el);
   };
   const area=(keys,style='three')=>'<div class="'+style+'">'+keys.map(box).join('')+'</div>';
   const shift=field('Event within the mechanical period',select('event13',n,events,D.names));
   const top=`<div class="row"><h3>Drive load · S07</h3><span class="push"></span>
     ${btn('page2','← Port duty',false,'link')+btn('demo13',demo?'Return to my data':'Worked example',demo)+btn('export13','Events · CSV')}</div>`;
   const context=demo?notice('Read-only example · Mode II, 7 L/min, 70 beats/min, 40% ejection. The forces, electrical data and limits are illustrative. The pump settings and saved records stay unchanged.'):
     notice('Use the spreadsheet for ID, rod ratio, lead and moving mass. Enter event pressures and drag here. The constant pressures and sliding force in the spreadsheet remain separate.');
   if(!known(a.D)||a.gear!==1)return top+context+notice(!known(a.D)?'Set cylinder ID in Spreadsheet → Inputs, or open the worked example.':'The direct-drive model needs a 1:1 coupling. Leave geared drives open.',true);
   const b=D.motion(a,1);
   const header=`<div class="caseScale">${[['Cylinder ID',show(a.D,2)+' mm'],['Rod OD',show(a.b*a.D,2)+' mm'],['Screw lead',show(a.lead,2)+' mm/rev'],['Translating mass',show(a.mass)+' kg']].map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('')}</div>`;
   return top+context+header+
    `<p>Travel ${show(b.travel)} mm · Peak screw speed ${show(b.speed,1)} rev/min · Centred stroke remaining ${show(b.room)} mm. Blank dimensions leave travel clearance open.</p>`+
    (b.room<0?notice('Insufficient centred travel. Resolve the end clearances before selecting this bore.',true):'')+
    (a.mode===2?notice('Transfer inventory and make-up remain open. On return, specify the actual cap pressure and the line contribution between the two valves. Do not reuse a parallel loss sum.',true):'')+
    `<details id="bore13" ${demo?'open':''}><summary>Compare bores at the same rod OD</summary>${a.mode===1?
       '<p>Hold the two delivery ratios and the rod fixed. Assume equal, constant effective valve areas and quasi-steady quadratic losses. The force ratio covers the valve contribution alone. The chart spans trial IDs around this case.</p>'+
       box('alt')+'<div id="compare13"></div><div class="twocol">'+ValvePlots.host('duty13')+ValvePlots.host('force13')+'</div>':
       '<p>The paired comparison applies to Mode II. Select the worked example for the 60 to 80 mm change.</p>'}</details>
    <h3>Common drive inputs</h3>${box('ref')}
    ${area(['J','Kt','Ke','R','L'])}
    <p>Include the rotor, screw and coupling once. Keep the two M66 catalogue torque constants separate. Save a study before changing the common assumptions. The example uses the F2.532 reference and RS sensitivity case.</p>
    ${shift}<div id="timing13"></div>
    ${n>=8?box('pct'):''}
    <p>Use simultaneous chamber pressures relative to the exposed rod. Positive travel is towards the cap. ${a.mode===0?'The rear is assumed vented.':''}</p>
    ${area(a.mode===0?['pc']:['pc','pr'],'twocol')}
    ${s?`<p>Optional pressure partition for confirmed conducting ports. These drops are already included in the chamber pressures. ${tr?'Use the signed line contribution excluding both valves.':'Enter positive forward losses only.'}</p>
       ${area(tr?['line']:a.mode===0?['dc']:['dc','dr'],'twocol')}
       <h3>Losses at this instant</h3>
       <p>Use non-negative sliding and rotary magnitudes. Enter the signed rate of pressure plus loss torque, excluding inertia, for smooth intervals. Leave unknowns blank.</p>
       ${area(['wet','gland','guide','rot','rate'])}
       <h3>Available motor limits</h3>
       <p>Enter signed limits at this speed, temperature and duty. Include driver and braking restrictions. These are motor-terminal values.</p>
       ${area(['lo','hi','umin','umax'],'twocol')}`:
       '<p>Use a genuine stationary test after the named move. A reversal instant is insufficient. Enter two positive breakaway magnitudes referred to the rod, including all static losses once.</p>'+area(['Bp','Bm','hold'])}
    <div id="result13" aria-live="polite"></div>
    <details ${demo?'open':''}><summary>Single supply · simultaneous input currents</summary>
    <p>Enter the bridge input, combined powered-valve inputs and all other currents on this one rail at the same instant. Include start-up separately. Enter zero for a confirmed absent load. Use the actual voltage and verify total current at the supply.</p>
    ${area(['rail','bridge','valve','other'],'twocol')}<div id="rail13"></div></details>
    <h3>Compare recorded instants</h3><div id="summary13"></div>
    ${notice('These are point calculations. Check the whole cycle, travel, screw limits, braking, heating, faults and measurement uncertainty before releasing a build. Attachment torque is a separate joint calculation.')}`;
 }
 function draw(state,demo){
   const a=demo?D.sample:state,el=panelId('bore13');
   if(!el||a.mode!==1)return;
   const plot=()=>{
     if(!el.open||!el.isConnected)return;
     const low=Math.max(5/6,a.b+(1-a.b)*.05);
     const p=Array.from({length:401},(_,i)=>D.compare(a,a.D*(low+(1.5-low)*i/400)));
     ValvePlots.draw('duty13',p.map(r=>[r.D,r.cap,r.rear]),[a.D]);
     ValvePlots.draw('force13',p.map(r=>[r.D,r.ratio]),[a.D]);
   };
   el.ontoggle=()=>{if(el.open&&!panelId('plot-duty13')?.plotTask)plot();};plot();
 }
 function refresh(state,log,n,demo,save){
   const a=demo?D.sample:state,c=values(log,-1,demo);
   const ev=i=>values(log,i,demo),model=i=>D.solve(a,c,ev(i),i);
   const z=model(n),x=ev(n),rows=events.map(i=>[D.names[i],model(i)]);
   if(save){
     const out=[['Study 13',save,demo?'Synthetic example':'User inputs · unverified'],['Case source',c.ref]];
     for(const k of ['mode','D','b','lead','gear','mass','s','q','h','etaC','etaR','length','thick','gB','gT'])
       out.push(['Pump',named(k),k==='mode'?['I','II','III'][a.mode]:a[k]]);
     for(const k of Object.keys(shared))out.push(['Case',shared[k],c[k]]);
     for(const [i,[event,r]] of rows.entries()){
       for(const [k,v] of Object.entries(ev(i)))out.push([event,'Input',labels[k],v]);
       for(const [k,v] of Object.entries(r||{})){
         if(k==='railCheck'){for(const [id,val] of Object.entries(v||{}))out.push([event,'Supply',named(id),val]);}
         else out.push([event,'Calculated',named(k),v]);
       }
     }
     return csv('Drive_loads_13',out);
   }
   if(!panelId('result13'))return;
   const compare=panelId('compare13'),base=D.compare(a,a.D),alt=D.compare(a,c.alt);
   if(compare)compare.innerHTML=table(['ID mm','Cap L/min','Rear L/min','Valve force ratio','Travel mm','Peak rev/min'],
     [base,alt].filter(Boolean).map(t=>[t.D,t.cap,t.rear,t.ratio,t.travel,t.rpm].map(v=>show(v))))+
     (!alt?notice('Enter an alternative ID larger than the fixed rod. The first row is the reference.'):'');
   const note=(id,s)=>panelId(id).innerHTML=s;
   const rail=D.supply(x);
   note('rail13',rail?notice('Combined '+show(rail.total)+' A · '+show(rail.watts,2)+' W. '+(rail.outside?'Outside the supply envelope.':rail.reverse?'Net energy return. Confirm a sink.':'Remaining to 5 A · '+show(rail.head)+' A.')+
       (rail.bridgeReturn?' Check the braking path and transient rail voltage.':''),rail.outside||rail.bridgeReturn):notice('Awaiting the rail voltage and all three simultaneous currents.'));
   note('summary13',table(['Event','Time ms','rev/min','Thrust N','Torque N m','Current A','Voltage V'],
     rows.map(([event,r],i)=>[i===n?'<b>'+event+'</b>':event,show(r?.ms,1),show(r?.rpm,1),show(r?.thrust),show(r?.torque,5),show(r?.current),show(r?.voltage)])));
   note('timing13',!z?'':z.s?'<p>'+show(z.ms,2)+' ms from advance start · '+show(z.rpm,2)+' rev/min · '+show(z.acc,4)+' m/s² · '+show(z.jerk,3)+' m/s³</p>':'');
   const text=[],partial=t=>text.push(notice(t));
   if(!c.ref?.trim())partial('Add a source and revision before using these descriptive results.');
   if(!z)partial('Select a point strictly between 0 and 100% of the move.');
   else if(!known(z.hyd))partial('Enter the simultaneous gauge pressures.');
   else{
     const part=[['Hydraulic demand',show(z.hyd),'N'],['Pressure torque',show(z.pressureTorque,5),'N m']];
     const pair=(lo,hi,d=3)=>show(lo,d)+' to '+show(hi,d);
     if(z.s){
       part.push(['Screw thrust',show(z.thrust),'N'],['Loss torque',show(z.loss,5),'N m'],['Inertial torque',show(z.inert,5),'N m'],
         ['Electromagnetic torque',show(z.torque,5),'N m'],['Mechanical conversion',show(z.power),'W'],
         ['Armature current',show(z.current),'A'],['Current margin',show(z.iMargin),'A'],
         ['Terminal voltage',show(z.voltage),'V'],['Voltage margin',show(z.uMargin),'V'],['Terminal power',show(z.electric),'W']);
       if(demo)part.push(['Current with alternative 0.098 N m/A',show(z.torque/.098),'A']);
       if(!known(z.torque))partial('Torque needs translating mass, all four drag inputs and rotary inertia.');
       if(known(z.torque)&&!known(z.current))partial('Enter a positive torque constant.');
       if(known(z.current)&&!known(z.voltage))partial('Voltage needs winding data and the signed load rate when inductance is positive.');
       if(x.lo>x.hi||x.umin>x.umax)partial('Correct the inverted motor limits.');
       if(z.uMargin<0||z.iMargin<0)text.push(notice('A signed motor limit is exceeded at this instant.',true));
       if(z.power<0)partial('Mechanical braking. Confirm available braking torque.');
       if(z.electric<0)text.push(notice('Electrical return. Verify the energy path independently.',true));
       if(known(z.Fv)){
         part.push(['Port resistance included in pressure demand',show(z.Fv),'N']);
         if(known(z.upper)){
           part.push(['Available port interval from current',z.lower>z.upper?'Empty':pair(z.lower,z.upper),'N'],
             ['Cap drop ceiling at fixed rear drop',show(z.dcMax),'kPa']);
           if(a.mode!==0)part.push(['Rear drop ceiling at fixed cap drop',show(z.drMax),'kPa']);
           partial('Each ceiling holds the other loss fixed. Never allocate both maxima. Negative ceilings exclude non-negative drops under the assumed load.');
         }
       }
       if(known(z.series))part.push(['Series drop · RO + CI',show(z.series),'kPa'],['Signed series range from current',pair(z.seriesLo,z.seriesHi),'kPa']);
     }else{
       part.push(['Stationary torque interval',pair(z.minHold,z.maxHold,5),'N m'],['Stationary current interval',pair(z.minI,z.maxI),'A']);
       partial(z.rest||'Supply measured directional thresholds, torque constant and stationary motor current. Equality cannot demonstrate restart.');
     }
     text.unshift('<h3>Signed demands and margins</h3>'+table(['Quantity','Value','Unit'],part));
   }
   note('result13',text.join(''));
 }
 return {panel,draw,refresh,validate,keyFor};
}
