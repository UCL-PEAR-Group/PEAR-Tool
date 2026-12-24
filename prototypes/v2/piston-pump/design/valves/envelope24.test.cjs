const assert=require('node:assert/strict'),E=require('./envelope24'),duty=require('./duty'),F=require('./fit');
const x=E.example(),run=(patch={})=>E.solve({...x,...patch}),r=run(),z=E.prepare(x);
function near(actual,expected,t=1e-8){assert.ok(Math.abs(actual-expected)<t,actual+' vs '+expected);}
near(r.joint.lo,Math.sqrt(700000/(Math.PI*29.655)+32));near(r.joint.hi,96.77465232866);
near(r.limits.stroke,29.655);near(r.parts[0].lo,86.681240814);near(r.parts[2].hi,136.62601021);
assert.equal(r.parts[0].status,'open');
const hyd=F.flow(F.sample,8,x.bounds);
near(run({cases:x.cases.filter(y=>y.h!==40)}).joint.lo,hyd.lower);
near(r.joint.hi,hyd.upper);near(run({travel:52}).joint.lo,r.joint.lo);
near(run({L:62.61}).joint.lo,83.636288537);
const free=run({L:74,travel:42});
near(free.optimum.factor,(33+32.7)/(2*32.8125));near(free.optimum.lo,8/Math.sqrt(1-32.7/33));
near(r.optimum.factor,1.00083035109);
const at=E.evaluate(z,r.optimum.lo);
near(at.max*r.optimum.factor,r.limits.stroke);near(at.peaks[2]*r.optimum.factor,32.7);
assert.equal(E.interval(z,z.rows,r.optimum.factor+1e-7).status,'empty');
assert.equal(run({etaC:.999,etaR:.999}).joint.status,'empty');
assert.ok(run({etaC:.99,etaR:.99}).joint.hard.length>0);
assert.equal(run({bounds:[null,null,null,null]}).joint.status,'open');
assert.equal(run({bounds:[0,null,null,null]}).joint.status,'empty');
assert.equal(run({travel:0}).joint.status,'empty');
assert.equal(run({rearAxis:'0'}).joint.status,'empty');
assert.equal(run({bounds:[null,null,null,32.7]}).optimum,null);
assert.throws(()=>run({cases:[{q:5,h:0,s:.5}]}));assert.throws(()=>run({rod:0}));
assert.throws(()=>run({etaC:1.1}));assert.throws(()=>run({bores:[8]}));
const a=E.evaluate(z,90),b=E.evaluate(z,76);
near(a.max,27.617367418);near(a.min,1.74655630279);near(a.v,86.30427318134);near(a.a,1993.11181413844);
near(a.makeup,175*(8/90)**2);near(a.alt,64/(2*90**2-64));near(a.area,Math.PI*90**2/4000);
near(b.volumeMax,175*29.655/b.max);near(b.max,38.7913,.0001);near(run({floor:a.min}).joint.hi,90);
near(run({v:a.v}).joint.lo,90);near(run({a:a.a}).joint.lo,90);
// Independent forward test with asymmetric capacity and delivery, in each mode.
let n=0,insideCount=0;
for(const patch of [{},{etaC:.97,etaR:.98,bounds:[35,34,33.55,33.8]},{etaC:.99,etaR:.95,bounds:[36,35,34.5,35]},
  {bounds:[32,33,35,33],cases:[{h:80,s:.43,q:6.8}]},{v:90,a:2300,floor:1.6},{L:72,travel:39,rod:12},
  {etaC:.94,etaR:1,bounds:[36,35,36,35],floor:1.5,v:89},{cases:[{q:6,h:90,s:.68}],bounds:[35,33,33,34]}]){
 const y={...x,...patch},u=E.prepare(y),w=E.solve(y);
 for(const mode of [0,1,2])for(let D=70.07;D<114;D+=.37){
   let ok=D>=72;
   for(const k of y.cases){
     const g=duty.demand({...k,mode,D,b:y.rod/D,etaC:y.etaC,etaR:y.etaR});
     const T=Math.min(...g.rows.filter(Boolean).map(o=>o.ms))/1000;
     ok=ok&&g.rows.every((v,i)=>!v||v.peak<=y.bounds[i])&&g.travel<=u.limits.stroke&&g.travel>=(y.floor||0)&&
       1.875*g.travel/T<=(y.v||Infinity)&&10/Math.sqrt(3)*g.travel/T**2<=(y.a||Infinity);
   }
   const interval=w.parts[mode];n++;if(ok)insideCount++;
   assert.equal(ok,interval.status!=='empty'&&D>=interval.lo&&D<=interval.hi,'Mode '+mode+', ID '+D);
 }
}
assert.ok(insideCount>0&&insideCount<n);
console.log('Study 24 inverse bounds and optimisation verified against '+n+' forward probes.');
