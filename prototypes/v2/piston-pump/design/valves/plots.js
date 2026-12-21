/* Rendering only. Figure definitions, axes, marks, hover formats and styling
 * are authored in Python (plot_models.py). Bind the current records to the
 * corresponding Plotly data series without converting data to pixels. */
const ValvePlots=(()=>{
  const specs=JSON.parse(document.getElementById('pythonFigures').textContent);
  const config={displaylogo:false,responsive:true,scrollZoom:false,
    modeBarButtonsToRemove:['select2d','lasso2d','autoScale2d','toggleSpikelines']};
  const host=k=>`<div id="plot-${k}" class="traceChart" aria-label="${specs[k].layout.title.text}"></div>`;
  function purge(parent){
    parent?.querySelectorAll('.traceChart').forEach(el=>{
      if(el.plotTask)el.plotTask.then(()=>{if(el.data)Plotly.purge(el);});
    });
  }
  function draw(k,rows,events=[],window=null,title=null){
    const div=document.getElementById('plot-'+k);
    const {data,layout}=JSON.parse(JSON.stringify(specs[k]));
    const x=rows.map(r=>r[0]);
    data.forEach((t,i)=>{t.x=x;t.y=rows.map(r=>r[i+1]);});
    layout.xaxis.range=[x[0],x[x.length-1]];
    if(title)layout.title.text=title;
    let line=0;
    layout.shapes=(layout.shapes||[]).filter(m=>{
      if(m.type==='rect'){
        if(!window)return false;
        [m.x0,m.x1]=window;return true;
      }
      const at=events[line++];
      if(!Number.isFinite(at))return false;
      m.x0=m.x1=at;return true;
    });
    paint(div,data,layout);
  }
  function paint(div,data,layout){
    // An occluded notebook or an offscreen viewer can suspend animation frames.
    // Start exactly one render when layout is ready, even without a frame signal.
    div.plotTask=new Promise(done=>{
      const timer=setTimeout(done,100);
      requestAnimationFrame(()=>{clearTimeout(timer);done();});
    }).then(()=>{
      if(div.isConnected)return Plotly.newPlot(div,data,layout,config);
    }).catch(error=>{
      console.error(error);
      if(div.isConnected)div.textContent='Plot unavailable. Check the data and the numerical table below.';
    });
  }
  function port(q,T,id,marks){
    const r=ValveWaveform.clip(q,0,T),reverse=[];
    for(let i=0;i<r.length;i++){
      const [t,y]=r[i];
      if(i){
        const [u,x]=r[i-1];
        if((x<0&&y>0)||(x>0&&y<0))reverse.push([u+(t-u)*x/(x-y),0]);
      }
      reverse.push([t,Math.max(0,-y)]);
    }
    const times=(marks||[]).map(t=>t>T?t-T:t);
    draw('port',r,times,null,id+' · signed flow');
    draw('return',reverse,times);
  }
  function radii(k,r){
    const div=document.getElementById('plot-'+k),{data,layout}=JSON.parse(JSON.stringify(specs[k]));
    const rows=[...r.depths,r];
    const labels=r.depths.map((d,i)=>(i+1)+' · '+d.name.slice(0,14).replace(/[<>&]/g,' ')).concat('Common');
    for(const [j,key] of ['i','o'].entries()){
      const lo=rows.map(d=>d['L'+key]),hi=rows.map(d=>d['U'+key]);
      data[j].y=labels;
      data[j].x=lo.map((l,i)=>hi[i]<l?null:hi[i]-l);
      data[j].base=lo;
      data[j].customdata=lo.map((l,i)=>[l,hi[i]]);
    }
    layout.height=Math.max(255,120+rows.length*36);
    paint(div,data,layout);
  }
  return {host,purge,draw,port,radii};
})();
