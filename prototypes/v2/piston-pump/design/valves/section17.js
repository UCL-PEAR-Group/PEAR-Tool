/* PEAR S09 · Study 17. Net radial section normal to the circumferential
 * bending direction. Dimensions in mm, angles in degrees. The wet face is
 * z = 0. The two opposed ports, groove and integral bosses share one material.
 * This is a geometric second moment about a radial axis through the centroid.
 * Composite action across a port is an assumption of the strip calculation.
 * No local notch stress, contact or leak resistance follows from this section.
 */
const ValveSection17 = (() => {
  const rad = Math.PI / 180;
  const need = (ok, message) => { if (!ok) throw new RangeError(message); };
  const finite = Number.isFinite;
  const wrap = (a, turn) => a % turn < 0 ? a % turn + turn : a % turn;
  function prepare(input) {
    const {inner,outer,t,gInner,gOuter,gDepth,portR,portDeg,hole,recess,cut,boss,rise} = input || {};
    need([inner,outer,t,gInner,gOuter,gDepth,portR,portDeg,hole,recess,cut,boss,rise].every(finite),
      'Complete all section dimensions and the port angle with finite numbers.');
    need(inner >= 0 && inner <= gInner && gInner < gOuter && gOuter <= outer,
      'Keep the groove between the two strip radii.');
    need(t > 0 && gDepth >= 0 && gDepth < t && cut >= 0 && cut < t && rise >= 0,
      'Allow positive stock under each cut and a non-negative boss height.');
    need(hole > 0 && hole <= recess && recess <= boss && portR > 0,
      'Check positive port radius and the order of hole, recess and boss diameters.');
    const eps = 8 * Number.EPSILON * portR; // Round-off only at strip boundaries.
    need(boss / 2 <= portR && portR - boss / 2 >= inner - eps && portR + boss / 2 <= outer + eps,
      'Keep both opposed bosses within the strip and clear of each other.');
    need(gDepth === 0 || portR + recess / 2 < gInner || portR - recess / 2 > gOuter,
      'Leave positive radial clearance between groove and valve recess.');
    need(finite(t + rise) && hole / 2 > 0, 'Section dimensions exceed the numerical range.');

    // A ray through this annulus can meet at most one opposed port. Each
    // feature is entirely within the strip, so its trace is a complete chord.
    const phase = wrap(portDeg, 180);
    const width = outer - inner, gland = gDepth ? gOuter - gInner : 0;
    const radii = [hole / 2, recess / 2, boss / 2];
    const points = [0, 360];
    function pair(a) {
      for (const c of [phase,phase + 180]) points.push(wrap(c-a,360),wrap(c+a,360));
    }
    pair(0);
    for (const r of radii) {
      pair(Math.asin(r / portR) / rad);
      // Intersections with circles on the plate axis. The half-angle
      // form also resolves contacts near the port centreline.
      for (const s of [inner,gInner,gOuter,outer]) {
        const d = Math.abs(s - portR);
        if (s > 0 && d <= r) {
          const v = (r - d) / s * ((r + d) / portR) / 4;
          pair(2 * Math.asin(Math.sqrt(Math.min(1,v))) / rad);
        }
      }
    }
    points.sort((a,b) => a-b);
    const tol = 8 * Number.EPSILON * 360;
    const breaks = [0];
    for (const a of points) {
      if (a > breaks[breaks.length - 1] + tol && a < 360 - tol) breaks.push(a);
    }
    breaks.push(360);

    function at(deg) {
      need(finite(deg), 'Supply a finite section angle in degrees.');
      const angle = Math.abs(wrap(deg,180) - phase);
      const delta = Math.min(angle,180-angle) * rad;
      const d = portR * Math.sin(delta);
      const chord = r => {
        if (d === 0) return 2*r;
        if (r === portR) return delta === Math.PI/2 ? 0 : 2*r*Math.cos(delta);
        if (r - d <= 8 * Number.EPSILON * portR) return 0;
        return 2 * Math.sqrt(r - d) * Math.sqrt(r + d);
      };
      const [holeWidth,recessWidth,bossWidth] = radii.map(chord);
      // Split into positive rectangles to avoid subtracting large raw
      // second moments. A boss above the groove adds only material above t.
      const parts = [
        [width - gland - recessWidth, 0, t],
        [gland, gDepth, t - gDepth],
        [recessWidth - holeWidth, 0, t - cut],
        [bossWidth - recessWidth, t, rise]
      ];
      let A=0, Q=0, minZ=Infinity, maxZ=-Infinity;
      for (const [w,b,h] of parts) {
        if (w <= 0 || h === 0) continue;
        A += w*h;
        Q += w*h*(b + h/2);
        minZ = Math.min(minZ,b);
        maxZ = Math.max(maxZ,b+h);
      }
      const z = Q/A;
      let I=0;
      for (const [w,b,h] of parts) {
        if (w > 0 && h > 0) I += w*h*(h*h/12 + (b+h/2-z)**2);
      }
      need(finite(A) && A > 0 && finite(I) && I > 0 && z > minZ && z < maxZ,
        'Check for an empty section or dimensions outside the numerical range.');
      return {A,I,z,minZ,maxZ,holeWidth,recessWidth,bossWidth};
    }
    return {at,breaks};
  }
  return {prepare};
})();
if (typeof module === 'object' && module.exports) module.exports = ValveSection17;
