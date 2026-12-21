/* PEAR S08 · F2.695–698. Circular port envelopes and concentric restrictions.
 * All lengths in mm. One centre per port through the full depth of a single face.
 * R = null selects a bore-limited edge. g = null removes the central obstruction.
 * Input envelopes and required gaps already contain the specified tolerance stack.
 */
const ValveRadial = (() => {
  const finite = Number.isFinite;
  const nonnegative = x => finite(x) && x >= 0;
  const positive = x => finite(x) && x > 0;
  function requireValid(ok) {
    if (!ok) throw new RangeError('Invalid radial fit input');
  }
  // Remove only round-off at coincidence, scaled to the local dimensions.
  // This is not an engineering tolerance or an allowance for missing evidence.
  function difference(a,b) {
    const delta = a-b;
    return Math.abs(delta) <= 8*Number.EPSILON*Math.max(Math.abs(a),Math.abs(b)) ? 0 : delta;
  }

  function solve(rows,D=null,centres=null) {
    requireValid(Array.isArray(rows) && rows.length>0 && (D===null || positive(D)));
    if (centres!==null) {
      requireValid(nonnegative(centres.ri) && nonnegative(centres.ro) &&
        nonnegative(centres.theta) && centres.theta<=360);
    }
    let Li=0, Lo=0, P=0, mi=null, mo=null, Hi=null, Ho=null;
    const depths=[];
    for (const row of rows) {
      requireValid(row && typeof row.name==='string' && row.name.trim().length);
      const {name,R,g,bi,bo,ei,eo,wi,wo,s}=row;
      requireValid((R===null || nonnegative(R)) && (g===null || nonnegative(g)) &&
        positive(bi) && positive(bo) && [ei,eo,wi,wo,s].every(nonnegative));
      const li=g===null ? 0 : (g+bi)/2+wi;
      const lo=g===null ? 0 : (g+bo)/2+wo;
      const p=(bi+bo)/2+s, i=ei+bi/2, o=eo+bo/2;
      requireValid([li,lo,p,i,o].every(finite));
      const rad=R===null ? (D===null ? null : D/2) : R;
      const ui=rad===null ? null : difference(rad,i);
      const uo=rad===null ? null : difference(rad,o);
      depths.push({name,Li:li,Lo:lo,Ui:ui,Uo:uo,P:p});
      Li=Math.max(Li,li);
      Lo=Math.max(Lo,lo);
      P=Math.max(P,p);
      if (R===null) {
        mi=Math.max(mi??0,i);
        mo=Math.max(mo??0,o);
      } else {
        Hi=Math.min(Hi??Infinity,ui);
        Ho=Math.min(Ho??Infinity,uo);
      }
    }

    // Enlarging the bore cannot correct a violation of a fixed outer radius.
    const hard=[];
    if (Hi!==null) {
      requireValid(finite(Hi+Ho));
      if (difference(Hi,Li)<0) hard.push('Fixed inlet radius');
      if (difference(Ho,Lo)<0) hard.push('Fixed outlet radius');
      if (difference(Hi+Ho,P)<0) hard.push('Fixed pair separation');
    }
    const terms=[];
    if (mi!==null) {
      const add=(name,value)=>{requireValid(finite(value));terms.push({name,value});};
      add('Inlet radial fit',2*(Li+mi));
      add('Outlet radial fit',2*(Lo+mo));
      add('Bore pair separation',P+mi+mo);
      if (Hi!==null) {
        add('Bore inlet and fixed outlet',2*(P+mi-Ho));
        add('Bore outlet and fixed inlet',2*(P+mo-Hi));
      }
    }
    const Dmin=hard.length ? null : Math.max(0,...terms.map(t=>t.value));
    const governing=hard.length ? [] :
      terms.filter(t=>difference(t.value,Dmin)===0).map(t=>t.name);
    const out={Dmin,hard,terms,governing,Li,Lo,Ui:null,Uo:null,P,mi,mo,Hi,Ho,
      marginI:null,marginO:null,marginPair:null,fit:null,witness:null,fixed:null,depths};
    if (D===null) return out;
    const Ui=mi===null ? Hi : Math.min(Hi??Infinity,difference(D/2,mi));
    const Uo=mo===null ? Ho : Math.min(Ho??Infinity,difference(D/2,mo));
    requireValid(finite(Ui+Uo));
    const marginI=difference(Ui,Li),marginO=difference(Uo,Lo),marginPair=difference(Ui+Uo,P);
    const fit=!hard.length && Math.min(marginI,marginO,marginPair)>=0;
    Object.assign(out,{Ui,Uo,marginI,marginO,marginPair,fit});
    if (fit) {
      // Reserve t requires both intervals to shrink by t at each end and
      // the pair distance to exceed P by t. The last test costs 3t in total.
      const reserve=Math.min(marginI/2,marginO/2,marginPair/3);
      out.witness={ri:Ui-reserve,ro:Uo-reserve,theta:180,reserve};
    }
    if (centres!==null) {
      const {ri,ro,theta}=centres;
      // Half-angle expression retains precision for nearly coincident centres.
      const angle=Math.min(theta,360-theta)*Math.PI/360;
      const distance=theta===180 ? ri+ro :
        Math.hypot((ri-ro)*Math.cos(angle),(ri+ro)*Math.sin(angle));
      requireValid(finite(distance));
      const a=Math.min(difference(ri,Li),difference(Ui,ri));
      const b=Math.min(difference(ro,Lo),difference(Uo,ro));
      const p=difference(distance,P);
      out.fixed={ri,ro,theta,distance,marginI:a,marginO:b,marginPair:p,
        fit:fit && Math.min(a,b,p)>=0};
    }
    return out;
  }
  return {solve};
})();
if (typeof module==='object' && module.exports) module.exports=ValveRadial;
