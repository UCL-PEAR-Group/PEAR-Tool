'use strict';
const assert = require('node:assert/strict');
const {solve} = require('./plate.js');
let checks = 0;
function near(actual, expected) {
  assert.ok(Number.isFinite(actual) && Math.abs(actual - expected) <= 3e-12 * Math.max(Math.abs(expected), 1e-10),
    actual + ' differs from ' + expected);
  ++checks;
}

// Constructed reference. p = 10 kPa = 0.010 N/mm².
const ref = Object.freeze({p:10, a:40, t:2, E:70000, nu:0.3, wLimit:0.0078, sLimit:3});
const {clamped, simple} = solve(ref);
near(clamped.w, 0.0078);
near(simple.w, 0.0318);
near(clamped.stress, 3);
near(simple.stress, 4.95);
near(clamped.tW, 2);
near(clamped.tS, 2);

// Independent moment check. The axisymmetric regular biharmonic field is
// w(r) = C r⁴ + B r² + A. Enforce zero edge slope or zero radial edge
// moment, then zero edge displacement. Recover surface stresses from both
// curvature components at the two extrema.
for (const nu of [-0.71, -1/3, 0, 0.3, 0.49]) {
  const input = {...ref, p:24.5, a:37.23, t:2.65, E:195000, nu};
  const {p,a,t,E,wLimit,sLimit} = input;
  const D = E * t**3 / (12 * (1 - nu**2));
  const C = (p / 1000) / (64 * D);
  for (const edge of ['clamped','simple']) {
    const B = edge === 'clamped' ? -2*C*a*a : -(12 + 4*nu)*C*a*a/(2 + 2*nu);
    const A = -(C*a**4 + B*a**2);
    const stresses = [];
    for (const r of [0,a]) {
      const radial = -(12*C*r*r + 2*B);
      const hoop = -(4*C*r*r + 2*B);
      for (const m of [radial + nu*hoop, hoop + nu*radial]) {
        stresses.push(6 * D * Math.abs(m) / (t*t));
      }
    }
    const row = solve(input)[edge];
    near(row.w, A);
    near(row.stress, Math.max(...stresses));
    near(solve({...input,t:row.tW})[edge].w, wLimit);
    near(solve({...input,t:row.tS})[edge].stress, sLimit);
    const thick = solve({...input,t:2*t})[edge];
    near(thick.w, row.w/8);
    near(thick.stress, row.stress/4);
    near(thick.tW, row.tW);
    near(thick.tS, row.tS);
    const broad = solve({...input,a:2*a})[edge];
    near(broad.w, 16*row.w);
    near(broad.stress, 4*row.stress);
    const stiff = solve({...input,E:2*E})[edge];
    near(stiff.w, row.w/2);
    near(stiff.stress, row.stress);
    const doubled = solve({...input,p:2*p})[edge];
    near(doubled.w, 2*row.w);
    near(doubled.stress, 2*row.stress);
  }
}

for (const edge of ['clamped','simple']) {
  assert.deepEqual(solve({...ref,p:0})[edge], {w:0,stress:0,tW:0,tS:0});
  for (const blank of [null, undefined, '', '  ']) {
    const wOnly = solve({...ref,sLimit:blank})[edge];
    const sOnly = solve({...ref,wLimit:blank})[edge];
    assert.equal(wOnly.tS, null);
    assert.equal(sOnly.tW, null);
    near(wOnly.tW, solve(ref)[edge].tW);
    near(sOnly.tS, solve(ref)[edge].tS);
  }
}
for (const [k, bad] of Object.entries({
  p:[-1, NaN, '10', null, undefined, Number.MIN_VALUE],
  a:[0, -1, '40', null, Number.MAX_VALUE], t:[0, -2, undefined, Number.MIN_VALUE],
  E:[Infinity, 0, -10, null], nu:[-1, 0.5, -1.01, NaN, null, '0.2'],
  wLimit:[-1, 0, true, NaN], sLimit:[0, -1, Infinity, '3']
})) {
  for (const x of bad) assert.throws(() => solve({...ref,[k]:x}), RangeError);
}
console.log('Study 15 · ' + checks + ' plate comparisons plus zero-load, optional limits and invalid inputs passed.');
