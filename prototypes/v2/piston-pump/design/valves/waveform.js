/* Study 12 • reduce synchronised, declared-plane flow and gauge pressure.
 * Rows already share a trigger. No alignment, smoothing or assumed waveform.
 * t in ms, Q signed in L/min, P in gauge mmHg. See GUI_REVIEW.md §2.44.
 */
const ValveWaveform=(()=>{
  const node=typeof module==='object'&&module.exports;
  const V=node?require('./reversal.js'):ValveReversal;
  const F=node?require('./fidelity.js'):ValveFidelity;
  const {abs,max,min}=Math;
  const check=(c,m)=>{if(!c)throw new RangeError(m);};
  const number=x=>/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(x)&&Number.isFinite(+x);
  function read(raw,T){
    check(typeof raw==='string'&&raw.length<=1000000&&Number.isFinite(T)&&T>0,'Check trace size and period.');
    const lines=raw.trim().split(/\r\n?|\n/);
    const delim=lines[0].includes('\t')?'\t':',';
    const split=s=>s.split(delim).map(x=>x.trim());
    const header=split(lines[0]).join(',');
    const Q=header.includes(',Q,'),P=header.includes(',P,');
    check(['ms,Q,Qref,P,Pref','ms,Q,Qref','ms,P,Pref'].includes(header),'Check the header. Use ms,Q,Qref,P,Pref or just one signal and its reference.');
    check(lines.length>=3&&lines.length<=50001,'Use 2 to 50,000 simultaneous samples.');
    let prev=-Infinity,gap=0;
    const input=[];
    for(let i=1;i<lines.length;i++){
      const a=split(lines[i]);
      check(a.length===(Q&&P?5:3)&&a.every(number),'Missing or invalid number on row '+(i+1)+'.');
      const r=a.map(Number),t=r[0];
      check(t>prev,'Times must increase strictly on row '+(i+1)+'.');
      if(prev!==-Infinity&&t>0&&prev<T)gap=max(gap,t-prev);
      prev=t;input.push(r);
    }
    check(input[0][0]<=0&&prev>=T&&gap>0&&Number.isFinite(gap),'Bracket 0 ms and the full mechanical period. No extrapolation.');
    return {rows:clip(input,0,T),Q,P,gap,count:input.length};
  }
  function clip(rows,a,b){
    const out=[];
    for(let i=1;i<rows.length;i++){
      const u=rows[i-1],v=rows[i];
      if(v[0]<=a)continue;
      if(u[0]>=b)break;
      function point(t){
        if(t===u[0])return u;
        if(t===v[0])return v;
        const w=(t-u[0])/(v[0]-u[0]);
        return u.map((x,j)=>j?x+w*(v[j]-x):t);
      }
      if(!out.length)out.push(point(a));
      out.push(point(min(v[0],b)));
    }
    check(a<b&&out.length>1&&out[0][0]===a&&out[out.length-1][0]===b&&out.every(r=>r.every(Number.isFinite)),
      'Check the event window and signal scales.');
    return out;
  }
  function extreme(rows,col,sign){
    let value=-Infinity;
    for(const r of rows)value=max(value,sign*r[col]);
    let time=null,hits=0;
    const tol=32*Number.EPSILON*max(1,abs(value));
    for(const r of rows)if(abs(value-sign*r[col])<=tol){time=r[0];hits++;}
    return {value:sign*value,time:hits===1?time:null};
  }
  function features(rows,col){
    const peak=extreme(rows,col,1),low=extreme(rows,col,-1);
    let rise=-Infinity,fall=Infinity,area=0;
    for(let i=1;i<rows.length;i++){
      const a=rows[i-1],b=rows[i],dt=b[0]-a[0],d=(b[col]-a[col])/dt;
      rise=max(rise,d);fall=min(fall,d);area+=dt*(a[col]+b[col])/2;
    }
    const mean=area/(rows[rows.length-1][0]-rows[0][0]);
    check([mean,rise,fall].every(Number.isFinite),'Check time and signal scaling.');
    return {peak,low,mean,rise,fall};
  }
  function flow(rows,col){
    const s=rows.map(r=>[r[0],r[col]]);
    const f=V.integrate(s,s[0][0],s[s.length-1][0]);
    let onset=null;
    for(let i=1;i<s.length;i++){
      const [a,q]=s[i-1],[b,r]=s[i];
      if(q<0){onset=a;break;}
      if(r<0){onset=a+q*(b-a)/(q-r);break;}
    }
    return {...f,onset,leftCensored:s[0][1]<0};
  }
  function stats(rows,kind){
    const m=features(rows,1),ref=features(rows,2);
    const e=features(rows.map(([t,x,y])=>[t,x-y]),1);
    const out={m,ref,e};
    if(m.peak.time!=null&&ref.peak.time!=null)out.lag=m.peak.time-ref.peak.time;
    if(kind==='Q'){
      out.actual=flow(rows,1);out.target=flow(rows,2);
      out.deltaR=out.actual.r-out.target.r;
    }
    return out;
  }
  function analyse(raw,T,beats,{start,end,contact,qFloor,pFloor}={}){
    check(beats===1||beats===2,'Check the selected mode.');
    const data=read(raw,T),{rows,Q,P}=data;
    const window=[start,end].every(Number.isFinite)&&start>=0&&end<=T&&end>start;
    const clock=window&&Number.isFinite(contact)&&contact>=start&&contact<=end;
    const out={...data,window,clock,phase:[]};
    for(const k of ['Q','P']){
      if(!data[k])continue;
      const j=k==='Q'||!Q?1:3;
      const a=rows.map(r=>[r[0],r[j],r[j+1]]);
      const z={rows:a,total:stats(a,k),metrics:F.compare(a,beats,k==='Q'?qFloor:pFloor),beats:[]};
      for(let b=0;b<beats;b++){
        z.beats.push(beats===1?z.total:stats(clip(a,b*T/beats,(b+1)*T/beats),k));
      }
      if(window){
        z.local=clip(a,start,end);
        z.event=stats(z.local,k);
        if(k==='Q'){
          z.event.otherMeasured=max(0,z.total.actual.r-z.event.actual.r);
          z.event.otherReference=max(0,z.total.target.r-z.event.target.r);
        }else if(clock){
          for(const key of ['peak','low']){
            const t=z.event.e[key].time;
            if(t!=null)z.event.e[key].fromContact=t-contact;
          }
        }
      }
      out[k]=z;
    }
    if(Q&&P)for(let k=1;k<=beats;k++)out.phase.push(F.phase(rows,k,qFloor,pFloor));
    return out;
  }
  // F2.485–489. Ideal Mode I shift alone. Input the shortest periodic
  // offset, without silently folding a delay across a missed beat.
  function shift(h,s,delay,limit=null){
    if(![h,s,delay].every(Number.isFinite)||h<=0||s<=0||s>=1)return null;
    const T=60000/h;
    if(abs(delay)>T/2||!Number.isFinite(T))return null;
    const d=abs(delay)/(s*T),n=(T-abs(delay))/(s*T);
    const c=x=>x>=1?0:(1-x)**5*(1+5*x+9*x*x+5*x**3+x**4);
    // Evaluate 1-C(d)/C(0) by expansion near d=0.
    const loss=d<.1?d*d*(6+d*d*(-21+d*(21+d*d*(-6+d*d)))):1-c(d);
    const D=Math.sqrt(max(0,20*(loss-c(n))/(10-7*s)));
    const K=Math.sqrt(120/(10-7*s))/s;
    const sufficient=Number.isFinite(limit)&&limit>=0?min(T/2,T*limit/K):null;
    return Number.isFinite(D)&&Number.isFinite(K)?{D,K,sufficient}:null;
  }
  return {read,clip,analyse,shift};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveWaveform;
