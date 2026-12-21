/* PEAR S09 · one face, one simultaneous load case.
 * mm, kPa gauge (inside minus outside), N, N m and degrees.
 * +z is outward. Look at the exterior with +x right and +y up.
 * Keep seal pressure diameter distinct from bore ID and protected diameter.
 * Exclude the rod only where its pressure force is carried outside this joint.
 * Include fitting reactions, any unbalanced hydraulic loads and eccentricity
 * in external, mx and my once, taking moments about the centre of this face.
 *
 * This is an equal, linear sector stiffness model of a rigid, still seated
 * flange. Signed sector demands precede the split between bolt and clamp.
 * Compression increases contact load. Do not redistribute after opening.
 * See Barrett, NASA RP-1228 pp. 17–18 on the importance of the neutral axis,
 * and J. Constr. Steel Res. 157 (2019), doi:10.1016/j.jcsr.2018.12.024,
 * on the limits of simple models of circular flange stiffness and resistance.
 * Neither source validates this idealisation for a ported PEAR faceplate.
 */
const ValvePattern = (() => {
  const finite=Number.isFinite;
  function requireValid(ok,why) {
    if (!ok) throw new RangeError(why);
  }
  // Cancel round-off at tangency only. No process tolerance is inferred.
  function delta(a,b) {
    const v=a-b;
    return Math.abs(v)<=8*Number.EPSILON*Math.max(Math.abs(a),Math.abs(b)) ? 0 : v;
  }
  function solve(input) {
    requireValid(input && typeof input==='object','Supply a face and load case.');
    const {p,seal,rod,external,mx,my,n,pcd,phi,hole,tool,plate,inner,web,ports=[]}=input;
    requireValid([p,external,mx,my,phi].every(finite),'Enter signed pressure, force, moments and angle, including zeros.');
    requireValid([seal,rod,inner].every(finite) && inner>=seal && seal>rod && rod>=0,
      'The protected OD must include the effective seal diameter, which must exceed the rod OD.');
    requireValid(Number.isInteger(n) && n>=3 && n<=360,'Use 3 to 360 equally spaced stations.');
    requireValid([pcd,hole,tool,plate].every(v=>finite(v) && v>0) && finite(web) && web>=0,
      'Enter positive circle, hole, tool and plate diameters and a non-negative web.');
    requireValid(Array.isArray(ports),'Supply an array of service envelopes.');
    for (const port of ports) {
      requireValid(port && [port.x,port.y,port.d,port.gap].every(finite) && port.d>0 && port.gap>=0,
        'Each service envelope needs x, y, positive diameter and non-negative additional gap.');
    }

    const R=pcd/2, sine=Math.sin(Math.PI/n);
    const thrust=p*Math.PI*(seal-rod)*(seal+rod)/4000;
    const total=thrust+external;
    // Hole edge to protected circle, outer boundary and next hole.
    // The allowable PCD interval accounts for these three webs only.
    const inside=delta(pcd,inner+hole)/2, outside=delta(plate,pcd+hole)/2;
    const neighbour=delta(pcd*sine,hole);
    const ligament=Math.min(inside,outside,neighbour), webMargin=delta(ligament,web);
    const pcdMin=Math.max(inner+hole+2*web,(hole+web)/sine), pcdMax=plate-hole-2*web;
    requireValid(R>0 && [thrust,total,inside,outside,neighbour,webMargin,pcdMin,pcdMax].every(finite),
      'Dimensions or loads are outside the numerical range.');

    // Sum x² = sum y² = nR²/2, sum xy = sum x = sum y = 0.
    // For outward demands Q, sum yQ = 1000 mx and sum -xQ = 1000 my.
    const stations=[];
    let peak=-Infinity,min=Infinity,toolGap=null,toolStation=null,toolPort=null;
    for (let j=0;j<n;j++) {
      const angle=((phi%360)+360+360*j/n)%360;
      const theta=angle*Math.PI/180;
      const x=R*Math.cos(theta),y=R*Math.sin(theta);
      const moment=2000*(mx*y-my*x)/(n*R*R);
      const signed=total/n+moment;
      requireValid(finite(signed),'Station force is outside the numerical range.');
      min=Math.min(min,signed);
      peak=Math.max(peak,signed);
      // Same-depth tool versus service envelope only. Physical ligament
      // to a port cut, head seating, adjacent nuts and removal need CAD.
      let local=null;
      for (let k=0;k<ports.length;k++) {
        const port=ports[k],distance=Math.hypot(x-port.x,y-port.y);
        const separation=(tool+port.d)/2+port.gap;
        requireValid(finite(distance) && finite(separation),'Service dimensions are outside the numerical range.');
        const clearance=delta(distance,separation);
        if (local===null || clearance<local) local=clearance;
        if (toolGap===null || clearance<toolGap) {
          toolGap=clearance;
          toolStation=j+1;
          toolPort=k+1;
        }
      }
      stations.push({i:j+1,angle,x,y,signed,tension:Math.max(0,signed),
        compression:Math.max(0,-signed),toolGap:local});
    }
    return {thrust,total,q:Math.max(0,peak),compression:Math.max(0,-min),peak,min,stations,
      pcdMin,pcdMax,inside,outside,neighbour,ligament,webMargin,toolGap,toolStation,toolPort};
  }
  return {solve};
})();
if (typeof module==='object' && module.exports) module.exports=ValvePattern;
