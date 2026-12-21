const assert=require('node:assert/strict'),F=require('./fit.js'),bands=require('./seal_bands.json');
const demo=F.demo(),a=F.sample,run=(changes={},params={})=>F.screen({...a,...params},{...demo,...changes},bands);
let checks=0;
function near(x,y,e=1e-9){checks++;assert.ok(Number.isFinite(x)&&Math.abs(x-y)<e,val(x,y));}
function val(x,y){return String(x)+' vs '+y;}
const z=run();
near(z.minima.cap.min,48);near(z.minima.rear.min,72);
near(z.faces.rear.radial.Li,25);near(z.faces.cap.radial.P,26);
near(F.minimum(F.parseFace(demo.rear.split('\n')[0],'none','')).min,66);
near(z.low,75.04665215717488,1e-6);near(z.hi,96.774651,2e-6);
near(z.lo0,75.06754546096586);near(z.hi0,96.75350096200138);
near(z.ax.util,29.655);near(z.ax.centred,31.95);near(z.box,52.5);
near(z.trials[2].min,75.9790956);
near(z.trials[2].rear.witness.ri,25.9947739);near(z.trials[2].rear.witness.reserve,.9947739);
near(z.trials[2].stroke,22.17869374808);
assert.deepEqual(z.trials.map(v=>v.matched),[[],[],['OR3006900']]);
assert.equal(z.trials[2].status,'Conditional');
assert.ok(z.trials[1].status.includes('Rod plate'));
assert.ok(run({rearAxis:'0'}).minima.rear.hard);
assert.deepEqual(run({rearAxis:'0'}).ringRows,[]);
const fixed=run({rearAxis:'30,26,26,180'});
near(fixed.minima.rear.min,74);near(fixed.trials[2].rear.witness.reserve,.9895478);
assert.ok(run({rearAxis:'30,26,26,30'}).minima.rear.hard);
assert.ok(run({rear:demo.rear.replace('44','38')}).minima.rear.hard);
assert.equal(run({rearObs:''}).trials[2].status,'Open inputs');
assert.equal(run({rod:null}).hyd.state,'unknown');
assert.equal(run({cap:''}).trials[2].status,'Open inputs');
assert.equal(run({bounds:[33,33,32.7,null]}).hyd.state,'unknown');
assert.ok(run({bounds:[25,30,30,30]}).conflicts.length>0);
assert.equal(run({},{mode:2}).hyd.state,'outside');
assert.equal(run({},{etaR:.99}).hyd.state,'outside');
assert.equal(run({},{mode:0}).trials[2].status,'Open inputs');
assert.equal(run({L:23}).trials[2].status.includes('Stroke'),true);
assert.equal(run({travel:10}).trials[2].status.includes('Stroke'),true);
assert.equal(run({use:1}).ax,null);
assert.equal(run({cc:0,cr:0,ic:0,ir:0}).ax.centred,43.95);
assert.ok(run({X:400,Y:400,Z:400}).conflicts.length===0);
assert.ok(run({X:400,Y:400,Z:400.01}).conflicts.length>0);
assert.equal(run({X:null}).box,null);
assert.equal(run({cond:'manual',under:.05,over:.1}).ringRows.length,0);
near(run({cond:'manual',under:.05,over:.1}).lo0,z.low+.05);
near(run({cond:'manual',under:.05,over:.1}).hi0,z.hi-.1);
assert.equal(run({cond:'manual'}).lo0,null);
for(const [cond,count,pass] of [['warm',9,1],['cold',6,0],['aligned',9,1],['swell',6,0]]){
  const t=run({cond,bores:'70,71.2,76,77.85'});
  assert.equal(t.ringRows.length,count);assert.equal(t.trials[2].matched.length,pass);
  assert.deepEqual(t.trials[3].matched,['ORAR00232']);
  for(const r of bands.rings){
    const expected=r[cond],q=t.ringRows.find(v=>v.id===r.id);
    const clip=expected&&expected[0]<t.hi0&&expected[1]>t.lo0;
    assert.equal(Boolean(q),Boolean(clip));
    if(q){near(q.lo,Math.max(expected[0],t.lo0));near(q.hi,Math.min(expected[1],t.hi0));}
  }
}
assert.equal(run({bores:'75.89585555'}).trials[0].matched.length,0);
for(const o of [{cap:'abc'},{cap:'Wet,bore,16,16,0,3,0,3,3,4'},{cap:demo.cap+'\n'+demo.cap},
 {rearAxis:'30,5'},{rearAxis:''},{capObs:'Bolt,z,0,1,10,2'},{bores:'-10'},{bores:'NaN'}])
 assert.throws(()=>run(o),RangeError);
const q=F.parseFace('A,bore,10,10,0,0,0,1,1,2','none','0,12,12,90');
near(F.minimum(q).min,36);assert.ok(!F.at(q,35.999).fit&&F.at(q,36).fit);
const b=F.parseFace('A,bore,10,10,10,0,0,1,1,2','Bolt,A,11,0,4,0','0');
near(F.minimum(b).min,48);assert.ok(!F.at(b,47.999).fit&&F.at(b,48).fit);
assert.equal(F.parseFace('A,bore,10,10,0,0,0,1,1,2','none','').rows[0].g,null);
console.log('Study 14 · '+checks+' numeric checks, 120 ring intervals and missing data, travel and exclusion guards passed.');
