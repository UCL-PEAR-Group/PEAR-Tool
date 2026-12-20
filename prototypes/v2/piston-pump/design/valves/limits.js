/* Study 07. Conditional bounds only. No scoring, agency to set limits or
 * defaults for bench measurements. All times in ms. L/min for pulse flows,
 * mL/min for leakage. See GUI_REVIEW.md for derivations and applicability. */
const ValveLimits=(()=>{
  const finite=Number.isFinite, positive=x=>finite(x)&&x>0, nonneg=x=>finite(x)&&x>=0;
  const value=x=>finite(x)?x:null;

  // Study 06 p. 2. I and L are gauge, Pmin and Patm absolute, all in kPa.
  // R bounds chamber pressure minus the local minimum. Repeat for each instant.
  function inlet(I,L,Pmin,Patm,R){
    if(!finite(I)||!finite(L)||!positive(Pmin)||!positive(Patm)||!nonneg(R))return null;
    return value(I-Math.max(L,Pmin-Patm+R));
  }
  // F2.326-328. Extra force per kPa and shared drive sensitivity on advance.
  // D in mm, b is the rod/cylinder diameter ratio. Excludes Mode III return.
  function pair({mode,D,b}){
    if(![1,2].includes(mode)||!positive(D)||!nonneg(b)||b>=1)return null;
    const cap=Math.PI*D*D/4000, rear=(1-b*b)*cap;
    if(!positive(cap)||!positive(rear)||!positive(1/(cap+rear)))return null;
    return {rearN:rear,exchange:rear/cap,equalKPaPerN:1/(cap+rear)};
  }

  // F2.419. The ideal unsplit quintic's steepest rise is a possible timestamp.
  // No mechanical port flow is substituted for an approved lower envelope.
  function marker({mode,q,h,s,etaC=1}){
    if(mode!==0||etaC!==1||!positive(q)||!positive(h)||!positive(s)||s>=1)return null;
    const u=(3-Math.sqrt(3))/6, f=u**3*(10-15*u+6*u*u), V=1000*q/h;
    const row=T=>{
      const mean=60*V/T;
      return {flow:5*mean/6,time:T*u,duration:T*(1-2*u),pre:V*f,
        remaining:60*V*(1-f)/(T*(1-u)),msPerLmin:T*Math.sqrt(3)/(10*mean)};
    };
    return {outlet:row(60000*s/h),inlet:row(60000*(1-s)/h)};
  }
  // Floor and ceiling are independently qualified for the same sustained interval.
  function band(floor,ceiling){
    return nonneg(floor)&&nonneg(ceiling)?value(ceiling-floor):null;
  }
  // Event difference on a common unwrapped clock. No physical guard deducted here.
  function gap(next,seat,u){
    return finite(next)&&finite(seat)&&nonneg(u)?value(next-seat-u):null;
  }
  // Duration from final seating to end of window. All remaining volume in
  // mL passes after first opposing unseat. Assumes instantaneous full capacity.
  function latest(windowMs,need,capacity){
    return positive(windowMs)&&positive(need)&&positive(capacity)?
      value(windowMs-60*need/capacity):null;
  }
  // One direction, one approved allocation in mL, after removing any transient.
  function leak(allocated,transient,duration){
    return nonneg(allocated)&&nonneg(transient)&&positive(duration)?
      value(60000*(allocated-transient)/duration):null;
  }
  // Unwrapped magnitude at beat frequency. A common delay cancels.
  function phase(h,lag){return positive(h)&&nonneg(lag)?value(0.006*h*lag):null;}
  // Triangle inequality and RMS bound for signed flows in the same window.
  function reversal(ms,rmse){return positive(ms)&&nonneg(rmse)?value(ms*rmse/60):null;}
  return {inlet,pair,marker,band,gap,latest,leak,phase,reversal};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveLimits;
