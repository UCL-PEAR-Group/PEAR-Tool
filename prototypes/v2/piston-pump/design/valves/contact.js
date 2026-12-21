/* PEAR S09 · Study 16. Rigid plane over two concentric lands of equal
 * normal stiffness per area. The ring reaction is concentric and additional
 * to the specified pressure thrust. Use bolt tension AT the event in N.
 * A negative minimum invalidates full contact. A positive value cannot prove
 * sealing or resolve between-bolt bending, port flexibility or barrel strain.
 */
const ValveContact=(()=>{
 const pi=Math.PI,tau=2*pi,finite=Number.isFinite;
 const need=(ok,msg)=>{if(!ok)throw new RangeError(msg);};
 const rad=x=>x*pi/180;
 const wrap=a=>((a%tau)+tau)%tau;
 const small=(a,s)=>Math.abs(a)<=64*Number.EPSILON*s?0:a;
 function budget({bore,od,gOD,width}){
   need([bore,od,gOD,width].every(finite)&&width>0&&bore>0&&od>gOD&&gOD-2*width>bore,
    'Use two uninterrupted supporting lands with the gland between bore and barrel OD.');
   const a=bore/2,b=gOD/2-width,c=gOD/2,d=od/2;
   const area=pi*((d-c)*(d+c)+(b-a)*(b+a));
   const I=pi/4*((d-c)*(d+c)*(d*d+c*c)+(b-a)*(b+a)*(b*b+a*a));
   const diameter=gOD-width,length=pi*diameter;
   need([area,I,length].every(v=>finite(v)&&v>0),'Check land dimensions.');
   return {area,I,length,diameter,outer:d};
 }
 function solve(x){
   const {area,I,length,diameter,outer}=budget(x);
   const {pcd,n,phi,total,mx,my,line,forces,U}=x;
   need(Number.isInteger(n)&&n>=3&&n<=360&&finite(pcd)&&pcd>0&&finite(phi),'Check bolt circle, count and first angle.');
   need([total,mx,my,line].every(finite)&&line>=0,'Supply the outward resultant, moments and non-negative ring line force.');
   need(Array.isArray(forces)&&forces.length===n&&Array.from(forces).every(v=>finite(v)&&v>=0),'Enter one non-negative loaded tension per station.');
   need(U==null||finite(U)&&U>=0&&forces.every(v=>U<=v),'Tension uncertainty must be between zero and the smallest reading.');
   const s=pcd/2,L=line*length,lever=outer/I,ratio=area*lever;
   const xy=forces.map((force,j)=>{
     const t=rad(phi%360)+tau*j/n;
     return {t,x:s*Math.cos(t),y:s*Math.sin(t),force};
   });
   const sum=forces.reduce((v,y)=>v+y,0);
   // First moments of land compression. x weighted reaction opposes My.
   const X=small(xy.reduce((v,r)=>v+r.x*r.force,1000*my),sum*s+1000*Math.abs(my));
   const Y=small(xy.reduce((v,r)=>v+r.y*r.force,-1000*mx),sum*s+1000*Math.abs(mx));
   const mean=(sum-total-L)/area,amplitude=lever*Math.hypot(X,Y);
   const min=mean-amplitude,max=mean+amplitude;
   const lowAngle=amplitude===0?null:wrap(Math.atan2(-Y,-X))*180/pi;
   const centre=total+L+ratio*1000*Math.hypot(mx,my);
   // Smallest load for equal bolt tension only. At equality one land just unloads.
   const equalThreshold=Math.max(0,centre);
   const capacity=(sum-total-ratio*Math.hypot(X,Y))/length;
   need([sum,L,mean,min,max,ratio,equalThreshold,capacity].every(finite),'Contact inputs outside numeric range.');
   const trace=angle=>{
     const t=rad(angle),c=Math.cos(t),d=Math.sin(t);
     const p=mean+lever*(X*c+Y*d);
     const e=U==null?null:U*xy.reduce((v,r)=>v+Math.abs(1/area+lever*(r.x*c+r.y*d)),0);
     return [angle,p,e==null?null:p-e,e==null?null:p+e];
   };
   // Exact minimum with independent symmetric ±U on every tension. At an
   // angle, choose the worst sign of each affine coefficient. Split at its
   // zeros. On every open arc, the result is a constant plus one sinusoid.
   let lower=null,worstDeg=null;
   if(U!=null){
     lower=min;worstDeg=lowAngle;
     if(U>0){
       const cuts=new Set([0,tau]);
       if(s*ratio>=1){
         const t=Math.acos(-1/(s*ratio));
         for(const r of xy){cuts.add(wrap(r.t+t));cuts.add(wrap(r.t-t));}
       }
       const arcs=[...cuts].sort((a,b)=>a-b);
       for(let i=1;i<arcs.length;i++){
         const l=arcs[i-1],h=arcs[i],m=(l+h)/2;
         let a=mean,b=lever*X,c=lever*Y;
         for(const r of xy){
           const e=U*Math.sign(1/area+lever*(r.x*Math.cos(m)+r.y*Math.sin(m)));
           a-=e/area;b-=e*lever*r.x;c-=e*lever*r.y;
         }
         for(const t of [l,h,wrap(Math.atan2(-c,-b))]){
           if(t<l||t>h)continue;
           const p=a+b*Math.cos(t)+c*Math.sin(t);
           if(p<lower){lower=p;worstDeg=wrap(t)*180/pi;}
         }
       }
     }
   }
   const eps=64*Number.EPSILON*(sum+Math.abs(total)+L+area*amplitude)/area;
   return {area,I,length,diameter,outer,ratio,line,ring:L,sum,mean,min,max,lowAngle,
     lower,worstDeg,capacity,equalThreshold,perBolt:equalThreshold/n,span:length/n,
     contact:min<=eps?'Redistribution':lower==null?'Uncertainty open':lower<=eps?'At risk':'Positive reference',
     curve:Array.from({length:181},(_,i)=>trace(2*i))};
 }
 function parse(raw){
   const s=raw?.trim();
   if(!s)return [];
   const parts=s.split(/[,\t]/).map(y=>y.trim());
   need(parts.every(y=>/^[+]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(y)&&finite(+y)&&(+y!==0||!/[1-9]/.test(y.split(/[eE]/)[0]))),
     'Separate loaded tensions with commas. Supply all stations in order.');
   return parts.map(Number);
 }
 return {solve,budget,parse};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveContact;
