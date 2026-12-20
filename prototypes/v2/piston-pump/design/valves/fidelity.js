/* Study 12. Same-plane, common-clock comparisons, F2.479–483.
 * Input rows span [0,T] ms with common knots. Every channel is piecewise
 * linear on these knots. No peak registration, resampling or choice of limits.
 */
const ValveFidelity=(()=>{
  const {abs,max,min,sqrt,PI,sin,cos,atan2,hypot}=Math;
  const finite=Number.isFinite;
  function check(condition,message){if(!condition)throw new RangeError(message);}
  function validate(rows,width,n,...floors){
    check(n===1||n===2,'Use one or two beats, or mechanical harmonic 1 or 2.');
    check(floors.every(f=>f==null||finite(f)&&f>=0),'Amplitude resolution must be non-negative or unknown.');
    check(Array.isArray(rows)&&rows.length>=2,'At least two trace knots are needed.');
    let previous=-1;
    for(const r of rows){
      check(Array.isArray(r)&&r.length===width,'Use the same trace columns at every knot.');
      for(const x of r)check(finite(x),'Missing or non-finite trace value.');
      check(r[0]>previous,'Time must increase strictly.');
      previous=r[0];
    }
    check(rows[0][0]===0&&previous>0,'The clipped trace must start at zero and span a full period.');
    return previous;
  }
  function safe(x){
    check(finite(x),'Check signal or time scale.');
    return x;
  }
  // Compensated accumulation of signed areas on uneven intervals.
  function sum(){
    let s=0,c=0;
    return {
      add(x){const t=s+x;c+=abs(s)>=abs(x)?s-t+x:x-t+s;s=t;},
      value(){return safe(s+c);}
    };
  }
  function scale(v){
    let m=0;
    for(const x of v)m=max(m,abs(x));
    return safe(m);
  }
  // Exact mean of a product of two affine functions on each segment.
  // Endpoint means give the constant term, half-differences the linear one.
  function inner(t,a,b){
    const T=t[t.length-1],s=sum();
    for(let i=1;i<t.length;i++){
      const h=(t[i]-t[i-1])/T;
      s.add(h*((a[i]+a[i-1])*(b[i]+b[i-1])/4+
               (a[i]-a[i-1])*(b[i]-b[i-1])/12));
    }
    return s.value();
  }
  function rms(t,v){
    const m=scale(v);
    if(!m)return 0;
    const y=v.map(x=>x/m);
    return safe(m*sqrt(inner(t,y,y)));
  }
  // Subtract a constant before integrating so a large steady pressure
  // does not dominate a small ripple. Never form variance as E[x²]−E[x]².
  function stats(t,v){
    const d=v.map(x=>x-v[0]),m=scale(d);
    if(!m)return {mean:v[0],ac:d,amp:0};
    const T=t[t.length-1],s=sum();
    for(let i=1;i<t.length;i++)s.add((t[i]-t[i-1])/T*(d[i]/m+d[i-1]/m)/2);
    const offset=safe(m*s.value()),ac=d.map(x=>x-offset);
    return {mean:safe(v[0]+offset),ac,amp:rms(t,ac)};
  }
  function interp(x,a,b,y,z){
    if(x===a)return y;
    if(x===b)return z;
    return y*((b-x)/(b-a))+z*((x-a)/(b-a));
  }
  // Merge the two sorted beat timelines in local time. Include the shared
  // boundary even if no sample fell at it, and retain both beat endpoints.
  function pair(t,e,T){
    const h=T/2;
    check(h>0,'The beat duration cannot be resolved.');
    let j=1;
    while(t[j]<h)j++;
    const edge=interp(h,t[j-1],t[j],e[j-1],e[j]);
    const u=t.slice(0,j),a=e.slice(0,j);
    u.push(h);a.push(edge);
    if(t[j]===h)j++;
    const w=[0],b=[edge];
    for(;j<t.length;j++){w.push(t[j]-h);b.push(e[j]);}
    const time=[0],plus=[a[0]/2+b[0]/2],minus=[a[0]/2-b[0]/2];
    let i=1;
    j=1;
    while(i<u.length&&j<w.length){
      const x=min(u[i],w[j]);
      const y=interp(x,u[i-1],u[i],a[i-1],a[i]);
      const z=interp(x,w[j-1],w[j],b[j-1],b[j]);
      time.push(x);plus.push(y/2+z/2);minus.push(y/2-z/2);
      if(u[i]===x)i++;
      if(w[j]===x)j++;
    }
    return {common:rms(time,plus),alt:rms(time,minus)};
  }
  // Rows [elapsed ms, measured, reference]. A null floor means unverified
  // resolution. An explicit zero is suitable for exact arithmetic examples.
  function compare(rows,beats,floor=null){
    const T=validate(rows,3,beats,floor);
    const t=rows.map(r=>r[0]),x=rows.map(r=>r[1]),y=rows.map(r=>r[2]);
    const a=stats(t,x),b=stats(t,y),e=x.map((v,i)=>v-y[i]);
    const bias=stats(t,e).mean,amplitude=rms(t,a.ac.map((v,i)=>v-b.ac[i]));
    const result={mean:a.mean,refMean:b.mean,bias,rms:rms(t,e),ac:amplitude,
      amp:a.amp,refAmp:b.amp,D:null,gain:null,rho:null,common:null,alt:null};
    if(floor!=null&&b.amp>floor){
      result.D=safe(amplitude/b.amp);
      if(a.amp>floor){
        result.gain=safe(a.amp/b.amp);
        const corr=inner(t,a.ac.map(v=>v/a.amp),b.ac.map(v=>v/b.amp));
        result.rho=max(-1,min(1,corr));
      }else if(floor===0&&a.amp===0)result.gain=0;
    }
    if(beats===2)Object.assign(result,pair(t,e,T));
    return result;
  }
  // Exact complex coefficient of the linear interpolant. At segment midpoint m
  // and half-angle v the kernel is exp(-iωm)[C sinc(v) - i B (sin v-v cos v)/v²].
  // C is the endpoint mean and B the signed endpoint half-difference.
  function harmonic(rows,j,T,k){
    const values=rows.map(r=>r[j]-rows[0][j]),m=scale(values);
    if(!m)return {amp:0,arg:0};
    const re=sum(),im=sum();
    for(let i=1;i<rows.length;i++){
      const t=rows[i-1][0],h=rows[i][0]-t,f=h/T,v=PI*k*f;
      const alpha=2*PI*k*(t/T+f/2),c=cos(alpha),s=sin(alpha);
      const z=v*v;
      const sinc=v===0?1:sin(v)/v;
      const slope=v<.05?v*(1/3-z/30+z*z/840-z*z*z/45360):(sin(v)-v*cos(v))/z;
      const y=values[i-1]/m,w=values[i]/m;
      const C=(y+w)*sinc/2,B=(w-y)*slope/2;
      re.add(f*(C*c-B*s));im.add(-f*(C*s+B*c));
    }
    const r=re.value(),u=im.value(),size=hypot(r,u);
    // Reject cancellation residuals even with a zero experimental floor.
    return {amp:size<=64*Number.EPSILON?0:safe(m*size),arg:atan2(u,r)*180/PI};
  }
  const wrap=x=>x-360*Math.floor((x+180)/360);
  // Rows [elapsed ms, Q, Qref, P, Pref]. Phase in degrees in [−180,180).
  // Magnitudes are absolute Fourier coefficients, not doubled sinusoid peaks.
  function phase(rows,k,qFloor=null,pFloor=null){
    const T=validate(rows,5,k,qFloor,pFloor);
    const c=[1,2,3,4].map(j=>harmonic(rows,j,T,k));
    const relative=(q,p)=>qFloor!=null&&pFloor!=null&&q.amp>qFloor&&p.amp>pFloor?
      wrap(p.arg-q.arg):null;
    const measured=relative(c[0],c[2]),reference=relative(c[1],c[3]);
    return {measured,reference,delta:measured==null||reference==null?null:wrap(measured-reference),
      amps:c.map(x=>x.amp)};
  }
  return {compare,phase};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveFidelity;
