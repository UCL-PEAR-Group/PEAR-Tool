const assert=require('node:assert/strict');
const B=require('./barrel26'),C=require('./combinations25'),E=require('./envelope24'),O=require('./capacity27');
const x={...E.example(),cc:5,cr:6,ic:0,ir:0};
const required='5,70\n7,50\n2,180';
const build=(t=x,D=80,rows=required,scope='all')=>O.frontier(t,B.size(t,D,B.read(rows)),scope);
const near=(a,b)=>assert.ok(Number.isFinite(a)&&Math.abs(a-b)<1e-8,a+' vs '+b);
let checks=0;
for(const [D,max] of [[76,7128],[80,7175],[84,7191],[87,7191]]){
 const f=build(x,D);
 assert.equal(f.points[0].n,7110);
 assert.equal(f.points.at(-1).n,max);
 let prev=null;
 for(const p of f.points){
   if(prev)assert.ok(p.n>prev.n&&p.L>prev.L&&p.S>prev.S);
   const total=L=>{
     const m=B.fitted(x,{D,L}).model;
     return C.rates.reduce((n,h)=>n+C.band(m,h).count,0);
   };
   assert.equal(total(p.L),p.n);
   // Just below each threshold at least one pair must be lost.
   if(prev)assert.equal(total(p.L-1e-6),prev.n);
   near(p.net,Math.PI*(D*D-32)*p.S/4000);
   near(p.cap,Math.PI*D*D*p.S/4000);
   near(p.L,27.05+p.S/.9);
   assert.ok(p.S<=32);
   prev=p;checks++;
 }
 const a=O.choose(x,f,'maximum');
 assert.equal(a.point.n,max);
 for(const e of f.base.events){
   const v=O.placement(x,a,e);
   assert.equal(v.why,'');near(v.tdc-v.bdc,e.S);near(v.tdc+v.bdc,a.point.L);
   assert.ok(v.spareRod>=-1e-9&&v.spareCap>=-1e-9&&v.share<=1+1e-9&&v.use<=x.use+1e-9);
   near(e.net,1000*e.q/e.h);
 }
}
const f=build(),a=O.choose(x,f),target=O.choose(x,f,'target',7150);
near(a.point.net,140);near(a.point.L,58.1523060202);near(a.lower,14.025);near(a.upper,a.point.L-13.025);
assert.equal(target.point.n,7151);near(target.point.net,150);near(target.point.L,60.3738993073);
assert.equal(O.choose(x,build(x,76),'target',7150).point,null);
assert.equal(O.choose(x,f,'target',7191).point,null);
near(O.choose(x,f,'maximum').point.net,160);
assert.deepEqual(build({...x,L:100}),f);
const [single,alt,tr]=O.request(x,a,5,70);
near(alt.bdc,21.9353174442);near(alt.tdc,36.21698857596);near(alt.share,5/7*50/70);
near(alt.use,alt.share*.9);near(alt.S,1000000*5/70/(Math.PI*(6400-32)/4));
near(alt.V,(alt.Wc+alt.Wr)/2);near(single.S,tr.S);near(tr.deficit,tr.V/100);
assert.deepEqual(O.request(x,a,4,56,'II').map(r=>r.S),[alt.S]);
for(const e of O.request(x,a,7,40)){
 assert.match(e.why,/Travel/);assert.equal(e.bdc,null);assert.equal(e.tdc,null);
}
assert.ok(O.request(x,a,5.6,40).every(e=>!e.why));
assert.equal(a.point.n,7110);
assert.match(O.choose(x,build(x,80,'7,40'),'target',5000).why,/Travel/);
assert.match(build({...x,floor:3}).conflict,/Control floor/);
assert.match(build({...x,v:5}).conflict,/Speed/);
assert.match(build({...x,a:50}).conflict,/Acceleration/);
assert.match(build({...x,bounds:[33,30,32.7,32.7]}).conflict,/CO/);
assert.match(build(x,60).conflict,/layout/);
const dry=build({...x,bounds:[33,33,0,0]},80,'7,50,I','I');
assert.equal(dry.conflict,'');assert.ok(dry.points.length>0);
assert.ok(build({...x,bounds:[33,33,0,0]},80,required,'I').conflict);
const y={...x,etaC:.84,etaR:.88,travel:null,bounds:[null,null,null,null]};
const off=build(y,80,'6.82,47.5,I\n4,57,II','II');
assert.ok(off.missing.includes('Drive travel'));
const r=O.choose(y,off);
near(r.point.S,6820000/47.5/(Math.PI*1600*.84));
for(const row of off.base.events)near(O.placement(y,r,row).net,1000*row.q/row.h);
const tiny=O.choose(x,build(x,80,'2,180'));
near(tiny.point.L,28.05+tiny.point.S);
near(O.request(x,tiny,2,180,'II')[0].spareRod,0);
for(const k of [null,0,1.5,7192])assert.throws(()=>O.choose(x,f,'target',k));
assert.throws(()=>build({...x,use:null}));
assert.throws(()=>O.request(x,a,4.25,70));
assert.throws(()=>O.request(x,a,5,70,'IV'));
console.log('Study 27 · '+checks+' capacity steps, coverage, reversals and constraint conflicts verified');
