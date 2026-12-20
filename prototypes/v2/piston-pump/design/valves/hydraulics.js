/* Study 05. Source records and installed pulse capacities never share an input.
 * Groups are explicitly reviewed. No automatic pooling across families or units.
 */
const ValveHydraulics=(()=>{
  const check=(ok,why)=>{if(!ok)throw new Error(why);};
  const normal=s=>s.trim().replace(/\s+/g,' ').toLowerCase();
  function summaries({mechanisms,groups}){
    const byRef=new Map(), seen=new Set();
    for(const m of mechanisms){
      for(const r of m.records){
        check(!byRef.has(r.ref),'Duplicate record '+r.ref);
        byRef.set(r.ref,{...r,id:m.id});
      }
    }
    return groups.map(g=>{
      check(g.refs.length>=2,'An individual observation has no group mean');
      const rows=g.refs.map(k=>byRef.get(k));
      const names=new Set();
      const values=rows.map(r=>{
        check(r && r.id===g.id && r.unit===g.unit && r.metric===rows[0].metric &&
          r.quantity===rows[0].quantity,'Incompatible measurement for '+g.measure);
        const design=normal(r.part);
        check(design && !names.has(design) && !seen.has(r.ref),'Repeated evidence '+r.ref);
        names.add(design);seen.add(r.ref);
        // No midpoints from intervals, lower bounds, missing entries or censored rates.
        check(/^\d+(?:\.\d+)?$/.test(r.value) && Number.isFinite(+r.value),'Non-point observation '+r.ref);
        return +r.value;
      });
      return {...g,metric:rows[0].metric,n:values.length,lo:Math.min(...values),hi:Math.max(...values),
        mean:values.reduce((a,b)=>a+b,0)/values.length};
    });
  }

  // §2.56.10–12, F2.689–691. Mode II, unit delivery and fixed rod OD.
  // Inputs are four separately established whole-pulse capacities in L/min,
  // in the order CI, CO, RI, RO. No catalogue coefficient is accepted here.
  function boreWindow({mode,q,s,D,b,etaC=1,etaR=1},bounds){
    if(mode!==1 || etaC!==1 || etaR!==1)return {state:'outside'};
    if(![q,s,D,b].every(Number.isFinite)||q<=0||s<=0||s>=1||D<=0||b<0||b>=1||
      !Array.isArray(bounds)||bounds.length!==4||!bounds.every(v=>Number.isFinite(v)&&v>=0))
      return {state:'unknown'};
    const rod=D*b, q0=15/8*q/s, cap=Math.min(bounds[0],bounds[1]),rear=Math.min(bounds[2],bounds[3]);
    const info={rod,q0,cap,rear};
    if(rod===0)return {...info,state:Math.min(cap,rear)>=q0?'rodless':'empty'};
    // Express these limits as differences to avoid cancellation near q0.
    const emin=(q0-rear)/q0, emax=(cap-q0)/q0;
    if(emax<=0 || emin>=1 || emin>emax)return {...info,state:'empty'};
    const diameter=e=>rod*Math.sqrt((1+e)/(2*e));
    const lowerOpen=emax>=1, lower=lowerOpen ? rod : diameter(emax);
    const upper=emin<=0?null:diameter(emin);
    return {...info,state:'window',lower,upper,lowerOpen};
  }
  return {summaries,boreWindow};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveHydraulics;
