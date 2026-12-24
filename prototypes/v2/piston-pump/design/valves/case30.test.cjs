const assert=require('node:assert/strict');
const B=require('./barrel26'),A=require('./actuator28'),E=require('./envelope24'),bridge=require('./case30');
const x={...E.example(),cc:5,cr:6,ic:0,ir:0};
const base=B.size(x,80,B.read('5,70,II\n7,50,II\n2,180,II'));
const trials=['screw','disc'].map(kind=>{
  const t=A.trial(x,base,A.profile(kind,{split:'40'}),'II');
  return {t,req:A.test(t,5,70,'II','40')};
});
const rows=bridge.candidates(trials,true);
assert.equal(rows.length,2);
assert.equal(rows[0].disc_ramp,0);
assert.equal(rows[1].disc_ramp,A.matched);
assert.ok(Math.abs(rows[0].length_mm-58.15230602019)<1e-9);
assert.ok(Math.abs(rows[1].stroke_mm-14.28167113172)<1e-9);
assert.ok(rows[0].design_stroke_mm>rows[1].stroke_mm);
assert.equal(bridge.candidates(trials,false)[0].source,'trial');
assert.ok(rows.every(x=>Object.values(x).every(v=>typeof v==='string'||Number.isFinite(v))));
if(process.argv[2]==='--sample')process.stdout.write(JSON.stringify(rows[0],null,2)+'\n');
for(const {t,req} of trials){
  t.inputs.etaC=.9;
  assert.deepEqual(bridge.candidates([{t,req}],true),[]);
  t.inputs.etaC=1;
  req[0].why='Travel';
  assert.deepEqual(bridge.candidates([{t,req}],true),[]);
}
