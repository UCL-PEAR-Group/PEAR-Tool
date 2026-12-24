/* Study 22 · first moments and compression on the two Study 16 lands.
 * One loaded face viewed from outside. Sector i is centred on bolt i and
 * runs from the preceding pitch midpoint to the next, anticlockwise.
 * R in N, X = ∫xp dA and Y = ∫yp dA in N mm. Do not include the ring
 * or wet traction again. This plane cannot resolve local plate bending.
 * When valid is false, all resultants are signed diagnostics only. */
const Land22=(()=>{
 const C=typeof ValveContact==='undefined'?require('./contact.js'):ValveContact;
 const pi=Math.PI,finite=Number.isFinite;
 const degrees=t=>((t*180/pi%360)+360)%360;
 const need=(ok,msg)=>{if(!ok)throw new RangeError(msg);};
 const keys=['area','Q','Js','Jt'];
 function solve(x){
   const contact=C.solve(x);
   const {n,phi,pcd,mx,my,forces,U}=x;
   const {area,I,mean,ring,sum,outer}=contact;
   const h=pi/n,half=pcd/2,sin=Math.sin(h),sc=sin*Math.cos(h);
   // In the frame of each sector, s is radial along the bisector and t
   // tangential. The first moment in t and the product moment both vanish.
   function band(a,b){
     const d2=(b-a)*(b+a),d3=(b-a)*(b*b+b*a+a*a),d4=d2*(b*b+a*a);
     return {a,b,area:h*d2,Q:2*sin*d3/3,Js:(h+sc)*d4/4,Jt:(h-sc)*d4/4};
   }
   const inner=band(x.bore/2,x.gOD/2-x.width),rim=band(x.gOD/2,outer);
   const both=Object.fromEntries(keys.map(k=>[k,inner[k]+rim[k]]));
   const bolts=forces.map((force,j)=>{
     const angle=(phi%360)*pi/180+2*pi*j/n,c=Math.cos(angle),s=Math.sin(angle);
     return {angle,c,s,x:half*c,y:half*s,force};
   });
   const target={
     R:sum-x.total-ring,
     X:bolts.reduce((v,b)=>v+b.x*b.force,1000*my),
     Y:bolts.reduce((v,b)=>v+b.y*b.force,-1000*mx)
   };
   // Same near-zero convention as the original reference. Check equilibrium
   // against the unrounded free-body quantities, including signed moments.
   const gradient=(v,m)=>Math.abs(v)<=64*Number.EPSILON*(sum*half+1000*Math.abs(m))?0:v/I;
   const gx=gradient(target.X,my),gy=gradient(target.Y,mx);
   const sectors=bolts.map(({angle,c,s},j)=>{
     const gs=gx*c+gy*s,gt=-gx*s+gy*c;
     // The least directional slope is on an endpoint or along −grad(p).
     // If the slope is positive, the smallest radius governs instead.
     const ray=Math.atan2(-gt,-gs);
     const offset=Math.max(-h,Math.min(h,ray));
     const slope=gs*Math.cos(offset)+gt*Math.sin(offset);
     const minAngle=contact.lowAngle===null?null:degrees(angle+offset);
     function integrate(g){
       const R=mean*g.area+gs*g.Q,Ms=mean*g.Q+gs*g.Js,Mt=gt*g.Jt;
       const X=c*Ms-s*Mt,Y=s*Ms+c*Mt;
       // One independent ±U on each bolt. Integrate the coefficients FIRST.
       // The weakest cases of two bands or sectors may be incompatible.
       const lower=U==null?null:R-U*bolts.reduce((a,b)=>
         a+Math.abs(g.area/area+g.Q*(c*b.x+s*b.y)/I),0);
       const values={area:g.area,R,X,Y,mean:R/g.area,lower};
       need(Object.values(values).every(z=>z===null||finite(z)),'Land resultant outside numerical range.');
       return values;
     }
     function measure(g){
       const minRadius=slope<0?g.b:g.a,min=mean+minRadius*slope;
       need(finite(min),'Land pressure outside numerical range.');
       return {...integrate(g),min,minAngle,minRadius:minAngle==null?null:minRadius};
     }
     const inside=measure(inner),outside=measure(rim);
     const {min,minRadius}=inside.min<=outside.min?inside:outside;
     return {i:j+1,angle:degrees(angle),start:degrees(angle-h),end:degrees(angle+h),
       ...integrate(both),min,minAngle,minRadius,inner:inside,outer:outside};
   });
   const totals={},residual={};
   const scale=sum+Math.abs(x.total)+ring;
   const armScale=scale*outer+sum*half+1000*(Math.abs(mx)+Math.abs(my));
   // Round-off only, never a proposed tolerance for a numerical FE solution.
   for(const k of ['R','X','Y']){
     totals[k]=sectors.reduce((v,g)=>v+g[k],0);
     residual[k]=totals[k]-target[k];
     const bound=64*Number.EPSILON*n*(k==='R'?scale+armScale/outer:armScale);
     need(finite(bound)&&finite(residual[k])&&Math.abs(residual[k])<=bound,
       'Check the integrated land equilibrium and numerical scale for '+k+'.');
   }
   const valid=contact.contact!=='Redistribution';
   const robust=U==null?null:contact.contact==='Positive reference';
   return {contact,sectors,totals,residual,valid,robust};
 }
 return {solve};
})();
if(typeof module==='object'&&module.exports)module.exports=Land22;
