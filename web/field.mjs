import {issuer,cards} from './cards.mjs'
import {icon as I} from './icons.mjs'
const $=s=>document.querySelector(s)
export async function verifyCard(card,serial,token){
  const key=await crypto.subtle.importKey('jwk',issuer,{name:'ECDSA',namedCurve:'P-256'},false,['verify'])
  const valid=await crypto.subtle.verify({name:'ECDSA',hash:'SHA-256'},key,Uint8Array.from(atob(card.signature),c=>c.charCodeAt(0)),new TextEncoder().encode(card.body))
  if(!valid)return false
  const claims=JSON.parse(card.body)
  return claims.purpose==='SAHAYAK AI rehearsal'&&claims.serial===serial&&claims.profile===token
}
export function verifyDialog(modal,token){
  modal('Service record check',`<div class="notice">Fictional cards only. Never enter a real service number.</div>
    <p>A number finds a record. Can this signed sample card link it to the active profile?</p>
    <form id="verify"><label>Sample roster number<select id="serial"><option>DEMO-042</option><option>DEMO-085</option></select></label>
    <label>Presented card<select id="card"><option value="0">Bravo · DEMO-042</option><option value="1">Alpha · DEMO-085</option></select></label>
    <p>Active profile · ${token}</p><button class="primary">Check signature and match</button><div role="status" id="match"></div></form>
    <details class="spaced"><summary>How a unit would verify a jawan</summary><p>An authorised enrolment officer checks the person against an official ID and the unit register. The unit binds a passkey to the verified account. A fresh sign-in challenge checks possession and user verification. Lost credentials require revocation and supervised recovery.</p>
    <p>This demo verifies signed fictional records only. A copy of a card cannot prove who holds it. No Army system is connected.</p></details>`)
  const form=$('#verify'),out=$('#match')
  let version=0
  form.onchange=()=>{version++;out.textContent='';out.className=''}
  form.onsubmit=async e=>{
    e.preventDefault()
    const seq=++version
    try{
      const valid=await verifyCard(cards[+$('#card').value],$('#serial').value,token)
      if(seq!==version)return
      out.className=valid?'result':'notice'
      out.textContent=valid?'Signed sample matches this profile. The person holding the card is still unverified.':'Mismatch. The card, number and active profile must all match.'
    }catch{out.textContent='Verification unavailable. No match confirmed.'}
  }
}
export function setupTheme(){
  const btn=$('#mode')
  const paint=theme=>{
    document.documentElement.dataset.theme=theme
    const dark=theme==='dark'
    btn.innerHTML=I(dark?'sun':'moon')
    btn.title='Switch to '+(dark?'light':'dark')+' mode'
    btn.setAttribute('aria-label',btn.title)
    $('meta[name=theme-color]').content=dark?'#141c19':'#f7f7f1'
  }
  paint(localStorage.getItem('appearance')||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'))
  btn.onclick=()=>{const next=document.documentElement.dataset.theme==='dark'?'light':'dark';paint(next);localStorage.setItem('appearance',next)}
}
export function intro(){
  const el=$('#intro')
  const done=()=>{el.hidden=true;el.classList.remove('show')}
  if(matchMedia('(prefers-reduced-motion: reduce)').matches){done();return}
  el.hidden=false;el.classList.add('show')
  const timer=setTimeout(done,2000)
  el.onclick=()=>{clearTimeout(timer);done()}
}
export const roles=[
  ['Jawan','You’ve just finished a night shift.','Try a short activity or request a conversation. Choose what to share.','Open private check-in',1],
  ['Welfare officer','Someone has asked to talk.','On the same device, open Requests. Review the workload and log an offer of support.','Review requests',2],
  ['Commander','Charlie has 159 night shifts.','Find room for more leave. Keep the same number of patrol hours each day.','Review roster',0],
  ['Jury','Challenge the evidence.','Compare published Army figures with the synthetic model evaluation. Find the missed high-tier case.','See the evidence',3]
]
export function roleGuide(modal,go,index){
  let i=index
  modal('Choose your role','<div id="roleSwipe" tabindex="0" aria-label="Role cards. Swipe or press left and right arrows."></div><div class="row coach"><button id="backCard" aria-label="Previous role">←</button><span></span><button id="nextCard" aria-label="Next role">→</button></div>')
  const el=$('#roleSwipe')
  const show=()=>{
    const [name,task,desc,cta,view]=roles[i]
    el.innerHTML=`<article aria-live="polite"><div class="eyebrow">${name}</div><h2>${task}</h2><p>${desc}</p><button id="choose" class="gold">${cta} ${I('arrow')}</button></article>`
    $('.coach span').textContent='Swipe · '+(i+1)+' of 4'
    $('#choose').onclick=()=>go(view)
  }
  const move=d=>{i=(i+d+4)%4;show()}
  $('#nextCard').onclick=()=>move(1);$('#backCard').onclick=()=>move(-1)
  el.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();move(e.key==='ArrowLeft'?-1:1);el.focus()}}
  let start
  el.onpointerdown=e=>{start=[e.clientX,e.clientY]}
  // Claim horizontal flicks so the browser doesn't swallow the following tap
  // as a stop-scroll gesture. Let the dialog retain vertical scrolling.
  el.addEventListener('touchmove',e=>{
    if(!start||!e.cancelable||e.touches.length!==1)return
    const t=e.touches[0]
    if(Math.abs(t.clientX-start[0])>Math.abs(t.clientY-start[1]))e.preventDefault()
  },{passive:false})
  el.onpointercancel=()=>{start=null}
  el.onpointerup=e=>{
    if(start&&Math.abs(e.clientX-start[0])>48&&Math.abs(e.clientY-start[1])<60)move(e.clientX<start[0]?1:-1)
    start=null
  }
  show();el.focus()
}
export const games={
  colour:['Colour focus','8 rounds','Read the ink colour, ignoring the word.'],
  memory:['Signal memory','3 rounds','Watch the numbered lights and repeat their order.'],
  breath:['Breathing break','30 sec','Follow the expanding ring at a comfortable pace. Stop whenever you wish.']
}
export function drill(k,modal,finish){
  let id=0,alive=true
  const wait=(fn,ms)=>{id=setTimeout(()=>{if(alive)fn()},ms)}
  const stop=()=>{alive=false;clearTimeout(id)}
  const done=value=>{stop();finish(value)}
  const [name,,hint]=games[k]
  modal(name,`<p>${hint}</p><div id="game"></div><p id="gameStatus" aria-live="polite"></p>`)
  const g=$('#game'),s=$('#gameStatus')
  if(k==='colour'){
    const labels=['Blue','Orange','Green','Purple']
    let q=0,right=0,ink,started
    const times=[]
    g.innerHTML='<div id="cue"></div><div class="choices">'+labels.map((l,i)=>'<button data-ink="'+i+'">'+l+'</button>').join('')+'</div>'
    const next=()=>{
      ink=Math.floor(Math.random()*4)
      const word=(ink+1+Math.floor(Math.random()*3))%4
      $('#cue').className='ink'+ink;$('#cue').textContent=labels[word]
      s.textContent='Round '+(q+1)+' of 8'
      started=performance.now()
    }
    g.querySelectorAll('button').forEach(b=>b.onclick=()=>{
      if(!alive)return
      times.push(Math.round(performance.now()-started))
      if(+b.dataset.ink===ink)right++
      if(++q===8)done({right,total:8,times})
      else next()
    })
    next()
  }else if(k==='memory'){
    let round=0,step=0,correct=0,sequence=[],listening=false
    g.innerHTML='<div class="choices pads">'+[1,2,3,4].map(n=>'<button data-pad="'+n+'">'+n+'</button>').join('')+'</div>'
    const keys=[...g.querySelectorAll('button')]
    function play(){
      step=0;listening=false
      sequence=Array.from({length:round+3},()=>Math.floor(Math.random()*4))
      s.textContent='Watch · Round '+(round+1)+' of 3'
      keys.forEach(b=>b.disabled=true)
      function light(i){
        if(i===sequence.length){
          listening=true;keys.forEach(b=>b.disabled=false)
          s.textContent='Your turn · Repeat '+sequence.length+' signals'
          return
        }
        const key=keys[sequence[i]]
        key.classList.add('lit')
        wait(()=>{key.classList.remove('lit');wait(()=>light(i+1),180)},510)
      }
      wait(()=>light(0),550)
    }
    keys.forEach((key,i)=>key.onclick=()=>{
      if(!listening)return
      const hit=i===sequence[step++]
      if(hit&&step<sequence.length){s.textContent='Correct · '+step+' of '+sequence.length;return}
      listening=false
      if(hit)correct++
      s.textContent=hit?'Sequence complete':'Different sequence · '+sequence.map(i=>i+1).join(' ')
      wait(()=>{if(++round===3)done({right:correct,total:3});else play()},850)
    })
    play()
  }else{
    g.innerHTML='<div class="breathe"><div></div><strong></strong></div>'
    const start=performance.now()
    function loop(){
      const t=(performance.now()-start)/1000
      if(t>=30){done({cycles:3});return}
      g.querySelector('strong').textContent=t%10<4?'Breathe in':'Breathe out'
      s.textContent=Math.ceil(30-t)+' seconds left'
      wait(loop,150)
    }
    loop()
  }
  return stop
}
export function timesChart(times){
  const max=Math.max(1,...times)
  return `<div class="attempts" aria-label="Response time in milliseconds">${times.map((v,i)=>`<div><small>${v}</small><i style="height:${Math.round(62*v/max)}px"></i><small>${i+1}</small></div>`).join('')}</div><small>Milliseconds per round · Lower is faster</small>`
}
