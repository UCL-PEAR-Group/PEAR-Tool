/* Study 12 • PDS P01/P06 and F2.478, 493–494. These are same-plane feature
 * comparisons, separate from pressure protection or full waveform acceptance. */
const ValvePressure=(()=>{
  const {abs,min,max,sqrt}=Math;
  const finite=Number.isFinite, nn=x=>finite(x)&&x>=0;
  // Allow round-off at an inclusive boundary, in the units of the operands.
  const eps=(...xs)=>16*Number.EPSILON*max(...xs.map(abs));

  // Qmean in L/min. Pressures are gauge mmHg. U is the expanded uncertainty
  // of this feature difference, including any common reference effects once.
  function tracking(plane,feature,actual,target,U){
    let fraction;
    if((plane==='OUT'&&feature==='Qmean')||(plane==='IN'&&feature==='Pmean'))fraction=.02;
    else if(plane==='SYS'&&['Pmean','Pmax','Pmin'].includes(feature))fraction=.03;
    else return null;
    if(!finite(actual)||!finite(target)||target===0)return null;
    const error=actual-target,limit=fraction*abs(target),margin=limit-abs(error);
    if(!finite(error)||limit===0)return null;
    let state='Inconclusive';
    if(nn(U)){
      const e=eps(target,actual,U);
      if(margin>=U-e)state='Inside';
      else if(margin< -U-e)state='Outside';
    }
    return {error,limit,margin,state};
  }

  // One [systemic systolic, systemic diastolic] pair per independent run.
  // Report the sample CV point estimate separately for each feature.
  function repeat(pairs){
    if(!Array.isArray(pairs)||pairs.length<2)return null;
    for(const row of pairs){
      if(!Array.isArray(row)||row.length!==2||!row.every(finite)||
         !(row[0]>=row[1]&&row[1]>0))return null;
    }
    function summary(j){
      const scale=pairs.reduce((m,row)=>max(m,row[j]),0);
      let centre=0,n=0;
      for(const row of pairs)centre+=(row[j]/scale-centre)/(++n);
      const ss=pairs.reduce((s,row)=>s+(row[j]/scale-centre)**2,0);
      const sigma=sqrt(ss/(n-1)),cv=100*sigma/centre;
      return {mean:centre*scale,sd:sigma*scale,cv,state:cv<=3+eps(3,cv)?'Within 3%':'Above 3%'};
    }
    return {sys:summary(0),dia:summary(1)};
  }

  // Conditional bound on one event R (mL), for a fixed shape and load.
  // |a + c(R - R0)| + U + B <= L, with signed sensitivity c per mL.
  // A missing input differs from a demonstrated empty intersection.
  function interval(a,c,L,U,B,R0,Rmin,Rmax){
    if(!finite(a)||!finite(c)||![L,U,B,R0,Rmin,Rmax].every(nn)||
       Rmin>R0||R0>Rmax)return null;
    const empty={empty:true,lo:null,hi:null};
    const budget=L-U-B;
    if(budget< -eps(L,U,B))return empty;
    const ell=max(0,budget);
    if(c===0)return abs(a)<=ell+eps(a,L,U,B)?{empty:false,lo:Rmin,hi:Rmax}:empty;
    const r1=R0+(-ell-a)/c,r2=R0+(ell-a)/c;
    const lo=max(Rmin,min(r1,r2)),hi=min(Rmax,max(r1,r2));
    if(lo<=hi)return {empty:false,lo,hi};
    // A root just outside the measured range can reflect cancellation
    // during inversion. Check the nearest endpoint in feature units.
    const edge=lo>Rmax?Rmax:Rmin,change=c*(edge-R0);
    if(finite(change)&&abs(a+change)<=ell+eps(a,change,L,U,B))
      return {empty:false,lo:edge,hi:edge};
    return empty;
  }
  return {tracking,repeat,interval};
})();
if(typeof module==='object'&&module.exports)module.exports=ValvePressure;
