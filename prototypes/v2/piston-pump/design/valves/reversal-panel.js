/* Study 11 • offline worksheet for simultaneous port traces. No writes to
 * pump settings, observations in the acceptance panel or supplier records. */
const ValveTraceView=({eb,btn,field,select,input,pill,table,fmt,notice,csv})=>{
 const V=ValveReversal,A=ValveAcceptance;
 const pfields=['start','hit','seat','end','seatU','opp','guard','gapU','epsilon','repeat'];
 const names=['ref','raw','port','basis','S','L','uq','inertia',...V.channels.flatMap(id=>pfields.map(k=>id+k))];
 const trials={mode:0,q:5,h:70,s:.4,D:60,b:.2,lead:12,gear:1};
 const example={ref:'Synthetic arithmetic check',port:'CO',basis:'fixed',S:'25.5',L:'25.5',
   COstart:'320',COhit:'350',COseat:'360',COend:'850',COseatU:'1',COopp:'375',COguard:'5',COgapU:'1',COepsilon:'.01',
   raw:`ms,CO,OUT
0,0,0
160,27,27
320,0,0
335,-2.6,-2.6
350,0,0
355,-1.8,-1.8
360,0,0
560,-0.06,-0.06
760,0,0
858,0,0`};
 const phases=['Before contact','Contact to stable seat','Seated','Other times'];
 const value=(v,k)=>v[k]?.trim()?Number(v[k]):null;
 const cards=a=>'<div class="caseScale">'+a.map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('')+'</div>';
 const display=(x,n=3)=>Number.isFinite(x)&&x!==0&&Math.abs(x)<.5*10**(-n)?x.toExponential(2):fmt(x,n);
 function validate(k,v){
   if(typeof v!=='string'||!names.includes(k))return false;
   if(k==='raw')return v.length<=1000000;
   if(v.length>380)return false;
   if(k==='ref')return true;
   if(k==='port')return V.channels.includes(v);
   if(k==='basis')return ['','fixed'].includes(v);
   if(k.endsWith('repeat'))return ['','yes'].includes(v);
   return v===''||v.trim()!==''&&Number.isFinite(+v)&&+v>=0;
 }
 function choose(s,r,demo){
   const a=demo?trials:s,v=demo?example:r||{},ids=V.allowed(a.mode);
   return {a,v,ids,id:ids.includes(v.port)?v.port:'CO',scale:A.scales(a)};
 }
 function panel(s,r,demo){
   const {a,v,id,ids,scale}=choose(s,r,demo);
   const entry=(k,title,typ='number')=>field(title,input('sig.'+k,v[k]||'',title,typ));
   const local=(k,title)=>entry(id+k,title);
   const selectOne=(k,title,values,labels)=>field(title,select('sig.'+k,v[k]||'',values,labels,title));
   const bar=`<div class="row"><h3>Reverse flow · Study 11</h3><span class="push"></span>
     ${btn('page2','← Port duty',false,'link')+btn('demo11',demo?'Return to my trace':'Worked example',demo)+btn('export11','Results · CSV')}</div>`;
   const header=demo?notice('Illustration only · Mode I, 5 L/min, 70 beats/min, 60 mm bore, 12 mm rod. The example is independent of your selected build and settings.'):
     `<p>Use one synchronised mechanical period (${fmt(scale.periodMs,4)} ms, ${scale.beats===2?'two beats':'one beat'}). Use advance start as time zero. Paste elapsed time in ms and signed flows in L/min. Positive follows each intended path. Keep the original files and download this study before replacing the record.</p>
     ${scale.stress?notice('Separate stress duty · compatibility remains open.',true):''}
     ${entry('ref','Trace revision · build, fluid, duty, measurement planes and timing evidence','text')}
     <label>Trace · comma or tab separated<textarea rows="4" maxlength="1000000" spellcheck="false" data-vkey="sig.raw" placeholder="ms,CO,OUT">${eb(v.raw)}</textarea></label>
     <p class="fine">Use ms first, then any subset of ${ids.join(', ')}. CI and CO are cap inlet and outlet, RI and RO are rear inlet and outlet. OUT is the external delivery meter. Include points at or beyond both ends of the period. Use a decimal point. A replacement trace retains the entries below. Recheck times and inputs before interpreting the result.</p>
     <div class="twocol">${field('Inspect a channel',select('sig.port',id,ids,ids,'Inspect a channel'))+entry(id+'epsilon','Optional continuous flow error bound ± (L/min)')}</div>`;
   const markers=demo?'<p>Closure starts at 320 ms, first contact at 350 ms, final seating at 360 ms and next intended reopening at 850 ms. The competing path opens at 375 ms. Guard 5 ms, gap uncertainty 1 ms, seating uncertainty ±1 ms and assumed continuous flow error ±0.01 L/min.</p>':
     id==='OUT'?notice('This meter checks net delivery. Use local port channels for individual closing and seating events.'):
     `<p>Mark one closure on the same continuous clock. Identify contact and stable seating independently of flow. First conflicting opening sets the safety margin. Next own opening ends the seated interval.</p>
     <div class="four">${local('start','Closure starts (ms)')+local('hit','First contact (ms)')+local('seat','Stable seat (ms)')+local('end','Next own opening (ms)')}</div>
     <div class="four">${local('seatU','Seat time ± (ms)')+local('opp','Conflict opens (ms)')+local('guard','Agreed guard (ms)')+local('gapU','Gap uncertainty (ms)')}</div>
     ${selectOne(id+'repeat','Events crossing the cycle boundary · use times beyond one period',['','yes'],['No wrap','Verified repeating cycle · wrap by phase'])}`;
   return bar+header+`<div id="curve11"></div>
     <h3>${id} · direction and timing</h3>${markers}<div id="events11"></div>
     <h3>Volume balance across the rig</h3><div id="volume11"></div>
     ${demo?'':entry('uq','OUT · expanded uncertainty of mean error (L/min), if established')}
     <div id="mean11"></div>
     <h3>Stroke and cylinder ID</h3>
     ${demo?'<p>Measured and available travel are both set to 25.5 mm for this arithmetic check. Assume the same gross delivery ratios and reverse volumes at the revised duty.</p>':
       `<p>Use actual one-way travel and the measured bore and rod settings for this record. An available travel limit must already account for clearance and drive constraints. The comparison leaves the pump settings unchanged.</p>
       <div class="twocol">${entry('S','Measured travel (mm)')+entry('L','Available travel (mm)')}</div>
       ${entry('inertia','Optional total inertia referred to motor (kg·m²)')}
       ${selectOne('basis','Conditional sizing assumption',['','fixed'],['Report observations only','Freeze branch gross ratios and reverse mL per period'])}`}
     <div id="sizing11"></div>
     <details><summary>Assumptions and evidence</summary>
     <p>Study 11 · F2.441–443, 461–465, 471 and 629. Segment edges and zero crossings are interpolated linearly. Confirm timing, repeatability, reference density, pressure differences and bandwidth. Gross forward divided by swept volume can exceed one. Preserve intended reversal at the phantom separately.</p>
     <p>Use the loaded stroke, installed routing and matched fluid. Check storage drift, branching and leakage before using external branches for sizing. No correction is applied to any existing net efficiency.</p></details>
     <div class="row">${btn('accept','Hydraulic acceptance →',false,'link')} ${btn('wave12','Waveforms →',false,'link')}<span class="push"></span>${btn('export11','Results · CSV')}</div>`;
 }
 // Min/max binning is for display only. Always integrate every raw segment.
 function plot(q,T,tot,id,marks){
   const X=t=>66+727*t/T;
   const bins=[];
   for(let i=1;i<q.length;i++){
     const [t,x]=q[i-1],[u,y]=q[i];
     if(u<=0||t>=T)continue;
     function take(s){
       const v=s===t?x:s===u?y:x+(y-x)*((s-t)/(u-t));
       const j=Math.floor(1000*s/T),a=[s,v],b=bins[j];
       if(!b)bins[j]=[a,a,a,a];
       else{if(v<b[1][1])b[1]=a;if(v>b[2][1])b[2]=a;b[3]=a;}
     }
     if(t<=0)take(0);
     take(Math.min(u,T));
   }
   const pts=bins.flatMap(b=>[...new Set(b)].sort((x,y)=>x[0]-y[0]));
   const coord=x=>x.toFixed(2);
   const scale=Math.max(tot.back,tot.peak)+Math.min(tot.back,tot.peak)||1;
   const Y=v=>33+97*(tot.peak-v)/scale,zero=Y(0);
   const low=v=>180+54*Math.max(0,-v)/(tot.back||1);
   const text=(x,y,t,a='start',col='#42606f')=>`<text x="${x}" y="${y}" fill="${col}" text-anchor="${a}" font-size="12">${t}</text>`;
   const line=(x,y,s,e,col='#d5e3e8')=>`<path d="M${x} ${y}L${s} ${e}" stroke="${col}" />`;
   let svg=`<svg class="traceChart" role="img" aria-label="${id} signed and reverse flow versus time" viewBox="0 0 820 270">
    ${text(12,18,id+'   /   Signed flow (L/min)','start','#006e69')}
    ${text(12,162,'Reverse magnitude (L/min)   ·   independent scale','start','#994119')}
    ${text(793,18,'Elapsed time (ms)','end')}
    ${line(66,zero,793,zero,'#96b0be')+line(66,180,793,180,'#96b0be')}
    ${text(57,zero+4,'0','end')+text(57,184,'0','end')}
    ${tot.peak&&zero-33>15?text(57,38,display(tot.peak,2),'end'):''}
    ${tot.back&&130-zero>15?text(57,134,'−'+display(tot.back,2),'end'):''}
    ${tot.back?text(57,238,display(tot.back,3),'end'):''}`;
   for(let j=0;j<=4;j++){
     const t=T*j/4,x=X(t);svg+=line(x,30,x,135)+line(x,175,x,238)+text(x,257,fmt(t,1),'middle');
   }
   if(marks)for(const m of marks){
     const x=X(m>T?m-T:m);
     svg+=`<path d="M${x} 29V136 M${x} 175V238" stroke="#a56736" stroke-width="1.2" stroke-dasharray="4 4"/>`;
   }
   let main='',rev='';
   pts.forEach(([t,v],i)=>{
     main+=(i?'L':'M')+coord(X(t))+' '+coord(Y(v));
     if(i&&((pts[i-1][1]<0&&v>0)||(pts[i-1][1]>0&&v<0))){
       const [a,b]=pts[i-1];rev+='L'+coord(X(a+(t-a)*b/(b-v)))+' 180';
     }
     rev+=(i?'L':'M')+coord(X(t))+' '+coord(low(v));
   });
   return svg+`<path d="${main}" fill="none" stroke="#00716e" stroke-width="2"/>
     <path d="${rev}L793 180H66Z" fill="#faddc8" stroke="#b34b18" stroke-width="1.7"/></svg>`;
 }
 function refresh(s,r,demo,download){
   const {a,v,id,scale}=choose(s,r,demo),T=scale.periodMs;
   const write=(k,html)=>{document.getElementById(k+'11').innerHTML=html;};
   const fail=msg=>{write('curve',notice(msg,!!v.raw?.trim()));for(const k of ['events','volume','mean','sizing'])write(k,'');};
   if(!v.ref?.trim()||!v.raw?.trim()){
     fail('Add the source and signed trace, or open the independent worked example.');return;
   }
   try{
     const data=V.reduce(v.raw,a.mode,T),{totals,beats,sum,residuals:e,junction}=data,t=totals[id],q=data.samples[id];
     const g=V.size(a,totals,scale.target,value(v,'S'),v.basis==='fixed'?value(v,'L'):null);
     const m=Object.fromEntries(pfields.map(k=>[k,k==='repeat'?v[id+k]==='yes':value(v,id+k)]));
     const f=t?V.split(q,T,id==='OUT'?{epsilon:m.epsilon}:m):{};
     const marks=f.parts?[m.start,m.hit,m.seat,m.end]:null;
     const gap=f.parts?A.closure(m.opp,m.seat,m.guard,m.gapU):{};
     const mean=totals.OUT?A.netFlow(a,totals.OUT.f,totals.OUT.r,value(v,'uq')):{};
     if(download){
       const rows=[['Reference','Build or demo','Bore mm','Rod mm','Measured one-way mm','Available mm','Mode','Rate bpm','Target L/min','Period ms','Plane','Interval','Forward mL','Reverse mL','Net mL',
         'Reverse ms','Peak reverse L/min','Gross ratio','Net ratio','Target travel mm','ID fixed rod mm','ID fixed ratio mm',
         'Seat range lower mL','Seat range upper mL','Conditional sensitivity']];
       const put=(k,when,x,face=null,bounds=[],size=false)=>{
         const fixed=size&&v.basis==='fixed'&&!g.reason;
         rows.push([v.ref,download,a.D,a.D==null?null:a.b*a.D,value(v,'S'),value(v,'L'),a.mode+1,a.h,a.q,T,k,when,x.f,x.r,x.net,x.minus,x.back,face?.g,face?.eta,
           fixed?g.req:null,fixed?g.fixedRod:null,fixed?g.fixedRatio:null,bounds[0],bounds[1],
           fixed?(g.faceConflict||g.rodConflict?'Check face or rod conflict':'Frozen gross and reverse only'):'']);
       };
       for(const k of data.ids){
         const face=g.faces?.find(x=>x.id===k);
         put(k,'Period',totals[k],face,[],!!face);
         beats[k]?.forEach((x,i)=>put(k,'Beat '+(i+1),x));
         if(k!=='OUT'){
           const marks=Object.fromEntries(pfields.map(j=>[j,j==='repeat'?v[k+j]==='yes':value(v,k+j)]));
           const parts=V.split(data.samples[k],T,marks);
           parts.parts?.forEach((x,i)=>put(k,phases[i],x,null,i===2?parts.combined||parts.seatRange:[]));
         }
       }
       csv('Reversal_'+download,rows);return;
     }
     let event='';
     if(!t)write('curve',notice('No '+id+' channel. Select '+data.ids.join(' or ')+' to inspect its trace.'));
     else{
       write('curve',cards([['Forward',display(t.f)+' mL'],['Reverse',display(t.r)+' mL'],['Net',display(t.net)+' mL'],
         ['Reverse duration',display(t.minus,2)+' ms']])+plot(q,T,t,id,marks)+
         `<p class="fine">${data.count} input samples · largest interval across the window ${display(data.gap)} ms. ${marks?'Dashed lines mark the four motion events. ':''}The plot retains local extremes. The calculation uses every segment. Check unresolved reversals with higher bandwidth.</p>`);
       if(f.reason&&id!=='OUT')event+=notice(f.reason);
       if(f.parts){
         event+=table(['Window','Time ms','Forward mL','Reverse mL','Reverse ms','Peak reverse L/min'],
           f.parts.map((x,i)=>[phases[i],display(f.durations[i],2),display(x.f,5),display(x.r,5),display(x.minus,2),display(x.back,4)]));
         if(f.seatedRate!=null)event+=`<p>During confirmed seating the mean directional rates at this meter are ${display(f.seatedForward)} mL/min forward and ${display(f.seatedRate)} mL/min reverse. Establish pressure, intervening storage and bypass flow before assigning these rates to a seat leak.</p>`;
         else event+=notice('No seated dwell. A leakage rate cannot be estimated.');
         event+=gap.margin!=null?notice('Conflict opening minus stable seat and guard · '+display(gap.margin)+' ms. '+gap.state+' for this gap alone.',gap.state==='Outside'):
           notice('Conflict timing remains open. Enter the first opposing opening, guard and gap uncertainty.');
       }
       for(const [title,bounds] of [['Period reverse · flow bound',f.range],['Seated reverse · timing only',f.seatRange],['Seated reverse · timing and flow',f.combined]])
         if(bounds)event+=`<p>${title} &nbsp; <b>${display(bounds[0],5)} to ${display(bounds[1],5)} mL</b></p>`;
       if(f.range||f.seatRange)event+='<p class="fine">Only the seat marker varies in the timing interval. A flow bound must cover the entire continuous signal. Never sum upper bounds that share an event.</p>';
     }
     write('events',event);
     let balance=table(['Plane','Forward mL','Reverse mL','Net mL','Peak reverse L/min','Reverse ms',...(a.mode===1?['Beat 1 net mL','Beat 2 net mL']:[])],
       data.ids.map(k=>{const x=totals[k];return [k,display(x.f),display(x.r),display(x.net),display(x.back),display(x.minus),...(beats[k]||[]).map(b=>display(b.net))];}));
     if(sum)balance+=`<p>External branches · ${display(sum.f)} mL forward less ${display(sum.r)} mL reverse gives <b>${display(sum.net)} mL net</b>. Target ${display(scale.target)} mL per period.</p>`;
     if(junction)balance+=notice('The instantaneous branch sum hides '+display(junction.hidden,5)+' mL of reverse volume. Compare OUT separately. Check both pulses, holds and spacing.');
     if(a.mode===1){
       const B=T/2,H=scale.advanceMs;
       const holds=data.ids.flatMap(k=>[0,B].map((start,i)=>{
         const part=V.integrate(data.samples[k],start+H,start+B);
         return [k,'Hold '+(i+1),display(part.f,5),display(part.r,5),display(part.net,5)];
       }));
       balance+='<details><summary>Both commanded holds · check unintended through-flow</summary>'+
         table(['Plane','Window','Forward mL','Reverse mL','Net mL'],holds)+
         '<p>Time zero must coincide with advance start. The commanded zero-speed window includes any settling. Confirm isolation on a separate physical trace.</p></details>';
     }
     if(a.mode===2)balance+=notice('Only CO delivers externally. RO feeds CI. For periodic inventory the required net input is '+display(e.line)+' mL for the transfer line and '+display(e.transfer)+' mL for the line plus cap. Negative values require a sink. Check the route and filling independently.',true);
     const checks=[['Cap in − out',e.cap],['Rear in − out',e.rear],['Branches − OUT',e.delivery]].filter(x=>x[1]!=null);
     if(checks.length)balance+=`<p>Signed residuals · ${checks.map(([k,x])=>k+' '+display(x,5)+' mL').join(' &nbsp; / &nbsp; ')}. Explain each residual through storage, other paths or measurement uncertainty before sizing.</p>`;
     write('volume',balance);
     write('mean',totals.OUT?notice('OUT · '+display(60*totals.OUT.net/T,4)+' L/min. '+(mean.mean==null?'Mean uncertainty unresolved.':mean.state+' for the mean-flow arithmetic alone.')+' A single period cannot demonstrate repeatability or set a valve leakage limit.',mean.state==='Outside'):'');
     let sizing=g.faces?table(['External port','Swept mL','Gross / swept','Net / swept'],g.faces.map(x=>[x.id,display(x.swept),display(x.g,5),display(x.eta,5)])):'';
     if(g.reason)sizing+=notice(g.reason);
     else if(v.basis==='fixed'){
       sizing+=cards([['Zero reverse reference',display(g.without,4)+' mm'],['Target stroke',display(g.req,4)+' mm'],
         ['Extra for reversal',display(g.extra,4)+' mm'],['Change from observed',display(g.change,4)+' mm']]);
       sizing+=`<p>Measured bore ${display(a.D)} mm, rod ${display(a.b*a.D)} mm. The alternative assumption of constant measured net ratios gives ${display(g.fixedNet,4)} mm travel. It already includes reverse loss.</p>`;
       if(g.reserve!=null)sizing+=notice('Travel remaining '+display(g.reserve,4)+' mm. At the travel ceiling, the volume balance gives ID '+display(g.fixedRod)+' mm with fixed rod OD or '+display(g.fixedRatio)+' mm with fixed diameter ratio. Recoverable branch reversal at the exact target is '+display(g.recoverable)+' mL.'+(g.recoverable<0?' Even zero reversal falls short.':''),g.reserve<0);
       if(g.faceConflict||g.rodConflict)sizing+=notice('Non-positive face delivery or rod clearance. Aggregate arithmetic cannot establish a viable build.',true);
       const paths=[['Advance',scale.advanceMs],['Return',scale.returnMs]];
       const changes=paths.flatMap(([label,ms])=>[['Zero reverse',g.extra],['Observed',g.change]].map(([ref,delta])=>{
         const r=V.drive(delta,ms,a.lead,a.gear,value(v,'inertia'));
         return [label,ref,display(delta,4),display(r?.rpm),display(r?.alpha),display(r?.torque,6)];
       }));
       sizing+='<h3>Motor demand from the change in stroke</h3>'+
         table(['Move','Baseline','Δ travel mm','Δ peak rpm','Δ peak rad/s²','Δ inertia N·m'],changes)+
         '<p>Lead '+display(a.lead,2)+' mm/rev and '+display(a.gear,2)+' motor turns per screw turn. Changes are in peak magnitudes at fixed quintic timing. The two peaks occur at different times. Torque requires equivalent inertia including translating mass once. Pressure, friction and losses remain separate.</p>';
       sizing+='<p class="fine">Sensitivity only. Recheck actual forward capacity, stroke limits, valve packing, seals, actuator speed, torque, pressure and timing at any revised geometry. No input has been applied to the design.</p>';
     }
     write('sizing',sizing);
   }catch(error){fail(error.message);}
 }
 return {names,validate,panel,refresh};
};
