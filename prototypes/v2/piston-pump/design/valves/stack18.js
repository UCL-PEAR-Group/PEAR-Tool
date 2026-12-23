/* PEAR · S09, study 18. Small-strain free tube and a separate
 * displacement-held concentric stack. Temperature increments in K,
 * coefficients in µm/(m K), MPa, mm and N. No leak or life model. */
const ValveStack18=(()=>{
 const Contact=typeof ValveContact!=='undefined'?ValveContact:require('./contact.js');
 const pi=Math.PI, finite=Number.isFinite;
 const need=(ok,msg)=>{if(!ok)throw new RangeError(msg);};
 const demo={bore:76,od:96,seal:90,width:4.75,gOD:90,L:100,E:3000,nu:.35,alpha:70,
   pressure:40,base:3000,plateSum:16,alphaPlate:23,alphaTie:12,Et:200000,At:14,
   dt:17,loss:10,ring:2400,capacity:900,moment:1.2,extra:0};
 function tube(x,C,p,dt){
   const {bore,od,E,nu,L,alpha}=x;
   need([bore,od,E,nu,L,alpha,C,p,dt].every(finite)&&od>bore&&bore>0&&L>0&&E>0&&nu> -1&&nu<.5,'Check tube geometry, elasticity and case input.');
   const a=bore/2,b=od/2,area=pi*(b-a)*(b+a),K=p*a*a/((b-a)*(b+a)),B=K*b*b,sz=-C/area;
   function at(r){
     need(finite(r)&&r>=a&&r<=b,'Radius outside the cylinder wall.');
     const sr=K-B/(r*r),hoop=K+B/(r*r);
     const u=r*((hoop-nu*(sr+sz))/E+alpha*dt*1e-6);
     return {sr,hoop,sz,u};
   }
   const inner=at(a),outer=at(b),dL=L*((sz-2*nu*K)/E+alpha*dt*1e-6);
   const dD=2*inner.u;
   need([dD,dL,area,inner.hoop,outer.u].every(finite)&&area>0,'Tube response outside numerical range.');
   return {a,b,C,area,K,B,sz,at,inner,outer,dD,dL};
 }
 function reference(){
   return [['A',3000,0,0],['P',0,.04,0],['T',0,0,17],['X',3000,.04,17]].map(
     ([id,C,p,dt])=>({id,p,dt,...tube(demo,C,p,dt)}));
 }
 function compare(x){
   need(Object.keys(demo).every(k=>finite(x[k])),'Complete the Joint geometry and all held-stack inputs. Enter zero only for a known zero.');
   const {L,E,nu,alpha,od,bore,seal,pressure,base,dt,plateSum,alphaPlate,alphaTie,Et,At,ring,capacity,moment,extra,loss}=x;
   need(pressure>=0&&dt>0&&base>0&&Et>0&&At>0&&plateSum>0&&ring>=0&&capacity>0&&moment>=0&&loss>=0&&extra>=0,'Use a positive temperature rise, stock, tie properties, initial load and ceiling. Other demands must be non-negative.');
   need(bore<=seal&&seal<=od,'Check the effective pressure diameter.');
   const {area}=tube(x,0,0,0);
   const land=Contact.budget(x),s=L/(E*area),grip=L+plateSum;
   const m=1000*moment*land.area*land.outer/land.I;
   const expansion=(alpha*L+alphaPlate*plateSum-alphaTie*grip)*1e-6;
   function layout(n){
     // Extra is aggregate tie-path compliance in µm/kN, zero thermal
     // mismatch, carrying T. It is not a gasket or pressure compliance.
     const st=grip/(Et*n*At),k=1/(st+s+extra*1e-6),ceiling=n*capacity;
     function row(id,pk,theta,set){
       const p=pk/1000,P=p*pi*bore*bore/4,H=p*pi*seal*seal/4;
       const free=theta*expansion+(1-2*nu)*s*P-set/1000;
       const change=free*k,T=base+change,C=T-P,Q=T-H;
       const floor=H+ring+m,margin=T-floor,upper=ceiling-T;
       const roundoff=64*Number.EPSILON*Math.max(1,base,Math.abs(change),floor,ceiling);
       const seated=margin>roundoff&&C>roundoff&&T>roundoff;
       const response=seated?tube(x,C,p,theta):null;
       need([free,k,T,C,Q,floor,upper,margin].every(finite),'Check the magnitude of stack inputs.');
       return {id,pk,theta,set,P,H,T,C,Q,change,floor,margin,upper,seated,free,each:T/n,
         response,permitted:seated&&upper>roundoff,lower0:floor-change,upper0:ceiling-change};
     }
     const rows=[row('Assembly',0,0,0),row('Cold pressure',pressure,0,0),
       row('Warm pressure',pressure,dt,0),row('Warm after set',pressure,dt,loss),
       row('Cold return',pressure,0,loss),row('Vented return',0,0,loss)];
     const lo=Math.max(...rows.map(w=>w.lower0)),hi=Math.min(...rows.map(w=>w.upper0));
     const cold=rows[1],hot=rows[2];
     return {n,s,st,k,rows,lo,hi,ceiling,threshold:1000*cold.margin/k,
       limit:expansion>0?cold.upper/(k*expansion):null,
       headroom:Math.min(...rows.map(v=>Math.min(v.upper,v.margin))),
       mismatch:expansion*dt,hotChange:hot.change};
   }
   const layouts=[6,8].map(layout);
   const curve=Array.from({length:61},(_,i)=>{
     const t=i*dt/60;
     return [t,...layouts.map(d=>d.rows[1].each+d.k*t*expansion/d.n),capacity];
   });
   return {layouts,curve,expansion,m,area,land};
 }
 // First-order local radial gap bounds at two stations. Input the actual
 // loaded diameters, including thermal effects. The same offsets must not
 // be counted again if the input is a complete ray-to-ray measurement.
 function alignment(x){
   const {D,root,land,cLo,cHi,form,dx1,dy1,dx2,dy2,span}=x;
   need([D,root,land,cLo,cHi,form,dx1,dy1,dx2,dy2,span].every(finite)&&D>0&&land>root&&root>0&&cLo>0&&cHi>=cLo&&form>=0&&span>0,'Check loaded diameters, section range, span and offsets.');
   const tilt=Math.hypot(dx2-dx1,dy2-dy1)/span; // µm/mm = mrad to first order
   const rows=[[dx1,dy1],[dx2,dy2]].map(([dx,dy])=>{
     const e=Math.hypot(dx,dy),w=(e+form)/1000;
     const a=(D-root)/2,b=(D-land)/2;
     const hMin=a-w,hMax=a+w,clear=b-w;
     return {e,hMin,hMax,clear,gap:b+w,lo:clear>0?100*(1-hMax/cLo):null,hi:clear>0?100*(1-hMin/cHi):null};
   });
   need([tilt,...rows.flatMap(v=>Object.values(v))].every(y=>y===null||finite(y)),'Check offset input scale.');
   return {tilt,rows};
 }
 return {tube,demo,reference,compare,alignment};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveStack18;
