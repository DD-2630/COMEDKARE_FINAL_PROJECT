import {units,sum,mean,score,companies,baseline,totals,optimize,coverage,caseState,action,gap,workloadCSV,parseWorkload} from './engine.mjs'
import {icon as I} from './icons.mjs'
import {setupTheme,intro,roleGuide,verifyDialog,games,drill,timesChart} from './field.mjs'
import {sample,capture} from './signal.mjs'
import * as vault from './vault.mjs'

const $=s=>document.querySelector(s)
const main=$('#main'),dialog=$('dialog')
setupTheme()
intro()
const data=await fetch('./sample.json').then(r=>r.json())
const sampleGroups=companies(data.rows),base=baseline(sampleGroups),original=totals(base)
let groups=sampleGroups
const fmt=x=>x.toLocaleString('en-US'),pct=x=>(x*100).toFixed(1)+'%'
const names=['Commander','Check-in','Welfare','Audit'],icons=['overview','heart','shield','audit']
const days=['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
const defaults=()=>({locked:[],cap:19,move:6})
let limits=defaults(),week=base,events=[],view=0,chart='Hours',filter='All',company='All',selected=data.profile
let results={},answers=[],survey=null,surveySample=false,stop=()=>{},toastTimer,epoch=0
function toast(text){
  $('#toast').textContent=text;clearTimeout(toastTimer)
  toastTimer=setTimeout(()=>$('#toast').textContent='',3800)
}
function modal(title,body){
  dialog.innerHTML=`<div class="row"><h2 id="modalTitle">${title}</h2><button aria-label="Close" class="plain" id="close">${I('close')}</button></div>${body}`
  $('#close').onclick=()=>dialog.close()
  if(!dialog.open)dialog.showModal()
  dialog.scrollTop=0
  $('#modalTitle').tabIndex=-1
  $('#modalTitle').focus({preventScroll:true})
}
dialog.onclose=()=>{if(dialog.open)return;stop();stop=()=>{};dialog.innerHTML=''}
function header(title,sub,buttons=''){
  return `<div class="row title"><div><h1>${title}</h1><p>${sub}</p></div><div class="actions">${buttons}</div></div>`
}
function stat(icon,label,val,unit=''){
  return `<div class="stat"><div>${I(icon)}${label}</div><strong>${val}</strong> <small>${unit}</small></div>`
}
function clearPrivate(){results={};answers=[];survey=null;surveySample=false}
function go(next){
  epoch++
  clearTimeout(toastTimer);$('#toast').textContent=''
  stop();stop=()=>{}
  if(dialog.open)dialog.close()
  if(view===1 && next!==1)clearPrivate()
  if(vault.enabled()&&next!==2){vault.lock();events=[]}
  view=next
  $('nav').innerHTML=names.map((n,i)=>`<button data-view="${i}" aria-current="${view===i?'page':'false'}">${I(icons[i])}${n}</button>`).join('')
  render();window.scrollTo(0,0)
}
function render(){[commander,checkin,welfare,audit][view]()}
$('nav').onclick=e=>{
  const b=e.target.closest('button')
  if(b){go(+b.dataset.view);$('nav [aria-current=page]').focus({preventScroll:true})}
}
$('#roles').onclick=()=>roleGuide(modal,next=>{
  if(next===2){filter=events.some(e=>e.request)||vault.enabled()?'Requests':'All';company='All';selected=data.profile}
  go(next)
},[2,0,1,3][view])
$('#settings').innerHTML='<i></i> Demo '+I('down')
$('#settings').onclick=()=>{
  modal('Demo settings',`<p>This device contains a synthetic battalion. Roles are open for judging unless you protect the welfare inbox. No requests reach a real service.</p>
    <div class="actions"><button id="replay">Replay intro</button><button id="credit">Source credits</button></div><h3>${I('lock')} Welfare inbox</h3>
    ${vault.enabled()?'<p>Encrypted on this device. Leaving Welfare locks the inbox. Unlock it before resetting.</p>':
    '<p>Requests and actions disappear on reload by default. Set an officer passphrase to encrypt and keep these entries locally. There is no password recovery.</p><form id="protect"><label>Officer passphrase<input type="password" autocomplete="new-password" minlength="10" required placeholder="At least 10 characters"></label><button class="primary">Protect inbox</button></form>'}
    <hr><p>Reset clears this device’s demo entries, protection and roster changes.</p>
    <button id="reset" ${vault.locked()?'disabled':''}>${I('reset')} Reset demonstration</button>`)
  $('#replay').onclick=()=>{dialog.close();intro()}
  $('#credit').onclick=()=>modal('About SAHAYAK AI','<p>Independent student project. No official Army affiliation or endorsement. The opening insignia identifies the Indian Army scenario.</p><p>Insignia · Indian Army, via Wikimedia Commons. Briefing photograph · US Army, Exercise Yudh Abhyas 2022, 9th Assam Regiment. No person pictured is a subject of any assessment.</p><p>Public evidence · Ministry of Defence, Lok Sabha question 4199, 20 December 2024. See the field guide for links.</p>')
  if($('#protect'))$('#protect').onsubmit=async e=>{
    e.preventDefault();const b=e.target.querySelector('button');b.disabled=true
    try{await vault.setup(e.target.querySelector('input').value,events);events=[];go(view);toast('Inbox protected on this device.')}
    catch{b.disabled=false;toast('Could not enable protection. Check local storage and secure context.')}
  }
  $('#reset').onclick=()=>{
    modal('Clear this demo?', '<p>This permanently removes local demo submissions, actions and the officer passphrase.</p><button class="primary" id="confirm">Clear and start again</button>')
    $('#confirm').onclick=()=>{vault.erase();events=[];clearPrivate();limits=defaults();groups=sampleGroups;week=base;chart='Hours';filter=company='All';selected=data.profile;go(0);toast('Demo reset.')}
  }
}
function downloadCSV(name,csv){
  if(window.RosterExport){window.RosterExport.save(csv);return}
  const link=document.createElement('a')
  link.download='sahayak-'+name+'.csv'
  link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
function ledger(plan){
  const proof=coverage(base,week,groups,limits)
  const {before,after}=proof
  const shifts=sum(week.flatMap((d,j)=>d.map((g,i)=>Math.max(0,g.night-base[j][i].night))))
  const gains=plan.map((g,i)=>({...g,change:g.night-original[i].night})).sort((a,b)=>b.change-a.change)
  const gain=gains[0],relief=gains.at(-1)
  return `<section class="panel pad" id="proposal" aria-label="Proposed changes">
    <div class="row"><h2>Proposed changes</h2><span class="tag">Review only</span></div>
    <p>${gain.change>0?relief.name+' has '+(-relief.change)+' fewer night assignments. '+gain.name+' takes '+gain.change+' more.':'Weekly night totals per company stay the same.'} Check individual availability, rest and skills before approval.</p>
    <table><caption>Current → proposed · ${shifts} night assignments moved</caption>
    <thead><tr><th>Company</th><th>Nights</th><th>Leave</th><th>Hours</th></tr></thead><tbody>
    ${plan.map((g,i)=>`<tr><th>${g.name}${limits.locked.includes(g.name)?' (fixed)':''}</th>${['night','leave','hours'].map(k=>`<td>${original[i][k]} → <b>${g[k]}</b></td>`).join('')}</tr>`).join('')}
    </tbody><tfoot><tr><th>Total</th>${['night','leave','hours'].map(k=>`<td>${before[k]} → <b>${after[k]}</b></td>`).join('')}</tr></tfoot></table>
    <div class="proof"><h3>${I('check')} ${proof.daily.filter(d=>d.valid).length} of 7 days verified</h3>
    <p>(${after.day} day + ${after.night} night) × 8 hours = <b>${fmt(after.hours)} patrol hours</b>. Leave stays at ${after.leave} person-days.</p>
    <details><summary>Inspect daily checks</summary>
    <p>Night cap ${limits.cap} · Maximum daily change ±${limits.move} nights and ±3 leave slots per company. All company headcounts and locks checked.</p>
    <table><thead><tr><th>Day</th><th>Day shifts</th><th>Nights</th><th>Leave</th></tr></thead><tbody>
    ${proof.daily.map((d,i)=>`<tr><th>${days[i]}</th>${['day','night','leave'].map(k=>`<td>${d.before[k]} → ${d.after[k]}</td>`).join('')}</tr>`).join('')}
    </tbody></table></details></div></section>`
}
function commander(){
  clearTimeout(toastTimer);$('#toast').textContent=''
  const plan=totals(week),preview=week!==base
  const total=k=>sum(plan.map(g=>g[k]))
  const peak=Math.max(...plan.map(g=>g.night))
  const leader=plan.find(g=>g.night===peak)
  const changed=sum(week.flatMap((d,j)=>d.map((g,i)=>Math.max(0,g.night-base[j][i].night))))
  const cols={Hours:['Weekly duty hours',g=>g.hours,'h',80],Leave:['Days since leave',g=>g.gap,'d',Math.max(200,...groups.map(g=>g.gap))],Training:['Training hours',g=>g.training,'h',10]}
  const [metric,value,unit,max]=cols[chart]
  const nightMax=Math.max(...week.map(d=>sum(d.map(g=>g.day+g.night))))
  main.innerHTML=header('Battalion overview','Commander view · Company totals only',`<button id="export">${I('export')} Export roster</button>`)+`
    <section class="hero photo"><img src="./briefing.jpg" class="briefing" alt="Indian Army soldier briefing participants at Exercise Yudh Abhyas 2022"><span class="photoCredit">Yudh Abhyas 2022 · US Army</span><div class="copy">
    <div class="eyebrow"><span class="light"></span>${preview?'Roster preview':'Weekly briefing · Sample unit'}</div>
    <h2>${preview?changed+' night shifts reassigned':leader.name+' carries the most night duty'}</h2>
    <p>${preview?'Peak company load moves from '+Math.max(...original.map(g=>g.night))+' to '+peak+' nights. All '+fmt(total('hours'))+' patrol hours remain covered.':leader.name+' has '+peak+' of '+total('night')+' night shifts this week, with '+leader.leave+' leave slots for 60 personnel.'}</p>
    <div class="actions"><button class="gold" id="solve">${I(preview?'reset':'shuffle')}${preview?'Undo preview':'Rebalance roster'}</button><button class="glass" id="limits">${I('settings')} Constraints</button></div></div></section>
    <section class="panel stats">${stat('users','Personnel',sum(groups.map(g=>g.count)),'in 4 companies')}${stat('clock','Patrol hours',fmt(total('hours')),'this week')}${stat('moon','Night shifts',total('night'),'assigned')}${stat('calendar','Leave slots',total('leave'),'person-days')}</section>
    ${preview?ledger(plan):''}
    <div class="grid"><section class="panel pad">
      <div class="row chartHead"><h2>Company workload</h2>
      <div class="switch">${Object.keys(cols).map(k=>`<button data-chart="${k}" class="${chart===k?'active':''}">${k}</button>`).join('')}</div></div>
      <p>${metric} per person · 0–${max}${unit} · ${groups===sampleGroups?'Sample average':'Imported company averages'}</p>
      <div class="bars">${groups.map(g=>`<div class="bar"><b>${g.name}</b><div><i class="${value(g)===Math.max(...groups.map(value))?'warm':''}" style="width:${value(g)*100/max}%"></i></div><strong>${value(g)}${unit}</strong></div>`).join('')}</div>
      <div class="note">${I('lock')} Surveys and sensors excluded.<button class="plain" id="workload">HRMS data ${I('arrow')}</button></div>
    </section>
    <section class="panel pad"><div class="row"><h2>Duty coverage</h2><span class="subtle">${I('calendar')} 7 days</span></div>
    <p>Patrol shifts · ${preview?'Proposed':'Current'} roster</p>
    <div class="columns">${week.map((d,i)=>{
      const a=sum(d.map(g=>g.day)),b=sum(d.map(g=>g.night))
      return `<div title="${days[i]} · ${a} day, ${b} night"><small>${a+b}</small><div style="height:${(a+b)*112/nightMax}px"><i style="height:${100*b/(a+b)}%"></i></div>${days[i]}</div>`
    }).join('')}</div><div class="legend"><span>Day</span><span>Night</span></div></section></div>
    <details class="panel pad"><summary>Daily roster by company</summary><p>Eight-hour shifts. Each cell shows day / night / leave. Slots are synthetic, with one assignment per person per day.</p>
    <table><thead><tr><th>Day</th>${units.map(n=>'<th>'+n+'</th>').join('')}</tr></thead><tbody>${week.map((d,i)=>'<tr><th>'+days[i]+'</th>'+d.map(g=>'<td>'+g.day+' / '+g.night+' / '+g.leave+'</td>').join('')+'</tr>').join('')}</tbody></table></details>`
  $('#limits').onclick=constraints
  $('#workload').onclick=editWorkload
  $('#solve').onclick=()=>{
    if(preview){week=base;commander()}else solve()
    if(!dialog.open)$('#solve').focus({preventScroll:true})
  }
  document.querySelectorAll('[data-chart]').forEach(b=>b.onclick=()=>{chart=b.dataset.chart;commander();$('.switch .active').focus({preventScroll:true})})
  $('#export').onclick=()=>{
    const csv=['Day,Company,Day shifts,Night shifts,Leave slots,Patrol hours',...week.flatMap((d,i)=>d.map((g,j)=>[days[i],units[j],g.day,g.night,g.leave,(g.day+g.night)*8].join(',')))].join('\r\n')
    downloadCSV(preview?'proposal':'current',csv)
  }
}
function editWorkload(){
  modal('Company HRMS data',`<p>Paste or edit four sample company averages. Leave out personal records and identifiers. Changes affect only the local planner and clear its preview.</p>
    <form id="hr"><label>Aggregate CSV<textarea spellcheck="false" maxlength="600" rows="8">${workloadCSV(groups)}</textarea></label>
    <p role="alert"></p><div class="actions"><button class="primary">Use these averages</button><button id="restore" type="button">Restore sample</button><button id="template" type="button">Download sample CSV</button></div></form>`)
  $('#template').onclick=()=>downloadCSV('companies',workloadCSV(sampleGroups))
  $('#restore').onclick=()=>{groups=sampleGroups;week=base;dialog.close();commander()}
  $('#hr').onsubmit=e=>{
    e.preventDefault()
    try{groups=parseWorkload($('#hr textarea').value);week=base;dialog.close();commander();toast('Planner updated. Rebalance to compare.')}
    catch(err){$('#hr p').textContent=err.message}
  }
}
function solve(){
  const plan=optimize(base,groups,limits)
  if(plan&&!coverage(base,plan,groups,limits).valid){
    week=base;commander();modal('Coverage check failed','<p>Cannot verify every assignment. Original roster retained.</p>');return
  }
  week=plan||base;commander()
  if(!plan){
    const conflict=base.flatMap((d,j)=>d.map((g,i)=>({name:units[i],day:days[j],night:g.night})))
      .find(g=>limits.locked.includes(g.name)&&g.night>limits.cap)
    const reason=conflict?`${conflict.name} is fixed at ${conflict.night} night shifts on ${conflict.day}, above the cap of ${limits.cap}.`:
      'The shift change limit, capacity or nightly cap prevents full coverage.'
    modal('No feasible roster',`<p>${reason} The current roster is unchanged.</p><button id="retry">Adjust constraints</button>`)
  }
  else if(JSON.stringify(plan)===JSON.stringify(base)){
    week=base;commander();toast('No changes possible with these constraints.')
  }
  if($('#retry'))$('#retry').onclick=constraints
}
function constraints(){
  modal('Roster constraints',`<p>Keep daily coverage fixed. Move up to three leave slots per company each day, favoring longer leave gaps.</p>
  <form id="constraints"><label>Maximum night shifts per company per day<input name="cap" type="number" min="10" max="30" required value="${limits.cap}"></label>
  <label>Maximum shift change per company per night<input name="move" type="number" min="0" max="12" required value="${limits.move}"></label>
  <h3>Keep assignments fixed</h3><div class="actions">${units.map(n=>`<label class="inline"><input type="checkbox" name="lock" value="${n}" ${limits.locked.includes(n)?'checked':''}>${n}</label>`).join('')}</div>
  <button class="primary">Preview roster</button></form>`)
  $('#constraints').onsubmit=e=>{
    e.preventDefault();const f=new FormData(e.target)
    limits={cap:+f.get('cap'),move:+f.get('move'),locked:f.getAll('lock')}
    dialog.close();solve()
  }
}

const tests={camera:['Camera check','15 sec','Face a steady light. Keep your forehead visible and stay still. Only you should be in frame.'],voice:['Voice check','10 sec','Speak in your usual voice. Describe a familiar place without naming anyone.'],reflex:['Reaction test','5 taps','Tap as soon as the target changes. Timing depends on your screen and device.']}
function result(k,r){
  if(!r)return ''
  const values=k==='voice'&&r.voiced!==undefined?['Pitch SD '+r.variation+' Hz',r.voiced+'% voiced · '+(100-r.voiced)+'% unvoiced or pause',r.energy+' dBFS mean voiced RMS']:
    k==='camera'&&r.frames?[r.bpm?r.bpm+' BPM estimate':'Pulse withheld',r.blinks+' blinks',r.closure+'% closed frames','Vertical motion '+r.nod+'%','Analysed '+r.frames+' clear frames']:
    k==='reflex'&&r.ms?[r.ms+' ms mean',r.early+' early',r.late+' over 500 ms']:
    r.total?[r.right+' / '+r.total+' correct',Math.round(100*r.right/r.total)+'% accuracy']:r.cycles?['3 cycles completed']:[]
  return `<div class="result"><b>${r.sample?'Simulated sample':'This session'}</b><br>${values.join(' · ')} ${r.error||''}</div>`
}
function report(){
  const entries=Object.entries(results)
  modal('My session report',`<p>Only you see these results here. Clear the session or leave Check-in to remove them. You can share a survey total separately when asking to talk.</p>
  ${survey!==null?`<h3>${surveySample?'Sample survey':'Personal reflection'}</h3><p>PSS-10 · ${survey}/40 · Higher totals reflect greater perceived stress. No diagnostic cut-off.</p>`:''}
  ${!entries.length&&survey===null?'<div class="result">Try any activity to see your results here. All checks are optional.</div>':''}
  ${entries.map(([k,r])=>`<h3>${(tests[k]||games[k])[0]}</h3>${result(k,r)}
    ${r.times?timesChart(r.times):''}
    ${r.voiced!==undefined?`<div class="fraction"><i style="width:${r.voiced}%"></i></div><small>Voiced windows versus pauses or unvoiced sound</small>`:''}
    ${r.frames?`<div class="fraction"><i style="width:${r.closure}%"></i></div><small>Closed-eye frames as a share of clear frames</small>`:''}
    ${r.total?`<div class="fraction"><i style="width:${100*r.right/r.total}%"></i></div><small>Correct responses out of ${r.total}</small>`:''}`).join('')}
    <p>Trial readings only. Lighting, background noise and device latency affect these measurements. They cannot establish stress, fatigue or fitness for duty.</p>
    <button id="eraseReport">Clear session</button>`)
  $('#eraseReport').onclick=()=>{dialog.close();$('#clear').click()}
}
function checkin(){
  const count=Object.keys(results).length+(survey!==null?1:0)
  main.innerHTML=header('Private check-in','Jawan view · Voluntary activities',`<button id="clear">${I('reset')} Clear session</button>`)+`
    <section class="personal"><div class="welcome">
      <div class="eyebrow">After duty</div><h2>How are you doing today?</h2>
      <p>Try a check or ask to talk. Your results stay on this device. You decide whether to share your survey total.</p>
      <div class="actions"><button id="support" class="gold">Request a conversation ${I('arrow')}</button><button class="glass" id="identity">${I('shield')} Check demo ID</button></div>
    </div>
    <div class="reflection panel pad"><div class="row"><h3>Monthly reflection</h3>${I('heart')}</div>
    <p>${survey===null?'10 questions about the last month. Skip any activity and still ask for support.':(surveySample?'Sample PSS-10 total · ':'Your PSS-10 total · ')+survey+' / 40. No diagnostic cut-off.'}</p>
    <button id="survey" class="primary">${survey===null?'Start self-assessment':'Review answers'} ${I('arrow')}</button></div></section>
    <div class="row activities"><div><h2>Pick an activity</h2><p>Optional checks and games</p></div><button id="report">${I('chart')} My report (${count})</button></div>
    <div class="activityGrid">${Object.entries({...tests,...games}).map(([k,[name,time,desc]])=>`<section class="panel pad test ${k}"><div class="row"><span class="tile">${I(k)}</span><small>${time}</small></div><h3>${name}</h3><p>${desc}</p>${result(k,results[k])}<button data-test="${k}">${results[k]?'Try again':games[k]?(k==='breath'?'Start break':'Play'):'Open check'} ${I('arrow')}</button></section>`).join('')}</div>
    <div class="note">${I('lock')} No recordings. Leaving Check-in clears private results. Submitted requests stay in the local demo inbox.</div>
    <p class="trial">Trial features only. Pulse, eye, voice and game results depend on the device and setting. They do not measure clinical stress or determine duty assignments.</p>
    ${count?'<button class="primary spaced" id="reportBottom">View my report</button>':''}`
  $('#clear').onclick=()=>{clearPrivate();checkin();toast('Private results cleared.')}
  $('#survey').onclick=()=>question(0)
  $('#identity').onclick=()=>verifyDialog(modal,data.profile)
  $('#support').onclick=support
  $('#report').onclick=report
  if($('#reportBottom'))$('#reportBottom').onclick=report
  document.querySelectorAll('[data-test]').forEach(b=>b.onclick=()=>{
    const k=b.dataset.test
    if(games[k])stop=drill(k,modal,value=>{results[k]=value;dialog.close();checkin();toast('Activity complete. View My report for details.')})
    else openTest(k)
  })
}
function question(i){
  const options=['Never','Almost never','Sometimes','Fairly often','Very often']
  modal('Personal reflection',`<p>PSS-10 · Question ${i+1} of 10</p><progress max="10" value="${i+1}"></progress>
  <h3>${data.questions[i]}</h3><div class="options">${options.map((v,j)=>`<button data-answer="${j}" class="${answers[i]===j?'primary':''}">${v}</button>`).join('')}</div>
  <div class="row"><button id="prev" ${i?'':'disabled'}>Back</button><button class="plain" id="fill">Use sample answers</button></div>`)
  $('#prev').onclick=()=>question(i-1)
  const first=$('[data-answer]')
  first.setAttribute('aria-describedby','prompt')
  $('dialog h3').id='prompt'
  first.focus()
  const done=()=>{survey=score(answers);dialog.close();checkin();$('#survey').focus()}
  $('#fill').onclick=()=>{answers=[1,2,1,3,3,2,3,3,1,2];surveySample=true;done();toast('Sample answers loaded.')}
  document.querySelectorAll('[data-answer]').forEach(b=>b.onclick=()=>{
    answers[i]=+b.dataset.answer
    if(survey!==null){survey=null;surveySample=false;checkin()}
    if(i===9)done();else question(i+1)
  })
}
async function record(entry){
  entry.at=Date.now()
  await vault.append(entry)
  if(!vault.locked())events.push(entry)
}
function support(){
  modal('Request a conversation',`<p>Send a request to the Welfare tab on this device under ${data.profile}. This is a simulation. No counselor is contacted.</p>
  <p>${vault.enabled()?'Encrypted until the local officer unlocks the inbox.':'Anyone using this demo can open Welfare. Use sample data only. Entries clear on reload.'}</p>
  ${survey===null?'':`<label class="inline"><input id="share" type="checkbox">Include ${surveySample?'the sample':'my'} PSS-10 total (${survey}/40)</label>`}
  <p>No answers, camera, voice or reaction results are shared.</p>
  <button class="primary" id="send">Add to demo inbox</button>`)
  $('#send').onclick=async e=>{
    const b=e.currentTarget;b.disabled=true
    try{await record({id:data.profile,request:true,total:$('#share')?.checked?survey:null,sample:!!($('#share')?.checked&&surveySample)})
      filter=company='All';selected=data.profile;dialog.close();toast('Request added to Welfare on this device.')
      const handoff=document.createElement('div')
      handoff.className='handoff'
      handoff.innerHTML='<p>Request added. Clear private results before handing over this device.</p><button class="primary">Hand to welfare officer</button>'
      handoff.querySelector('button').onclick=()=>{filter='Requests';go(2)}
      $('.personal').before(handoff);window.scrollTo(0,0)}
    catch{b.disabled=false;toast('Request could not be stored.')}
  }
}
function openTest(k){
  const [name,time,desc]=tests[k]
  modal(name,`<p>${desc}</p><p>${k==='reflex'?'Five randomized targets.':('Allow the '+(k==='voice'?'microphone':'camera')+' for '+time+'. Processing runs locally. You can stop at any time.')}</p>
  <div class="actions"><button id="begin" class="primary">${k==='reflex'?'Begin':'Allow and start'}</button>${k==='reflex'?'':'<button id="sample">Use sample</button>'}</div>`)
  if($('#sample'))$('#sample').onclick=()=>{results[k]={...sample(k),sample:true};dialog.close();checkin()}
  $('#begin').onclick=()=>{
    if(k==='reflex'){reflex();return}
    modal(name,`<p id="time" role="status">Waiting for permission and preparing the sensor…</p><div class="sensor">${k==='camera'?'<video muted playsinline></video>':''}<canvas width="540" height="130"></canvas></div><button id="cancel">Stop and discard</button>`)
    $('#cancel').onclick=()=>{stop();dialog.close()}
    $('#cancel').focus()
    stop=capture(k,$('video'),$('canvas'),(s,bad)=>$('#time').textContent=s+'s remaining · '+(bad?'Center one face in good light':k==='voice'?'Speak naturally':'Hold still'),r=>{
      results[k]=r;dialog.close();checkin();toast(r.error||'Check complete. Results are below.')
    })
  }
}
function reflex(){
  modal('Reaction test','<button id="target">Wait</button><p id="trials"></p>')
  const b=$('#target'),times=[]
  let timer,ready=0,early=0
  stop=()=>clearTimeout(timer)
  function next(){
    ready=0;b.className='';b.textContent='Wait for green'
    $('#trials').textContent='Target '+(times.length+1)+' of 5 · '+early+' early taps'
    timer=setTimeout(()=>{
      ready=performance.now();b.className='primary';b.textContent='Tap now'
      timer=setTimeout(()=>{dialog.close();toast('Test timed out. Try again when ready.')},5000)
    },900+Math.random()*1800)
  }
  b.onclick=()=>{
    clearTimeout(timer)
    if(!ready){early++;next();b.textContent='Too soon · Wait';return}
    times.push(performance.now()-ready)
    if(times.length===5){
      results.reflex={times:times.map(Math.round),ms:Math.round(mean(times)),early,late:times.filter(v=>v>500).length}
      dialog.close();checkin()
    }else next()
  }
  next();b.focus()
}

function spark(a,big=false){
  const w=big?420:78,h=big?94:30
  return `<svg aria-hidden="true" class="${big?'trend':'spark'}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
    ${big?[.05,.5,.95].map(p=>`<path d="M0 ${p*h}h420" stroke="#dae2da" stroke-dasharray="4 4"/>`).join(''):''}
    <polyline points="${a.map((n,i)=>i*w/29+','+(h-2-n*(h-4)/100)).join(' ')}" stroke="${a.at(-1)>a[15]+10?'#aa521e':'#236453'}" stroke-width="${big?2.5:1.6}" fill="none" vector-effect="non-scaling-stroke"/></svg>`
}
function cases(){
  return data.rows.map(raw=>caseState(raw,events.filter(e=>e.id===raw.id),data.variants))
    .sort((a,b)=>b.rank-a.rank)
}
function escapeText(value){
  return String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
}
function welfare(){
  if(vault.locked()){
    main.innerHTML=header('Welfare inbox','Officer access · This device')+'<section class="panel pad narrow"><h2>Inbox locked</h2><p>Enter the passphrase set in Demo mode.</p><form id="unlock"><label>Officer passphrase<input type="password" required autocomplete="current-password"></label><button class="primary">Unlock inbox</button><p role="alert"></p></form></section>'
    $('#unlock').onsubmit=async e=>{
      e.preventDefault();const form=e.target, token=epoch
      try{const items=await vault.unlock(form.querySelector('input').value)
        if(token!==epoch){vault.lock();return}
        events=items;welfare()
      }catch{form.querySelector('p').textContent='Could not open inbox. Check your passphrase.'}
    }
    return
  }
  const all=cases(),active=all.filter(r=>r.open)
  const options=['All','Alerts','Requests','High tier','Workload review','Sustained load','Missing survey','Follow-ups','Closed']
  const rows=all.filter(r=>(company==='All'||r.unit===company)&&({
    All:true,Alerts:active.includes(r),Requests:r.request&&!r.closed,'High tier':r.tier===2&&!r.closed,'Workload review':gap(r)&&!r.closed,
    'Sustained load':r.persistent&&!r.closed,'Missing survey':r.pss===null,'Follow-ups':!!r.status&&!r.closed,Closed:r.closed
  })[filter])
  const r=rows.find(v=>v.id===selected)||rows[0]
  selected=r?.id
  const select=(id,label,values,chosen)=>`<select id="${id}" aria-label="${label}">${values.map(v=>`<option value="${v}" ${chosen===v?'selected':''}>${v==='All'?'All '+label:v}</option>`).join('')}</select>`
  main.innerHTML=header('Welfare inbox',active.length+' open alerts · '+all.filter(r=>r.request&&!r.closed).length+' conversation requests',`<button id="protectInfo">${I('lock')} ${vault.enabled()?'Lock inbox':'Protect inbox'}</button>`)+`
    <div class="grid welfare"><section class="panel queue"><div class="actions">${select('filter','cases',options,filter)}${select('company','companies',['All',...units],company)}</div>
    <p>${rows.length} profiles · 30-day simulated trends</p><a class="skip" href="#detail">Skip to selected case</a><div class="list">
    ${rows.map(v=>`<button data-id="${v.id}" class="${v===r?'current':''}"><div><b>${v.id}</b><small>${v.unit} · ${escapeText(v.status||v.reason)}</small></div>${spark(v.trend)}<strong>${v.score}</strong></button>`).join('')||'<p>No matching cases.</p>'}</div></section>
    ${r?inspect(r):'<div class="panel pad">Try another filter.</div>'}</div>`
  $('#protectInfo').onclick=()=>{if(vault.enabled()){vault.lock();events=[];go(2)}else $('#settings').click()}
  if($('.current'))$('.list').scrollTop=Math.max(0,$('.current').offsetTop-$('.list').offsetTop-56)
  $('#filter').onchange=e=>{filter=e.target.value;welfare();$('#filter').focus({preventScroll:true})}
  $('#company').onchange=e=>{company=e.target.value;welfare();$('#company').focus({preventScroll:true})}
  document.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{
    const offset=$('.list').scrollTop;selected=b.dataset.id;welfare();$('.list').scrollTop=offset
    $('#detail').focus({preventScroll:true})
    if(innerWidth<800)$('#detail').scrollIntoView()
  })
  if(r)$('#log').onsubmit=async e=>{
    e.preventDefault();const b=e.target.querySelector('button');b.disabled=true
    const f=new FormData(e.target),token=epoch
    try{
      await record({id:r.id,step:f.get('step'),status:f.get('status')})
      if(token!==epoch||vault.locked())return
      welfare();toast('Action logged for '+r.id)
      $('#filter').focus({preventScroll:true})
    }
    catch{b.disabled=false;toast('Could not save action.')}
  }
}
function inspect(r){
  const top=r.shap.map((v,i)=>[data.fields[i],v]).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,4)
  const sign=v=>(v>0?'+':'')+v
  return `<section id="detail" tabindex="-1" aria-label="Selected welfare case" class="panel pad"><div class="row"><h2>${r.id}</h2><span class="tag">${r.unit}</span></div>
    <p>${r.status?escapeText(r.status)+' · ':''}${r.reason} · ${['Low','Moderate','High'][r.tier]} model tier</p>
    ${r.request?`<div class="result">Conversation requested · ${r.shared==null?'No new score shared. Model uses the original synthetic profile.':'Shared PSS-10 total '+r.shared+'/40'+(r.history.findLast(e=>e.request)?.sample?' (sample)':'')}</div>`:''}
    ${gap(r)?'<div class="notice">Heavy duty and a low survey total can coexist. Offer a private conversation without assuming why.</div>':''}
    <div class="row spaced"><h3>Model index · ${r.score}/100</h3><b>${sign(r.rise)} pts in 14 days</b></div>
    <div class="plot"><div><small>100</small><small>50</small><small>0</small></div>${spark(r.trend,true)}</div>
    <div class="row"><small>Day 1</small><small>14 days ago · ${r.trend[15]}</small><small>Today · ${r.score}</small></div>
    <p>30 simulated snapshots · ${r.split==='test'?'Held-out':'Training'} profile. Weekly hours moved from ${r.priorHours[15]} to ${r.hours} over 14 days.</p>
    <div class="${r.persistent?'notice':'result'}"><b>${r.persistent?'Sustained workload · Review rest time':'Workload history'}</b><br>Weekly duty exceeded 55 hours in ${r.heavyDays} of 14 daily snapshots. This flag uses duty hours alone.</div>
    <div class="facts">${[['Duty / week',r.hours+' h'],['Last leave',r.leave+' d ago'],['Denied leave',r.denied],['Hard posting',r.posting+' mo'],['Transfers / 3 yr',r.transfers],['Training / week',r.training+' h'],['Avg sleep',r.sleep+' h'],['Family apart',r.separation+' mo'],['PSS-10',r.pss??'Missing']].map(([k,v])=>`<div><small>${k}</small><b>${v}</b></div>`).join('')}</div>
    <h3>Why this prediction?</h3><p>Largest SHAP contributions to the high-tier model margin. Positive values push it up. ${r.pss===null?'Missing survey imputed at '+data.median+'.':''}</p>
    ${top.map(([k,v])=>`<div class="driver"><span>${k}</span><div><i style="width:${Math.abs(v/top[0][1])*50}%;${v>0?'left:50%;background:#bf7134':'right:50%'}"></i></div><b>${sign(+v.toFixed(2))}</b></div>`).join('')}
    <hr><h3>Support plan</h3><p>Suggested next step · ${action(r)}</p>
    <form id="log"><label>Welfare action<select name="step">${[...new Set([action(r),'Offer a private conversation','Review outstanding leave','Review duty rotation','Arrange family contact time','Schedule a follow-up'])].map(x=>'<option>'+x+'</option>').join('')}</select></label>
    <label>Status<select name="status">${['Planned','Outreach started','Closed'].map(s=>'<option '+(r.status===s?'selected':'')+'>'+s+'</option>').join('')}</select></label>
    <button class="primary">Log action</button></form>
    ${r.history.slice().reverse().map(e=>`<p>${new Date(e.at).toLocaleString()} · ${e.request?'Conversation requested':escapeText(e.step)+' · '+escapeText(e.status)}</p>`).join('')}</section>`
}
function audit(){
  const m=data.matrix,n=sum(m.flat()),correct=sum(m.map((r,i)=>r[i]))
  main.innerHTML=header('Evidence & limits','XGBoost · Synthetic evaluation · 192 training and 48 test profiles')+`
  <section class="panel pad public"><div class="eyebrow">Published evidence · Indian Army</div>
    <h2>12 military stations, 2,500 personnel</h2><p>The Army’s wellness campaign collected data from 2,500 personnel between August and December 2023. The Ministry of Defence also describes buddy support, counselling and leave measures.</p>
    <small>Source · Lok Sabha question 4199, 20 December 2024, pp. 1–2. These figures provide context only. The app has no access to those records.</small></section>
  <h2 class="spaced">Synthetic model results</h2>
  <section class="panel stats">${stat('chart','Accuracy',pct(correct/n))}${stat('shield','High-tier recall',m[2][2]+'/'+sum(m[2]))}${stat('users','High-tier precision',m[2][2]+'/'+sum(m.map(r=>r[2])))}${stat('audit','Macro F1',data.f1)}</section>
  <div class="grid"><section class="panel pad"><h2>Where the model missed</h2><p>Rows are generated labels. Columns are predictions.</p><table>
  <thead><tr><th>Actual</th><th>Low</th><th>Moderate</th><th>High</th></tr></thead><tbody>
  ${m.map((r,i)=>'<tr><th>'+['Low','Moderate','High'][i]+'</th>'+r.map((v,j)=>'<td class="'+(i===j?'correct':'')+'">'+v+'</td>').join('')+'</tr>').join('')}</tbody></table>
  <p>${sum(m[2])-m[2][2]} high-tier miss · ${m[0][2]+m[1][2]} high-tier false alarm. A direct support request always reaches the demo inbox.</p></section>
  <section class="panel pad"><h2>What the score means</h2><p>The index weights predicted classes at 0, 50 and 100. The model learns artificial labels derived from overlapping workload and survey features. Performance on real personnel is unknown.</p>
  <p>The 30-day paths and training hours are illustrative. The current index and signed SHAP values come from a local Python model, precomputed for the sample records and all 41 survey totals for one booth profile.</p></section></div>
  ${[
  ['How labels were made','The synthetic label combines duty hours (25%), time since leave (20%), denied leave (15%), hard posting (15%), sleep (12%), survey (8%) and night duty (5%), with noise. Percentiles 50 and 82 were set across all 240 profiles before splitting. The model sees the same inputs and posting patterns differ by company. This overlap and shared thresholds limit generalization.'],
  ['Missing surveys and trends',`${data.rows.filter(r=>r.pss===null).length} of 240 surveys are missing. The generator used 16 for those labels. The model uses the training median of ${data.median}. The 29 earlier points use simulated schedules with baseline survey values held fixed. Only the last point can change with a shared total. No future outcomes were measured.`],
  ['Alerts and review','Open requests, high model tier, a rise of 15 points or a low survey total (≤13) with over 55 duty hours prompt review. These are demonstration rules. The independent sustained load flag requires weekly duty above 55 hours in at least 10 of 14 daily snapshots. Never use a score to diagnose burnout or take disciplinary action.'],
  ['Privacy and access','All 240 profiles are synthetic. The commander interface and CSV use company totals. Sample data is bundled and accessible. Private results clear on leaving Check-in. Requests and actions clear on reload unless protected. Protected entries remain encrypted locally until reset or device data removal. Production requires authenticated roles, independent oversight, secure HRMS ingestion and a retention policy.'],
  ['Roster method','Leave is assigned against leave gaps. Night shifts then minimize squared distance to workload-adjusted targets under daily caps. Day shifts stay fixed. This company-level simulation assumes personnel are interchangeable. Coverage counts do not establish operational readiness.'],
  ['Signal quality','The 15-second camera check measures green intensity from a tracked forehead. The camera requires one face, at least 120 valid frames covering 13 seconds, 85% valid samples, no gaps above 450 ms and green intensity between 32 and 235. Motion spread over 2.2% on either axis or peak concentration at or below 32% withholds pulse. Eye closure describes sampled frames. The 10-second voice check requires at least 18 voiced windows and 12% voiced coverage. Unvoiced sound can include quiet speech or noise. Neither test establishes fatigue, HRV or psychological stress.'],
  ['Evidence and next steps','See the included demo guide for sources. Before field use, obtain independent ethics and security review, compare sensors against reference devices and evaluate prospective errors across settings. Track voluntary uptake, time to first offer of support and missed requests.']
  ].map(([k,v])=>'<details class="panel pad"><summary>'+k+'</summary><p>'+v+'</p></details>').join('')}`
}
document.addEventListener('visibilitychange',()=>{
  if(document.hidden){
    if(dialog.open)dialog.close()
    stop()
    if(vault.enabled()&&view===2){vault.lock();events=[];go(2)}
  }
})
window.addEventListener('pagehide',()=>{
  stop()
  if(vault.enabled()&&view===2){vault.lock();events=[];go(2)}
})
go(window.RosterExport?1:0)
if(window.RosterExport)$('#offline').textContent='Offline Android build'
else if('serviceWorker' in navigator)navigator.serviceWorker.register('./sw.js')
  .then(()=>navigator.serviceWorker.ready).then(()=>$('#offline').textContent='Available offline')
  .catch(()=>$('#offline').textContent='Offline cache unavailable')
