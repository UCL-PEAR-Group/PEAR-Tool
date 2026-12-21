/* PEAR S09. Kirchhoff–Love reference for a flat, solid, homogeneous,
 * isotropic disc loaded by a uniform static differential over the whole span.
 * Both edge conditions have continuous support. Check t/a and w/t are small.
 * Ports, recesses, rod opening, seal contact, local bolt loads and creep are
 * outside this model. Neither solution bounds a perforated plate. Centre
 * displacement cannot establish seal opening or an allowable pressure.
 *
 * T. Wierzbicki, MIT 2.080J Lecture 7, eqs (7.24–29) and (7.34).
 * https://ocw.mit.edu/courses/2-080j-structural-mechanics-fall-2013/f8fd2ad49d100766335b4e129a8a4791_MIT2_080JF13_Lecture7.pdf#page=3
 * A. Marinescu, Ş. Sorohan and T. Cicone, U.P.B. Sci. Bull. D 84(1),
 * 2022, pp. 181–183, eqs (2–5) for deflections and centre stresses.
 * https://www.scientificbulletin.upb.ro/rev_docs_arhiva/fullc03_960321.pdf#page=4
 */
const ValvePlate = (() => {
  const positive = x => Number.isFinite(x) && x > 0;
  function limit(x, name) {
    if (x == null || (typeof x === 'string' && !x.trim())) return null;
    if (!positive(x)) throw new RangeError(name + ' must be positive or blank.');
    return x;
  }

  // p = magnitude in kPa. a = unsupported radius, t = uniform trial net
  // thickness, wLimit = centre displacement limit (all mm). E and sLimit
  // in MPa. sLimit is for absolute principal bending stress, not von Mises.
  function solve({p, a, t, E, nu, wLimit, sLimit} = {}) {
    if (!Number.isFinite(p) || p < 0) throw new RangeError('Enter a non-negative pressure magnitude in kPa.');
    if (![a,t,E].every(positive)) throw new RangeError('Radius, net thickness and modulus must be positive.');
    if (!Number.isFinite(nu) || nu <= -1 || nu >= 0.5) throw new RangeError('Poisson ratio must lie strictly between −1 and 0.5.');
    const wMax = limit(wLimit, 'Deflection limit');
    const sMax = limit(sLimit, 'Stress limit');
    const q = p / 1000; // N/mm²
    const W = 3 * q * a**4 / (16 * E);
    const S = 3 * q * a**2 / 8;

    // For each ideal case, w = A/t³ and stress = B/t². Inverse values
    // are individual pressure-only requirements, independent of trial t.
    function result(A, B) {
      const row = {
        w: A / t**3,
        stress: B / t**2,
        tW: wMax === null ? null : Math.cbrt(A / wMax),
        tS: sMax === null ? null : Math.sqrt(B / sMax)
      };
      for (const x of Object.values(row)) {
        if (x !== null && (!Number.isFinite(x) || (p > 0 && x <= 0))) {
          throw new RangeError('Plate calculation exceeds the numerical range.');
        }
      }
      return row;
    }

    // The two principal bending moments are affine in (r/a)². Their
    // absolute maxima lie at the centre or the rim. The clamped rim
    // governs radially. For a simple support the hoop stress at the rim
    // overtakes the centre stress for auxetic materials with nu < −1/3.
    return {
      clamped: result(W * (1 - nu**2), 2 * S),
      simple: result(W * (1 - nu) * (5 + nu), S * Math.max(3 + nu, 2 * (1 - nu)))
    };
  }
  return {solve};
})();
if (typeof module === 'object' && module.exports) module.exports = ValvePlate;
