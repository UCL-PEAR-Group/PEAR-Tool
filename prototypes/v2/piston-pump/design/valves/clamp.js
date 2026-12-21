/* PEAR S09 • Local elastic clamp screen for the most loaded fastener.
 * All forces in N per bolt, d in mm, effective torque in N m.
 * Use one load case with q and capacity already factored. Apply the same
 * inequalities to every other case and intersect their permissible intervals.
 * References: NASA-STD-5020B §§4.3 and 4.4.3, appendices A.2 (Eq. 24),
 * A.4 (Eqs 47–49) and A.11. The interval inversion below is project algebra.
 * C includes load introduction as well as stiffness. Test Clo = 0 when
 * assessing loss of contact without load-sharing credit. This spring model
 * assumes closed, linear interfaces. It cannot qualify seal compression,
 * leakage, gasket response, prying, shear, installation torsion or fatigue.
 * No fastening instruction. Establish K limits from actual stacks and
 * finishes. Remove running torque and include its uncertainty just once.
 */
const ValveClamp=(()=>{
  'use strict';
  const present=x=>x!==undefined && x!==null && x!=='';
  const requireValue=(ok,msg)=>{if(!ok)throw new RangeError(msg);};
  const finite=Number.isFinite;
  // Suppress round-off-only intervals. This is not a design allowance.
  const wider=(hi,lo)=>hi-lo>32*Number.EPSILON*Math.max(Math.abs(hi),Math.abs(lo));
  function solve(args){
    requireValue(args&&typeof args==='object','Supply bolt-sector data');
    const {q,seat,capacity,Clo,Chi,loss,gain,d,kLo,kHi,err,tSet}=args;
    requireValue([q,seat,capacity,Clo,Chi,loss,gain].every(finite),'Complete force and load-share inputs');
    requireValue(q>=0&&seat>=0&&capacity>0&&loss>=0&&gain>=0,'Use non-negative forces and a positive allowable bolt load');
    requireValue(0<=Clo&&Clo<=Chi&&Chi<=1,'Require 0 ≤ lower share ≤ upper share ≤ 1');
    const group=[d,kLo,kHi,err],hasTorque=group.some(present);
    if(hasTorque){
      requireValue(group.every(finite),'Complete diameter, nut factors and torque error together');
      requireValue(0<d&&0<kLo&&kLo<=kHi&&0<=err&&err<1,'Check thread diameter, ordered positive K factors and fractional error below 1');
    }
    if(present(tSet))requireValue(hasTorque&&finite(tSet)&&tSet>0,'A positive trial setting requires complete torque inputs');

    // Closed contact: Q_bolt = initial + gain + C q. Remaining clamp
    // = initial − loss − (1−C) q. Different extrema can govern the two tests.
    const lower0=seat+loss, upper0=capacity-gain;
    const fMin=lower0+(1-Clo)*q, fMax=upper0-Chi*q;
    requireValue([fMin,fMax].every(finite),'Force outside numeric range');
    const preloadWindow=wider(fMax,fMin);

    // For effective setting T, initial preload lies between T/A and T/B.
    // In preload-only mode use unit multipliers for the inverse force check.
    const A=hasTorque?(d/1000)*kHi/(1-err):1;
    const B=hasTorque?(d/1000)*kLo/(1+err):1;
    requireValue(finite(A)&&finite(B)&&A>=B&&B>0,'Torque conversion outside numeric range');
    const left=A*fMin,right=B*fMax;
    requireValue([left,right].every(finite)&&(fMin===0||left>0)&&(fMax<=0||right>0),'Torque bounds outside numeric range');
    const tMin=hasTorque&&fMax>0?left:null;
    const tMax=hasTorque&&fMax>0?right:null;
    const window=hasTorque&&preloadWindow&&wider(right,left);

    // The width vanishes at qMax. For q ≥ 0 a non-positive intercept
    // leaves no interval even without any separating load.
    const upper=B*upper0, lower=A*lower0, slope=A*(1-Clo)+B*Chi;
    requireValue([upper,lower,slope].every(finite)&&slope>0,'Inverse bound outside numeric range');
    const qMax=wider(upper,lower)?(upper-lower)/slope:null;
    requireValue(qMax===null||finite(qMax)&&qMax>0,'Sector load outside numeric range');
    let trial=null;
    if(present(tSet)){
      // Signed residuals against the pre-separation inequalities only.
      // A negative residual does not predict the post-opening bolt force.
      const fLo=tSet/A,fHi=tSet/B;
      const seatMargin=fLo-fMin,boltMargin=fMax-fHi;
      requireValue([fLo,fHi,seatMargin,boltMargin].every(finite)&&fLo>0,'Trial result outside numeric range');
      trial={fLo,fHi,seatMargin,boltMargin,inside:window&&wider(fLo,fMin)&&wider(fMax,fHi)};
    }
    return {fMin,fMax,preloadWindow,hasTorque,tMin,tMax,window,qMax,trial};
  }
  return {solve};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveClamp;
