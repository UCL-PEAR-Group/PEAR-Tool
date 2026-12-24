/* Study 28. Inputs stay with the current layout. No setpoint is sent to hardware. */
function PumpActuatorView({btn,field,select,input,table,fmt,notice,csv,eb}){
 const motor=PumpMotorView({btn,field,select,input,table,fmt,notice,csv,eb});
 const A=PumpActuator,O=PumpCapacity;
 const kinds=['both','screw','disc'],splits=['all','40','50','60'];
 const names=['screwRpm28','screwAcc28','screwMove28','discRpm28','discAcc28','rmin28','rmax28','edge28','ramp28'];
 const valid=(k,v)=>motor.valid(k,v)||typeof v==='string'&&v.length<=380&&(
   k==='drive28'?kinds.includes(v):k==='timing28'?splits.includes(v):
   names.includes(k)&&(v===''||v.trim()!==''&&Number.isFinite(+v)&&+v>=0));
 const label=k=>k==='screw'?'Leadscrew':'Disc';
 function controls(y){
   const entry=(k,t,h='Open')=>field(t,input('env.'+k,y[k]??'',h,'number'));
   return `<h3>Compare mechanical drives</h3>
   <div class="twocol">${field('Actuator',select('env.drive28',y.drive28||'both',kinds,
     ['Compare both','A · Reversing leadscrew','B · Adjustable disc'],'Actuator'))+
     field('Required move fraction',select('env.timing28',y.timing28||'all',splits,
     ['All three fractions','40%','50%','60%'],'Sizing timing'))}</div>
   <details><summary>Actuator settings · shaft limits and pin geometry</summary>
   <p><b>A · Ooznest TR12×12–2P.</b> Direct coupling, six starts, 2 mm pitch and 12 mm per revolution. The 300 mm stock length does not establish usable carriage travel.</p>
   <div class="three">${entry('screwMove28','Usable screw stroke (mm)')+entry('screwRpm28','Screw limit (rpm)')+entry('screwAcc28','Screw limit (rad/s²)')}</div>
   <p><b>B · Adjustable Scotch yoke.</b> The pin stays at one radius for each settled duty. Each half-turn uses two raised-cosine speed ramps. Blank matches the leadscrew peak piston speed. Enter zero for continuous uniform rotation, available in I or III at 50% only.</p>
   <div class="three">${entry('rmin28','Minimum pin radius (mm)')+entry('rmax28','Maximum pin radius (mm)')+entry('edge28','Pin centre to rim (mm)')+
   entry('discRpm28','Disc limit (rpm)')+entry('discAcc28','Disc limit (rad/s²)')+entry('ramp28','Each ramp (% of move)','16.2242% · matched peak')}</div>
   <p>The rim allowance includes the outer pin carriage envelope and edge margin. Check the hub and counterweight separately. Use shaft limits under load. Blank limits stay open.</p></details>
   <div id="sizing28" aria-live="polite"></div>`;
 }
 function clear(){
   for(const id of ['sizing28','output28','result29','case30']){
     const elem=document.getElementById(id);if(elem)elem.innerHTML='';
   }
 }
 function run(x,designs,y,save,d,save29){
   const trials=[];
   const sizing=document.getElementById('sizing28'),view=document.getElementById('output28');
   const n=k=>y[k]?.trim()?Number(y[k]):null,choice=y.drive28||'both',split=y.timing28||'all';
   const goal=y.goal27||'minimum',scope=y.scope27||'all',count=n('count27');
   const envelopes=[],ramps=[],reports=[],rows=[],details=[],motion=[],bad=[],open=[];
   const q=n('q25'),h=n('h25'),route=y.mode25||'all',testSplit=y.split25||'all';
   const raw=[['Study 28',save,d?'Example':'Trial','Kinematic screen only',y.basis24],
    ['Source','pump.pdf pp. 57, 64–65, 68, 77, 161','TR12×12–2P, direct 12 mm/rev','Concept 01, fixed r per duty'],
    ['Goal',goal,'Target',count,'Coverage modes',scope,'Required fraction (%)',split,'Actuator',choice],
    ['Test Q (L/min)',q,'H (bpm)',h,'Route',route,'Test fraction (%)',testSplit],
    ...names.map(k=>[k,n(k)]),...['rod','t','cc','cr','use','etaC','etaR','travel','floor','v','a','cap','rear','capObs','rearObs','capAxis','rearAxis'].map(k=>[k,x[k]]),
    ['Units','mm, s, L/min, rpm, rad/s², mm/s, mm/s²','Angles at output shaft','Travel shared, additional screw stroke cap optional'],
    ['Port limits','CI','CO','RI','RO'],['Peak',...x.bounds]];
   const records=[],steps=[];
   const scenario=o=>o.q+' / '+o.h+' · '+o.mode;
   function record(kind,D,type,row,reason){
     records.push([kind,D,type,row.q,row.h,row.mode,row.s,row.V,row.S,row.bdc,row.tdc,row.t1,row.t2,row.hold,
       row.turns,row.radius,row.mean,row.forward,row.back,row.alpha,row.v,row.a,row.arm,row.ci,row.co,row.ri,row.ro,reason||row.why]);
   }
   for(const k of choice==='both'?['screw','disc']:[choice]){
     const name=label(k);
     try{
       const law=A.profile(k,{split,stroke:n('screwMove28'),rpm:n(k+'Rpm28'),alpha:n(k+'Acc28'),
         rmin:n('rmin28'),rmax:n('rmax28'),edge:n('edge28'),ramp:n('ramp28')==null?null:n('ramp28')/100});
       raw.push([name,'Peak speed factor',law.cv,'Acceleration factor',law.ca,'Ramp fraction',law.b,'Open',...law.missing]);
       if(law.missing.length)open.push(name+' · '+law.missing.join(', '));
       for(const b of designs){
         const t=A.trial(x,b,law,scope,goal,count),{chosen:a,requirements:r,f}=t,p=a.point;
         const range=law.screw?fmt(r.min/A.lead,3)+'–'+fmt(r.max/A.lead,3)+' rev':fmt(r.inner,3)+'–'+fmt(r.outer,3)+' mm';
         const worst=r.rows.some(row=>row.why)?null:r.peak;
         rows.push([fmt(b.D),name,range,fmt(worst?.rpm,1),fmt(worst?r.angular?.alpha:null,1),
           p?'<b>'+fmt(p.L,3)+'</b>':'—',p?p.n:'—',p?(law.screw?fmt(p.S/A.lead,3)+' rev':fmt(p.S/2,3)+' mm'):'<span class="pill bad">'+eb(a.why)+'</span>']);
         details.push([fmt(b.D),name,worst?scenario(worst):'—',fmt(worst?r.maxV?.v:null,2),fmt(worst?r.maxA?.a:null,1),
            fmt(t.designOD,3),fmt(p?.net,2),f.points.at(-1)?.n??'—']);
         if(t.envelope){
           const v=t.envelope;
           envelopes.push([fmt(b.D),name,fmt(v.min,3)+'–'+fmt(v.max,3),
             fmt(v.rpm,1),fmt(v.alpha,1),fmt(v.v,2),fmt(v.a,1)]);
           raw.push(['Required rows and covered grid',name,b.D,'Stroke min and max',v.min,v.max,'Peak rpm, rad/s², mm/s, mm/s²',v.rpm,v.alpha,v.v,v.a]);
         }
         if(t.ramps){
           const {lo,hi,by,empty}=t.ramps;
           const message=empty?'No interval':(lo===0?'Above 0':fmt(lo*100,4))+' to '+fmt(hi*100,4);
           ramps.push([fmt(b.D),fmt(r.max/r.min,2)+'×',message,by,fmt(law.b*100,4)]);
           raw.push(['Disc ramp bounds for required rows',b.D,'Lower fraction (zero excluded)',lo,'Upper fraction',hi,'Limit',by,empty?'Empty':'Necessary only']);
         }
         reports.push([name,b.D,r.min,r.max,r.inner,r.outer,p?.S,p?.L,p?.n,p?.net,law.screw||!p?null:p.S/2,t.designOD,a.why]);
         if(b===designs[0]&&k===(choice==='both'?'screw':choice)){
           const missing=f.missing.concat(y.basis24?.trim()?[]:['Sources']);
           if(missing.length)open.push('Shared · '+missing.join(', '));
         }
         if(save){
           for(const row of r.rows){
             const placed=p?O.placement(t.inputs,a,row,String(Math.round(row.s*100))):row;
             record(name,b.D,'Required',placed,a.why);
           }
           for(const z of f.points)steps.push([name,b.D,z.n,z.L,z.S,z.net]);
         }
         if(!p)continue;
         let req=[];
         try{req=A.test(t,q,h,route,testSplit);}catch(e){bad.push(e.message);}
         trials.push({t,req});
         for(const e of req){
           const w=e.peak;
           motion.push([fmt(b.D),name,e.mode,fmt(e.S,3),fmt(e.bdc,3),fmt(e.tdc,3),
             e.why?'<span class="pill bad">'+eb(e.why)+'</span>':law.screw?fmt(w.turns,3)+' rev':fmt(w.radius,3)+' mm',
             e.why?'—':fmt(e.forward,1),e.why?'—':fmt(e.back,1),e.why?'—':fmt(w.alpha,1)]);
           if(save)for(const row of e.rows)record(name,b.D,'Test',row);
         }
       }
     }catch(e){bad.push(name+' · '+e.message);}
   }
   const errors=[...new Set(bad)];
   sizing.innerHTML=(rows.length?table(['ID mm','Actuator','Required range','Peak rpm','rad/s²','L mm','Pairs','Design setting or conflict'],rows):'')+
     '<p class="fine">Ranges and peaks refer to the required rows only. Each peak may come from a different duty. Ranges are turns per stroke or pin radii. L and the design setting include any extra coverage requested.</p>'+
     (errors.length?notice(errors.join(' / '),true):'')+
     (envelopes.length?'<details><summary>Drive requirements for all covered pairs</summary>'+
      table(['ID mm','Actuator','Stroke range mm','Peak rpm','rad/s²','mm/s','mm/s²'],envelopes)+
      '<p>Includes the required rows and all grid settings counted above. These are separate peaks. Divide travel by 12 for screw turns or by two for pin radius.</p></details>':'')+
     '<details><summary>Governing speed case, piston peaks and minimum disc diameter</summary>'+
     table(['ID mm','Actuator','rpm case Q / H · mode','mm/s','mm/s²','Disc OD mm','Net mL/beat','Max pairs'],details)+
     '<p>One governing shaft speed case is shown for the required rows. Piston speed and acceleration are separate maxima. OD uses the design radius plus the declared edge allowance on each side. Check inertia, pin reactions, balance and packaging.</p></details>'+
     (ramps.length?'<details><summary>Disc adjustment range and timing bounds</summary>'+
      table(['ID mm','Required radius ratio','Possible ramp per end (%)','Upper limit or conflict','Entered ramp (%)'],ramps)+
      '<p>Ratio is the largest required radius divided by the smallest. Positive ramps must satisfy these shaft speed, shaft acceleration, piston speed and port bounds. Check piston acceleration, travel, packaging and load separately. Zero selects a separate uniform-speed case.</p></details>':'')+
     notice((d?'Illustration. ':'')+(open.length?'Open limits · '+open.join(' / ')+'. ':'')+'Verify torque, filling, pressure and waveform under load. Mode III requires make-up.');
   view.innerHTML=motion.length?table(['ID mm','Actuator','Mode','S mm','BDC mm','TDC mm','Setting','Out rpm','Back rpm','rad/s²'],motion)+
     '<p class="fine">Signed shaft peaks in each direction may occur at different splits. The screw reverses. The disc turns forwards by half a revolution per stroke. Mode II gives two beats per disc revolution, with a hold after each movement. BDC and TDC track the plunger mid-plane from the rod plate.</p>':
     notice('No test command available. Check sizing and the requested pair above.',true);
   PumpCase30.render(trials,d);
   motor.run(y,trials,save29,d,y.basis24);
   if(save&&reports.length){
     raw.push(['Messages',...errors,...open],['Drive','ID','Min required stroke','Max required stroke','Min required radius','Max required radius','Design stroke','L','Pairs','Net mL/beat','Design radius','Disc OD lower bound','Conflict'],
        ...reports,['Drive','ID','Type','Q','H','Mode','s','mL/beat','S','BDC','TDC','Advance s','Return s','Hold each s','rev/move','Pin r','Mean signed rpm','Out peak rpm','Back peak rpm','Peak rad/s²','Peak mm/s','Peak mm/s²','Max ideal arm mm','CI','CO','RI','RO','Conflict']);
     csv('Actuators_28_'+save,raw.concat(records,[['Drive','ID','Pairs','Min L','S','Net mL/beat']],steps));
   }
 }
 return {controls,clear,run,valid,motor};
}
