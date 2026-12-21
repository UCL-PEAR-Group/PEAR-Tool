/* PEAR S09 · one regular bolt pattern through both plates. Lengths in mm.
 * Each face is viewed from its own exterior with +y up. The rear reflection
 * reverses x. A cap station at phi degrees maps to 180 - phi on the rear.
 * Port diameters and tool OD are circular occupied envelopes at the same
 * depth. The returned clearance is what remains after the stated gap.
 * This maximises only the worst tool-to-port clearance. Also check hole
 * ligaments, adjacent hardware, tool withdrawal and loads at this angle.
 */
const ValveClock=(()=>{
  const deg=Math.PI/180;
  const need=(ok,msg)=>{if (!ok) throw new RangeError(msg);};
  const finite=Number.isFinite;
  function fold(angle,step) {
    // Reduce whole turns first. Negative angles are equivalent modulo pitch.
    const a=(angle%360)%step;
    const p=a<0 ? a+step : a;
    return p===0 || p>=step ? 0 : p;
  }
  function prepare(input) {
    need(input && typeof input==='object','Supply a common bolt circle and both faces.');
    const {n,pcd,tool,cap,rear}=input;
    need(Number.isInteger(n) && n>=3 && n<=360,'Use 3 to 360 equally spaced stations.');
    need(finite(pcd) && pcd/2>0 && finite(tool) && tool>0,'Enter positive pitch and tool diameters.');
    const R=pcd/2, step=360/n;
    function face(ports,mirror) {
      need(Array.isArray(ports) && ports.length,'Supply at least one service envelope on each face.');
      const out=[];
      for (const p of ports) {
        need(p && [p.x,p.y,p.d,p.gap].every(finite) && p.d>0 && p.gap>=0,
          'Each port needs x, y, positive diameter and non-negative extra gap.');
        const r=Math.hypot(p.x,p.y), sep=(tool+p.d)/2+p.gap;
        need(finite(R+r) && finite(sep),'Service dimensions are outside the numerical range.');
        const angle=r===0 ? 0 : fold(Math.atan2(p.y,mirror ? -p.x : p.x)/deg,step);
        // Stable half-angle form d² = (R-r)² + 4Rr sin²(delta/2).
        out.push({angle,sep,base:R-r,chord:2*Math.sqrt(R)*Math.sqrt(r)});
      }
      return out;
    }
    const a=face(cap,false), b=face(rear,true);
    return {cap:a,rear:b,all:a.concat(b),step,R};
  }
  function clearance(ports,phi,step) {
    let min=Infinity;
    for (const p of ports) {
      const a=Math.abs(phi-p.angle), delta=Math.min(a,step-a);
      min=Math.min(min,Math.hypot(p.base,p.chord*Math.sin(delta*deg/2))-p.sep);
    }
    return min;
  }
  // Round-off only, never a design allowance.
  const clean=(value,R)=>Math.abs(value)<=64*Number.EPSILON*R ? 0 : value;
  function at(input,phi) {
    need(finite(phi),'Enter the cap phase in degrees.');
    const {all,step,R}=prepare(input);
    return clean(clearance(all,fold(phi,step),step),R);
  }
  function solve(input) {
    const {cap,rear,all,step,R}=prepare(input);
    // Every port sees the nearest regular station. Over one pitch its
    // clearance rises from alignment to half a pitch, then falls. Cut the
    // domain at every such turn. In each open piece the minima over rising
    // and falling ports remain monotone. Their lower envelope peaks at an
    // endpoint or a crossing. A central port is constant and belongs in the
    // falling group, so the first point of a limiting plateau is retained.
    const cuts=new Set([0,step]);
    for (const p of all) if (p.chord>0) {
      cuts.add(p.angle);
      cuts.add(fold(p.angle+step/2,step));
    }
    const edges=[...cuts].sort((a,b)=>a-b);
    let phi=0, best=clearance(all,0,step);
    function consider(x) {
      if (x<=0 || x>=step) return;
      const value=clearance(all,x,step);
      const tol=64*Number.EPSILON*Math.max(R,Math.abs(best),Math.abs(value));
      // Visit candidates in increasing phase order. Retain the first tie.
      if (value>best+tol) {phi=x;best=value;}
    }
    for (let i=1;i<edges.length;i++) {
      let lo=edges[i-1],hi=edges[i];
      const mid=(lo+hi)/2,rising=[],falling=[];
      for (const p of all) {
        let diff=mid-p.angle;
        if (diff>step/2) diff-=step;
        if (diff<-step/2) diff+=step;
        (diff>0 && p.chord>0 ? rising : falling).push(p);
      }
      const below=x=>clearance(rising,x,step)<clearance(falling,x,step);
      if (rising.length && falling.length && below(lo) && !below(hi)) {
        // First crossing of two monotone envelopes. End at machine precision.
        for (let k=0;k<64;k++) {
          const x=(lo+hi)/2;
          if (x===lo || x===hi) break;
          if (below(x)) lo=x;
          else hi=x;
        }
        consider(hi);
      }
      consider(edges[i]);
    }
    const capMargin=clean(clearance(cap,phi,step),R);
    const rearMargin=clean(clearance(rear,phi,step),R);
    const margin=Math.min(capMargin,rearMargin);
    return {phi,rearPhi:180-phi,margin,step,contact:margin===0,capMargin,rearMargin};
  }
  return {solve,at};
})();
if (typeof module==='object' && module.exports) module.exports=ValveClock;
