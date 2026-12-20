/* PEAR Study 11. Piecewise-linear trace reduction, F2.441–443, 461–465, 471.
 * Positive = intended flow at each named port. Time ms, signed flow L/min,
 * volumes mL. There is no assumed time history between trials or simulation.
 */
const ValveReversal=(()=>{
  const {max,min,abs,PI,sqrt}=Math;
  const ok=Number.isFinite,positive=x=>ok(x)&&x>0,nn=x=>ok(x)&&x>=0;
  const channels=['CI','CO','RI','RO','OUT'];
  const allowed=mode=>mode===0?['CI','CO','OUT']:channels;
  const check=(q,m)=>{if(!q)throw new RangeError(m);};
  const close=(a,b)=>abs(a-b)<=1e-9*max(1,abs(a),abs(b));
  const number=s=>/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(s)&&ok(+s);
  // Paste/export contract. Strictly increasing, no inferred data across blanks.
  function read(raw,mode,T){
    check(typeof raw==='string'&&raw.length<=1000000,'Use at most 1,000,000 characters per trace.');
    check([0,1,2].includes(mode)&&positive(T),'Check mode and period.');
    const lines=raw.trim().split(/\r\n?|\n/),tab=lines[0].includes('\t');
    const row=s=>s.split(tab?'\t':',').map(x=>x.trim());
    const [time,...ids]=row(lines[0]);
    check(time==='ms'&&ids.length&&new Set(ids).size===ids.length&&ids.every(k=>allowed(mode).includes(k)),
      'Start with ms and distinct active channel names. Check the operating mode.');
    check(lines.length>=3&&lines.length<=50001,'Use 2 to 50,000 simultaneous samples.');
    const samples=Object.fromEntries(ids.map(k=>[k,[]]));
    let prev=-Infinity,gap=0;
    for(let i=1;i<lines.length;i++){
      const r=row(lines[i]);
      check(r.length===ids.length+1&&r.every(number),'Missing or invalid sample on row '+(i+1)+'.');
      const t=+r[0];
      check(t>prev,'Time must increase strictly at row '+(i+1)+'.');
      if(prev!==-Infinity&&prev<T&&t>0)gap=max(gap,t-prev);
      ids.forEach((k,j)=>samples[k].push([t,+r[j+1]]));
      prev=t;
    }
    check(samples[ids[0]][0][0]<=0&&prev>=T,'Bracket 0 ms and the entire mechanical period. No extrapolation.');
    check(positive(gap),'Check the sample times.');
    return {ids,samples,gap,count:lines.length-1};
  }
  function empty(){
    return {f:0,r:0,net:0,plus:0,minus:0,peak:0,back:0};
  }
  // Clip each measured linear segment to [a,b] and split at zero before rectification.
  // Internal use after read() has established simultaneous time coverage.
  function integrate(q,a,b,offset=0){
    check([a,b,offset].every(ok)&&a<=b&&q[0][0]<=a&&q[q.length-1][0]>=b,'Window outside the trace.');
    const z=empty();
    if(a===b)return z;
    for(let i=1;i<q.length;i++){
      const [t,x]=q[i-1],[u,y]=q[i];
      if(t>=b)break;
      if(u<=a)continue;
      const l=max(t,a),h=min(u,b),dt=h-l;
      const at=s=>s===t?x:s===u?y:x+(y-x)*((s-t)/(u-t));
      const v=at(l)+offset,w=at(h)+offset;
      z.peak=max(z.peak,v,w);z.back=max(z.back,-v,-w);
      const signed=(v+w)*dt/120;
      z.net+=signed;
      if(v>=0&&w>=0){z.f+=signed;if(v>0||w>0)z.plus+=dt;}
      else if(v<=0&&w<=0){z.r-=signed;z.minus+=dt;}
      else{
        const p=max(v,w),n=-min(v,w),up=dt*p/(p+n),down=dt*n/(p+n);
        z.f+=p*up/120;z.r+=n*down/120;z.plus+=up;z.minus+=down;
      }
    }
    check(Object.values(z).every(ok)&&abs(z.net-z.f+z.r)<=1e-9*max(1,z.f+z.r),'Signed volume did not close. Check scaling.');
    return z;
  }
  function add(a,b){
    const z=empty();
    for(const k of Object.keys(z))z[k]=k==='peak'||k==='back'?max(a[k],b[k]):a[k]+b[k];
    return z;
  }
  // end = next intended opening of THIS valve. Opposite opening is a separate event.
  function split(q,T,{start,hit,seat,end,repeat=false,seatU,epsilon}={}){
    const out={};
    if(nn(epsilon)){
      out.range=[integrate(q,0,T,epsilon).r,integrate(q,0,T,-epsilon).r];
    }
    if(![start,hit,seat,end].every(nn)){out.reason='Enter all four motion times to separate the return.';return out;}
    if(!(start<T&&start<=hit&&hit<=seat&&seat<=end&&end<=start+T)){
      out.reason='Order the events from closure to next own opening within one period.';return out;
    }
    if(end>T&&!repeat){out.reason='Crossing the period boundary needs a verified repeating cycle.';return out;}
    const piece=(a,b,offset=0)=>{
      if(b<=T)return integrate(q,a,b,offset);
      const wrap=x=>min(T,max(0,x-T));
      return add(a<T?integrate(q,a,T,offset):empty(),integrate(q,wrap(a),wrap(b),offset));
    };
    // The complement is integrated directly, including the part before closure.
    const other=end<=T?add(piece(0,start),piece(end,T)):piece(min(start,end-T),start);
    out.parts=[piece(start,hit),piece(hit,seat),piece(seat,end),other];
    const sum=out.parts.reduce(add),total=integrate(q,0,T);
    check(['f','r','plus','minus'].every(k=>close(sum[k],total[k])),'Window volumes do not reconcile.');
    out.durations=[hit-start,seat-hit,end-seat,max(0,T-(end-start))];
    if(end>seat){
      out.seatedRate=60000*out.parts[2].r/(end-seat);
      out.seatedForward=60000*out.parts[2].f/(end-seat);
    }
    if(nn(seatU)){
      const early=max(hit,seat-seatU),late=min(end,seat+seatU);
      out.seatRange=[piece(late,end).r,piece(early,end).r];
      if(nn(epsilon))out.combined=[piece(late,end,epsilon).r,piece(early,end,-epsilon).r];
    }
    return out;
  }
  function reduce(raw,mode,T){
    const data=read(raw,mode,T),totals={},beats={};
    for(const k of data.ids){
      const s=data.samples[k];
      totals[k]=integrate(s,0,T);
      if(mode===1)beats[k]=[integrate(s,0,T/2),integrate(s,T/2,T)];
    }
    const {CI,CO,RI,RO,OUT}=totals;
    const branches=mode===1?[CO,RO]:[CO];
    const sum=branches.every(Boolean)?Object.fromEntries(['f','r','net'].map(k=>
      [k,branches.reduce((s,x)=>s+x[k],0)])):null;
    const diff=(x,y)=>x&&y?x.net-y.net:null;
    const residuals={delivery:diff(sum,OUT),cap:diff(CI,CO),rear:diff(RI,RO),
      line:mode===2?diff(CI,RO):null,transfer:mode===2?diff(CO,RO):null};
    // The net of a simultaneous sum is additive. Its reverse magnitude generally is not.
    let junction;
    if(mode===1&&sum){
      const q=data.samples.CO.map(([t,x],i)=>[t,x+data.samples.RO[i][1]]);
      junction=integrate(q,0,T);
      check(abs(junction.net-sum.net)<=1e-9*max(1,sum.f+sum.r),'Junction balance failed.');
      junction.hidden=max(0,sum.r-junction.r);
    }
    return {...data,totals,beats,sum,residuals,junction};
  }
  // Explicit gross path. Ratios and per-period branch reverse volumes frozen.
  // A measured net ratio is a separate sensitivity, never charged R a second time.
  function size({mode,D,b},totals,target,S,L){
    check([0,1,2].includes(mode)&&positive(target),'Check mode and target.');
    if(!positive(D)||!nn(b)||b>=1||!positive(S))return {reason:'Set cylinder ID, rod ratio and measured one-way travel.'};
    const rod=D*b,cap=PI*D*D/4,areas=[cap,cap*(1-b*b)];
    const ids=mode===1?['CO','RO']:['CO'];
    if(!ids.every(k=>totals[k]))return {reason:'Use all external branch traces. A common meter alone cannot identify face ratios.'};
    const faces=ids.map((id,i)=>{
      const q=totals[id],swept=areas[i]*S/1000;
      return {id,swept,g:q.f/swept,eta:q.net/swept};
    });
    const gain=faces.reduce((a,x,i)=>a+x.g*areas[i]/1000,0);
    const R=ids.reduce((a,k)=>a+totals[k].r,0);
    const net=ids.reduce((a,k)=>a+totals[k].net,0);
    if(!positive(gain))return {faces,reason:'No positive gross delivery coefficient.'};
    const req=(target+R)/gain;
    const z={faces,gain,R,net,without:target/gain,req,extra:R/gain,change:req-S};
    faces.forEach(x=>{x.projected=totals[x.id].f*req/S-totals[x.id].r;});
    if(faces.every(x=>x.eta>0))z.fixedNet=target*S/net;
    z.faceConflict=faces.some(x=>x.eta<=0||x.projected<=0);
    if(positive(L)){
      const c=faces[0].g,r=faces[1]?.g||0,v=4000*(target+R)/(PI*L);
      z.fixedRod=sqrt((v+r*rod*rod)/(c+r));
      z.fixedRatio=sqrt(v/(c+(1-b*b)*r));
      z.reserve=L-req;
      z.recoverable=gain*L-target;
      z.rodConflict=z.fixedRod<=rod;
      const d2=z.fixedRod**2;
      for(const [i,x] of faces.entries()){
        x.atRod=PI*(d2-(i?rod**2:0))*L*x.g/4000-totals[x.id].r;
        if(x.atRod<=0)z.faceConflict=true;
      }
    }
    check(faces.every(x=>[x.swept,x.g,x.eta,x.projected,x.atRod??0].every(ok))&&Object.values(z).every(x=>typeof x!=='number'||ok(x)),
      'Check geometry and volume scale.');
    return z;
  }
  // F2.466–467. Change of peak magnitude, not a simultaneous speed/torque point.
  function drive(delta,ms,lead,gear,J){
    if(!ok(delta)||![ms,lead,gear].every(positive))return null;
    const T=ms/1000,turns=delta*gear/lead;
    const rpm=112.5*turns/T,alpha=20*PI*turns/(sqrt(3)*T*T);
    const torque=positive(J)?J*alpha:null;
    return [rpm,alpha,torque??0].every(ok)?{rpm,alpha,torque}:null;
  }
  return {read,integrate,split,reduce,size,drive,channels,allowed};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveReversal;
