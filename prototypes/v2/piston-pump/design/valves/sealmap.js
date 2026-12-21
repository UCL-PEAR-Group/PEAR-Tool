/* PEAR Study 16. One static seal, one face and one simultaneous event.
 * Each signed motion is the relative local change in closed gland height
 * from the same reference as the Study 15 budgets. Opening is positive.
 * Use µm, degrees and µm/degree. Do not substitute centre flexure or
 * combine different phases, faces or measurement reference conditions.
 *
 * U is a pointwise absolute allowance, counted once per station. Treat
 * an expanded uncertainty as a design bound only on a stated basis.
 * A statistical coverage interval does not guarantee simultaneous coverage.
 * A slope limit needs independent evidence over the entire circumference.
 * The resulting geometric screen cannot establish leakage or validation.
 */
const ValveSealMap=(()=>{
  'use strict';
  const finite=Number.isFinite;
  const need=(ok,msg)=>{if(!ok)throw new RangeError(msg);};
  const blank=x=>x==null||typeof x==='string'&&!x.trim();
  const real=/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/;
  function number(x,msg){
    if(typeof x==='string'){
      x=x.trim();
      need(real.test(x),msg);
      // A non-zero decimal that underflows must not become a stated zero.
      need(+x!==0||!/[1-9]/.test(x.split(/[eE]/)[0]),msg);
      x=Number(x);
    }
    need(finite(x),msg);
    return x;
  }
  function optional(x,label,allowZero){
    if(blank(x))return null;
    const msg=label+(allowZero?' must be non-negative.':' must be positive.');
    const n=number(x,msg);
    need(allowZero?n>=0:n>0,msg);
    return n;
  }
  function stations(data){
    if(blank(data))return [];
    need(typeof data==='string','Supply rows of angle and signed local opening.');
    const rows=data.split(/\r\n?|\n/).filter(s=>s.trim()).map((row,i)=>{
      const parts=row.split(/[,\t]/);
      const msg='Check seal row '+(i+1)+'. Enter angle in degrees and signed motion in µm.';
      need(parts.length===2,msg);
      const a=number(parts[0],msg)%360;
      const angle=a<0?360+a:a;
      return {angle:angle===360||angle===0?0:angle,motion:number(parts[1],msg)};
    });
    return rows.sort((a,b)=>a.angle-b.angle);
  }
  const tol=(a,b)=>32*Number.EPSILON*Math.max(Math.abs(a),Math.abs(b));
  const margin=(a,b)=>Math.abs(a-b)<=tol(a,b)?0:a-b;
  function solve(input={}){
    need(input&&typeof input==='object','Supply seal map inputs.');
    const samples=stations(input.data),count=samples.length;
    const U=optional(input.U,'Station uncertainty',true);
    const slope=optional(input.slope,'Slope bound',true);
    const open=optional(input.open,'Opening allowance',false);
    const close=optional(input.close,'Closure allowance',false);
    const spread=optional(input.spread,'Peak-to-peak limit',false);
    const missing=[],conflicts=[];
    if(!count)missing.push('Local motion samples');
    if(U===null)missing.push('Station uncertainty');
    if(slope===null)missing.push('Independent slope bound');
    if(open===null)missing.push('Opening allowance');
    if(close===null)missing.push('Closure allowance');
    const out={samples,count,U,slope,open,close,spread,missing,conflicts,
      min:null,max:null,span:null,gap:null,gapStart:null,gapEnd:null,
      requiredSlope:null,inconsistent:null,observedConflict:null,sampledConflict:null,
      sample:null,full:null,betweenUnknown:true};
    if(!count)return out;
    let min=Infinity,max=-Infinity,gap=0;
    for(let i=0;i<count;i++){
      const s=samples[i],next=samples[(i+1)%count];
      min=Math.min(min,s.motion);
      max=Math.max(max,s.motion);
      const distance=i===count-1?(360-s.angle)+next.angle:next.angle-s.angle;
      need(distance>tol(360,0),'Use distinct angles after wrapping the circle.');
      if(distance>gap){
        gap=distance;
        out.gapStart=s.angle;
        out.gapEnd=next.angle;
      }
    }
    function bounds(allowance){
      const lo=min-allowance,hi=max+allowance,span=hi-lo;
      const openLeft=open===null?null:margin(open,hi);
      const closeLeft=close===null?null:margin(close,-lo);
      const spreadLeft=spread===null?null:margin(spread,span);
      const checks=[openLeft,closeLeft,spreadLeft].filter(x=>x!==null);
      need([lo,hi,span,...checks].every(finite),'Seal motion bounds exceed the numerical range.');
      const ok=checks.some(v=>v<=0)?false:open===null||close===null?null:true;
      return {lo,hi,span,openLeft,closeLeft,spreadLeft,ok};
    }
    const raw=bounds(0);
    Object.assign(out,{min,max,span:raw.span,gap,observedConflict:raw.ok===null?null:!raw.ok});
    if(U===null)return out;
    out.sample=bounds(U);
    out.sampledConflict=out.sample.ok===null?null:!out.sample.ok;
    if(out.sampledConflict)conflicts.push('No positive motion reserve at sampled stations under the stated allowance');
    // Every pair must admit an actual difference no larger than slope
    // times its shortest circular separation. Matching this lower bound
    // cannot establish the unsampled slope or justify its use as an input.
    let requiredSlope=0,inconsistent=false;
    for(let i=0;i<count;i++)for(let j=0;j<i;j++){
      const a=samples[i],b=samples[j];
      const arc=Math.min(a.angle-b.angle,(360-a.angle)+b.angle);
      const diff=Math.abs(a.motion-b.motion);
      const excess=Math.max(0,margin(diff,2*U));
      requiredSlope=Math.max(requiredSlope,excess/arc);
      // The modulo of a decimal such as 360.1 need not be exactly 0.1.
      // Only suppress differences due to rounding in positions and readings.
      if(slope!==null&&excess-slope*arc>tol(a.motion,b.motion)+slope*tol(360,0))inconsistent=true;
    }
    need(finite(requiredSlope),'Required slope exceeds the numerical range.');
    out.requiredSlope=requiredSlope;
    if(slope===null)return out;
    out.inconsistent=inconsistent;
    if(out.inconsistent){
      conflicts.push('The slope bound is inconsistent with station differences even after uncertainty');
      return out;
    }
    // Every unsampled angle lies within gap/2 of at least one station.
    // The extrema can each worsen by slope × gap/2. The spread therefore
    // includes two such terms. A missing reserve triggers a review, not a
    // prediction that the hardware will reach the conservative extreme.
    out.full=bounds(U+slope*(gap/2));
    out.betweenUnknown=false;
    if(!out.sampledConflict&&out.full.ok===false)conflicts.push('No positive motion reserve in the full-circle bound');
    return out;
  }
  return {solve};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveSealMap;
