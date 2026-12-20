/* Study 10 • necessary first-reach bounds. This is a closed-form comparison,
 * not a trajectory or a gate. Refer to GUI_REVIEW.md for assumptions, proof
 * and units. Never substitute the Study 08 local pressure for a force bound.
 */
const ValveDynamics=(()=>{
  const {PI,sqrt,sin,cos,exp,expm1,max,min}=Math;
  const finite=Number.isFinite, pos=x=>finite(x)&&x>0, nn=x=>finite(x)&&x>=0;
  const angular=id=>id==='M04'||id==='M05';
  const mapped=id=>id==='M09'||id==='M11';
  const active=id=>id==='M10'||id==='M11';
  // Unit step to the first peak. M in N s²/mm or N mm s²/rad. T in seconds.
  // extra = 1/J - k is evaluated directly in the decaying tail.
  function step(M,b,k,T){
    if(!pos(M)||!nn(b)||!nn(k)||!pos(T))return null;
    const a=b/(2*M),u=k/M,w2=u-a*a;
    if(![a,u,w2].every(finite))return null;
    const t=w2>0?min(T,PI/sqrt(w2)):T;
    const r=b*t/M,s=u*t*t;
    let J,extra;
    if(max(r,sqrt(s))<0.1){
      // Normalised Taylor expansion prevents cancellation at short times.
      let p=0,q=.5,total=q;
      for(let n=3;n<=14;n++){
        const c=-(r*(n-1)*q+s*p)/(n*(n-1));
        total+=c;p=q;q=c;
      }
      J=t*t/M*total;
    }else if(k===0){
      J=(t+M/b*expm1(-r))/b;
    }else{
      let phi,gain;
      if(w2>0){
        const w=sqrt(w2);
        phi=exp(-a*t)*(cos(w*t)+a*sin(w*t)/w);
        gain=1-phi;
      }else{
        // Also valid for a repeated root. Use the slow pole and expm1
        // rather than taking the difference of two large hyperbolics.
        const g=sqrt(-w2),slow=u/(a+g),h=slow*(g===0?t:-expm1(-2*g*t)/(2*g));
        const z=-slow*t;
        phi=exp(z)*(1+h);
        gain=-expm1(z)-h*exp(z);
        if(phi===0)return null; // unresolved tail, never treat as a finite zero
      }
      J=gain/k;
      extra=phi/J;
        if(w2<=0&&!pos(extra))return null;
    }
    if(!pos(J)||!pos(1/J))return null;
    if(extra===undefined)extra=1/J-k;
    return finite(extra)?{J,extra,t}:null;
  }
  // Signed command times on one unwrapped time axis. Guard included in safe.
  function command({safe,lag,delay,jitter},at){
    if(!finite(safe)||![lag,delay,jitter].every(nn)||delay<lag||!pos(at))return null;
    const lo=safe-lag+jitter,hi=at-delay-jitter;
    return [lo,hi].every(finite)?{lo,hi}:null;
  }
  // x is the Study 09 inverse. For M09 and M11 measured linkage is essential.
  function screen(id,event,at,x,v={}){
    const out={};
    if(!/^M(0[1-9]|1[01])$/.test(id))return {excluded:true};
    const rising=Number.isInteger(event)&&event>=0&&event<=2;
    const rot=angular(id),scale=rot?PI/180:1;
    const {mass,drag,k,qo,qc,release,travel,close,guard,bounce,unc,pre,seat,stick}=v;
    const target=mapped(id)?v.linked:x;
    if(rising&&pos(x)&&pos(target)&&(!rot||target<=90)){
      out.target=target;
      if(pos(at)&&nn(release)&&finite(at-release))out.to=at-release;
      if(active(id))out.command=command(v,at);
    }
    if([close,guard,bounce,unc].every(nn)&&finite(close-guard-bounce-unc))
      out.tc=close-guard-bounce-unc;
    if(rising&&finite(seat)&&nn(stick)&&finite(seat-stick))out.crack=seat-stick;
    if(!pos(mass)||!nn(drag)||!nn(k))return out;
    const M=mass/(rot?1000:1e6),b=drag/(rot?1:1000);
    const openStep=step(M,b,k,out.to/1000),closeStep=step(M,b,k,out.tc/1000);
    if(openStep&&finite(qo)){
      const minimum=out.target*scale/openStep.J;
      if(pos(minimum)&&finite(qo-minimum)){
        out.minimum=minimum;out.hi=qo-minimum;
      }
    }
    if(closeStep&&finite(qc)&&pos(travel)&&(!rot||travel<=90)){
      const lower=travel*scale*closeStep.extra-qc;
      if(finite(lower))out.lo=max(0,lower);
    }
    // A freely moving ball has neither a return spring nor installed preload.
    if(id==='M01'&&(k!==0||nn(pre)&&pre!==0))return {freeOnly:true};
    const p=id==='M01'?0:pre;
    if(finite(out.hi)&&finite(out.lo)){
      out.empty=(id==='M01'&&out.lo>0)||out.hi<out.lo||finite(out.crack)&&out.lo>=out.crack;
    }
    if(nn(p)){
      if(finite(out.hi))out.openMargin=out.hi-p;
      if(finite(out.lo))out.closeMargin=p-out.lo;
      if(finite(out.crack))out.releaseMargin=out.crack-p;
    }
    return out;
  }
  return {step,angular,mapped,active,command,screen};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveDynamics;
