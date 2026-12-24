const assert=require('node:assert/strict');
const A=require('./actuator28'),D=require('./disc29');
const near=(a,b,e=1e-8)=>assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=e,a+' vs '+b);
const S=14.281671131720687;
const row=(b=A.matched,s=.4,mode='II')=>{
 const law=A.profile('disc',{ramp:b}),event={S,h:70,mode,Wc:71.79,Wr:71.07};
 return {...event,...A.demand(law,event,s),b};
};
const test=row(),mid=D.sample(test,.5),back=D.sample(test,.5,true);
near(mid.z,S/2);near(back.z,S/2);
near(mid.arm,S/2000);near(back.arm,-S/2000);
near(mid.v,78.1028890016);near(back.v,-mid.v);
near(mid.omega*30/Math.PI,104.445431404);near(back.omega,mid.omega);
near(D.sample(test,A.matched/2).alpha,test.alpha);
near(D.sample(test,1-A.matched/2,true).alpha,-test.alpha);
const uniform=row(0,.5,'I');
for(const t of [test,uniform,row(.5,.6,'III'),row(.07,.4,'I')]){
 for(const ret of [false,true]){
   const T=ret?t.t2:t.t1,start=D.sample(t,0,ret),stop=D.sample(t,1,ret);
   near(start.z,ret?S:0);near(stop.z,ret?0:S);
   for(const edge of [start,stop]){
     near(edge.v,0);near(edge.arm,0);near(edge.alpha,0);
     if(t.b){near(edge.omega,0);near(edge.a,0);}
     else {near(edge.omega,70*Math.PI/30);near(Math.abs(edge.a),S/2*edge.omega**2);}
   }
   const N=5000,dt=T/N;
   let last=start,dz=0,angle=0;
   for(let i=1;i<=N;i++){
     const m=D.sample(t,i/N,ret);
     near(m.arm*m.omega,m.v/1000);
     assert.ok(m.omega>=0&&(ret?m.arm<=0:m.arm>=0));
     angle+=(m.omega+last.omega)*dt/2;
     dz+=(m.v+last.v)*dt/2;last=m;
   }
   near(angle,Math.PI,1e-7);near(dz,ret?-S:S,1e-6);
   for(const u of [.023,.123,.38,.68,.94,.988]){
     const du=1e-6,l=D.sample(t,u-du,ret),m=D.sample(t,u,ret),r=D.sample(t,u+du,ret);
     near((r.z-l.z)/(2*du*T),m.v,1e-6);
     near((r.v-l.v)/(2*du*T),m.a,1e-5);
     near((r.omega-l.omega)/(2*du*T),m.alpha,1e-5);
     // At fixed radius the axial inertia contributes m*a*arm. Its power
     // is exactly the derivative of slider kinetic energy on both strokes.
     const mass=.76;
     near(mass*m.a/1000*m.arm*m.omega,mass*(r.v*r.v-l.v*l.v)/(4e6*du*T),1e-6);
   }
 }
}
const blank={mass:.2,inner:5,outer:35,pin:.04,radius:10,weight:.02,offset:20};
near(D.inertia(blank),137);
near(D.inertia({...blank,pinJ:2,weightJ:3}),142);
near(D.inertia({...blank,pin:0,weight:0,inner:0}),122.5);
for(const patch of [{inner:35},{mass:0},{pin:-1},{offset:null},{weight:0,weightJ:3}])
 assert.throws(()=>D.inertia({...blank,...patch}),RangeError);
for(const patch of [{b:null},{b:.51},{b:0},{S:0},{t1:0},{b:undefined}])
 assert.throws(()=>D.sample({...test,...patch},.5),RangeError);
assert.throws(()=>D.sample(uniform,-1),RangeError);
assert.throws(()=>D.sample({...uniform,t2:1},.5),RangeError);
console.log('Study 29 disc · signed virtual work, phase derivatives, turns and rotary inertia verified');
