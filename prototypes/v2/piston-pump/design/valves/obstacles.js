/* PEAR S08. Round, off-axis exclusions on one face. Dimensions in mm.
 * A layer is the zero-based row containing the relevant pair of port diameters.
 * The entered gap includes the required assembly and location allowances once.
 * Check each affected layer. No angular search, fastener-to-fastener, edge,
 * gland-to-fastener, axial, hose routing or structural check is implied.
 */
const ValveObstacles=(()=>{
  const finite=Number.isFinite;
  function valid(test){if(!test)throw new RangeError('Invalid obstacle geometry');}
  function unit(phi){
    const a=phi%360;
    if(a===0)return [1,0];
    if(Math.abs(a)===180)return [-1,0];
    if(a===90||a===-270)return [0,1];
    if(a===-90||a===270)return [0,-1];
    return [Math.cos(a*Math.PI/180),Math.sin(a*Math.PI/180)];
  }
  // Round-off at contact only. Input clearances remain the designer's responsibility.
  function diff(x,y,scale=0){
    valid(finite(x)&&finite(y));
    const v=x-y;
    return Math.abs(v)<=16*Number.EPSILON*Math.max(Math.abs(x),Math.abs(y),scale)?0:v;
  }
  function exclusions(rows,r,obs,phi){
    valid(Array.isArray(rows)&&rows.length>0&&r&&[true,false,null].includes(r.fit)&&
      [r.Li,r.Lo,r.P,phi].every(finite)&&Array.isArray(obs));
    if(r.fit!==null)valid(finite(r.Ui)&&finite(r.Uo));
    return obs.map((o,i)=>{
      valid(o&&typeof o.name==='string'&&o.name.trim()&&Number.isInteger(o.layer)&&
        o.layer>=0&&o.layer<rows.length&&[o.x,o.y,o.d,o.gap].every(finite)&&o.d>0&&o.gap>=0);
      const row=rows[o.layer];
      valid(row&&[row.bi,row.bo].every(v=>finite(v)&&v>0));
      const ci=(row.bi+o.d)/2+o.gap,co=(row.bo+o.d)/2+o.gap;
      valid(finite(ci)&&finite(co));
      return {x:o.x,y:o.y,ci,co,index:i+1};
    });
  }
  function evaluate(r,discs,{ri,ro,phi,theta}){
    const [u,v]=unit(phi),[a,b]=theta===180?[-u,-v]:unit(phi%360+theta);
    const distance=theta===180?ri+ro:Math.hypot(ri*u-ro*a,ri*v-ro*b);
    const marginI=Math.min(diff(ri,r.Li),diff(r.Ui,ri));
    const marginO=Math.min(diff(ro,r.Lo),diff(r.Uo,ro));
    const marginPair=diff(distance,r.P);
    let reserve=Math.min(marginI,marginO,marginPair),obstacleMargin=null;
    let limiting=reserve===marginI?'Inlet radius':reserve===marginO?'Outlet radius':'Port separation';
    for(const {x,y,ci,co,index} of discs){
      const di=diff(Math.hypot(ri*u-x,ri*v-y),ci,ri);
      const dO=diff(Math.hypot(ro*a-x,ro*b-y),co,ro);
      obstacleMargin=Math.min(obstacleMargin??Infinity,di,dO);
      if(di<reserve){limiting='Inlet vs obstacle '+index;reserve=di;}
      if(dO<reserve){limiting='Outlet vs obstacle '+index;reserve=dO;}
    }
    return {fit:r.fit&&reserve>=0,marginI,marginO,marginPair,distance,obstacleMargin,limiting,reserve};
  }
  // Check selected centres independently of the opposed-ray construction.
  function check(rows,r,obs,centres){
    valid(centres&&[centres.ri,centres.ro].every(t=>finite(t)&&t>=0));
    const c={theta:180,...centres};
    valid(finite(c.theta)&&c.theta>=0&&c.theta<=360);
    const discs=exclusions(rows,r,obs,c.phi);
    return r.fit===null?null:evaluate(r,discs,c);
  }

  // A disc removes the OPEN interval projection ± sqrt(radius² − normal²).
  // Coincident endpoints of two forbidden intervals remain feasible singletons.
  function intervals(lo,hi,cuts,sign,extra){
    let cursor=lo+extra;
    const top=hi-extra;
    if(diff(top,cursor)<0)return [];
    const holes=[];
    for(const {along,normal,ci,co} of cuts){
      const required=(sign===1?ci:co)+extra;
      if(diff(required,normal,Math.abs(along))<=0)continue;
      const half=normal===0?required:Math.sqrt(required-normal)*Math.sqrt(required+normal);
      const centre=sign*along;
      holes.push([diff(centre,half),diff(centre,-half)]);
    }
    holes.sort((a,b)=>a[0]-b[0]);
    const out=[];
    for(const [left,right] of holes){
      if(diff(left,top)>=0)break;
      if(diff(right,cursor)<=0)continue;
      if(diff(left,cursor)>=0)out.push([cursor,Math.max(cursor,left)]);
      cursor=right;
      if(diff(cursor,top)>0)return out;
    }
    out.push([Math.min(cursor,top),top]);
    return out;
  }
  function solve(rows,r,obs,phi){
    const discs=exclusions(rows,r,obs,phi);
    const empty={fit:r.fit===null?null:false,allowedI:[],allowedO:[],witness:null};
    if(r.fit===null)return {...empty,reason:'Bore required'};
    if(!r.fit)return {...empty,reason:'Concentric limits conflict'};
    const [u,v]=unit(phi);
    const cuts=discs.map(o=>({...o,along:o.x*u+o.y*v,normal:Math.abs(o.x*v-o.y*u)}));
    function at(extra,prune=false){
      const I=intervals(r.Li,r.Ui,cuts,1,extra),O=intervals(r.Lo,r.Uo,cuts,-1,extra);
      if(!I.length||!O.length)return null;
      const ri=I[I.length-1][1],ro=O[O.length-1][1],P=r.P+extra;
      if(diff(ri+ro,P)<0)return null;
      const trial={ri,ro,theta:180,phi};
      const result=evaluate(r,discs,trial);
      if(!result.fit)return null;
      if(!prune)return {...trial,reserve:result.reserve};
      // The upper endpoint of the other port maximises separation. These
      // are projections. Selected radii must still obey ri + ro ≥ P jointly.
      const project=(a,b)=>a.filter(t=>diff(t[1]+b,P)>=0)
        .map(([l,h])=>[Math.min(h,Math.max(l,P-b)),h]);
      return {fit:true,allowedI:project(I,ro),allowedO:project(O,ri),
        witness:{...trial,reserve:result.reserve},reason:''};
    }
    const out=at(0,true);
    if(!out)return {...empty,reason:'No opposed pair at this angle'};
    // Increasing extra tightens every inequality. The concentric solution
    // bounds the best possible minimum reserve. Recheck the actual distances.
    let low=0,high=Math.min((r.Ui-r.Li)/2,(r.Uo-r.Lo)/2,(r.Ui+r.Uo-r.P)/3);
    for(let k=0;k<56&&high>low;k++){
      const t=k===0?high:low+(high-low)/2;
      if(t===low)break;
      const w=at(t);
      if(w){
        if(w.reserve>out.witness.reserve)out.witness=w;
        if(t===high)break;
        low=t;
      }else if(k>0)high=t;
    }
    return out;
  }
  return {solve,check};
})();
if(typeof module==='object'&&module.exports)module.exports=ValveObstacles;
