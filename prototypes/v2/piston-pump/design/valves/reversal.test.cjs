const assert=require('node:assert/strict');
const V=require('./reversal.js');
const A=require('./acceptance.js');
let n=0;
function near(x,y){assert.ok(Math.abs(x-y)<1e-10*Math.max(1,Math.abs(y)),x+' versus '+y);n++;}
const q=[[0,-2],[60,2]];
const a=V.integrate(q,0,60);
near(a.r,.5);near(a.f,.5);near(a.net,0);near(a.minus,30);near(a.plus,30);
near(V.integrate(q,15,45).r,.125);near(V.integrate(q,15,45).f,.125);
near(V.integrate([[0,-2],[30,0],[60,2]],0,60).r,a.r);
near(V.integrate([[0,-2],[15,-1],[60,2]],0,60).r,a.r);
assert.throws(()=>V.integrate(q,0,61));
const zero=[[0,0],[60,0]];
const z=V.split(zero,60,{start:0,hit:0,seat:0,end:0,epsilon:.1});
near(z.range[0],0);near(z.range[1],.1);assert.equal(z.seatedRate,undefined);
const rev=[[-1,-1],[30,-1],[60,-1]];
const wr={start:50,hit:55,seat:65,end:95,seatU:5,epsilon:.1};
assert.equal(V.split(rev,60,wr).parts,undefined);
const p=V.split(rev,60,{...wr,repeat:true});
[5,10,30,15].forEach((v,i)=>near(p.parts[i].r,v/60));
near(p.seatRange[0],25/60);near(p.seatRange[1],35/60);
near(p.combined[0],.9*25/60);near(p.combined[1],1.1*35/60);
near(p.seatedRate,1000);
for(const bad of [{seat:53},{start:65},{start:-1},{hit:NaN},{end:115},{end:null}])
  assert.equal(V.split(rev,60,{...wr,repeat:true,...bad}).parts,undefined);
const raw=`ms,CO,OUT
0,0,0
160,27,27
320,0,0
335,-2.6,-2.6
350,0,0
355,-1.8,-1.8
360,0,0
560,-0.06,-0.06
760,0,0
858,0,0`;
const s={mode:0,D:60,b:.2,q:5,h:70,s:.4},T=A.scales(s).periodMs,target=A.scales(s).target;
const w=V.reduce(raw,0,T),t=w.totals.CO;
near(t.f,72);near(t.r,1);near(t.net,71);near(t.minus,440);near(t.peak,27);near(t.back,2.6);
near(w.residuals.delivery,0);near(A.netFlow(s,t.f,t.r,.02).mean,4.97);
const part=V.split(w.samples.CO,T,{start:320,hit:350,seat:360,end:850,seatU:1});
[.65,.15,.2,0].forEach((v,i)=>near(part.parts[i].r,v));
near(part.seatRange[1],.203);
const g=V.size(s,w.totals,target,25.5,25.5);
near(g.faces[0].eta,71/(.9*Math.PI*25.5));near(g.extra,25.5/72);
near(g.req,25.5*(target+1)/72);near(g.change,g.req-25.5);
near(g.fixedNet,25.5*target/71);near(g.fixedRod,60*Math.sqrt(g.req/25.5));
near(g.fixedRatio,g.fixedRod);near(g.recoverable,72-target);
assert.ok(g.reserve<0&&g.change<g.extra);
assert.ok(V.size(s,{OUT:t},target,25.5,25.5).reason);
assert.ok(V.size({...s,D:null},w.totals,target,25.5,25.5).reason);
assert.ok(V.size(s,w.totals,target,null,null).reason);
assert.ok(V.size(s,{CO:a},target,25,25).fixedNet===undefined);
const parallel='ms,CO,RO,OUT\n0,5,-1,4\n60,-1,5,4';
const both=V.reduce(parallel,1,60);
near(both.sum.net,4);near(both.junction.r,0);near(both.junction.hidden,1/6);
near(both.residuals.delivery,0);near(both.beats.CO[0].net,1.75);near(both.beats.CO[1].net,.25);
const two=V.size({...s,mode:1},both.totals,8,2,3);
const [c,r]=two.faces.map(f=>f.g);
near((c*two.fixedRod**2+r*(two.fixedRod**2-12**2))*Math.PI*3/4000,8+1/6);
near(two.fixedRatio**2*(c+.96*r)*Math.PI*3/4000,8+1/6);
assert.ok(V.size({...s,mode:1},w.totals,target,25.5,25.5).reason);
const tr=V.reduce('ms\tCO\tRO\tCI\tRI\n0\t4\t3\t4\t3\n60\t4\t3\t4\t3',2,60);
near(tr.sum.net,4);near(tr.residuals.transfer,1);near(tr.residuals.cap,0);near(tr.residuals.rear,0);
near(V.size({...s,mode:2},tr.totals,4,1,1).req,1);
for(const bad of ['ms,CO\n1,1\n60,2','ms,CO\n0,1\n59,2','ms,CO\n0,1\n0,1\n60,2',
 'ms,CO\n0,\n60,1','ms,CO,CO\n0,1,2\n60,1,2','ms,RO\n0,1\n60,2','ms,CO\n0,Infinity\n60,2',
 'ms,CO\n0,1\n\n60,2','ms,CO\n0,1\n60,2a','ms,CO\n0,1\n60,1,2'])
  assert.throws(()=>V.read(bad,0,60));
const crossed=V.reduce('ms,CO,RO,OUT\n0,3,-1,2\n120,3,-1,2',1,120);
near(crossed.junction.hidden,2);near(crossed.sum.net,4);
const flip=V.size({...s,mode:1},crossed.totals,6,2,3);
assert.ok(flip.faceConflict&&flip.fixedNet===undefined);
const mismatch=V.reduce('ms,CO,RO,CI\n0,4,3,5\n60,4,3,5',2,60);
near(mismatch.residuals.line,2);near(mismatch.residuals.transfer,1);
near(mismatch.residuals.cap,1);
near(V.split([[0,1],[60,1]],60,{...wr,repeat:true}).seatedForward,1000);
const ref=V.drive(12,1000,12,1,.01);
near(ref.rpm,112.5);near(ref.alpha,20*Math.PI/Math.sqrt(3));near(ref.torque,.01*ref.alpha);
const fast=V.drive(12,1000/3,12,1);
near(fast.rpm,3*ref.rpm);near(fast.alpha,9*ref.alpha);
assert.equal(fast.torque,null);assert.equal(V.drive(1,0,1,1),null);
near(V.drive(-6,1000,12,2).rpm,-ref.rpm);
console.log('Study 11 · '+n+' numerical identities plus CSV, timing, geometry and plane guards passed.');
