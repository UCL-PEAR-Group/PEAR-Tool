const assert=require('node:assert/strict');
const D=require('./dynamics.js');
let n=0;
function near(x,y,eps=2e-11){
  assert.ok(Math.abs(x-y)<=eps*Math.max(1e-19,Math.abs(y)),x+' versus '+y);n++;
}
const M=.00001;
near(D.step(M,0,0,.02).J,20);
near(D.step(M,.001,0,.01).J,10/Math.E);
near(D.step(1,0,1,2).J,1-Math.cos(2));
near(D.step(1,0,1,4).J,2); // after first peak, not value at deadline
near(D.step(1,.4,1,6).J,1+Math.exp(-.2*Math.PI/Math.sqrt(.96)));
near(D.step(1,2,1,2).J,1-3*Math.exp(-2));
near(D.step(1,2,1,50).extra,51*Math.exp(-50));
near(D.step(1,3,2,1).J,.5*(1-Math.exp(-1))**2);
near(D.step(1,3,2,1e-9).J,.5e-18*(1-1e-9));
near(D.step(1,1e6,1e-12,.5).J,(.5-1e-6)/1e6);
near(D.step(1,2.00000000001,1,1).J,1-2/Math.E);
for(const x of [[0,1,2,1],[1,-1,2,1],[1,1,-1,1],[1,1,2,0],[1,0,0,NaN],[1,2,1,800]])
  assert.equal(D.step(...x),null);
const d=4.6945643177124685;
const trial={qo:.144*Math.PI,qc:0,release:0,travel:d,close:35,guard:0,bounce:0,unc:0,
 mass:10,drag:Math.sqrt(2.8),k:.07,pre:.1};
const test=(values={},id='M03',event=2,x=d)=>D.screen(id,event,1200/7,x,{...trial,...values});
near(test().hi,.12376686392445557);near(test().lo,.08741505986800069);
assert.equal(test().empty,false);
const short=test({guard:2,bounce:2,unc:1});
near(short.lo,.13115254285788358);assert.equal(short.empty,true);
assert.ok(short.openMargin>0&&short.closeMargin<0);
near(test({qc:-.1}).lo,test().lo+.1);
near(test({qc:.1}).lo,0);
assert.equal(test({seat:test().lo+.01,stick:.01}).empty,true);
assert.equal(test({close:1,bounce:1}).lo,undefined);
assert.equal(test({release:180}).hi,undefined);
assert.equal(test({unc:null}).lo,undefined);
assert.equal(test({mass:0}).hi,undefined);
assert.equal(test({},'M01').freeOnly,true);
assert.equal(test({k:0,pre:0},'M01').empty,true);
assert.ok(test({k:0,pre:0},'M01').closeMargin<0);
assert.equal(test({},'M03',3).hi,undefined);
assert.equal(test({},'M03',4).lo,test().lo);
assert.equal(test({},'M03',2,null).hi,undefined);
for(const id of ['M04','M05']){
  const z=D.screen(id,1,100,90,{...trial,mass:5,k:0,drag:0,travel:45,close:100});
  near(z.minimum,.5*Math.PI);near(z.lo,.25*Math.PI);
}
for(const id of ['M09','M11']){
  assert.equal(test({},id).hi,undefined);
  near(test({linked:d},id).hi,test().hi);
  assert.equal(test({linked:d},id,2,null).hi,undefined);
}
assert.deepEqual(test({},'M12'),{excluded:true});
const lag={safe:-2,lag:1,delay:8,jitter:2};
assert.deepEqual(D.command(lag,30),{lo:-1,hi:20});
assert.equal(D.command({...lag,lag:20},30),null);
assert.equal(test(lag).command,undefined);
assert.ok(test(lag,'M10').command);
assert.equal(test(lag,'M10',3).command,undefined);
console.log('Study 10 · '+n+' analytical comparisons plus force, torque, command and exclusion guards passed.');
