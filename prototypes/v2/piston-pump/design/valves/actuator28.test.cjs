const assert=require('node:assert/strict');
const A=require('./actuator28'),B=require('./barrel26'),E=require('./envelope24'),O=require('./capacity27');
const x={...E.example(),cc:5,cr:6,ic:0,ir:0};
const rows='5,70\n7,50\n2,180';
const at=(kind,p={},q=x,d=80,req=rows,scope='all',goal='minimum',count=null)=>
 A.trial(q,B.size(q,d,B.read(req)),A.profile(kind,p),scope,goal,count);
const near=(a,b,t=1e-8)=>assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=t,a+' vs '+b);
const s=at('screw'),d=at('disc');
assert.deepEqual(s.f.points,O.frontier(x,s.base).points);
assert.deepEqual(d.f.points,s.f.points);
assert.equal(d.chosen.point.n,7110);
const run=(t,q=5,h=70,mode='II',split='40')=>A.test(t,q,h,mode,split)[0];
const a=run(s),b=run(d);
near(a.bdc,b.bdc);near(a.tdc,b.tdc);near(a.S,b.S);
near(a.peak.turns,1.19013926098);near(b.peak.radius,7.14083556586);
near(a.forward,390.514445008);near(a.back,-a.forward);
near(b.forward,104.445431404);near(b.back,b.forward);
near(a.peak.v,b.peak.v);near(a.peak.co,b.peak.co);
near(b.peak.mean,35);near(b.peak.t1+b.peak.hold,60/70);
near(a.peak.arm,12/(2*Math.PI));near(b.peak.arm,b.S/2);
near(b.peak.rpm*b.peak.arm,a.peak.rpm*a.peak.arm);
near(run(s,5,120).forward,a.forward);
near(run(d,5,120).forward,b.forward*12/7);
near(run(d,5,120).peak.alpha,b.peak.alpha*(12/7)**2);
near(d.requirements.inner,1.1052426604);near(d.requirements.outer,13.9960377091);
near(d.requirements.maxV.v,109.344044602);
near(d.envelope.alpha,2042.25745386);near(s.envelope.alpha,1322.18772388);
near(d.envelope.a,run(d,7,180).peak.a);near(s.envelope.a,run(s,7,180).peak.a);
const both=run(d,5,70,'I','all');
near(both.back,both.forward);near(run(s,5,70,'I','all').back,-a.forward*.995);
const uniform=at('disc',{ramp:0,split:'50'},x,80,'5,70,I','I');
const z=run(uniform,5,70,'I','50');
near(z.peak.mean,70);near(z.forward,70);near(z.peak.alpha,0);
near(z.peak.v,Math.PI*z.S*70/60);
assert.match(run(uniform,5,70,'II','50').why,/Uniform/);
assert.match(at('disc',{ramp:0}).chosen.why,/Uniform/);
assert.match(at('disc',{rmin:4,rmax:25}).chosen.why,/Pin minimum/);
assert.match(at('disc',{rmax:13}).chosen.why,/Pin maximum/);
assert.match(at('screw',{stroke:27}).chosen.why,/Screw travel/);
assert.match(at('screw',{rpm:500}).chosen.why,/Screw rpm/);
assert.match(at('screw',{alpha:370}).chosen.why,/Screw acceleration/);
assert.match(at('disc',{rpm:200}).chosen.why,/Disc rpm/);
assert.match(at('disc',{alpha:2000}).chosen.why,/Disc acceleration/);
assert.match(at('disc',{ramp:.2}).chosen.why,/CI|CO/);
assert.match(at('disc',{}, {...x,a:800}).chosen.why,/Acceleration/);
assert.ok(at('screw',{}, {...x,a:800}).chosen.point);
near(d.ramps.hi,.162816028052);
assert.equal(at('disc',{alpha:2000}).ramps.empty,true);
assert.ok(!at('disc',{alpha:2200}).ramps.empty);
near(at('disc',{edge:6}).designOD,d.chosen.point.S+12);
const limited=at('disc',{rpm:150},x,80,'5,70');
assert.ok(limited.chosen.point);assert.match(run(limited,2,180).why,/Disc rpm/);
assert.equal(run(limited,2,180).bdc,null);
assert.ok(limited.envelope.rpm<=150);
assert.ok(!run(limited,5,70).why);
assert.equal(at('disc',{},x,80,rows,'all','target',7150).chosen.point.n,7151);
assert.equal(at('screw',{},x,84,rows,'all','maximum').chosen.point.n,7191);
for(const p of [{ramp:.51},{ramp:-.2},{rmin:2,rmax:1},{alpha:0},{rpm:0}])assert.throws(()=>A.profile('disc',p));
// Independently differentiate and integrate the disc law in normalised time.
for(const ramp of [0,.04,A.matched,.25,.5]){
 const law=A.profile('disc',{ramp}),N=20000;
 let v=0,a=0,theta=0,last=0;
 for(let j=0;j<=N;j++){
   const y=A.point(j/N,ramp);
   v=Math.max(v,y.v);a=Math.max(a,Math.abs(y.a));
   if(j>0)theta+=(last+y.w)/(2*N);
   last=y.w;
 }
 near(v,law.cv);near(a,law.ca,3e-5);near(theta,Math.PI,1e-7);
 for(const u of [.02,.111,.345,.678,.951]){
   const dx=1e-6,p=A.point(u,ramp),l=A.point(u-dx,ramp),r=A.point(u+dx,ramp);
   near(p.v,(r.z-l.z)/(2*dx),1e-7);near(p.a,(r.v-l.v)/(2*dx),1e-6);
 }
}
// Direct count at each pair using separate forward motion and port equations.
for(const [k,p] of [['disc',{rpm:155,rmin:3,rmax:12,alpha:640,ramp:.22}],['screw',{rpm:460,alpha:390}]]){
 const t=at(k,p,x,80,'5,70','all','maximum');
 assert.ok(t.chosen.point);
 let n=0,v=0,alpha=0;
 for(let h=40;h<=180;h++)for(let tick=20;tick<=70;tick++){
   const q=tick/10,T=24/h,S=1e6*q/h/(Math.PI*1592),smin=1e6*q/h/(Math.PI*1600);
   const screw=k==='screw',cv=screw?1.875:Math.PI/(2*(1-.22));
   const w=screw?60*cv*S/(12*T):30/(.78*T);
   const acc=screw?2*Math.PI*10*S/(12*Math.sqrt(3)*T*T):Math.PI**2/(2*.22*.78*T*T);
   if(!screw&&(smin<6||S>24))continue;
   if(S>32||w>p.rpm||acc>p.alpha)continue;
   if(cv*q/.4/.995>33||cv*q/.4*.99/.995>32.7)continue;
   n++;v=Math.max(v,cv*S/T);alpha=Math.max(alpha,acc);
 }
 assert.equal(t.chosen.point.n,n);near(t.envelope.v,v);near(t.envelope.alpha,alpha);
}
console.log('Study 28 · motion, reversal, drive bounds, shaft speeds, integrated turns and independent grid counts verified');
