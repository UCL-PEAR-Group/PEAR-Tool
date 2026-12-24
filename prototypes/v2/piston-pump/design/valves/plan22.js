/* Study 22 · the signed event, sector boundaries and probe locations travel
 * together. No as-built tension or FE result is inferred from a torque. */
const Plan22=(()=>{
 const node=typeof module==='object'&&module.exports;
 const C=node?require('./contact.js'):ValveContact;
 const J=node?require('./joint.js'):ValveJoint;
 const M=node?require('./material23.js'):Material23;
 const L=node?require('./land22.js'):Land22;
 const H=node?require('./fastener20.js'):Fastener20;
 const must=(ok,m)=>{if(!ok)throw Error(m);};
 const optional=v=>v==null||String(v).trim()===''?null:Number(v);
 const wrap=a=>((a%360)+360)%360;
 function probes(x,id,extra){
   const R=C.budget(x).diameter/2,points=new Map(),sign=id==='rear'?-1:1;
   function mark(angle,tag){
     must(Number.isFinite(angle),'Supply finite probe angles in degrees.');
     const a=wrap(angle);
     const key=wrap(+a.toFixed(8));
     if(points.has(key)){const tags=points.get(key).tags;if(!tags.includes(tag))tags.push(tag);return;}
     const t=a*Math.PI/180;
     points.set(key,{angle:a,tags:[tag],X:sign*R*Math.cos(t),Y:R*Math.sin(t),normalZ:sign});
   }
   for(let j=0;j<x.n;j++){
     mark(x.phi%360+360*j/x.n,'Bolt '+(j+1));
     mark(x.phi%360+360*(j+.5)/x.n,'Midpoint after '+(j+1));
   }
   for(const [j,p] of J.read(x.ports,4,'ports').entries()){
     if(p.x||p.y)mark(180*Math.atan2(p.y,p.x)/Math.PI,'Envelope axis '+(j+1));
   }
   if(extra?.trim())for(const t of extra.trim().split(/[,\s]+/)){
     must(t!==''&&Number.isFinite(Number(t)),'Separate extra angles with commas or spaces.');
     mark(Number(t),'Local feature');
   }
   return [...points.values()].sort((a,b)=>a.angle-b.angle).map((p,i)=>({...p,probe:'P'+(i+1)}));
 }
 function record(raw,id,resolved){
   const {x,r}=resolved;
   const t=r.rows.find(e=>e.name===raw.test16);
   must(x.route19==='ring','Choose an O-ring and hard stops. Gaskets need a different contact model.');
   must(['shared','local','blind'].includes(x.path20),'Choose the fastener load path.');
   must(t?.b,'Complete the Joint pattern and select the simultaneous event.');
   must(x.ref?.trim()&&raw.ref16?.trim(),'Supply the drawing and event reference.');
   const forces=C.parse(raw.forces16),line=optional(raw.line16),U=optional(raw.tol16);
   const {bore,od,gOD,width,n,pcd,phi}=x;
   const args={bore,od,gOD,width,n,pcd,phi,total:t.b.total,mx:t.mx,my:t.my,line,forces,U};
   const {length}=C.budget(args);
   must(!forces.length||forces.length===n,'Supply one service tension per bolt or leave the list blank.');
   must(line===null||Number.isFinite(line)&&line>=0,'Check the additional line reaction.');
   let prediction=null;
   if(forces.length&&line!==null){
     const {contact,sectors,totals,residual,valid,robust}=L.solve(args);
     prediction={valid,robust,sectors,totals,residual,minMPa:contact.min,minBoundMPa:contact.lower};
   }
   const g=r.packing,ports=J.read(x.ports,4,'ports');
   const limits={open_um:g?1000*g.open:null,close_um:g?.jointClose!=null?1000*g.jointClose:null,
     spread_um:optional(raw.spread16),capacity_N:x.capacity??null};
   must(limits.spread_um==null||limits.spread_um>0,'Use a positive spread limit or leave it open.');
   return {args,prediction,limits,probes:probes(x,id,raw.extra22),length,
     bolts:t.b.stations.map(({i,x,y,angle})=>({i,angle,X:id==='rear'?-x:x,Y:y,physical:id+'-'+i})),
     designRef:x.ref,eventRef:raw.ref16,case:t.name,retention:x.path20,
     load:{p_kPa:t.p,axial_N:t.external,mx_Nm:t.mx,my_Nm:t.my,seal_mm:x.seal,excluded_mm:x.rod},
     plate:{od_mm:x.plate,net_mm:x.t??null,modulus_MPa:x.E??null,nu:x.nu??null,hole_mm:x.hole,ports},
     toolGap_mm:t.b.toolGap,webMargin_mm:t.b.webMargin,
     conflicts:r.conflicts,missing:r.missing};
 }
 function build({cap,rear,build,key,read,fit,torque}){
   const design=cap.id22?.trim(),protocol=cap.protocol22?.trim();
   must(/^[a-z0-9][a-z0-9_.-]{0,63}$/i.test(design||''),'Use a short design ID with letters, numbers, dots, hyphens or underscores.');
   must(protocol,'Identify the common duty, supports, datum and preload protocol.');
   const control=cap.control22;
   must(['equal','installed'].includes(control),'Select the load policy for this comparison.');
   const faces={};
   for(const [id,raw] of Object.entries({cap,rear})){
     try{faces[id]=record(raw,id,read(raw,false,id,fit));}
     catch(e){throw Error((id==='cap'?'Cap':'Rod')+' · '+e.message);}
   }
   const a=faces.cap,b=faces.rear;
   if(control==='equal')for(const f of [a,b])must(f.args.forces.length===f.args.n&&f.args.forces.some(v=>v>0),'Enter the planned service tensions on both faces for equal-total comparison.');
   must(a.case===b.case,'Match simultaneous event names on both ends.');
   must(a.args.bore===b.args.bore&&a.args.od===b.args.od,'Confirm common barrel dimensions.');
   if(a.retention==='shared'||b.retention==='shared'){
     const flags=H.shared(cap,rear);
     must(!flags.length,flags.join(' '));
     const n=a.args.n,pitch=360/n,phase=(180-a.args.phi%360-b.args.phi%360)/pitch;
     must(n===b.args.n&&a.args.pcd===b.args.pcd&&Math.abs(phase-Math.round(phase))*pitch<1e-7,'Align the shared tie axes in both exterior views.');
     for(const [j,bolt] of a.bolts.entries()){
       const k=((Math.round(phase)-j)%n+n)%n;
       bolt.physical=b.bolts[k].physical='Tie-'+(j+1);
       if(a.args.forces.length&&b.args.forces.length){
         must(a.args.forces[j]===b.args.forces[k],'Give one common service tension per physical tie in mirrored order.');
       }
     }
   }
   for(const [id,raw,other] of [['cap',cap,rear],['rear',rear,cap]]){
     const r=torque(raw,id,fit,other);
     faces[id].materials=M.pair(raw,other);
     faces[id].tightening={group:r.group,status:r.status,open:r.open,conflicts:r.conflicts,rows:r.rows};
   }
   return {schema:'PEAR-22',design,case:a.case,protocol,control,build,key,faces,
     status:'FEA preparation only. S09 and S11 open. No matrix score.'};
 }
 return {record,build,probes};
})();
if(typeof module==='object'&&module.exports)module.exports=Plan22;
