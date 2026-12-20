/* PEAR V2 · §2.56 review equations F2.682–686, 692, 699–700.
 * Static geometric demands. No time stepping, leakage or valve dynamics.
 * Physical names stay fixed when stage numbers change. HTML and Node use this file.
 */
const ValveDuty = (() => {
  const ports = ['CI', 'CO', 'RI', 'RO'];
  function check(ok) { if (!ok) throw new RangeError('Invalid valve duty input'); }
  const positive = n => Number.isFinite(n) && n > 0;

  function demand({mode, q, h, b, s, D, etaC=1, etaR=1}) {
    check([0,1,2].includes(mode) && positive(q) && positive(h) &&
      Number.isFinite(b) && b >= 0 && b < 1 && positive(s) && s < 1 &&
      (D == null || positive(D)) && positive(etaC) && positive(etaR));
    // q in L/min, h in beats/min, b = rod OD / cylinder ID. Travel in mm.
    const beat = 60000/h, two = mode === 1, tr = mode === 2;
    const r = 1-b*b, sv = 1000*q/h;
    const cap = two ? 2*sv/(etaC+r*etaR) : sv/etaC, rear = cap*r;
    const advance = beat*s, back = two ? advance : beat*(1-s);
    function event(stage, phase, ml, ms) {
      // mL / ms = L/s. 15/8 is the no-cruise quintic peak factor.
      return {stage, phase, ml, ms, mean:60*ml/ms, peak:112.5*ml/ms};
    }
    const rows = [
      event(tr?'I2':'I1','Return',cap,back),
      event(tr?'O2':'O1','Advance',cap,advance),
      mode ? event(tr?'I1':'I2','Advance',rear,advance) : null,
      mode ? event(tr?'O1':'O2','Return',rear,back) : null
    ];
    return {rows, beat, cap, rear, tr, two, travel:D ? 4000*cap/(Math.PI*D*D) : null,
      deficit:tr ? cap*b*b : 0, hold:two ? beat*(1-s) : 0,
      peak:Math.max(...rows.filter(Boolean).map(row=>row.peak))};
  }

  // Each pressure loss is in kPa at the SAME speed peak. mm² × kPa / 1000 = N.
  // Positive resisting magnitude on a moving sweep. Omit the dry rear only in Mode I.
  function resistance({D, b, mode}, losses, advance) {
    if (!positive(D)) return null;
    check(Number.isFinite(b) && b >= 0 && b < 1 && [0,1,2].includes(mode));
    const cap = losses[advance?1:0], rear = mode ? losses[advance?2:3] : 0;
    if (![cap,rear].every(v => Number.isFinite(v) && v>=0)) return null;
    return Math.PI*D*D*(cap+(1-b*b)*rear)/4000;
  }

  // Offer no favourable verdict. A capacity must be the installed whole-pulse
  // bound of F2.688. A catalogue limit or Kv is not a capacity.
  function margins(row, capacity, loss, allowance) {
    const valid = x => Number.isFinite(x) && x >= 0;
    return {
      flow: row && valid(capacity) ? capacity-row.peak : null,
      pressure: row && valid(allowance) && valid(loss) ? allowance-loss : null
    };
  }
  return {demand,resistance,margins,ports};
})();
if (typeof module === 'object' && module.exports) module.exports = ValveDuty;
