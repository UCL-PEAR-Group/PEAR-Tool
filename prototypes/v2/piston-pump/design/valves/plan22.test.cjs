const assert=require('node:assert/strict');
const J=require('./joint.js'),P=require('./plan22.js');
function pair(){
  function face(id){
    return {...J.demo(id),ref16:'Synthetic',test16:'300 mmHg',line16:'8',spread16:'40',tol16:'2',
      route19:'ring',path20:'shared',forces16:'500,500,500,500,500,500',extra22:'30,33,390'};
  }
  const cap={...face('cap'),control22:'equal',id22:'TEST',protocol22:'Unit test'};
  return {cap,rear:face('rear'),key:'test',build:'TEST',
    read:x=>({x,r:J.solve(x)}),torque:()=>({status:'Open',open:[],conflicts:[],rows:[]})};
}
const p=pair();
if(process.argv.includes('--fixture')){console.log(JSON.stringify(P.build(p)));process.exit(0);}
const z=P.build(p);
assert.equal(z.faces.cap.probes.length,13);
assert.equal(z.faces.cap.probes.find(v=>v.angle===30).tags.length,3);
assert.equal(z.faces.cap.probes[0].normalZ,1);
assert.equal(z.faces.rear.probes[0].normalZ,-1);
assert(z.faces.rear.probes[0].X<0);
assert.equal(z.faces.rear.bolts[0].physical,'Tie-4');
assert(z.faces.rear.prediction.valid);
for(const b of z.faces.cap.bolts){
 const r=z.faces.rear.bolts.find(q=>q.physical===b.physical);
 assert(Math.hypot(r.X-b.X,r.Y-b.Y)<1e-8);
}
const wrong=[{test16:'250 mmHg'},{phi:1},{forces16:'501,500,500,500,500,500'},
 {forces16:''},{path20:'blind'},{route19:'gasket'},{spread16:0},{extra22:'45,missing'}];
for(const patch of wrong)assert.throws(()=>P.build({...p,rear:{...p.rear,...patch}}));
p.cap.forces16='100,200,300,400,500,600';p.rear.forces16='400,300,200,100,600,500';
assert(!P.build(p).faces.rear.prediction.valid);
p.cap.control22='installed';p.rear.forces16='';p.cap.forces16='';
assert.equal(P.build(p).faces.rear.prediction,null);
p.cap.id22='=formula';assert.throws(()=>P.build(p));
console.log('Study 22 shared physical station IDs, plan export and missing-data checks passed.');
