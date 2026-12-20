/* Review arithmetic. Only the technical catalogue can supply observations.
 * Each distinct design or published cohort gets one vote per declared stratum. */
const ValveMatrices = (() => {
  const normal = value => value.trim().toLowerCase().replace(/\s+/g,' ');
  function summarise({products, observations}) {
    const designs = new Map(), ids = new Set(), groups = new Map();
    for(const p of products) {
      const key = JSON.stringify([normal(p.manufacturer),normal(p.part)]);
      if(ids.has(key) || designs.has(p.id)) throw Error('Duplicate technical identity '+p.id);
      ids.add(key);
      designs.set(p.id,p);
    }
    for(const o of observations) {
      const p = designs.get(o.product);
      if(!p || !o.metric.trim() || !o.group.trim() || !o.source.trim()) throw Error('Incomplete observation');
      if(o.value == null || o.value==='') continue;
      if(!Number.isFinite(o.value)) throw Error('Expected a numeric observation');
      const id = p.mechanism, key = JSON.stringify([id,o.metric,o.group,p.study]);
      if(!groups.has(key)) groups.set(key,{id,metric:o.metric,group:o.group,study:p.study,values:new Map()});
      const values = groups.get(key).values;
      if(!values.has(p.id)) values.set(p.id,new Set());
      values.get(p.id).add(o.value);
    }
    return Array.from(groups.values(),({id,metric,group,study,values})=>{
      const points = [...values.values()];
      const conflict = points.some(s=>s.size!==1);
      const a = points.map(s=>s.values().next().value);
      const n = a.length;
      return {id,metric,group,study,n,conflict,refs:[...values.keys()],
        mean: conflict || n<2 ? null : a.reduce((t,x)=>t+x,0)/n,
        lo:conflict?null:Math.min(...a),hi:conflict?null:Math.max(...a)};
    });
  }

  // Both monetary inputs use one declared GBP tax basis.
  // Missing costs must not be silently replaced by zero.
  function quoteTotal({qty,unit,other}) {
    const values = [qty,unit,other];
    if(!values.every(x=>['string','number'].includes(typeof x) && String(x).trim()!=='' && Number.isFinite(+x) && +x>=0)) return null;
    if(!Number.isSafeInteger(+qty) || +qty===0) return null;
    const total = +qty * +unit + +other;
    return Number.isFinite(total) ? total : null;
  }
  function amounts({qty,pack,price,delivery,vat}) {
    const valid=[qty,pack].every(n=>Number.isSafeInteger(+n)&&+n>0);
    const packs=valid?Math.ceil(+qty / +pack):null;
    const units=valid?packs * +pack:null;
    const total=valid && ['VAT included','VAT excluded'].includes(vat)
      ? quoteTotal({qty:packs,unit:price,other:delivery}) : null;
    return {packs,units,total};
  }
  return {summarise,quoteTotal,amounts};
})();
if(typeof module!=='undefined' && module.exports) module.exports=ValveMatrices;
