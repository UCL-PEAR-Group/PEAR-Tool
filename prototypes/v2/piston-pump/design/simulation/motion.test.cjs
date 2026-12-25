// Run from design/ with node simulation/motion.test.cjs /absolute/path/to/motion
'use strict';
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const barrel = require('../valves/barrel26');
const actuator = require('../valves/actuator28');
const example = require('../valves/envelope24').example;
const drives = {screw: require('../valves/screw29'), disc: require('../valves/disc29')};
const exe = process.argv[2], N = 200;
assert.ok(exe, 'Supply the compiled motion executable');
function run(args) {
  const p = spawnSync(exe, args.map(String), {encoding:'utf8'});
  if (p.error) throw p.error;
  assert.equal(p.signal, null);
  return p;
}
const columns = 'time_s,z_m,v_m_s,a_m_s2,omega_rad_s,alpha_rad_s2,Qcap_m3_s,Qrod_m3_s,Qout_m3_s';
const x = {...example(), cc:5, cr:6, ic:0, ir:0};
const bore = 80, Ac = Math.PI*(bore/2000)**2, Ar = Ac-Math.PI*(x.rod/2000)**2;
let cycles = 0, samples = 0;
for (const mode of ['I','II','III']) {
  const cases = barrel.read(['5,70','7,50','2,180'].map(pair=>pair+','+mode).join('\n'));
  const {events,L} = barrel.size(x,bore,cases);
  // Size one barrel for the three duties. Retain the commanded stroke for each.
  for (const [i,e] of events.entries()) for (const drive of ['screw','disc']) {
    const s = [0.4,0.5,0.6][i], two = mode==='II';
    const b = drive==='screw' || (!two && s===0.5) ? 0 : actuator.matched;
    const row = {...e,...actuator.demand(actuator.profile(drive,{ramp:b}),e,s),b};
    const p = run([drive,mode,bore/1000,x.rod/1000,e.S/1000,L/1000,e.q,e.h,s,b,N]);
    assert.equal(p.status,0,p.stderr);
    const [header,...lines] = p.stdout.trim().split(/\r?\n/);
    assert.equal(header,columns);
    assert.equal(lines.length,(two?2:1)*N+1);
    lines.forEach((line,k)=>{
      // Subtract the step numbers before dividing to avoid drift at dwells.
      const move = Math.round(N*s), reverse = two ? N : move, back = k >= reverse;
      const u = (back?k-reverse:k)/(back && !two ? N-move : move);
      const m = u>1 ? {z:back?0:e.S,v:0,a:0,omega:0,alpha:0} : drives[drive].sample(row,u,back);
      const v = m.v/1000, qc = Ac*v, qr = mode==='I'?0:-Ar*v;
      const out = Math.max(0,qc)+(two?Math.max(0,qr):0);
      const ref = [60*k/(N*e.h),((L-e.S)/2+m.z)/1000,v,m.a/1000,m.omega,m.alpha,qc,qr,out];
      const actual = line.split(',').map(Number);
      assert.equal(actual.length,ref.length);
      ref.forEach((r,j)=>assert.ok(Math.abs(actual[j]-r)<=1e-12+1e-10*Math.abs(r),
        drive+' '+mode+' sample '+k+' '+columns.split(',')[j]+' differs from handler'));
      ++samples;
    });
    ++cycles;
  }
}
const base = ['screw','II',0.08,0.008,0.014281671131720685,0.058,5,70,0.4,0,100];
for (const [key,value] of [[0,'disc'],[1,'IV'],[3,0.08],[4,0.012],[5,0.01],[6,'nan'],[7,0],[8,0.2],[9,0.2],[10,11]]) {
  const args = [...base];
  args[key] = value;
  const p = run(args);
  assert.equal(p.status,1,'Expected invalid input to be rejected at argument '+key);
  assert.equal(p.stdout,'');
}
console.log('Motion regression passed for '+cycles+' cycles, '+samples+' samples and 10 invalid cases.');
