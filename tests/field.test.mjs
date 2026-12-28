import test from 'node:test'
import assert from 'node:assert/strict'
import data from '../web/sample.json' with { type:'json' }
import {baseline,companies,totals,optimize,sum,score,gap,trajectory,workloadCSV,parseWorkload,caseState,coverage} from '../web/engine.mjs'
import {pulse,voice,sample,pitch} from '../web/signal.mjs'
import {cards} from '../web/cards.mjs'
import {verifyCard} from '../web/field.mjs'
test('issued demo card must match the selected number and profile',async()=>{
  assert.equal(await verifyCard(cards[0],'DEMO-042',data.profile),true)
  assert.equal(await verifyCard(cards[1],'DEMO-085',data.profile),false)
  assert.equal(await verifyCard(cards[0],'DEMO-085',data.profile),false)
  const changed={...cards[0],body:cards[0].body.replace('042','085')}
  assert.equal(await verifyCard(changed,'DEMO-085',data.profile),false)
})
const groups=companies(data.rows),base=baseline(groups)
test('only expected company aggregates are accepted for roster planning',()=>{
  const csv=workloadCSV(groups)
  assert.equal(workloadCSV(parseWorkload(csv)),csv)
  for(const bad of ['CAPF-1234','Alpha,personal','=A1'])assert.throws(()=>parseWorkload(csv.replace('Alpha',bad)))
  assert.throws(()=>parseWorkload(csv.replace('60','1')))
})
test('questionnaire requires ten valid responses and reverses the four positive items',()=>{
  assert.equal(score([0,0,0,4,4,0,4,4,0,0]),0)
  assert.equal(score([4,4,4,0,0,4,0,0,4,4]),40)
  for(const bad of [[],Array(10),Array(10).fill(5),Array(10).fill(null)])assert.throws(()=>score(bad))
})
test('sample case, contributions and 41 counterfactual totals exist',()=>{
  assert.equal(new Set(data.rows.map(r=>r.id)).size,240)
  const row=data.rows.find(r=>r.id===data.profile)
  assert.ok(gap(row));assert.ok(!gap({...row,pss:null}))
  assert.equal(data.variants.length,41)
  for(const r of [...data.rows,...data.variants]){
    assert.equal(r.shap.length,9)
    assert.ok(r.shap.every(Number.isFinite))
    assert.ok(r.shap.some(v=>v!==0))
    const series=trajectory({...row,...r});assert.equal(series.length,30);assert.equal(series.at(-1),r.score)
  }
  assert.equal(data.rows.filter(r=>r.split==='test').length,48)
  assert.equal(data.rows.filter(r=>r.pss===null).length,37)
  assert.equal(sum(data.matrix.flat()),48)
})
test('a shared total changes only the endpoint and never changes workload flags',()=>{
  const row=data.rows.find(r=>r.id===data.profile)
  const model=events=>caseState(row,events,data.variants)
  const before=model([])
  assert.equal(before.heavyDays,14)
  for(let total=0;total<=40;total++){
    const next=model([{request:true,total}])
    assert.equal(next.pss,total)
    assert.equal(next.score,data.variants[total].score)
    assert.deepEqual(next.trend.slice(0,29),before.trend.slice(0,29))
    assert.equal(next.rise,next.score-row.priorScores[15])
    assert.equal(next.persistent,before.persistent)
  }
  assert.equal(model([{request:true,total:null}]).score,row.score)
  const history=[{request:true,total:40},{status:'Outreach started'},{status:'Closed'}]
  assert.ok(!model(history).open)
  assert.ok(model([...history,{request:true,total:null}]).open)
})
test('independent ledger rejects changes to coverage, locks and capacity',()=>{
  const plan=optimize(base,groups)
  const proof=coverage(base,plan,groups)
  assert.deepEqual(proof.before,{day:769,night:390,leave:139,hours:9272})
  assert.deepEqual(proof.before,proof.after)
  assert.ok(proof.valid)
  assert.ok(!coverage(base,plan,groups,{locked:['Charlie']}).valid)
  assert.ok(!coverage(base,plan,groups,{cap:10}).valid)
  assert.ok(!coverage(base,plan,groups.map(g=>({...g,count:20}))).valid)
  plan[0][0].leave++;plan[1][0].leave--
  assert.ok(!coverage(base,plan,groups).valid)
})
test('locked companies, caps, change bounds, leave and duty conservation across 448 scenarios',()=>{
  let feasible=0
  for(let mask=0;mask<16;mask++)for(let cap=13;cap<=25;cap+=2)for(let move=0;move<=12;move+=4){
    const locked=groups.filter((g,i)=>mask&(1<<i)).map(g=>g.name)
    const week=optimize(base,groups,{locked,cap,move})
    if(!week)continue
    feasible++
    assert.ok(coverage(base,week,groups,{locked,cap,move}).valid)
    week.forEach((d,i)=>{
      for(const k of ['leave','day','night'])assert.equal(sum(d.map(r=>r[k])),sum(base[i].map(r=>r[k])))
      d.forEach((r,j)=>{
        const prev=base[i][j]
        assert.equal(prev.day,r.day)
        assert.ok(sum(Object.values(r))<=groups[j].count)
        assert.ok(r.night<=cap && Math.abs(r.night-prev.night)<=move)
        assert.ok(Math.abs(r.leave-prev.leave)<=3)
        if(locked.includes(groups[j].name))assert.deepEqual(prev,r)
      })
    })
  }
  assert.ok(feasible>0)
  assert.equal(optimize(base,groups,{cap:10}),null)
  assert.equal(optimize(base,groups,{locked:['Charlie']}),null)
  assert.equal(totals(optimize(base,groups))[2].night,117)
})
test('pulse accepts a clean periodic signal, rejects motion and missing or flat signals',()=>{
  assert.equal(sample('camera').bpm,72)
  const frames=Array.from({length:360},(_,i)=>({t:i/24,x:.5,y:.4,ear:.3,g:80,valid:true}))
  assert.ok(pulse(frames).error)
  assert.ok(pulse(frames.map((f,i)=>({...f,y:i%2}))).error)
  assert.ok(pulse([]).error)
})
test('microphone rejects silence and recovers synthetic pitch',()=>{
  assert.ok(voice([]).error)
  assert.equal(pitch(new Float32Array(2048),48000).hz,0)
  const wave=Float32Array.from({length:2048},(_,i)=>.15*Math.sin(2*Math.PI*i*185/48000))
  assert.ok(Math.abs(pitch(wave,48000).hz-185)<1)
})
