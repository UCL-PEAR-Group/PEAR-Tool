/* Study 12. Separate raw records per installed case and plane. */
const ValveWaveView=({eb,btn,field,select,input,table,fmt,notice,csv})=>{
 const W=ValveWaveform,P=ValvePressure;
 const planes=['PH','SYS','PUL','OUT','IN','LOCAL'];
 const labels=['Phantom inlet','Systemic arterial','Pulmonary arterial','Pump delivery','Pump inlet','Valve tap'];
 const sample={q:5,h:60,s:.4,mode:0};
 const example={plane:'SYS',ref:'Synthetic arithmetic check',run:'Example',quality:'clear',adopt:'yes',
    start:'400',end:'500',contact:'410',qFloor:'0',pFloor:'0',umax:'1',umean:'1',umin:'1',
    raw:`ms,Q,Qref,P,Pref
0,0,0,80,80
20,0,2.6,84,84
200,23.4,26,120,120
220,26,23.4,117.333333333,117.333333333
400,2.6,0,93.333333333,93.333333333
408,1.56,-0.64,92.266666667,92.266666667
410,1.3,-0.8,128,92
412,1.04,-0.96,91.733333333,91.733333333
420,0,-1.6,90.666666667,90.666666667
450,-2.4,-4,86.666666667,86.666666667
470,-4,-2.4,84,84
500,-1.6,0,80,80
520,0,0,80,80
1000,0,0,80,80`};
 const fields=['ref','run','raw','quality','adopt','qFloor','pFloor','start','end','contact',
    'uq','umax','umean','umin','pairs','shift','dl','fit','a','c','limit','U','B','R0','Rmin','Rmax'];
 const num=(v,k)=>v[k]?.trim()?Number(v[k]):null;
 const show=(x,d=3)=>!Number.isFinite(x)?'—':Math.abs(x)<1e-12?fmt(0,d):
   Math.abs(x)<.5*10**(-d)||Math.abs(x)>99999?x.toExponential(2):fmt(x,d);
 const cards=a=>'<div class="caseScale">'+a.map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('')+'</div>';
 function validate(k,v){
   if(!fields.includes(k)||typeof v!=='string')return false;
   if(k==='raw'||k==='pairs')return v.length<=(k==='raw'?1000000:20000);
   if(v.length>380)return false;
   if(k==='quality')return ['','clear','invalid'].includes(v);
   if(k==='adopt')return ['','yes'].includes(v);
   return ['ref','run','fit'].includes(k)||v===''||v.trim()!==''&&Number.isFinite(+v)&&(['a','c'].includes(k)||+v>=0);
 }
 function context(s,log,plane,demo){
   const a=demo?sample:s,v=demo?example:log.find(r=>r.plane===plane)||{plane};
   return {a,v,id:v.plane,clock:ValveAcceptance.scales(a)};
 }
 function panel(s,log,plane,demo){
   const {a,v,id,clock}=context(s,log,plane,demo);
   const entry=(k,title,typ='number')=>{
     let el=input('wave.'+k,v[k]||'',title,typ);
     if(k==='a'||k==='c')el=el.replace('min="0"','');
     return field(title,el);
   };
   const area=(k,title,hint,n)=>field(title,`<textarea rows="${n}" maxlength="${k==='raw'?1000000:20000}" spellcheck="false" data-vkey="wave.${k}" placeholder="${hint}">${eb(v[k])}</textarea>`);
   const pick=(k,t,opts,text)=>field(t,select('wave.'+k,v[k]||'',opts,text,t));
   const rules=id==='SYS'||id==='OUT'||id==='IN';
   const header=`<div class="row"><h3>Waveform fidelity · Study 12</h3><span class="push"></span>
     ${btn('page2','← Port duty',false,'link')+btn('demo12',demo?'Return to my data':'Worked example',demo)+btn('export12','Results · CSV')}</div>`;
   const main=demo?notice('Synthetic systemic example · 60 beats/min, single chamber, 5 L/min. Flow is delayed 20 ms. A separate triangular pressure excursion lasts 4 ms. The 400–500 ms window contains an assumed contact at 410 ms. Live settings are unchanged.'):
    `<div class="row">${planes.map((x,i)=>btn('plane12_'+i,labels[i],x===plane)).join('')}</div>
    <details><summary>Before testing · ideal Mode I delay at ${show(a.h,0)} beats/min</summary>
     <p>For the ideal single-chamber quintic pulse only, shift the entire delivery trace without changing its shape or volume. Compare all three splits at the selected rate. The shift is independent of the measured valve contact time.</p>
     <div class="twocol">${entry('shift','Shortest absolute shift (ms)')+entry('dl','Optional relative RMS allocation D (%)')}</div>
     <div id="delay12"></div></details>
    <p>${labels[planes.indexOf(id)]} · Use the same tap, datum and trigger for each signal and its reference. One period spans ${show(clock.periodMs,4)} ms (${clock.beats===2?'two beats':'one beat'}). Keep the original clock. Do not shift peaks to match.</p>
    ${clock.stress?notice('Separate stress case. The combined load still requires review.',true):''}
    <div class="twocol">${entry('run','Run ID · match across planes','text')+entry('ref','Trace and target revisions, taps, fluid and load','text')}</div>
    ${area('raw','Signed flow Q (L/min) and gauge pressure P (mmHg) · measured and reference','ms,Q,Qref,P,Pref',3)}
    <p class="fine">Start at advance onset. Paste comma or tab separated rows with header ms,Q,Qref,P,Pref or ms,Q,Qref or ms,P,Pref. Bracket both period ends. Keep raw records. Save before replacing this plane. Recheck retained windows, uncertainties and response inputs when changing a trace.</p>
    ${pick('quality','Record quality',['','clear','invalid'],['Unverified · descriptive only','Checked · calibration, timing, coverage and no trips','Invalid, saturated or trip-affected · withhold analysis'])}`;
   const setup=demo?'':`<div class="three">${entry('start','Window start (ms)')+entry('end','Window end (ms)')+entry('contact','First contact (ms)')}</div>
     <div class="twocol">${entry('qFloor','Flow resolution (L/min)')+entry('pFloor','Pressure resolution (mmHg)')}</div>
     <p class="fine">Predefine the window and independently observe contact. Use a conservative amplitude resolution for both RMS and absolute Fourier coefficients. Missing resolution withholds normalised and phase results.</p>`;
   const checks=demo?'<p>For arithmetic only, treat the systemic reference as the target. Use 1 mmHg expanded uncertainty for each difference. This example uses exact amplitude resolution.</p>':
     rules?`${pick('adopt','Scalar comparison',['','yes'],['Descriptive only',id==='OUT'?'Use the selected pump mean setpoint':'Use the trace features as adopted targets at this plane'])}
     <div class="three">${id==='OUT'?entry('uq','Mean difference U (L/min)'):entry('umean','Mean difference U (mmHg)')+(id==='SYS'?entry('umax','Systolic difference U (mmHg)')+entry('umin','Diastolic difference U (mmHg)'):'')}</div>`:
     notice('No project percentage is applied to this plane. Establish its local waveform criteria separately.');
   const optional=demo?'':`${id==='SYS'?`<details><summary>Between-run repeatability · systemic pressure</summary><p>One independent matched run per line. Use the agreed systolic and diastolic estimates in mmHg, separated by a comma. Exclude the header. Do not treat adjacent beats as separate runs.</p>
     ${area('pairs','Systolic, diastolic pairs (mmHg)','',3)}<div id="cv12"></div></details>`:''}
     <details><summary>Valve event volume · conditional feature limit</summary>
     <p>Use a calibrated response at this plane to a specific local valve event. Record the valve, reference, feature, units, operating range and validation. Keep shape, compensation and load fixed. This is independent of the observed reverse volume at the phantom.</p>
     ${entry('fit','Response evidence · event, feature, units and model revision','text')}
     <div class="three">${entry('a','Signed baseline error')+entry('c','Signed sensitivity per mL')+entry('limit','Absolute feature limit')+
       entry('U','Expanded uncertainty')+entry('B','Bound on fit remainder')+entry('R0','Baseline reversal (mL)')+
       entry('Rmin','Tested minimum (mL)')+entry('Rmax','Tested maximum (mL)')}</div><div id="fit12"></div></details>`;
   return header+main+setup+`<div id="fig12"></div><div id="event12"></div><div id="metric12"></div>
     <h3>Tracking at this plane</h3>${checks}<div id="scalar12"></div>${optional}
     <div id="compare12"></div>
     <details><summary>Interpretation and scope</summary>
     <p>F2.478–484 and F2.493–494. All means and errors use time integrals on linear segments. Phase is pressure relative to flow. A dash denotes missing input or an unresolved feature. A tied peak has no unique time. Inspect each beat, interval and raw signal before attributing a transient to a valve.</p>
     <p>Tracking checks are distinct from pressure protection. Measure fault peaks separately and verify the weakest derated component, connections and stopping response. No protective settings are generated.</p></details>
     <div class="row">${btn('flow11','Reverse flow →',false,'link')}<span class="push"></span>${btn('accept','Hydraulic acceptance →',false,'link')}</div>`;
 }
 function chart(rows,unit,title,window,point,delta=false){
   const a=rows[0][0],b=rows[rows.length-1][0];
   const get=(r,i)=>delta?r[1]-r[2]:r[i];
   let lo=Infinity,hi=-Infinity;
   for(const r of rows){lo=Math.min(lo,get(r,1),get(r,2));hi=Math.max(hi,get(r,1),get(r,2));}
   if(delta||unit==='L/min'){lo=Math.min(lo,0);hi=Math.max(hi,0);}
   if(hi===lo){lo-=1;hi+=1;}
   const X=t=>68+715*(t-a)/(b-a),Y=v=>144-103*(v-lo)/(hi-lo);
   const txt=(x,y,t,anchor='start',k='#365568',w=400)=>`<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${k}" font-size="12" font-weight="${w}">${t}</text>`;
   const line=(x,y,u,v,k='#dbe6eb')=>`<path d="M${x} ${y}L${u} ${v}" stroke="${k}"/>`;
   const path=(j,col,dash='')=>{
      const bins=[];
      for(const r of rows){
        const k=Math.floor(X(r[0])),v=get(r,j),p=bins[k];
        if(!p)bins[k]=[r,r,r,r];
        else{if(v<get(p[1],j))p[1]=r;if(v>get(p[2],j))p[2]=r;p[3]=r;}
      }
      const pts=bins.flatMap(bin=>[...new Set(bin)].sort((x,y)=>x[0]-y[0]));
      return '<polyline fill="none" stroke="'+col+'" stroke-width="2.3" stroke-dasharray="'+dash+'" points="'+pts.map(r=>X(r[0]).toFixed(2)+','+Y(get(r,j)).toFixed(2)).join(' ')+'"/>';
   };
   let svg=`<svg class="traceChart" viewBox="0 0 820 180" role="img" aria-label="${title} by time in ms">
     ${txt(14,20,title+'  /  '+unit,'start','#10374a',700)}
     ${!delta?txt(460,20,'━  Measured','start','#00716e',700)+txt(566,20,'┄  Reference','start','#a34b1d',700):txt(470,20,'Measured − reference','start','#a34b1d',700)}
     ${txt(783,20,'Time (ms)','end')}`;
   if(window&&!delta)svg+=`<rect x="${X(window[0])}" y="32" width="${X(window[1])-X(window[0])}" height="117" fill="#faeadb"/>`;
   for(let i=0;i<=4;i++){
     const t=a+(b-a)*i/4;svg+=line(X(t),34,X(t),150)+txt(X(t),168,show(t,2),'middle');
   }
   for(const v of [hi,(lo+hi)/2,lo])svg+=line(68,Y(v),783,Y(v))+txt(60,Y(v)+4,show(v,2),'end');
   if(lo<=0&&hi>=0)svg+=line(68,Y(0),783,Y(0),'#98adba');
   if(point!=null)svg+=`<path d="M${X(point)} 32V149" stroke="#845b36" stroke-width="1.3" stroke-dasharray="3 4"/>`;
   return svg+path(1,delta?'#a34b1d':'#00716e')+(delta?'':path(2,'#b75721','6 4'))+'</svg>';
 }
 function analyse(v,clock){
   if(v.quality==='invalid')throw Error('Invalid or trip-affected trace. Keep it for fault review and repeat the waveform test.');
   if(!v.run?.trim()||!v.ref?.trim()||!v.raw?.trim())throw Error('Add the run ID, trace reference and data, or open the worked example.');
   return W.analyse(v.raw,clock.periodMs,clock.beats,Object.fromEntries(
     ['start','end','contact','qFloor','pFloor'].map(k=>[k,num(v,k)])));
 }
 function extras(v,id,a){
   const dt=num(v,'shift'),alloc=num(v,'dl');
   const vals=[.4,.5,.6].map(s=>W.shift(a.h,s,dt,alloc==null?null:alloc/100));
   write('delay',vals.every(Boolean)?table(['Ejection / refill','Move time ms','Refill time ms','Pulsatile error %','Sufficient shift ms'],
     vals.map((x,i)=>{const s=[.4,.5,.6][i];return [[40,50,60][i]+' / '+[60,50,40][i],
       show(s*60000/a.h,2),show((1-s)*60000/a.h,2),show(100*x.D,4),show(x.sufficient,4)];}))+
     '<p>A lower relative error at longer ejection leaves less refill time. The last column is sufficient for a rigid shift alone. A larger shift requires the exact comparison.</p>':
     notice('Enter a shift from zero to half a beat ('+show(30000/a.h,3)+' ms). The optional allocation requires its own justification.'));

   if(id==='SYS'){
     const pairs=v.pairs?.trim().split(/\r?\n/).map(s=>s.split(/[,\t]/).map(x=>x.trim()?Number(x):null));
     const result=P.repeat(pairs);
     write('cv',result?table(['Systemic feature','Runs','Mean mmHg','Sample SD','CV %','Estimate'],['sys','dia'].map(k=>{
       const x=result[k];return [k==='sys'?'Systolic':'Diastolic',pairs.length,show(x.mean),show(x.sd),show(x.cv),x.state];
     }))+notice('The 3% comparison is a point estimate. Within-duty variability remains a separate objective.'):
       notice('Use at least two complete positive pressure pairs, with systolic at least diastolic.'));
   }
   const z=v.fit?.trim()?P.interval(...['a','c','limit','U','B','R0','Rmin','Rmax'].map(k=>num(v,k))):null;
   write('fit',!z?notice('Add the evidence and all eight inputs. Keep the baseline in the tested range.'):
     z.empty?notice('No event volume meets this feature bound inside the tested range.',true):
     notice('Conditional absolute event volume · '+show(z.lo,5)+' to '+show(z.hi,5)+' mL. Intersect with all other features, timing, drive and hydraulic limits.'));
 }
 function write(k,html){document.getElementById(k+'12').innerHTML=html;}
 function refresh(s,log,plane,demo,exportId){
   const {a,v,id,clock}=context(s,log,plane,demo),name=labels[planes.indexOf(id)];
   if(!demo)extras(v,id,a);
   let w;
   try{w=analyse(v,clock);}
   catch(e){
     for(const k of ['event','metric','scalar','compare'])write(k,'');
     write('fig',notice(e.message,v.quality==='invalid'||!!v.raw?.trim()));return;
   }
   const keys=['Q','P'].filter(k=>w[k]),unit=k=>k==='Q'?'L/min':'mmHg';
   const start=num(v,'start'),end=num(v,'end'),window=w.window?[start,end]:null;
   const contact=w.clock?num(v,'contact'):null;
   const checked=v.quality==='clear'&&v.adopt==='yes';
   const checks=[];
   function track(feature,title,x,y,k){
     const u=num(v,k),result=P.tracking(id,feature,x,y,u);
     if(result)checks.push({feature,title,x,y,u,...result});
   }
   if(checked){
     if(id==='OUT'&&w.Q)track('Qmean','Mean flow',w.Q.metrics.mean,a.q,'uq');
     if(w.P){
       track('Pmean','Mean pressure',w.P.metrics.mean,w.P.metrics.refMean,'umean');
       if(id==='SYS')w.P.beats.forEach(({m,ref},i)=>{
         track('Pmax','Systolic · '+(i+1),m.peak.value,ref.peak.value,'umax');
         track('Pmin','Diastolic · '+(i+1),m.low.value,ref.low.value,'umin');
       });
     }
   }
   if(exportId){
     const head=['Build','Run','Trace revision','Plane','Record status','Mode','Rate bpm','Period ms','Signal','Units','Window','Metric','Value'];
     const report=[head],put=(k,units,part,key,x)=>report.push([exportId,v.run,v.ref,id,v.quality||'Unverified',a.mode+1,a.h,clock.periodMs,k,units,part,key,x]);
     for(const k of keys){
       const z=w[k];
       for(const [key,x] of Object.entries(z.metrics))put(k,['D','gain','rho'].includes(key)?'ratio':unit(k),'Period',key,x);
       function emit(title,r){
         for(const [signal,p] of [['Measured',r.m],['Reference',r.ref],['Error',r.e]]){
           for(const [key,b] of [['Max',p.peak],['Min',p.low]]){
             put(k,unit(k),title,signal+' '+key,b.value);put(k,'ms',title,signal+' '+key+' time',b.time);
           }
         }
         if(k==='Q')for(const [signal,f] of [['Measured',r.actual],['Reference',r.target]]){
           put(k,'mL',title,signal+' net',f.net);put(k,'mL',title,signal+' reverse',f.r);
           put(k,'ms',title,signal+' reverse duration',f.minus);
         }
       }
       emit('Period',z.total);
       if(z.event)emit(start+' to '+end+' ms',z.event);
       if(clock.beats===2)z.beats.forEach((r,i)=>emit('Beat '+(i+1),r));
     }
     w.phase.forEach((p,i)=>['measured','reference','delta'].forEach(k=>put('P relative to Q','deg','k='+Number(i+1),k,p[k])));
     for(const c of checks)for(const key of ['x','y','error','limit','u','state'])
       put(c.feature,key==='state'?'decision':unit(c.feature[0]),c.title,({x:'Actual',y:'Target',u:'Expanded uncertainty'})[key]||key,c[key]);
     csv('Waveform_'+exportId+'_'+id,report);return;
   }
   const quick=[];
   if(w.Q)quick.push(['Mean flow',show(w.Q.metrics.mean)+' L/min'],['Flow peak shift',show(w.Q.total.lag,2)+' ms']);
   if(w.P)quick.push(['Mean pressure error',show(w.P.metrics.bias)+' mmHg'],['Max P error¹',show(w.P.total.e.peak.value)+' mmHg']);
   write('fig',(v.quality!=='clear'?notice('Unverified trace · diagnostics only. Review acquisition quality before scalar comparisons.',true):'')+
    (clock.stress?notice('Combined stress duty · compatibility remains open.',true):'')+
    cards(quick)+keys.map(k=>chart(w[k].rows,unit(k),k==='Q'?'Signed flow':'Gauge pressure',window,contact)).join('')+
    `<p class="fine">${name} · ${w.count} samples, largest interval ${show(w.gap,3)} ms. ${w.P?'¹ Maximum signed pressure difference at matching times. ':''}${w.window?'Shading marks the selected interval. ':''}${w.clock?'The dashed vertical marks first contact. ':''}All segments enter the calculations.</p>`);
   let event='';
   if(!w.window)event=notice('Choose an increasing window within one period to inspect a transient and intended reversal.',!!(v.start||v.end));
   else{
     event+='<h3>Event window · '+show(start,2)+' to '+show(end,2)+' ms</h3>';
     if(v.contact&&!w.clock)event+=notice('First contact lies outside the selected window. Relative timing is withheld.',true);
     if(w.P){
       const r=w.P.event;
       event+=chart(w.P.local,'mmHg','Pressure difference',null,contact,true);
       event+=table(['Pressure · mmHg','Min','Time ms','Max','Time ms','Mean'],
         [['Measured',r.m],['Reference',r.ref],['Same-time difference',r.e]].map(([key,z])=>
           [key,show(z.low.value),show(z.low.time),show(z.peak.value),show(z.peak.time),show(z.mean)]));
       if(w.clock)event+='<p>Relative to contact · highest signed difference '+show(r.e.peak.fromContact)+' ms, lowest '+show(r.e.low.fromContact)+' ms. Coincidence alone cannot identify a valve as the cause.</p>';
     }
     if(w.Q){
       const z=w.Q.event;
       event+=table(['Reverse flow','First negative ms','Duration ms','Peak L/min','Inside mL','Outside mL'],
         [['Measured',z.actual,z.otherMeasured],['Reference',z.target,z.otherReference]].map(([title,r,other])=>
           [title,(r.leftCensored?'≤ ':'')+show(r.onset),show(r.minus),show(r.back),show(r.r,5),show(other,5)]));
       event+='<p>Excess reverse volume inside the window · '+show(z.deltaR,5)+' mL. Full period · '+show(w.Q.total.deltaR,5)+' mL. Check flow sign against sensor uncertainty.</p>';
     }
   }
   write('event',event);
   let metrics='<h3>Full-period agreement</h3>'+table(['Channel','Measured mean','Target mean','Bias','RMS error','Centred RMS','D (%)','Gain','Correlation'],
     keys.map(k=>{const z=w[k].metrics;return [unit(k),...[z.mean,z.refMean,z.bias,z.rms,z.ac,z.D==null?null:100*z.D,z.gain,z.rho].map(x=>show(x))];}));
   metrics+='<p>Bias, RMS and centred RMS use the stated units. D is centred error relative to reference pulsation. Gain compares RMS pulsations. Correlation uses zero time shift.</p>';
   if(clock.beats===2)metrics+=table(['Paired error','Common RMS','Alternating RMS'],keys.map(k=>[unit(k),show(w[k].metrics.common),show(w[k].metrics.alt)]));
   metrics+=table(['Beat · channel','Peak','Ref peak','Peak time ms','Ref time ms','Net mL','Ref net mL'],
     keys.flatMap(k=>w[k].beats.map((x,i)=>[(i+1)+' · '+unit(k),show(x.m.peak.value),show(x.ref.peak.value),show(x.m.peak.time),show(x.ref.peak.time),show(x.actual?.net),show(x.target?.net)])));
   if(w.phase.length){
     metrics+=table(['Pressure relative to flow','Measured °','Reference °','Wrapped error °'],w.phase.map((x,i)=>
       [i+1===clock.beats?'Beat · k = '+(i+1):'Alternation · k = 1',show(x.measured),show(x.reference),show(x.delta)]));
     metrics+='<p class="fine">A common delay cancels from relative phase. Keep trigger-based times. Missing or unresolved coefficients have no phase.</p>';
   }
   write('metric',metrics);
   write('scalar',checks.length?table(['Feature','Measured','Target','Error','Limit ±','U','Tracking only'],checks.map(x=>
     [x.title,show(x.x),show(x.y),show(x.error),show(x.limit),show(x.u),x.state]))+
     '<p>Signal units apply. U is expanded uncertainty of the difference. For a pair, use the same verified conservative U for each like peak. No transient safety or waveform verdict follows.</p>':
     (['IN','OUT','SYS'].includes(id)?notice('Requires a checked record, an adopted target and the matching signal. Scalar percentage checks need a non-zero reference.'):''));
   const matches=demo?[]:log.filter(y=>y.plane!==id&&y.run?.trim()===v.run.trim());
   const summary=[];
   for(const r of [v,...matches]){
     try{
       const z=r===v?w:analyse(r,clock);
       summary.push([labels[planes.indexOf(r.plane)],r.quality==='clear'?'Checked':'Unverified',
         show(z.Q?.metrics.mean),show(z.Q?.total.lag,2),show(z.P?.metrics.mean),show(z.P?.total.m.peak.value),show(z.P?.total.e.peak.value)]);
     }catch(err){summary.push([labels[planes.indexOf(r.plane)],'Withheld','—','—','—','—','—']);}
   }
   write('compare',matches.length?'<h3>Same run · local targets</h3>'+table(['Plane','Record','Mean L/min','Q peak shift ms','Mean mmHg','Peak mmHg','Max P error mmHg'],summary)+
     '<p>Confirm common clock, installation and measurement revisions. Values are local comparisons. The table cannot establish a transfer coefficient.</p>':'');
 }
 return {fields,planes,validate,panel,refresh};
};
