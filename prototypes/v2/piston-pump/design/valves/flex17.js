/* S09 · Study 17. Static flexibility of a straightened strip at the groove
 * midline. Reference q = 1 N/mm throughout. No conversion from bolt load.
 * Each pitch is checked twice, with free and restrained end rotations.
 * Mean displacement is a comparison metric. It is not a local seal opening. */
const ValveFlex17=(()=>{
 const S=typeof ValveSection17!=='undefined'?ValveSection17:require('./section17.js');
 const pi=Math.PI, finite=Number.isFinite, wrap=a=>((a%360)+360)%360;
 const need=(v,m)=>{if(!v)throw new RangeError(m);};
 // Positive abscissae and weights of 16-point Gauss–Legendre quadrature.
 const gauss=[
 [0.09501250983763744,0.1894506104550685],[0.2816035507792589,0.1826034150449236],
 [0.4580167776572274,0.1691565193950025],[0.6178762444026438,0.1495959888165767],
 [0.755404408355003,0.1246289712555339],[0.8656312023878318,0.09515851168249279],
 [0.9445750230732326,0.06225352393864789],[0.9894009349916499,0.027152459411754095]];
 // u=x/L. Cluster towards tangencies to regularise square-root chords.
 const rule=gauss.flatMap(([p,w])=>[-p,p].map(v=>{
   const a=pi*(v+1)/2;
   return [(1-Math.cos(a))/2,w*pi*Math.sin(a)/4];
 }));
 function pitch(sec,start,step,L,E,kG){
   const cuts=[0,1];
   for(const b of sec.breaks){
     const u=wrap(b-start)/step;
     if(u>0&&u<1)cuts.push(u);
   }
   const knots=[...new Set(cuts)].sort((a,b)=>a-b);
   let h00=0,h01=0,h11=0,g0=0,g1=0;
   const nodes=[];
   for(let j=1;j<knots.length;j++){
     const a=knots[j-1],du=knots[j]-a;
     for(const [p,w] of rule){
       const u=a+du*p, v=1-u, {A,I}=sec.at(start+step*u);
       // Integrate over u. The L in dx cancels the divisor in the mean.
       const b=w*du/(E*I),s=w*du/(kG*A),m=L*L*u*v/2,f=L*(.5-u);
       h00+=b*v*v+s/(L*L);h01+=b*u*v-s/(L*L);h11+=b*u*u+s/(L*L);
       g0+=b*v*m-s*f/L;g1+=b*u*m+s*f/L;
       nodes.push([u,v,b,s,m,f]);
     }
   }
   const det=h00*h11-h01*h01;
   need(det>0&&finite(det),'Cannot resolve the end reactions. Check the geometry and modulus.');
   function response(left,right){
     let bending=0,shear=0;
     for(const [u,v,b,s,m,f] of nodes){
       bending+=b*(m+v*left+u*right)**2;
       shear+=s*(f+(right-left)/L)**2;
     }
     const mean=1000*(bending+shear);
     need(finite(mean)&&mean>0,'Flexibility outside the numerical range.');
     return {mean,shear:1000*shear,bending:1000*bending,left,right,
       leftN:L/2+(right-left)/L,rightN:L/2-(right-left)/L};
   }
   return {start:wrap(start),end:wrap(start+step),pinned:response(0,0),
     fixed:response((g1*h01-g0*h11)/det,(g0*h01-g1*h00)/det)};
 }
 function ring(sec,n,phi,r,E,nu,k){
   need(Number.isInteger(n)&&n>=3&&n<=100&&finite(phi)&&finite(r)&&r>0,'Check bolt pitch and seal radius.');
   need([E,nu,k].every(finite)&&E>0&&nu>-1&&nu<.5&&k>0&&k<=1,'Check E, Poisson ratio and shear factor.');
   const L=2*pi*r/n, step=360/n,kG=k*E/(2*(1+nu));
   const rows=Array.from({length:n},(_,i)=>pitch(sec,wrap(phi)+i*step,step,L,E,kG));
   function worst(key){
     const high=Math.max(...rows.map(z=>z[key].mean));
     const j=rows.findIndex(z=>z[key].mean>=high*(1-1e-10));
     return {...rows[j][key],pitch:j+1,start:rows[j].start,end:rows[j].end};
   }
   return {n,L,rows,pinned:worst('pinned'),fixed:worst('fixed')};
 }
 function band(x){
   const a=x.gInner-x.bore/2+x.od/2-x.gOuter,b=x.gOuter-x.gInner;
   const u=x.t,v=u-x.gDepth,A=a*u+b*v;
   const I=(a*u**3+b*v**3)/12+(a*u*b*v/A)*(x.gDepth/2)**2;
   const z=(a*u*u+b*v*(u+x.gDepth))/(2*A);
   return {at:()=>({A,I,z,minZ:0,maxZ:u}),breaks:[0,360]};
 }
 const demo={inner:12,outer:52,t:8,gInner:40.25,gOuter:45,gDepth:2.64,
   portR:26,portDeg:30,hole:16,recess:22,cut:3,boss:28,rise:2,
   thick:10,k:5/6,E:70000,nu:.3,phi:0,pcd:110,boltHole:5.5,plate:124,bore:76,od:96};
 function compare(x){
   need(Object.keys(demo).every(k=>finite(x[k])),'Complete the strip and Joint dimensions.');
   need(x.thick>x.t&&x.rise>0&&x.boss>x.recess,'Use thicker comparison stock and a positive annular boss.');
   need(x.bore>0&&x.od>x.bore&&x.gInner>x.bore/2&&x.gOuter<x.od/2&&x.gDepth>0,
     'Both support lands must be present and the groove depth positive.');
   need(x.portR+x.recess/2<x.bore/2,'The valve recess reaches the inner support land. Review the radial layout.');
   need(x.boltHole>0&&x.pcd>x.od+x.boltHole&&x.plate>x.pcd+x.boltHole&&
        x.outer<=(x.pcd-x.boltHole)/2&&x.inner<=x.bore/2&&x.outer>=x.od/2,
     'Include the whole bearing band within the strip. Keep bolt holes outside the strip and within the plate.');
   const r=(x.gInner+x.gOuter)/2;
   const designs=[
    ['through','Through alone',S.prepare({...x,cut:0,rise:0})],
    ['recessed','Recessed',S.prepare({...x,rise:0})],
    ['thick','Thicker',S.prepare({...x,t:x.thick,rise:0})],
    ['boss','Boss',S.prepare(x)],
    ['narrow','Seal band only',band(x)]
   ];
   const rows=[];
   for(const [key,label,section] of designs){
     const {A,I,z,minZ,maxZ}=section.at(x.portDeg);
     const Z=I/Math.max(z-minZ,maxZ-z);
     for(const n of [6,8]){
       rows.push({key,label,A,I,z,Z,...ring(section,n,x.phi,r,x.E,x.nu,x.k)});
     }
   }
   const base=rows.find(w=>w.key==='recessed'&&w.n===6);
   for(const row of rows)for(const key of ['pinned','fixed'])row[key].ratio=row[key].mean/base[key].mean;
   // Keep the same actual angular samples at all four profiles. Include
   // tangencies, centre lines and the 0/360 seam in the plot.
   const cuts=new Set([...Array.from({length:361},(_,i)=>i),...designs[3][2].breaks]);
   const curve=[...cuts].sort((a,b)=>a-b).map(d=>[d,...designs.slice(0,4).map(a=>a[2].at(d).I)]);
   const rotation=[0,15,30].map(shift=>{
     const phi=wrap(x.phi+shift);
     const {pinned,fixed}=ring(designs[1][2],6,phi,r,x.E,x.nu,x.k);
     return {shift,phi,pinned,fixed};
   });
   // Match the eight-bolt recessed mean by increasing only six-bolt stock.
   // At each radial line the retained material is nested as thickness grows.
   // This gives a monotone energy even after minimising over end moments.
   function match(key){
     const target=rows.find(a=>a.n===8&&a.key==='recessed')[key].mean;
     if(base[key].mean<=target)return x.t;
     const value=t=>ring(S.prepare({...x,t,rise:0}),6,x.phi,r,x.E,x.nu,x.k)[key].mean;
     let lo=x.t,hi=2*lo;
     if(value(hi)>target)return null; // outside the stated comparison interval
     for(let j=0;j<20;j++){
       const m=(lo+hi)/2;
       if(value(m)>target)lo=m;else hi=m;
     }
     return hi;
   }
   const equivalent={pinned:match('pinned'),fixed:match('fixed')};
   return {r,rows,curve,rotation,equivalent,ringLoad:2*pi*r,landGap:x.bore/2-x.portR-x.recess/2,
     grooveGap:x.gInner-x.portR-x.recess/2,bossGap:x.gInner-x.portR-x.boss/2,
     bossVolume:pi/2*(x.boss*x.boss-x.recess*x.recess)*x.rise/1000};
 }
 return {demo,compare,ring};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveFlex17;
