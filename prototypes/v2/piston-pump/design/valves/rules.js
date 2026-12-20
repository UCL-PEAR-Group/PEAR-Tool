/* Cross-consistency rules on complete combinations. No scores, ratings or automatic passes. */
const ValveReview = (() => {
  const forms = ['Seat insert','Inline body','Wafer','Tube clamp','Unspecified'];
  const locations = ['On plate','Separate line','Unspecified'];
  const control = ['Unspecified','Passive only','Independent commands'];
  const sources = ['Open','Supply make-up','Recirculation','Direct only','Revised path'];
  const placement = {
    M02:'GF 562 needs 10 DN upstream and 5 DN downstream at a pump. See M02 [2].',
    M03:'Genebre 2415 04 excludes pump adjacency. See M03 [2].',
    M04:'Genebre 2430 04 excludes pump adjacency. See M04 [2].',
    M05:'Genebre 2401 09 advises against pump adjacency. Keep this layout out unless the supplier confirms a revision. See M05 [2].'
  };
  function blank() {
    return {name:'', revision:'', control:control[0], source:sources[0], fluid:'Unspecified',
      ports:Array.from({length:4},()=>({id:'',sample:false,form:'Unspecified',location:'Unspecified',part:''})),
      records:[]};
  }
  function assess(set,a,specs) {
    const fail=[],open=[],notes=[];
    if (!set.name.trim() || !set.revision.trim()) open.push('Name the build and give the full drawing and plumbing revision.');
    if (!(a.D && a.db && a.b>0)) open.push('Enter cylinder ID, positive rod ratio and measured common passage. The rodless limit is analytical only.');
    if (a.D && a.db && a.db>=a.D) fail.push('S08 · A single full-diameter port leaves no land for this layout.');
    if (set.source==='Direct only' && a.b>0) fail.push('S02 · A direct hose alone leaves a rod-volume deficit in Mode III, required across the full pack.');
    if (set.source==='Open') open.push('S02 · Specify the source of liquid in Mode III.');
    if (set.source==='Recirculation') notes.push('Subtract the diverted return volume at the external delivery plane.');
    if (set.source==='Revised path') open.push('Supply a new routing diagram and signed volume balance.');
    if (set.control==='Unspecified') open.push('Declare how each path closes, including dwell and power loss.');
    if (set.fluid==='Unspecified') open.push('Declare whether the working liquid contains solid tracers.');
    set.ports.forEach((p,i)=>{
      const ref=specs.find(x=>x.id===p.id), name=ValveDuty.ports[i]+' · ';
      if(!ref) {open.push(name+'Select an element for the full three-mode build.');return;}
      if(p.id==='M12') fail.push(name+'S01 · The two-position selector cannot isolate both routes at dwell.');
      if(['M10','M11'].includes(p.id) && set.control==='Passive only')
        fail.push(name+'S13 · The powered element requires an independent command.');
      if(p.form==='Unspecified'||p.location==='Unspecified'||(!p.sample && !p.part.trim())) open.push(name+'Resolve the part, interface and location.');
      if(p.form!=='Unspecified' && ((p.id==='M11')!==(p.form==='Tube clamp')))
        fail.push(name+'S01 · A pinch head requires a flexible tube in a clamp. Assign the interface of the selected moving element.');
      if(p.sample) {
        if(p.form!=='Unspecified' && p.form!==ref.mountForm) open.push(name+'A different carrier needs a revised drawing and new evidence.');
        if(p.location==='On plate' && placement[p.id]) fail.push(name+placement[p.id]);
        if(p.id==='M02' && set.fluid==='Solid tracers') fail.push(name+'GF excludes media containing solids. See M02 [2].');
        if(p.id==='M01') open.push(name+'Reconcile SXE envelopes and masses before sizing the plate.');
      }
      if (p.location==='Separate line') notes.push('Include line inertia, support reaction, purge and hose volume at the installed pressure planes.');
      if (p.id==='M10'||p.id==='M11') notes.push('Verify simultaneous power, actual shut-off time and the de-energised state. An open actuator can pass reverse flow.');
    });
    return {fail,open,notes:[...new Set(notes)],label:fail.length?'Excluded':open.length?'Incomplete':'Evidence needed'};
  }

  // The exact setting and build snapshot credits one duty only. Never carry it across revisions.
  const key=(set,params)=>JSON.stringify([set.name,set.revision,set.control,set.source,set.fluid,
    set.ports.map(p=>[p.id,p.sample,p.form,p.location,p.part]),params]);
  return {blank,assess,key,forms,locations,control,sources};
})();
