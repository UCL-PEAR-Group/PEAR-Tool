// Reuse exactly the viewer's force and motion models for imported FE states.
// No analysis launched. Only data on stdin, no file or code paths supplied.
const L=require('./land22.js'),M=require('./sealmap.js'),C=require('./contact.js');
function compute({args,forces,ring,limits,points,U,slope}){
 const line=ring/C.budget(args).length;
 const land=L.solve({...args,line,forces,U:null});
 const {sectors,totals,valid}=land;
 const open=limits.open_um,close=limits.close_um,spread=limits.spread_um;
 const motion=M.solve({data:points.map(p=>p.join(',')).join('\n'),U,slope,
    open:open>0?open:null,close:close>0?close:null,spread:spread>0?spread:null});
 return {valid,totals,sectors:sectors.map(r=>[r.inner.R,r.outer.R]),min:land.contact.min,
   full:motion.full,missing:motion.missing,conflicts:motion.conflicts,gap:motion.gap};
}
if(require.main===module){
 const jobs=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
 console.log(JSON.stringify(jobs.map(compute)));
}
module.exports=compute;
