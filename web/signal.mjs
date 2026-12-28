import {mean,sum} from './engine.mjs'
const spread=a=>{const m=mean(a);return Math.sqrt(mean(a.map(x=>(x-m)**2)))}
export function eye(points,w,h) {
  const dist=(i,j)=>Math.hypot((points[i].x-points[j].x)*w,(points[i].y-points[j].y)*h)
  const ear=(a,b,c,d,e,f)=>(dist(b,f)+dist(c,e))/(2*dist(a,d))
  return (ear(33,160,158,133,153,144)+ear(362,385,387,263,373,380))/2
}
// Evaluate the band-limited Fourier spectrum directly at actual capture
// timestamps. A regular FFT grid would assume constant camera frame spacing.
export function pulse(frames) {
  const a=frames.filter(f=>f.valid)
  if(a.length<120||a.length<.85*frames.length||a.at(-1).t-a[0].t<13||
     a.some((f,i)=>i && f.t-a[i-1].t>.45)) return {error:'Too few clear frames. Face the light and hold still.'}
  const nod=spread(a.map(f=>f.y))*100
  if(nod>2.2||spread(a.map(f=>f.x))>.022) return {error:'Movement was too high. Rest the phone on a stand.'}
  let closed=0,blinks=0,start=null
  const open=a.map(f=>f.ear).sort((a,b)=>a-b)[Math.floor(a.length*.8)]
  if(open<.14) return {error:'Eyes not clearly visible. Improve the lighting.'}
  for(const f of a) {
    if(f.ear<open*.56){closed++; start??=f.t}
    else if(start!==null) {if(f.t-start>=.05 && f.t-start<.55) blinks++;start=null}
  }
  const metrics={blinks,closure:Math.round(100*closed/a.length),nod:+nod.toFixed(2),frames:a.length}
  const values=a.map(f=>f.g-mean(a.filter(p=>Math.abs(p.t-f.t)<.55).map(p=>p.g)))
  const y=values.map((v,i)=>v*(.5-.5*Math.cos(2*Math.PI*i/(a.length-1))))
  const bins=[]
  for(let bpm=42;bpm<=180;bpm++){
    let re=0,im=0
    for(let i=0;i<a.length;i++){
      const angle=2*Math.PI*bpm*a[i].t/60
      re+=y[i]*Math.cos(angle);im+=y[i]*Math.sin(angle)
    }
    bins.push({bpm,p:re*re+im*im})
  }
  const best=bins.reduce((a,b)=>a.p>b.p?a:b)
  const share=sum(bins.filter(b=>Math.abs(b.bpm-best.bpm)<=5).map(b=>b.p))/sum(bins.map(b=>b.p))
  if(!(share>.32)||spread(values)<.015||spread(values)>4||best.bpm===42||best.bpm===180)
    return {...metrics,error:'No stable pulse peak. Retry in steady, even light.'}
  return {...metrics,bpm:best.bpm}
}
export function pitch(samples,rate) {
  const rms=Math.sqrt(mean(samples.map(x=>x*x)))
  if(rms<.009) return {rms,hz:0}
  let peak=.57, hz=0, prev=1, rising=false
  for(let lag=Math.floor(rate/420);lag<=Math.ceil(rate/70);lag++){
    let xy=0,xx=0,yy=0
    for(let i=0;i<samples.length-lag;i+=3){
      const x=samples[i],y=samples[i+lag]
      xy+=x*y;xx+=x*x;yy+=y*y
    }
    const corr=xy/Math.sqrt(xx*yy)
    if(corr>prev) rising=true
    else if(rising && prev>peak){peak=prev;hz=rate/(lag-1);break}
    else rising=false
    prev=corr
  }
  return {rms,hz}
}
export function voice(frames){
  const voiced=frames.filter(f=>f.hz)
  if(voiced.length<18||voiced.length<frames.length*.12) return {error:'Too little voiced sound. Try speaking closer to the microphone.'}
  return {variation:+spread(voiced.map(f=>f.hz)).toFixed(1), voiced:Math.round(100*voiced.length/frames.length),
    energy:Math.round(20*Math.log10(mean(voiced.map(f=>f.rms))))}
}
export function sample(type){
  if(type==='voice') return voice(Array.from({length:200},(_,i)=>({hz:i%7<5?154+23*Math.sin(i):0,rms:.06})))
  return pulse(Array.from({length:360},(_,i)=>({valid:true,t:i/24,x:.5,y:.48+.003*Math.sin(i/20),g:105+.24*Math.sin(i*2*Math.PI*1.2/24),ear:i%96<4?.06:.28})))
}
export function capture(type,video,canvas,progress,finish){
  const camera=type==='camera', duration=camera?15:10
  const ctx=canvas.getContext('2d')
  let stream,context,detector,timer,raf,stopped=false,frames=[]
  const stop=()=>{
    stopped=true;cancelAnimationFrame(raf);clearTimeout(timer)
    stream?.getTracks().forEach(t=>t.stop())
    if(video) video.srcObject=null
    if(context && context.state!=='closed') context.close().catch(()=>{})
    try{detector?.close()}catch{/* A failed detector may already be disposed. */}
    detector=null;frames=[]
  }
  function end(result){if(stopped)return;stop();finish(result)}
  function fail(e){
    end({error:e.name==='NotAllowedError'?'Permission declined. You can skip this check.':'Sensor unavailable. Use a supported device, localhost or the APK, or try the sample.'})
  }
  function graph(values,bars=false){
    ctx.clearRect(0,0,canvas.width,canvas.height)
    ctx.strokeStyle='#dbeba4';ctx.lineWidth=3;ctx.beginPath()
    const m=mean(values),scale=35/Math.max(.1,spread(values))
    values.forEach((v,i)=>{
      const x=i*canvas.width/values.length
      if(bars)ctx.moveTo(x,canvas.height)
      ctx.lineTo(x,bars?canvas.height*(1-v/255):canvas.height/2+(v-m)*scale)
    })
    ctx.stroke()
  }
  async function run(){
    timer=setTimeout(()=>end({error:'Setup timed out. Retry or use the sample.'}),35000)
    if(!camera){context=new AudioContext();await context.resume()}
    if(stopped)return
    stream=await navigator.mediaDevices.getUserMedia(camera?{video:{facingMode:'user',width:{ideal:640},height:{ideal:480}}}:{audio:true})
    if(stopped){stop();return}
    stream.getTracks().forEach(track=>track.addEventListener('ended',()=>{
      end({error:'The sensor disconnected. Reconnect it or try the sample.'})
    },{once:true}))
    let read
    if(camera){
      video.srcObject=stream
      await video.play()
      const {FaceLandmarker}=await import('./vendor/vision_bundle.mjs')
      if(stopped)return
      const file=s=>new URL('./vendor/'+s,import.meta.url).href
      detector=await FaceLandmarker.createFromOptions({
        wasmLoaderPath:file('vision_wasm_internal.js'),wasmBinaryPath:file('vision_wasm_internal.wasm')
      },{baseOptions:{modelAssetPath:file('face_landmarker.task'),delegate:'CPU'},runningMode:'VIDEO',numFaces:2})
      if(stopped){stop();return}
      const crop=document.createElement('canvas')
      crop.width=32;crop.height=12
      const pixels=crop.getContext('2d',{willReadFrequently:true})
      read=(now,t)=>{
        const faces=detector.detectForVideo(video,now).faceLandmarks
        if(faces.length!==1)return {t,valid:false}
        const p=faces[0],w=video.videoWidth,h=video.videoHeight
        const width=Math.abs(p[454].x-p[234].x)*.33
        const height=(p[9].y-p[10].y)*.45
        const x=(p[10].x+p[9].x)/2,y=(p[10].y+p[9].y)/2
        if(width<.06||height<.01||y<height||x<width||x>1-width)return {t,valid:false}
        pixels.drawImage(video,(x-width/2)*w,(y-height/2)*h,width*w,height*h,0,0,32,12)
        const data=pixels.getImageData(0,0,32,12).data
        let g=0
        for(let k=1;k<data.length;k+=4)g+=data[k]
        g/=384
        return {t,g,x,y:p[1].y,ear:eye(p,w,h),valid:g>32&&g<235}
      }
    } else {
      const analyzer=context.createAnalyser()
      analyzer.fftSize=2048
      context.createMediaStreamSource(stream).connect(analyzer)
      const samples=new Float32Array(2048),bins=new Uint8Array(1024)
      read=()=>{
        analyzer.getFloatTimeDomainData(samples);analyzer.getByteFrequencyData(bins)
        graph(Array.from(bins.slice(0,128)),true)
        return pitch(samples,context.sampleRate)
      }
    }
    const start=performance.now()
    let last=-100,videoTime=-1
    clearTimeout(timer)
    timer=setTimeout(()=>{
      try{end(camera?pulse(frames):voice(frames))}catch(e){fail(e)}
    },duration*1000)
    function tick(now){
      if(stopped)return
      try {
        const t=Math.max(0,(now-start)/1000)
        if(now-last>=(camera?30:44)&&(!camera||video.currentTime!==videoTime)){
          if(camera)videoTime=video.currentTime
          last=now
          const frame=read(now,t)
          frames.push(frame)
          if(camera)graph(frames.slice(-100).filter(f=>f.valid).map(f=>f.g))
          progress(Math.max(0,Math.ceil(duration-t)),camera&&!frame.valid)
        }
        raf=requestAnimationFrame(tick)
      }catch(e){fail(e)}
    }
    raf=requestAnimationFrame(tick)
  }
  run().catch(fail)
  return stop
}
