/* PEAR Study 29 · Concept 01 adjustable Scotch yoke, radius fixed per cycle.
 * Positive piston travel towards the cap. Forward rotation on both half-turns.
 * Position from BDC in mm, time in s, shaft angle in rad, signed arm in m/rad.
 */
const PumpDisc29=(()=>{
 const drive=typeof module==='object'&&module.exports?require('./actuator28'):PumpActuator;
 const check=(test,message)=>{if(!test)throw new RangeError(message);};
 const positive=x=>Number.isFinite(x)&&x>0;
 const nonneg=x=>Number.isFinite(x)&&x>=0;
 function sample(row,u,back=false){
   const {S,b,t1,t2}=row,T=back?t2:t1;
   check(positive(S)&&positive(T),'Enter a positive stroke and movement time.');
   check(nonneg(u)&&u<=1&&nonneg(b)&&b<=.5,'Check time and disc ramp fractions.');
   check(b>0||(row.mode!=='II'&&!row.hold&&t1===t2),'Uniform rotation requires equal moves without dwell.');
   const {theta,w,alpha:du2}=drive.phase(u,b);
   // Back travel adds pi to the local angle. Set dead-centre moment arms
   // exactly to zero to avoid a spurious work term at a stationary piston.
   const sign=back?-1:1,sin=(u===0||u===1)?0:sign*Math.sin(theta),cos=sign*Math.cos(theta);
   const omega=w/T,alpha=du2/(T*T),r=S/2;
   const z=r*(1-cos),v=r*sin*omega,a=r*(cos*omega*omega+sin*alpha);
   return {z,v,a,omega,alpha,arm:r*sin/1000};
 }
 // Uniform annulus plus two rigid parts fixed to the rotor during a move.
 // Each offset is from shaft axis to that part's centre of mass. Centroidal
 // moments default to zero only for point masses. Excludes coupling, motor,
 // moving yoke and slider. See pump.pdf pp. 69–70 for rotary bookkeeping.
 function inertia({mass,outer,inner,pin,radius,weight,offset,pinJ=0,weightJ=0}){
   check(positive(mass)&&positive(outer)&&nonneg(inner)&&inner<outer,'Check disc mass and annulus radii.');
   check([pin,radius,weight,offset,pinJ,weightJ].every(nonneg),'Enter the two offset masses and moments in kg and mm.');
   check((pin>0||pinJ===0)&&(weight>0||weightJ===0),'An omitted part cannot have a centroidal moment.');
   const J=mass*(outer*outer+inner*inner)/2+pinJ+pin*radius*radius+weightJ+weight*offset*offset;
   check(positive(J),'Check the calculated rotary inertia.');
   return J; // kg mm². Multiply by 1e-6 once for kg m².
 }
 return {sample,inertia};
})();
if(typeof module==='object'&&module.exports)module.exports=PumpDisc29;
