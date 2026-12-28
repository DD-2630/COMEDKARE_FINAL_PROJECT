export const units = ['Alpha','Bravo','Charlie','Delta']
export const sum = a => a.reduce((s,v)=>s+v,0)
export const mean = a => sum(a)/a.length
const hrHeader='company,personnel,weekly_hours,days_since_leave,training_hours'
export function workloadCSV(groups){
  return [hrHeader,...groups.map(g=>[g.name,g.count,g.hours,g.gap,g.training].join(','))].join('\n')
}
export function parseWorkload(text){
  const rows=text.trim().split(/\r?\n/)
  if(rows.length!==5||rows.shift()!==hrHeader)throw Error('Keep the template header and exactly four company rows.')
  return rows.map((row,i)=>{
    const fields=row.split(',').map(v=>v.trim())
    const [name,...values]=fields
    const [count,hours,gap,training]=values.map(Number)
    if(name!==units[i]||fields.length!==5||!values.every(v=>/^\d{1,3}(\.\d{1,2})?$/.test(v))||count!==60||
        hours<1||hours>80||gap>365||!Number.isInteger(gap)||training>Math.min(hours,10)){
      throw Error('Check '+units[i]+'. Use 60 people, 1–80 duty hours, 0–365 whole days and 0–10 training hours within duty.')
    }
    return {name,count,hours,gap,training}
  })
}
export function score(answers) {
  if(answers.length!==10 || Array.from(answers).some(x=>!Number.isInteger(x)||x<0||x>4)) throw Error('Answer all ten questions.')
  return sum(answers.map((v,i)=>[3,4,6,7].includes(i)?4-v:v))
}
export function companies(rows) {
  return units.map(name=>{
    const group=rows.filter(r=>r.unit===name)
    const avg=k=>mean(group.map(r=>r[k]))
    return {name,count:group.length,hours:+avg('hours').toFixed(1),gap:Math.round(avg('leave')),
      over:group.filter(r=>r.hours>55).length, training:+avg('training').toFixed(1)}
  })
}
// Illustrative upcoming week. One duty block is 8 person-hours. A leave slot is one person-day.
export function baseline(groups) {
  return Array.from({length:7},(_,d)=>groups.map((g,i)=>({
    day:[29,28,26,27][i]+(d+i)%3-1,
    night:[8,14,23,11][i]+(d*3+i)%5-2,
    leave:[7,5,2,6][i]+(d+i)%3-1
  })))
}
export function totals(week) {
  return units.map((name,i)=>{
    const count=k=>sum(week.map(day=>day[i][k]))
    return {name,night:count('night'),leave:count('leave'),hours:8*(count('night')+count('day'))}
  })
}
// For a separable convex cost, the cheapest available marginal unit is optimal
// for this stage. First allocate relief, then nights under residual capacity.
function allocate(total,lower,upper,target) {
  const x=lower.slice()
  if(sum(x)>total || x.some((v,i)=>v>upper[i])) return null
  for(let n=sum(x);n<total;n++) {
    let best=-1, cost=Infinity
    for(let i=0;i<x.length;i++) {
      const delta=2*(x[i]-target[i])+1
      if(x[i]<upper[i] && delta<cost) {best=i;cost=delta}
    }
    if(best<0) return null
    x[best]++
  }
  return x
}
export function optimize(week,groups,{locked=[],cap=19,move=6}={}) {
  const result=[]
  for(const day of week) {
    const n=sum(day.map(g=>g.night)), l=sum(day.map(g=>g.leave))
    const fixed=i=>locked.includes(groups[i].name)
    const leave=allocate(l,day.map((g,i)=>fixed(i)?g.leave:Math.max(1,g.leave-3)),
      day.map((g,i)=>fixed(i)?g.leave:Math.min(10,g.leave+3,groups[i].count-g.day-Math.max(1,g.night-move))),
      groups.map(g=>l*(g.gap+1)/sum(groups.map(x=>x.gap+1))))
    if(!leave) return null
    const nights=allocate(n,day.map((g,i)=>fixed(i)?g.night:Math.max(1,g.night-move)),
      day.map((g,i)=>Math.min(cap,groups[i].count-g.day-leave[i],g.night+(fixed(i)?0:move))),
      groups.map(g=>n/groups.length-(g.hours-mean(groups.map(x=>x.hours)))/5))
    if(!nights) return null
    result.push(day.map((g,i)=>({day:g.day,night:nights[i],leave:leave[i]})))
  }
  return result
}
// Check the output independently of the allocation algorithm. The same daily
// ledger feeds both the on-screen arithmetic and the decision to show a plan.
export function coverage(original,proposal,groups,{locked=[],cap=19,move=6}={}) {
  const count=day=>Object.fromEntries(['day','night','leave'].map(k=>[k,sum(day.map(g=>g[k]))]))
  const daily=original.map((day,d)=>{
    const before=count(day),after=count(proposal[d])
    const valid=Object.keys(before).every(k=>before[k]===after[k]) &&
      proposal[d].every((g,i)=>{
        const prev=day[i],fixed=locked.includes(groups[i].name)
        return [g.day,g.night,g.leave].every(x=>Number.isInteger(x)&&x>=0) &&
          g.day===prev.day && g.night<=cap && Math.abs(g.night-prev.night)<=(fixed?0:move) &&
          Math.abs(g.leave-prev.leave)<=(fixed?0:3) && g.day+g.night+g.leave<=groups[i].count
      })
    return {before,after,valid}
  })
  const summarize=side=>{
    const total=k=>sum(daily.map(pair=>pair[side][k]))
    const day=total('day'),night=total('night')
    return {day,night,leave:total('leave'),hours:8*(day+night)}
  }
  return {daily,before:summarize('before'),after:summarize('after'),
    valid:daily.length===7&&proposal.length===7&&daily.every(d=>d.valid)}
}
export function trajectory(r) {
  return [...r.priorScores,r.score]
}
export const gap=r=>r.pss!==null && r.pss<=13 && r.hours>55
export function caseState(raw,history,variants){
  const req=history.findLast(e=>e.request)
  const current=history.at(-1)
  const r={...raw,history,request:!!req,shared:req?.total}
  if(req?.total!=null)Object.assign(r,variants[req.total],{pss:req.total})
  r.trend=trajectory(r)
  r.rise=r.score-r.trend[15]
  r.heavyDays=[...raw.priorHours,raw.hours].slice(-14).filter(v=>v>55).length
  r.persistent=r.heavyDays>=10
  r.status=current?.status||''
  r.closed=r.status==='Closed'
  r.reason=r.request?'Conversation requested':r.tier===2?'High model tier':r.rise>=15?'Rising trend':
    gap(r)?'Workload review':r.persistent?'Sustained load':'Routine'
  r.open=!r.closed&&(r.reason!=='Routine'||!!r.status)
  r.rank=(r.closed?-500:0)+(r.request?300:0)+r.score+(r.rise>=15?25:0)
  return r
}
export function action(r) {
  if(r.request) return 'Offer a private conversation'
  if(r.leave>120||r.denied>=2) return 'Review outstanding leave'
  if(r.hours>55||r.night>.4||r.persistent) return 'Review duty rotation'
  if(r.separation>8) return 'Arrange family contact time'
  return 'Offer a routine check-in'
}
