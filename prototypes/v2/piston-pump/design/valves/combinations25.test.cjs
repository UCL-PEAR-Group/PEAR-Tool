const assert=require('node:assert/strict'),E=require('./envelope24'),C=require('./combinations25'),U=require('./duty');
const x=E.example(),base=C.setup(x);
assert.equal(C.N,7191);
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,a+' vs '+b);
for(const [D,cap,first,total] of [[76,5.35133614737,53,7074],[80,5.93267907146,48,7143],[84,6.54383445319,43,7181],[87,7,40,7191]]){
 const m=C.model(base,D),o=C.query(m,7,40);
 near(o.row.hi,cap);assert.equal(o.full.first,first);assert.equal(o.full.last,180);assert.equal(o.total,total);
 assert.equal(o.row.max,Math.floor(cap*10)/10);
}
const m=C.model(base,80);
assert.equal(C.band(m,47).max,6.9);assert.equal(C.band(m,48).max,7);
assert.equal(C.query(m,5,40).why,'');assert.match(C.query(m,6,40).why,/Travel/);
assert.equal(C.query(m,2,180).why,'');
assert.equal(C.query(C.model(base,70),5,70).total,0);
assert.deepEqual(C.query(m,5,70),C.query(C.model(C.setup({...x,cases:[{q:7,h:40,s:0}]}),80),5,70));
assert.throws(()=>C.query(m,2.01,180));assert.throws(()=>C.query(m,2,40.1));
assert.throws(()=>C.setup(x,'foo'));assert.throws(()=>C.model(base,8));
assert.equal(C.range(C.model(C.setup({...x,bounds:[33,33,0,0]}),80),7),null);
assert.equal(C.range(C.model(C.setup({...x,bounds:[33,33,0,0]},'I'),80),7).first,47);
assert.ok(C.setup({...x,travel:null}).missing.includes('Drive travel'));
assert.ok(C.setup({...x,bounds:[null,null,null,null]}).missing.includes('CI bound'));
// Hidden constraints can close the upper rate and lift the lower flow.
const small=C.model(C.setup({...x,floor:3}),80);
assert.equal(C.range(small,2).last,132);assert.equal(C.band(small,180).min,2.8);
const slow=C.model(C.setup({...x,a:1800}),80);
assert.ok(C.range(slow,7).last<180);
assert.equal(C.query(C.model(C.setup({...x,v:0}),80),2,70).total,0);
// Check every command against direct quintic displacements, timings and port peaks.
// These are checks of the inverse implementation, independent of the UI and probe rows.
let tests=0;
for(const [D,patch,mode='all',split='all'] of [
 [76,{}],[80,{}],[84,{}],[87,{}],[90,{floor:2.8,v:84,a:1300}],
 [76,{etaC:.95,etaR:.91,bounds:[35,32,31,30]},'II','50'],
 [80,{etaC:.92,etaR:.98,bounds:[30,33,29,31]},'III','60'],
 [80,{bounds:[33,32,null,null],v:104,a:1100},'I','40'],
 [84,{bounds:[0,32,30,34]}],[80,{floor:2.5,etaC:.99,etaR:.99}]]){
 const y={...x,...patch},u=C.setup(y,mode,split),t=C.model(u,D);
 const full=C.range(t,2,7);
 for(const H of C.rates){
   let count=0;
   const b=C.band(t,H);
   for(let j=20;j<=70;j++){
     const Q=j/10,rev=C.range(t,Q);
     const direct=u.ms.every(mode=>u.ss.every(s=>{
       const g=U.demand({mode,h:H,q:Q,s,b:y.rod/D,D,etaC:y.etaC,etaR:y.etaR});
       const T=Math.min(...g.rows.filter(Boolean).map(r=>r.ms))/1000;
       return g.travel>= (y.floor??0)-1e-10&&g.travel<=29.655+1e-10&&1.875*g.travel/T<=(y.v??Infinity)+1e-10&&
         10*g.travel/(Math.sqrt(3)*T*T)<=(y.a??Infinity)+1e-10&&
         g.rows.every((r,i)=>!r||r.peak<=(y.bounds[i]??Infinity)+1e-10);
     }));
     assert.equal(direct,b.count>0&&Q>=b.min&&Q<=b.max);
     assert.equal(direct,!!rev&&H>=rev.first&&H<=rev.last);
     if(direct)count++;tests++;
   }
   assert.equal(count,b.count);
   assert.equal(count===51,!!full&&H>=full.first&&H<=full.last);
 }
}
console.log('Study 25 verified against '+tests+' individual command checks.');
