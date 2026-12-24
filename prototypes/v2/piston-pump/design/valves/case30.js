/* Export exactly one accepted geometric test command. The saved valve study
 * remains the editable source. No motor approval or pressure is implied. */
const PumpCase30=(()=>{
 function candidates(trials,demo){
   const rows=[];
   for(const {t,req} of trials){
     const x=t.inputs,p=t.chosen.point;
     if(!p || x.etaC!==1 || x.etaR!==1)continue;
     for(const event of req)for(const r of event.rows){
       if(event.why||r.why||!(r.S>0&&r.S<=p.S+1e-10))continue;
       rows.push({schema:'PEAR-motion-1',source:demo?'example':'trial',drive:t.law.kind,mode:r.mode,
         bore_mm:t.base.D,rod_mm:x.rod,plunger_mm:x.t,cap_gap_mm:x.cc,rod_gap_mm:x.cr,
         utilisation:x.use,design_stroke_mm:p.S,length_mm:p.L,stroke_mm:r.S,
         flow_L_min:r.q,rate_bpm:r.h,move_fraction:r.s,disc_ramp:t.law.b??0});
     }
   }
   return rows;
 }
 function render(trials,demo){
   const host=document.getElementById('case30');
   if(!host)return;
   const cases=candidates(trials,demo);
   host.replaceChildren();
   if(!cases.length){
     host.textContent='No motion case available. Check the test pair, geometry, limits and both delivery ratios. The ideal model requires unit delivery.';
     return;
   }
   const choice=document.createElement('select'),button=document.createElement('button');
   choice.setAttribute('aria-label','Export one test command');
   const key=c=>[c.drive,c.bore_mm,c.mode,c.move_fraction].join('_');
   for(const c of cases){
     const text=[c.bore_mm+' mm',c.drive==='screw'?'Leadscrew':'Disc','Mode '+c.mode,
       c.move_fraction*100+'%',c.flow_L_min+' L/min',c.rate_bpm+' bpm'].join(' · ');
     choice.add(new Option(text,key(c)));
   }
   const previous=host.dataset.selected;
   if(cases.some(c=>key(c)===previous))choice.value=previous;
   choice.onchange=()=>{host.dataset.selected=choice.value;};
   button.type='button';button.textContent='Motion case · JSON';button.id='export30';
   button.onclick=()=>{
     const c=cases[choice.selectedIndex];
     saveBlob(JSON.stringify(c,null,2)+'\n','PEAR_30_'+key(c)+'_'+c.flow_L_min+'L_'+c.rate_bpm+'bpm.json','application/json');
   };
   host.append(choice,button);
 }
 return {candidates,render};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpCase30;
