/* Study 06. Planning scales at the external delivery plane, not valve ratings.
 * F2.461–462, PDS P01 and P03. Inputs use the same units as ValveDuty.
 * These functions have no access to offers, mechanism means or approval flags.
 */
const ValveAcceptance=(()=>{
  function scales({mode,q,h,s}){
    if(![0,1,2].includes(mode)||![q,h,s].every(Number.isFinite)||q<=0||h<=0||s<=0||s>=1)
      throw new RangeError('Invalid compatible-case inputs');
    const beats=mode===1?2:1, beatMs=60000/h, periodMs=beats*beatMs;
    const target=1000*beats*q/h;
    return {beats,periodMs,target,flowTolerance:0.02*q,volumeTolerance:0.02*target,
      advanceMs:beatMs*s,returnMs:beatMs*(beats===2?s:1-s),
      holdMs:beats===2?beatMs*(1-s):0,stress:q===7&&h===180};
  }
  // A signed margin is positive in the permissible direction. The uncertainty
  // supplied is for this residual, including common-channel and timing effects.
  function interval(margin,u,strict=false){
    if(![margin,u].every(Number.isFinite)||u<0)return 'Inconclusive';
    if(strict ? margin>u : margin>=u)return 'Inside';
    if(strict ? margin<=-u : margin< -u)return 'Outside';
    return 'Inconclusive';
  }
  // One necessary scalar condition. The reference limit is the PDS value.
  // Forward and reverse are average gross mL per mechanical period at the SAME
  // external plane. UQ is expanded uncertainty of the mean error in L/min.
  function netFlow(settings,forward,reverse,UQ){
    const a=scales(settings);
    if(![forward,reverse,UQ].every(n=>Number.isFinite(n)&&n>=0))
      return {state:'Inconclusive'};
    const signed=forward-reverse, u=UQ*a.periodMs/60;
    const margin=a.volumeTolerance-Math.abs(signed-a.target);
    const remaining=(a.flowTolerance-UQ)*a.periodMs/60;
    return {state:interval(margin,u),signed,remaining,mean:60*signed/a.periodMs};
  }
  // F2.441. next and seated are on one unwrapped clock, guard is a
  // physical separation, independent of measurement uncertainty. All in ms.
  function closure(next,seated,guard,u){
    if(![next,seated,guard].every(Number.isFinite)||guard<0)
      return {state:'Inconclusive'};
    const margin=next-seated-guard;
    return {state:interval(margin,u),margin};
  }
  return {scales,interval,netFlow,closure};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveAcceptance;
