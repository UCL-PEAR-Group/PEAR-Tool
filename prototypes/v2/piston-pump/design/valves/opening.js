/* Study 08. Optimistic upper bounds for the prescribed gap-flow reference.
 * F2.414–423, 433 and 687–688. These are analytical inequalities, never a
 * predicted valve trajectory, measured capacity or eligibility disposition.
 * Units: ms, mL, L/min, mm, mm², mm²/ms, kPa and kg/m³.
 */
const ValveOpening=(()=>{
  const finite=Number.isFinite;
  const positive=x=>finite(x)&&x>0;
  const nonnegative=x=>finite(x)&&x>=0;
  const safe=x=>finite(x)?x:null;
  const marker=(3-Math.sqrt(3))/6;
  const events=[['Rising marker',marker],['Rising third',1/3],['Peak',.5],
                ['Falling third',2/3],['Falling marker',1-marker]];
  const shape=u=>16*u*u*(1-u)*(1-u);
  // Invert the area under min(C,S t) for gross V starting from zero area.
  function usableTime(V,C,S){
    if(![V,C,S].every(positive))return null;
    const tau=C/S;
    return safe(V<=C*tau/120?Math.sqrt(120*V/S):60*V/C+tau/2);
  }
  // Exclude the Mode III transfer path until the make-up split is known.
  const applicable=(mode,i)=>Number.isInteger(i)&&i>=0&&i<4&&
    (mode===0?i<2:mode===1||(mode===2&&(i===1||i===2)));

  // B is an upper bound for the WHOLE move. Each optional local bound can
  // tighten the two continuous inequalities. Missing samples do not imply
  // constant measured pressure. Never infer B from mean inlet or peak loss.
  function solve(row,{rho,B,A,R,db,local=[]}={}){
    if(!row||![row.ms,row.peak].every(positive))return null;
    const T=row.ms,Q=row.peak,rate=(64/27)*Q/T;
    const area=positive(db)?Math.PI*db**2/4:null;
    const k=p=>positive(rho)&&nonnegative(p)?safe(.06*Math.sqrt(2000*p/rho)):null;
    const factor=k(B), bounded=nonnegative(A)&&nonnegative(R);
    const C=bounded&&finite(factor)?safe(A*factor):null;
    const S=bounded&&finite(factor)?safe(R*factor):null;
    const slopeLimit=finite(S)?safe(S*T*27/64):null;
    const candidates=[],needs=[],rates=[];
    // From q <= k min(A,Rt), f <= 1 and max f/u = 64/27 at u = 1/3.
    if(finite(C)&&finite(slopeLimit)){
      candidates.push([C,'Maximum area'],[slopeLimit,'Opening at one-third']);
    }
    if(positive(factor)){
      needs.push(Q/factor);
      rates.push(rate/factor);
    }
    let blocked=finite(B)&&B<=0;
    const points=events.map(([name,u],i)=>{
      const t=T*u, f=shape(u), q=Q*f;
      const point=local[i];
      const head=finite(point)&&finite(B)?Math.min(point,B):finite(point)?point:finite(B)?B:null;
      const g=k(head),top=bounded?Math.min(A,R*t):null;
      const need=positive(g)?safe(q/g):null;
      if(finite(head)&&head<=0)blocked=true;
      if(finite(point)&&positive(g)&&finite(need)){
        needs.push(need);
        rates.push(need/t);
      }
      if(finite(point)&&bounded&&finite(g))candidates.push([g*top/f,name]);
      return {name,u,t,q,head,need,top,
        phi:finite(need)&&positive(area)?safe(need/area):null,
        headNeeded:positive(rho)&&positive(top)?safe(rho/2000*(q/(.06*top))**2):null};
    });
    const complete=positive(factor)&&!blocked;
    const areaMin=complete?safe(Math.max(...needs)):null;
    const riseMin=complete?safe(Math.max(...rates)):null;
    const control=candidates.filter(e=>finite(e[0])).sort((a,b)=>a[0]-b[0])[0];
    const cap=blocked?0:complete&&finite(C)&&finite(slopeLimit)&&control?control[0]:null;
    const V=Q*T*(8/15)/60; // ideal gross forward volume, with no return
    const usable=usableTime(V,C,S);
    return {points,rate,T,Q,areaMin,riseMin,blocked,C,S,cap,
      governing:blocked?'No positive pressure':finite(cap)?control[1]:null,
      eqDiameter:positive(areaMin)?safe(Math.sqrt(4*areaMin/Math.PI)):null,
      pressureMin:positive(A)&&positive(R)&&positive(rho)?
        safe(rho/2000*(Math.max(Q/A,rate/R)/.06)**2):null,
      volumeDelay:finite(usable)&&!blocked?safe(T-usable):null};
  }
  return {solve,applicable,usableTime,shape,events};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveOpening;
