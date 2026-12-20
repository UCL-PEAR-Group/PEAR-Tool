/* Study 09 • conditional reference geometry for S04. Length in mm, area
 * in mm², angle in degrees at the interface. No hydraulic coefficients,
 * product dimensions, eligibility or mechanism weights are supplied here. */
const ValveMotion=(()=>{
  const {PI:pi,sqrt,sin,cos,asin,acos,min,max}=Math;
  const rad=pi/180;
  const circle=d=>pi*d*d/4;
  const nonneg=x=>Number.isFinite(x)&&x>=0;
  const positive=x=>nonneg(x)&&x>0;
  const valid=x=>nonneg(x)?x:null;
  const ids=Array.from({length:12},(_,i)=>'M'+String(i+1).padStart(2,'0'));
  function link(id,values=[]){
    if(!ids.includes(id)||!Array.isArray(values))return null;
    const [a,b,c]=values;
    const form=(ceiling,limit,area,inverse)=>positive(ceiling)&&
      (positive(limit)||limit===Infinity)?{ceiling,limit,area,inverse}:null;
    const linear=(K,ceiling=Infinity)=>positive(K)&&(positive(ceiling)||ceiling===Infinity)?
      {ceiling,limit:Infinity,area:x=>K*x,inverse:G=>G/K}:null;
    if(id==='M12'&&a===0&&nonneg(b)&&nonneg(c)&&c<=90)
      return {ceiling:0,limit:Infinity,area:x=>x,inverse:G=>G};
    if(!positive(a))return null;
    switch(id){
      case 'M01':{ // Sharp circular lip, centred spherical ball, axial motion.
        if(!positive(b)||b<=a)return null;
        const r=a/2,B=b/2,z=sqrt((B-r)*(B+r));
        return form(circle(a),Infinity,h=>pi*r*h*(2*z+h)/Math.hypot(r,z+h),G=>{
          const y=G/(pi*r),L=(y+Math.hypot(y,2*B))/2;
          return y*L/(sqrt(z*z+y*L)+z);
        });
      }
      case 'M02':{ // Sharp lip against a cone. Half-angle to the axis.
        if(!positive(b)||b>=90)return null;
        const s=sin(b*rad),k=cos(b*rad);
        return form(circle(a),a/(2*s*k),h=>pi*h*s*(a-h*s*k),
          G=>2*G/(pi*s*(a+sqrt(max(0,a*a-4*k*G/pi)))));
      }
      case 'M03':return linear(pi*a,circle(a));
      case 'M04':{ // Circular rim height index. No universal angle coefficient.
        if(!positive(b)||b<a/2)return null;
        const K=pi*a*b;
        return form(circle(a),90,t=>K*sin(t*rad),G=>asin(min(1,G/K))/rad);
      }
      case 'M05':{ // Leaf two is observed independently. Both hinge at rib edges.
        if(!nonneg(b)||b>=a||!nonneg(c)||c>90)return null;
        const r=a/2,v=acos(b/a),s=sin(v);
        const M=2*r*r*(s-v*cos(v)),P=r*r*(v-s*cos(v));
        if(!positive(M)||!positive(P))return null;
        const leaf=t=>min(P,M*sin(t*rad)),other=leaf(c);
        return form(leaf(90)+other,90,t=>leaf(t)+other,
          G=>asin(min(1,max(0,G-other)/M))/rad);
      }
      case 'M06': // Rectangular tip plus two exposed edges, measured mean shape.
        return positive(b)&&nonneg(c)&&c<=1?linear(a+2*c*b):null;
      case 'M07':return linear(a); // mean slit gap, including contact
      case 'M08':return Number.isSafeInteger(b)&&b>0&&positive(c)?
        linear(pi*a,b*circle(c)):null;
      case 'M09':return form(a,100,x=>a*x/100,G=>100*G/a);
      case 'M10':return positive(b)?linear(pi*a,circle(b)):null;
      case 'M11': // Constant inner perimeter stadium, no wall contact.
        return form(circle(a),a,h=>pi*h*(2*a-h)/4,
          G=>4*G/(pi*(a+sqrt(max(0,a*a-4*G/pi)))));
      case 'M12': // CAD areas at one angle only. No shaft angle extrapolation.
        if(!nonneg(b)||!nonneg(c)||c>90)return null;
        return form(a,Infinity,x=>x,G=>G);
    }
  }

  // C is the installed effective / geometric ratio for this exact convention.
  // Holding C fixed through the inversion is a local scenario assumption.
  // F includes every other fixed restriction at that state. x is observed or
  // proposed opening. A separate optional stop is a physical travel limit.
  function evaluate(id,{p=[],C,F,x,stop,need}={}){
    const m=link(id,p);
    const out={excluded:id==='M12',overlap:id==='M12'&&nonneg(p?.[1])&&p[1]>0&&positive(x),
      goal:null,coordinate:null,geometric:null,effective:null,residual:null,cap:null,
      reason:'Geometry missing or out of range'};
    if(!m)return out;
    if(!nonneg(F)){out.reason='Fixed free area required';return out;}
    const cap=min(F,m.ceiling);
    if(!nonneg(cap)){out.reason='Check area scale';return out;}
    out.cap=cap;
    const bounded=stop!=null;
    if(bounded&&(!nonneg(stop)||stop>m.limit)){
      out.reason='Stop outside coordinate range';return out;
    }
    const stopCap=bounded?valid(m.area(stop)):null;
    if(bounded&&stopCap==null){out.reason='Check stop geometry';return out;}
    const invalid=x!=null&&(!nonneg(x)||x>m.limit||(bounded&&x>stop));
    if(!invalid&&nonneg(x)){
      const geometric=valid(m.area(x));
      if(geometric!=null)out.geometric=min(cap,geometric);
    }
    if(!positive(C)){out.reason='Positive installed ratio required';return out;}
    if(out.geometric!=null)out.effective=valid(C*out.geometric);
    if(!positive(need)){out.reason='Positive area demand required';return out;}
    out.goal=valid(need/C);
    if(!positive(out.goal)){out.reason='Check ratio scale';return out;}
    if(out.effective!=null)out.residual=out.effective-need;
    if(out.goal>cap){out.reason='Area exceeds passage limit';return out;}
    if(bounded&&out.goal>stopCap){out.reason='Area exceeds stop limit';return out;}
    out.coordinate=valid(m.inverse(out.goal));
    out.reason=out.coordinate==null?'Check geometry scale':invalid?'State outside geometry or stop':
      out.overlap?'Both routes exposed':out.excluded?'Excluded routing':
      out.effective==null?'State still needed':out.residual< -1e-12*need?'Below demand':'Check full trace';
    return out;
  }
  return {ids,link,evaluate};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveMotion;
