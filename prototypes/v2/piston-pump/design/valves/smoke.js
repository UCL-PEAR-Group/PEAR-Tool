// Run only inside the temporary HTML produced by build.py --smoke.
// Exercise DOM events, links, interrupted records, export, import and invalidation.
// No site, downloads or hardware required.
(async () => {
  const panel=document.getElementById('valveWorkspace');
  const check=(truth,label)=>{if(!truth)throw Error(label);};
  const press=cmd=>{
    document.title='Testing button · '+cmd;
    panel.querySelector('[data-v="'+cmd+'"]').click();
  };
  const field=k=>panel.querySelector('[data-vkey="'+k+'"]');
  function set(k,value) {
    document.title='Testing field · '+k;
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
    Object.defineProperty(input,'files',{configurable:true,value:[new File([JSON.stringify(data)],'study.json',{type:'application/json'})]});
    input.dispatchEvent(new Event('change',{bubbles:true}));
    for(let i=0;i<80&&!panel.querySelector('[data-v=replace]');i++)
      await new Promise(res=>setTimeout(res,10));
    press('replace');
  }
  try {
    await new Promise(res=>setTimeout(res,300)); act("view5");
    check(panel.querySelectorAll('tbody tr').length===12,'Mechanism rows');
    check(text().includes('9 means across 6')&&!text().includes('Genebre')&&!text().includes('All Valves'),'Mechanism unit of comparison');
    press('means');const initial=file;
    check(name==='PEAR_Valve_mechanisms.csv'&&initial.includes('3.55')&&initial.includes('4.6')&&!initial.includes('P18'),'Means export');
    press('hyd');check(panel.querySelectorAll('.hydCompare tbody tr').length===12,'Hydraulic mechanisms');
    check(!text().includes('All Valves')&&!text().includes('Bürkert'),'No merchants or brands in hydraulic overview');
    press('hRawCsv');check(file.split('\r\n').length===95&&file.includes('H93')&&file.includes('https://'),'93 evidence records');
    for(let i=0;i<12;i++){
       press('hydRec'+i);check(panel.querySelectorAll('.hydRecord a').length>=4,'Expected links');
       check(text().includes('Next liquid test'),'Mechanism test');
       press('hyd');
    }
    press('hMeans');check(panel.querySelectorAll('.hydMeans tbody tr').length===14,'Matched groups');
    press('hAvgCsv');check(file.includes('6.716667')&&file.includes('G14')&&!file.includes('M12'),'Means CSV');
    press('hydRec1');check(text().includes('Cone lift differential'),'Group to record');
    press('save');const hydDoc=JSON.parse(file);press('page5');await restore(hydDoc);
    check(text().includes('Cone lift differential'),'Evidence selection saved');
    press('overview');press('basis');check(text().includes('10 criteria'),'Criterion hierarchy');
    press('page5');check(panel.querySelectorAll('tbody tr').length===3,'Leads');
    press('parts');check(panel.querySelectorAll('tbody tr').length===17&&!text().includes('Poli-Valve'),'Orderable records');
    press('enquire03');check(field('offer.3.product').value==='P03','Part link');
    set('offer.3.qty','5');set('offer.3.pack','4');set('offer.3.price','13.25');set('offer.3.vat','VAT excluded');
    check(!text().includes('£26.50'),'No assumed free delivery');
    set('offer.3.delivery','0');
    check(text().includes('£26.50')&&text().includes('8 units'),'Pack cost');
    set('offer.3.seller','Test supplier');
    press('copyOffer');check(field('offer.4.product').value==='P03'&&field('offer.4.price').value==='','Separate offer');
    set('offer.4.seller','=1+1');press('offers');press('offerCsv');
    check(file.includes("'=1+1")&&file.includes('80208-04')&&file.includes('26.5'),'Offers CSV');
    press('save');const quoteDoc=JSON.parse(file);
    press('addOffer');await restore(quoteDoc);
    check(text().includes('Test supplier')&&text().includes('£26.50')&&panel.querySelectorAll('tbody tr').length===5,'Quote restore');
    const invalid=JSON.parse(JSON.stringify(quoteDoc));
    invalid.work.offers[0].product='P20';await restore(invalid);
    check(text().includes('Study unchanged'),'Study specimen rejected');
    press('editOffer4');press('discard');press('keepOffer');check(field('offer.4.seller').value==='=1+1','Keep offer');
    press('discard');press('removeOffer');check(panel.querySelectorAll('tbody tr').length===4,'Remove offer');
    press('page0');press('means');check(file===initial,'Offer edits affected means');
    const legacy={...quoteDoc,page:0,format:'PEAR-valves-1',catalogue:'2026-12-20.1'};
    delete legacy.work.offers;await restore(legacy);
    check(text().includes('Study 03 restored'),'Legacy import');
    press('page5');check(panel.querySelectorAll('tbody tr').length===3,'Legacy default leads');
    press('page0');
    for(let i=0;i<12;i++){
      press('select'+i);
      check(panel.querySelector('article h2').textContent.includes('M'+String(1+i).padStart(2,'0')),'Wrong mechanism');
      const img=panel.querySelector('img');
      for (let j=0; j<70&&!img.complete; j++) await new Promise(res=>setTimeout(res,12));
      check(img.naturalWidth>100,'Section image');
      check(panel.querySelectorAll('article a').length>=4,'Sources');
    }
    press('overview');check(panel.querySelectorAll('tbody tr').length===12,'Overview');
    press('atlas');press('download');check(file.includes('UM 250.001') && name.endsWith('.csv'),'Facts export');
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
    check(text().includes('four whole-pulse bounds'),'Missing bounds');
    [33,35,34,32.7].forEach((z,i)=>set('datum.'+i+'.0',z));
    check(text().includes('75.05') && text().includes('96.77'),'Mode II bound');
    set('trace','');check(!text().includes('75.05'),'No inference without trace');
    set('trace','Test only');set('datum.0.0',0);
    check(text().includes('no shared ID'),'Incompatible capacities');
    state.D=64;refresh();check(field('trace').value===''&&text().includes('retained'),'Modified assembly');
    state.D=60;refresh();check(field('trace').value==='Test only','Restored assembly');
    press('open8');
    const get8=id=>document.getElementById(id).textContent;
    check(get8('summary8').includes('Add a calculation')&&get8('points8').includes('Rising third'),'Pressure and opening');
    check(get8('example8').includes('93.75%')&&!field('trial.rho8').value,'Illustration is separate');
    set('trial.rho8',1051);set('trial.COB',1);set('trial.COA',400);set('trial.COR',5);
    check(get8('summary8').includes('Add a calculation'),'No unreferenced bound');
    set('trial.opRef','Synthetic jig only');check(get8('summary8').includes('Upper bound only'),'Finite ceiling');
    set('trial.COp4',.01);check(get8('summary8').includes('Falling marker'),'Falling local budget');
    press('port8_0');check(!field('trial.CIB').value&&field('trial.rho8').value==='1051','Separate ports');
    set('trial.CIB',0);check(get8('summary8').includes('non-positive'),'Zero head');
    set('trial.CIB',1);set('trial.CIA',400);set('trial.CIR',5);
    for(const j of [2,3]){
      press('port8_'+j);const id='trial.'+(j===2?'RI':'RO');
      set(id+'B',1);set(id+'A',400);set(id+'R',5);
    }
    check(get8('ports8').includes('no shared ID'),'Conditional bounds linked to ID');
    press('slot1');check(!field('trial.opRef').value,'Isolated worksheet');press('slot0');
    press('port8_1');press('save');const opDoc=JSON.parse(file);
    set('trial.COp4',1);check(get8('ports8').includes('Fixed rod OD'),'Relaxed local bound');
    await restore(opDoc);check(field('trial.COp4').value==='0.01'&&get8('summary8').includes('Falling marker'),'Opening restore');
    press('motion9');
    check(get8('demo9').includes('211.12')&&!field('geo.ref').value,'Independent example');
    check(panel.querySelectorAll('#matrix9 tbody tr').length===12,'12 opening models');
    for(let i=0;i<12;i++){
      const id='M'+String(1+i).padStart(2,'0');
      set('model9',id);check(field('geo.p0')&&panel.querySelector('.detail img')&&text().includes(id),'Geometry '+id);
    }
    check(text().includes('Excluded for present routing'),'Selector stays excluded');
    set('model9','M03');set('geo.ref','Trial geometry');set('geo.C',.8);
    set('geo.p0',24);set('geo.F',400);set('geo.x',3.5);
    check(get8('answer9').includes('211.12')&&get8('answer9').includes('Below demand'),'Disc inversion');
    press('show10');check(document.getElementById('dynamics10').open,'Force shortcut');
    const dyn={effortRef:'Bounds example',mass:10,drag:Math.sqrt(2.8),k:.07,pre:.1,release:0,qo:.49,seat:.44,stick:.01,
        travel:4.69456,close:35,guard:0,bounce:0,unc:0,qc:0};
    for(const [k,v] of Object.entries(dyn))set('geo.'+k,v);
    check(get8('result10').includes('0.0874')&&get8('result10').includes('bounds overlap'),'Damped return');
    set('geo.guard',5);set('geo.qc',-.1);
    check(get8('result10').includes('0.2312')&&get8('result10').includes('No shared'),'Signed force conflict');
    press('export9');check(file.includes('Bounds example')&&file.includes('Conflict'),'Force export');check(file.split('\r\n').length===14&&file.includes('Trial geometry')&&file.includes('M12'),'Motion CSV');
    set('event9','2');check(!field('geo.ref').value,'Time isolation');
    set('event9','1');set('model9','M05');check(!field('geo.ref').value,'Model isolation');
    set('model9','M03');press('port8_0');check(!field('geo.ref').value,'Port isolation');
    press('port8_1');set('trial.rho8',1050);check(!field('geo.ref').value,'Fluid isolation');
    set('trial.rho8',1051);check(field('geo.ref').value==='Trial geometry','Restore fluid');
    press('save');const motionDoc=JSON.parse(file);
    set('geo.ref','Changed');check(!field('geo.effortRef').value,'New geometry clears evidence link');
    await restore(motionDoc);
    check(field('geo.qc').value==='-0.1'&&get8('result10').includes('0.2312'),'Force study restore');
    set('event9','3');check(!field('geo.qo')&&field('geo.qc'),'Return only');
    set('event9','1');set('model9','M05');check(field('geo.mass').getAttribute('aria-label').includes('kg·mm²'),'Angular units');
    set('model9','M11');check(field('geo.linked')&&field('geo.jitter'),'Jaw mapping');
    set('model9','M12');check(!field('geo.mass'),'No selector approval');set('model9','M03');
    check(field('geo.ref').value==='Trial geometry'&&field('model9').value==='M03','Motion study restore');
    await restore({...motionDoc,motion:[12,4]});check(text().includes('Study unchanged'),'Invalid mechanism index');
    await restore(opDoc);press('motion9');check(!field('geo.ref').value,'Old study has no geometry');
    press('flow11');press('demo11');
    await document.getElementById('plot-return').plotTask;
    check(get8('curve11').includes('71.000')&&get8('events11').includes('0.65000')&&
      get8('sizing11').includes('25.6518')&&document.getElementById('plot-return').data[0].y.includes(2.6),'Worked example and plot');
    press('demo11');check(!field('sig.raw').value,'Demo isolation');
    const raw11='ms,CO,RO,OUT\n0,5,-1,4\n2000,-1,5,4';
    set('sig.raw',raw11);
    check(!panel.querySelector('.traceChart'),'Unreferenced trace');
    set('sig.ref','Synthetic pair');
    for(const [k,v] of Object.entries({COstart:1400,COhit:1500,COseat:1600,COend:1750,
       COseatU:1,COopp:1640,COguard:2,COgapU:1,COepsilon:.02,S:25,L:27,inertia:.001,basis:'fixed'}))set('sig.'+k,v);
    check(get8('sizing11').includes('Δ inertia')&&get8('volume11').includes('Hold 2')&&get8('volume11').includes('hides')&&get8('volume11').includes('Beat 2'),'Two-beat trace');
    check(get8('events11').includes('verified repeating cycle'),'No unverified wrap');set('sig.COrepeat','yes');
    check(get8('events11').includes('38.000 ms')&&get8('events11').includes('timing and flow'),'Gap and uncertainty');
    set('sig.port','OUT');check(!field('sig.OUTseat')&&get8('events11')==='','No common seat inference');
    set('sig.port','CO');check(field('sig.COseat').value==='1600','Event recall');
    press('export11');check(file.includes('Synthetic pair')&&file.includes('Seated')&&file.includes('Beat 2'),'Trace CSV');
    press('slot1');check(field('sig.ref').value==='','Trace build scope');press('slot0');
    press('save');const flowDoc=JSON.parse(file);
    set('sig.raw','ms,CO\n0,1\n0,1');check(get8('curve11').includes('strictly'),'Time order');
    await restore(flowDoc);check(field('sig.raw').value===raw11&&field('sig.COseat').value==='1600','Trace restore');
    await restore({...flowDoc,flowView:42});check(text().includes('Study unchanged'),'Reject invalid view');
    press('wave12');press('demo12');
    const plotted=k=>document.getElementById('plot-'+k);
    await Promise.all(['Q','P','difference'].map(k=>plotted(k).plotTask));
    check(['Q','P','difference'].every(k=>plotted(k)?.querySelector('path.js-line')?.getTotalLength()>500),'Plotly waveform rendering');
    check(plotted('Q').data[0].y[3]===26&&plotted('P').data[0].y[6]===128&&Math.max(...plotted('difference').data[0].y)===36,'Plotly ordinates');
    check(get8('fig12').includes('0.072')&&get8('event12').includes('36.000')&&get8('metric12').includes('20.654'),'Waveform example');
    check(get8('scalar12').includes('Outside')&&get8('scalar12').includes('Inside'),'Systemic features');
    press('demo12');check(!field('wave.ref').value,'Wave demo isolation');
    set('wave.shift',5);check(get8('delay12').includes('5.9514')&&get8('delay12').includes('4.4215'),'Ideal Mode I shift');
    const q12='ms,Q,Qref,P,Pref\n0,0,0,80,80\n250,12,10,128,120\n500,0,0,80,80\n2000,0,0,80,80';
    set('wave.run','R12');set('wave.ref','Phantom');set('wave.raw',q12);
    check(!field('wave.adopt')&&get8('metric12').includes('Alternating RMS'),'Local waveform and paired clocks');
    press('plane12_1');check(!field('wave.ref').value,'Wave plane separation');
    for(const [k,v] of Object.entries({ref:'Systemic',run:'R12',raw:q12,start:200,end:300,contact:245,
      pFloor:0,qFloor:0,quality:'clear',adopt:'yes',umax:1,umean:1,umin:1,pairs:'97,70\n100,70\n103,70'}))set('wave.'+k,v);
    check(get8('compare12').includes('Phantom inlet')&&get8('event12').includes('5.000 ms'),'Matched run and contact time');
    check(get8('cv12').includes('Within 3%')&&get8('scalar12').includes('Outside'),'Repeatability and peak tracking');
    for(const [k,v] of Object.entries({fit:'Test only',a:1,c:-2,limit:2,U:.1,B:.2,R0:1,Rmin:0,Rmax:4}))set('wave.'+k,v);
    check(get8('fit12').includes('0.65000')&&get8('fit12').includes('2.35000'),'Signed event response');
    press('export12');check(file.includes('Systolic')&&file.includes('rms')&&file.includes('delta'),'Wave CSV');
    press('save');const waveDoc=JSON.parse(file);set('wave.quality','invalid');
    check(!get8('metric12')&&get8('fig12').includes('trip-affected'),'Invalidate trace');
    await restore(waveDoc);check(field('wave.c').value==='-2'&&field('wave.raw').value===q12,'Wave study restore');
    press('slot1');check(!field('wave.run').value,'Wave case separation');press('slot0');
    set('wave.raw',q12+'\n2001,0,0,80,80');check(!field('wave.quality').value&&!field('wave.adopt').value,'Reset trace confirmation');
    await restore({...waveDoc,wavePlane:'OTHER'});check(text().includes('Study unchanged'),'Wave plane guard');
    press('page2');press('drive13');press('demo13');
    await Promise.all(['duty13','force13'].map(k=>plotted(k).plotTask));
    check(plotted('duty13').data[0].x.length===401&&plotted('force13').querySelector('path.js-line').getTotalLength()>200,'Drive plots');
    check(get8('compare13').includes('1.784')&&get8('result13').includes('0.10933'),'Bore and signed load example');
    set('event13',6);check(get8('result13').includes('Static balance possible'),'Rest interval');
    press('export13');check(file.includes('Synthetic arithmetic')&&file.includes('thrust'),'Drive CSV');
    press('demo13');check(field('drv.pc').value===''&&!field('drv.wet'),'Independent rest');
    set('event13',0);set('drv.ref','Trial paired pressure');set('drv.pc',13);set('drv.pr',1);set('drv.Kt',.09);
    check(get8('result13').includes('33.979'),'Face pressure');
    set('event13',3);check(field('drv.Kt').value==='0.09'&&field('drv.pc').value==='','Event isolation');
    set('drv.pc',-2);set('drv.pr',4);check(get8('result13').includes('-16.'),'Signed return');
    press('slot1');check(!field('drv.ref').value,'Separate drive record');press('slot0');
    press('save');const drDoc=JSON.parse(file);
    await restore(drDoc);check(field('drv.pc').value==='-2'&&field('drv.ref').value==='Trial paired pressure','Drive restore');
    await restore({...drDoc,driveEvent:12});check(text().includes('Study unchanged'),'Drive guard');
    press('page2');press('fit14');press('demo14');
    check(get8('fitSummary14').includes('75.068')&&get8('fitSummary14').includes('OR3006900'),'Thermal intersection');
    await Promise.all(['cap14','rear14'].map(k=>plotted(k).plotTask));
    check(plotted('rear14').data[0].base[2]===25&&plotted('rear14').querySelectorAll('g.point path').length>=6,'Shared radius bars');
    set('fit.cond','cold');check(!get8('fitSummary14').includes('OR3006900')&&get8('fitSummary14').includes('ORAR00232'),'Condition change');
    press('fitPick14_3');check(get8('fitDetails14').includes('77.850'),'Fourth ID');
    check(get8('sensitivity14').includes('72.1069')&&get8('sensitivity14').includes('No overlap'),'Common drawing sensitivity');
    press('export14');check(file.includes('ORAR00232')&&file.includes('Cold start'),'Fit CSV');
    press('demo14');check(!field('fit.rod').value,'Example isolated');
    set('fit.ref','Interface A');set('fit.rod',8);set('fit.bores','70,76');set('fit.cond','warm');
    set('fit.rear','Wet,bore,16,16,22,3,3,3,3,4\nOuter,44,22,22,22,3,3,3,3,4');
    check(get8('fitSummary14').includes('72.000'),'Outside recess');
    set('fit.rearAxis','0');set('fit.rearObs','Bolt,Outer,38,0,10,1');
    check(get8('fitSummary14').includes('No opposed pair'),'Exclusion block');
    set('fit.rearAxis','30');check(!get8('fitSummary14').includes('No opposed pair'),'Rotation');
    press('slot1');check(!field('fit.ref').value,'Fit build isolation');press('slot0');
    press('save');const doc14=JSON.parse(file);set('fit.rear','bad');
    check(get8('fitSummary14').includes('nine fields'),'Invalid depth');
    await restore(doc14);check(field('fit.rearAxis').value==='30'&&get8('fitSummary14').includes('72.000'),'Restore fit');
    await restore({...doc14,fitView:21});check(text().includes('Study unchanged'),'Guard view');
    await restore(flowDoc);check(field('sig.raw').value===raw11,'Open old trace study');
    press('page2');press('motion9');
    press('open8');
    act('mode2');check(!panel.querySelector('[data-v="port8_0"]')&&!!panel.querySelector('[data-v="port8_2"]'),'Unresolved transfer');
    act('mode1');press('demand8');
    check(field('datum.0.0').value==='0','Installed evidence independent');
    press('page3');press('checks');check(panel.querySelectorAll('details').length===16,'Requirements');
    press('accept');check(panel.querySelectorAll('.reviews details').length===7,'Seven checks');
    press('matrixcsv');check(file.includes('Objective P04')&&file.includes('S06'),'Acceptance basis exported');
    set('trial.trace','Bench check only');set('trial.kind','Strict');set('trial.up',0);set('trial.dpMargin',0);
    const result=id=>document.getElementById(id).textContent;
    check(result('pressureReview').includes('Outside'),'Strict bound');
    set('trial.kind','Upper');check(result('pressureReview').includes('Inside'),'Inclusive bound');
    set('trial.seated',-2);set('trial.next',3);set('trial.ut',1);
    check(result('timeReview').includes('Inconclusive'),'Missing guard');
    check(panel.querySelectorAll('#limits7 details').length===5,'Five limit worksheets');
    for(const [k,v] of Object.entries({pin:-.2,low:-1,pmin:99,atm:100,recover:.1,
     floorQ:1,sustained:1,available:200,needed:10,capacity:5,budget:.02,spent:0,duration:400,
     lag:1,windowMs:100,rmse:.1}))set('trial.'+k,v);
    check(result('inlet7').includes('0.7000'),'Gauge and local pressure floors');
    check(result('band7').includes('No open interval'),'Empty marker range');
    check(result('gap7').includes('4.000')&&result('gap7').includes('80.000'),'Separate gap bounds');
    check(result('leak7').includes('3.00000'),'Seated rate');
    check(result('wave7').includes('0.16667'),'Reverse volume bound');
    set('trial.trace','');check(!result('wave7').includes('0.16667'),'No trace');
    set('trial.trace','Bench check only');
    set('trial.guard',4);check(result('timeReview').includes('Inside'),'Signed event timing');
    set('trial.uq',0);set('trial.forward',200);set('trial.reverse',0);
    check(result('flowReview').includes('Inside'),'Two-beat target');
    press('slot1');check(!field('trial.trace').value,'Build separation');press('slot0');
    press('save');const study6=JSON.parse(file);set('trial.guard',6);await restore(study6);
    check(field('trial.guard').value==='4'&&result('timeReview').includes('Inside'),'Trial restore');
    check(field('trial.pin').value==='-0.2'&&result('leak7').includes('3.00000'),'Bounds restored');
    const earlier=JSON.parse(file);
    for(const r of earlier.work.trials){delete r.pin;delete r.duration;}
    await restore(earlier);
    check(!field('trial.pin').value&&!result('leak7').includes('3.00000')&&field('trial.guard').value==='4','Optional Study 07 fields');
    const oldDoc={...study6,format:'PEAR-valves-2',catalogue:'2026-12-20.2',sub:0};
    delete oldDoc.work.trials;await restore(oldDoc);press('accept');
    check(!field('trial.trace').value,'Study 05 import');
    await restore(study6);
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
