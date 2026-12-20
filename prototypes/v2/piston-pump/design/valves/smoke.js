// Run only inside the temporary HTML produced by build.py --smoke.
// Exercise DOM events, links, interrupted records, export, import and invalidation.
// No site, downloads or hardware required.
(async () => {
  const panel=document.getElementById('valveWorkspace');
  const check=(truth,label)=>{if(!truth)throw Error(label);};
  const press=cmd=>panel.querySelector('[data-v="'+cmd+'"]').click();
  const field=k=>panel.querySelector('[data-vkey="'+k+'"]');
  function set(k,value) {
    const el=field(k);
    el.value=value;
    check(el.value===String(value),'Invalid choice '+k);
    el.dispatchEvent(new Event('change',{bubbles:true}));
  }
  const text=()=>panel.textContent;
  let file, name;
  saveBlob=(s,n)=>{file=s;name=n;};
  async function restore(data) {
    const input=document.getElementById('studyFile');
    Object.defineProperty(input,'files',{value:[new File([JSON.stringify(data)],'study.json',{type:'application/json'})]});
    input.dispatchEvent(new Event('change',{bubbles:true}));
    for(let i=0;i<80&&!panel.querySelector('[data-v=replace]');i++)
      await new Promise(res=>setTimeout(res,10));
    press('replace');
  }
  try {
    await new Promise(res=>setTimeout(res,300)); act("view5");
    for(let i=0;i<12;i++){
      press('select'+i);
      check(panel.querySelector('article h2').textContent.includes('M'+String(1+i).padStart(2,'0')),'Wrong mechanism');
      const img=panel.querySelector('img');
      for (let j=0; j<70&&!img.complete; j++) await new Promise(res=>setTimeout(res,12));
      check(img.naturalWidth>100,'Section image');
      check(panel.querySelectorAll('article a').length>=4,'Sources');
    }
    press('overview');check(panel.querySelectorAll('tbody tr').length===12,'Overview');
    press('download');check(file.includes('UM 250.001') && name.endsWith('.csv'),'Facts export');
    press('page1');press('slot3');press('pattern3');
    check(text().includes('Excluded') && text().includes('GF 562'),'Exclusion demonstrator');
    press('slot0');set('name','Review');set('revision','R1');
    for(let i=0;i<4;i++){
       set('port.'+i+'.id',i%2?'M08':'M07');set('port.'+i+'.sample','1');set('port.'+i+'.location','On plate');
    }
    set('source','Direct only');check(text().includes('Excluded'),'Transfer exclusion');
    set('source','Supply make-up');set('fluid','No solid tracers');set('control','Passive only');
    for (let id of ['M02','M03','M04','M05']) {
       set('port.0.id',id);set('port.0.sample','1');
       check(text().includes('Excluded'),'Pump proximity '+id);
       set('port.0.sample','0');check(!text().includes('Excluded'),'Mechanism should remain open '+id);
    }
    set('port.0.id','M12');check(text().includes('Excluded'),'Missing isolation');
    set('port.0.id','M11');set('port.0.sample','1');check(text().includes('Excluded'),'Powered shutoff');
    set('port.0.id','M07');set('port.0.sample','1');
    state.D=60;state.b=8/60;state.db=12;state.q=7;state.mode=1;state.s=.4;refresh();
    press('row');check(file.includes('M07')&&name.includes('C24_L24'),'Assembly transfer');
    press('page2');check(text().includes('33.11'),'Mode II cap demand');
    set('trace','Test only');set('datum.0.0',0);set('datum.0.1',2);set('datum.0.2',1);
    check(text().includes('-33.11')&&text().includes('-1.00'),'Signed margins and measured zeros');
    state.D=64;refresh();check(field('trace').value===''&&text().includes('retained'),'Modified assembly');
    state.D=60;refresh();check(field('trace').value==='Test only','Restored assembly');
    press('page3');check(panel.querySelectorAll('details').length===16,'Requirements');
    press('criteria');check(panel.querySelectorAll('table')[1].querySelectorAll('tbody tr').length===10,'Criteria');
    press('page4');press('stage1');set('task.2.owner','Reviewer');set('task.2.status','In progress');
    press('save');const doc=JSON.parse(file);
    check(doc.work.tasks[2].owner==='Reviewer'&&doc.work.tasks[2].zone==='To do','Task fields');
    set('task.2.owner','Changed');
    await restore(doc);
    check(field('task.2.owner').value==='Reviewer','Restore JSON');
    press('page2');check(field('trace').value==='Test only'&&text().includes('-33.11'),'Restore case data');
    await restore({...doc,slot:11});
    check(text().includes('Study unchanged')&&field('trace').value==='Test only','Malformed file');
    act('mode2');check(text().includes('more than the rear'),'Stage switch');
    act('mode0');check(text().includes('Vented'),'Single');
    act('view4');check(!document.getElementById('grid').hidden,'Spreadsheet');
    act('view5');check(!panel.hidden,'Return to valves');
    document.title='PASS · PEAR handler smoke checks';
  }catch(err){
    document.title='FAIL · '+err.message;
    console.error(document.title,err.stack);
  }
  const status=document.createElement('div');status.textContent=document.title;
  status.style.cssText='position:fixed;top:0;left:0;z-index:500;background:white;color:#163649;font:20px Arial;padding:16px';
  document.body.appendChild(status);
})();
