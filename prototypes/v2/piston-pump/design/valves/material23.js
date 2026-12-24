/* Study 23. One material condition and tolerance case at a time.
 * No default properties and no automatic changes to the entered axial limit. */
const Material23=(()=>{
 const J=typeof ValveJoint==='undefined'?require('./joint.js'):ValveJoint;
 const P=typeof ValvePlate==='undefined'?require('./plate.js'):ValvePlate;
 const fields={plate23:'Plate grade, condition and stock form',tube23:'Cylinder grade and stock form',
   basis23:'Source, temperature, exposure, dwell and basis for limits',
   bearing23:'Allowable mean bearing (MPa)',cte23:'Plate α (µm/m·K)',head23:'Plate in grip (mm)'};
 const texts=['plate23','tube23','basis23'];
 const n=v=>v==null||String(v).trim()===''?null:Number(v);
 const label=v=>String(v??'').trim();
 const finite=Number.isFinite;
 const positive=x=>finite(x)&&x>0;
 const near=(a,b)=>Math.abs(a-b)<=64*Number.EPSILON*Math.max(Math.abs(a),Math.abs(b));
 const pick=(o,keys,prefix='')=>Object.fromEntries(keys.map(k=>[k,n(o[prefix+k])]));
 function bearing(v){
   const {hole,inside20,washer,capacity,bearing23}=pick(v,['hole','inside20','washer','capacity','bearing23']);
   if(!(positive(hole)&&inside20>=hole&&washer>inside20))return {};
   const area=Math.PI/4*(washer-inside20)*(washer+inside20);
   if(!positive(area))return {};
   const limit=positive(bearing23)?area*bearing23:null;
   const demand=positive(capacity)?capacity/area:null;
   if((limit!=null&&!positive(limit))||(demand!=null&&!positive(demand)))return {};
   const conflict=limit!=null&&demand!=null&&(limit<capacity||near(limit,capacity));
   return {area,limit,demand,conflict};
 }
 function face(v){
   const x=pick(v,['a','t','E','nu','wLimit','sLimit','t17','head23','cte23','bearing23']);
   const b=bearing(v),open=[],flags=[],edges=[];
   const z={grade:label(v.plate23),basis:label(v.basis23),fluid:label(v.media19),...x,bearing:b,
     fastener:label(v.part),mates:label(v.mates),assembly:label(v.condition20),proofSource:label(v.quality),
     seal:label(v.route19==='gasket'?v.sheetPart19:v.sealPart),stackSource:label(v.ref18),
     tube:label(v.tube23),stack:pick(v,['L','E','nu','alpha','Et','At','alphaTie','plateSum','alphaPlate','dt','extra'],'bar18_'),
     D:null,event:null,edges,open,flags};
   if(!z.grade||!z.basis)open.push('Plate grade and source for the selected condition');
   if(!z.fluid)open.push('Fluid, conditioning and dwell in section 4');
   if(!z.fastener||!z.mates||!z.assembly)open.push('Fastener, mating parts and surface condition in section 3');
   if(!z.seal)open.push('Static seal material');
   if(!b.area||!b.demand||!b.limit)open.push('Supported washer footprint, axial ceiling and bearing limit');
   if(b.conflict)flags.push('The axial ceiling leaves no mean bearing reserve on the plate.');
   for(const k of ['head23','bearing23','t17','a','t','E','wLimit','sLimit']){
     if(x[k]!=null&&!positive(x[k]))flags.push('Check '+(fields[k]||k)+' value.');
   }
   if(x.nu!=null&&!(x.nu> -1&&x.nu<.5))flags.push('Check plate Poisson ratio.');
   if(positive(x.t17)&&positive(x.t)&&x.t>x.t17)flags.push('Check net thickness against stock or document an integral boss.');
   if(positive(x.E)&&positive(x.t)&&x.nu!=null&&x.nu> -1&&x.nu<.5){
     const D=x.E*x.t**3/(12*(1-x.nu**2));
     if(positive(D))z.D=D;else flags.push('Check rigidity scale.');
   }else open.push('Young’s modulus, Poisson ratio and net thickness');
   if(!positive(x.a)||!positive(x.wLimit)||!positive(x.sLimit))open.push('Support radius, centre movement and bending limits');
   try{
     const rows=J.read(v.cases,5,'cases');
     const event=rows.reduce((a,r)=>a&&Math.abs(a.p)>=Math.abs(r.p)?a:r,null);
     if(!event||!event.p)open.push('Non-zero pressure differential');
     else if(positive(x.t)&&positive(x.a)&&x.nu!=null){
       const p=Math.abs(event.p);
       z.event={name:event.name,p_kPa:event.p};
       // Invert w E at a fixed thickness. A unit coefficient does not assign
       // an unknown modulus to the part. Stress is independent of E here.
       const disc=P.solve({...x,p,E:positive(x.E)?x.E:1});
       for(const [edge,r] of Object.entries(disc)){
         const Emin=positive(x.wLimit)?r.w*(positive(x.E)?x.E:1)/x.wLimit:null;
         const tW=positive(x.E)?r.tW:null,tS=r.tS;
         const tMin=tW!=null&&tS!=null?Math.max(tW,tS):null;
         if(Emin!=null&&!positive(Emin))throw Error('Check modulus scale.');
         const governs=tMin==null?'Open':near(tW,tS)?'Both':tW>tS?'Movement':'Stress';
         const reserve=tMin==null?null:x.t-tMin;
         edges.push({edge,Emin,stress:r.stress,tW,tS,tMin,governs,reserve});
         if((tW!=null&&(x.t<tW||near(x.t,tW)))||(tS!=null&&(x.t<tS||near(x.t,tS))))
           flags.push(edge+' edge · no positive net thickness reserve in the pressure reference.');
       }
     }
   }catch(e){flags.push(e.message);}
   return z;
 }
 // The tube and continuous ties have common properties. Never average a
 // disagreement between the two independent symmetric Study 18 records.
 function pair(v,other={}){
   const a=face(v),b=face(other),shared=v.path20==='shared'&&other.path20==='shared';
   const open=[],flags=[],s={};
   const tube=a.tube||b.tube;
   if(!tube)open.push('Cylinder stock and grade');
   if(a.tube&&b.tube&&a.tube!==b.tube)flags.push('Cylinder grade differs between ends.');
   if(!a.stackSource&&!b.stackSource)open.push('Source for the cylinder and tie properties in Study 18');
   const terms=['L','E','nu','alpha',...(shared?['Et','At','alphaTie','dt','extra']:[])];
   for(const k of terms){
     const u=a.stack[k],w=b.stack[k];
     if(u!=null&&w!=null&&u!==w){flags.push('Resolve differing Study 18 values for '+k+'.');s[k]=null;}
     else s[k]=u??w;
   }
   if(!positive(s.L)||!positive(s.E)||s.nu==null||s.nu<=-1||s.nu>=.5||!finite(s.alpha))
     open.push('Tube length, E, Poisson ratio and expansion in Cylinder & FEA');
   const result={local:a,tube,shared,properties:s,open,flags,free_um:null,shift_N:null};
   if(!shared)return result;
   if(!positive(a.head23)||!positive(b.head23)||!finite(a.cte23)||!finite(b.cte23))
     open.push('Actual plate grip and expansion at both ends');
   if(!positive(s.Et)||!positive(s.At)||!finite(s.alphaTie)||!positive(s.dt)||!finite(s.extra)||s.extra<0)
     open.push('Tie properties, effective area, rise and extra compliance in Cylinder & FEA');
   const count=n(v.n),bore=n(v.bore),od=n(v.od);
   if(!Number.isInteger(count)||count<3||count>360||!positive(bore)||!(od>bore)||
      count!==n(other.n)||bore!==n(other.bore)||od!==n(other.od))
     open.push('Matching shared bolt count and tube geometry');
   if(a.fastener&&b.fastener&&a.fastener!==b.fastener)flags.push('Shared fastener identity differs.');
   if(open.length||flags.length)return result;
   const grip=s.L+a.head23+b.head23;
   const area=Math.PI/4*(od-bore)*(od+bore);
   const difference=(s.alpha-s.alphaTie)*s.L+(a.cte23-s.alphaTie)*a.head23+(b.cte23-s.alphaTie)*b.head23;
   const free=difference*s.dt/1000;
   const compliance=s.L/(s.E*area)+grip/(count*s.Et*s.At)+s.extra*1e-6;
   const shift=free/(1000*count*compliance);
   if(!positive(compliance)||!finite(free)||!finite(shift))flags.push('Check thermal scale and units.');
   else {result.free_um=free;result.shift_N=shift;}
   return result;
 }
 return {face,pair,fields,texts,bearing};
})();
if(typeof module==='object'&&module.exports)module.exports=Material23;
