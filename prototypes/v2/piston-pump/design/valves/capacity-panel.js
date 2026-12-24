/* Study 27. Keep design targets separate from the independent test request. */
function PumpCapacityView({btn,field,select,input,table,fmt,notice,csv,eb}){
 const O=PumpCapacity,C=PumpCombinations;
 const goals=['minimum','target','maximum'],modes=['all','I','II','III'];
 const valid=(k,v)=>typeof v==='string'&&(k==='goal27'?goals.includes(v):k==='scope27'?modes.includes(v):
    k==='count27'&&v.length<=8&&(v===''||/^\d+$/.test(v)));
 function controls(y){
   return `<h3>Optimise the useful stroke capacity</h3>
   <p>Keep every sizing row. At each bore choose the shortest cylinder meeting your coverage goal. A pair counts once when it fits every selected mode at all three timing splits.</p>
   <div class="three">${field('Goal',select('env.goal27',y.goal27||'minimum',goals,
    ['Required rows only','At least this many pairs','Most pairs, then shortest'],'Capacity goal'))+
    field('Minimum pairs · target only',input('env.count27',y.count27||'','1 to 7191','number')
      .replace('min="0" step="any"','min="1" max="7191" step="1"'))+
    field('Count pairs for',select('env.scope27',y.scope27||'all',modes,
    ['All three modes','I · Single','II · Parallel','III · Transfer'],'Coverage modes'))}</div>
   <div id="capacity27" aria-live="polite"></div>`;
 }
 function clear(){
   for(const id of ['capacity27','motion27']){
     const el=document.getElementById(id);if(el)el.innerHTML='';
   }
 }
 function run(x,designs,y,save,d){
   const summary=document.getElementById('capacity27'),view=document.getElementById('motion27');
   const goal=y.goal27||'minimum',scope=y.scope27||'all',n=y.count27?Number(y.count27):null;
   try{
     const trials=designs.map(b=>{
       const f=O.frontier(x,b,scope),selected=O.choose(x,f,goal,n);
       return {f,selected,p:selected.point};
     });
     const rows=trials.map(({f,selected:a,p})=>[fmt(f.D,2),f.points[0]?.n??'—',f.points.at(-1)?.n??'—',
       p?'<b>'+p.n+'</b>':'—',fmt(p?.net,2),fmt(p?.S,3),p?'<b>'+fmt(p.L,3)+'</b>':'—',
       p?fmt(p.cap,2):'<span class="pill bad">'+eb(a.why)+'</span>']);
     const dry=scope==='I'&&y.mode25==='I'&&designs[0].events.every(e=>e.mode==='I');
     const warnings=trials[0].f.missing.filter(k=>!dry||!['RI bound','RO bound'].includes(k)).concat(y.basis24?.trim()?[]:['Load and limit sources']);
     summary.innerHTML=table(['ID mm','Base pairs','Max pairs','Selected','Net mL/beat','Sweep mm','Length mm','Cap mL or conflict'],rows)+
       '<p class="fine">Mode II values are means over two alternating beats. Net capacity uses the smallest effective delivery area in the coverage modes. Cap mL is geometric sweep at the design stroke. Length is inner faceplate separation. Counts use 7,191 settings in 0.1 L/min and 1 bpm increments.</p>'+
       notice((d?'Illustrative only. ':'')+(warnings.length?'Open · '+warnings.join(', ')+'. ':'')+'Verify pressure, filling and waveform under load. Mode III needs make-up. Pair counts have no physiological weighting.')+
       '<details><summary>Fixed plunger limits for each selected barrel</summary>'+
       table(['ID mm','Rear limit mm','Front limit mm','Geometric travel mm','Centre mm','Drive spare mm'],
         trials.filter(o=>o.p).map(({f,selected:a,p})=>[fmt(f.D),fmt(a.lower,3),fmt(a.upper,3),fmt(a.upper-a.lower,3),
          fmt(p.L/2,3),x.travel==null?'—':fmt(x.travel-p.S,3)]))+
       '<p>Coordinates locate the plunger mid-plane from the inner rod plate. These limits include total end gaps. The command uses only the required part of the travel.</p></details>';
     const active=trials.filter(o=>o.p);
     const q=Number(y.q25),h=Number(y.h25);
     const required=[],test=[];
     for(const {f,selected:a} of active){
       for(const e of f.base.events)required.push([f.D,O.placement(x,a,e)]);
     }
     let err='';
     try{
       for(const {f,selected:a} of active)for(const e of O.request(x,a,q,h,y.mode25,y.split25))test.push([f.D,e]);
     }catch(e){err=e.message;}
     const show=records=>table(['ID mm','Mode','L/min · bpm','mL/beat','Stroke mm','BDC mm','TDC mm','Design used','Travel used','Check'],
       records.map(([D,e])=>[fmt(D),e.mode,e.q+' · '+e.h,fmt(e.V),fmt(e.S,3),fmt(e.bdc,3),fmt(e.tdc,3),
         e.why?'—':fmt(100*e.share,1)+'%',e.why?'—':fmt(100*e.use,1)+'%',e.why?'<span class="pill bad">'+eb(e.why)+'</span>':e.mode==='III'?'Make-up':'Trial']));
     view.innerHTML=!active.length?notice('No barrel meets this goal within the entered limits. Check the conflicts above.',true):
       (err?notice(eb(err),true):show(test))+
       '<p>BDC and TDC locate the plunger mid-plane from the inner rod plate. The reference stays at half the internal length. Design used is the share of the selected sweep. Travel used is the share of geometric travel. Missing endpoints indicate a constraint conflict.</p>'+
       '<details><summary>Reversals for every required duty</summary>'+show(required)+'</details>'+
       '<details><summary>Flow and rate coverage at the selected capacity</summary>'+
       table(['ID mm','First bpm for 2–7','Last bpm for 2–7','At 40 bpm (L/min)','At 180 bpm (L/min)'],
         active.map(({f,selected:a})=>{
           const m=C.model({...a.cfg,ms:scope==='all'?[0,1,2]:[modes.indexOf(scope)-1]},f.D);
           const band=H=>{const b=C.band(m,H);return b.count?fmt(b.min,1)+'–'+fmt(b.max,1):'None';};
           const r=C.range(m,2,7);
           return [fmt(f.D),r?.first??'—',r?.last??'—',band(40),band(180)];
         }))+'<p>Uses the coverage modes and all three timing splits. The test controls affect only the requested pair.</p></details>';
     if(!save)return;
     const records=[['Study 27',save,d?'Illustration':'Trial inputs','Analytical only',y.basis24],['Goal',goal,'Minimum count (target only)',n,'Scope',scope],
       ['Design splits',.4,.5,.6,'All selected coverage modes','Mode III requires replenishment'],['Open',...warnings],
       ['Units','mm, s, L/min, bpm, mL','Origin at inner rod plate, track plunger mid-plane','PEAR pump.pdf pp. 1–3, 9, 15–22, 161'],
       ...['rod','t','cc','cr','use','etaC','etaR','travel','floor','v','a','cap','rear','capObs','rearObs','capAxis','rearAxis'].map(k=>[k,x[k]]),
       ['Bounds L/min','CI','CO','RI','RO'],['Values',...x.bounds],
       ['ID','Mode','Required Q','Required H','Net mL/beat','Required sweep'],
       ...designs.flatMap(b=>b.events.map(e=>[b.D,e.mode,e.q,e.h,e.V,e.S])),
       ['ID','Min pairs','Max pairs','Selected pairs','Design sweep','Selected length','Net capacity mL/beat','Cap swept mL','Rear limit','Front limit','Conflict'],
       ...trials.map(({f,selected:a,p})=>[f.D,f.points[0]?.n,f.points.at(-1)?.n,p?.n,p?.S,p?.L,p?.net,p?.cap,a.lower,a.upper,a.why]),
       ['Test pair',q,h,y.mode25,y.split25,err],['Type','ID','Mode','Q','H','V','Stroke','BDC','TDC','Design fraction','Geometric fraction','Rear spare','Cap spare','Centre min','Centre max','Swept cap mL','Swept rod mL','III shortfall mL','Conflict']];
     for(const [kind,values] of [['Test',test],['Required',required]])for(const [D,e] of values)
       records.push([kind,D,e.mode,e.q,e.h,e.V,e.S,e.bdc,e.tdc,e.why?null:e.share,e.why?null:e.use,e.spareRod,e.spareCap,e.centreMin,e.centreMax,e.Wc,e.Wr,e.mode==='III'?e.deficit:null,e.why]);
     records.push(['ID','Coverage breakpoint','Min inside length','Design sweep','Net capacity mL/beat','Cap swept mL']);
     for(const {f} of trials)for(const p of f.points)records.push([f.D,p.n,p.L,p.S,p.net,p.cap]);
     csv('Capacity_27_'+save,records);
   }catch(e){summary.innerHTML=notice(eb(e.message),true);view.innerHTML='';}
 }
 return {controls,clear,run,valid};
}
