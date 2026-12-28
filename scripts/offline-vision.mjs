// Vendor MediaPipe Tasks Vision 1.5.0 with its telemetry transport removed.
import {readFileSync,writeFileSync} from 'node:fs'
const original=readFileSync('.build/node_modules/@mediapipe/tasks-vision/vision_bundle.mjs','utf8')
const a=original.indexOf('flush(t,e){if(this.error)e?.("net-send-failed")')
const b=original.indexOf('};class Sh',a)
if(a<0||b<a||!original.slice(a,b).includes('odml.pa.googleapis.com/v1/log'))throw Error('Review vendor version before bundling.')
const bundle=original.slice(0,a)+'flush(t){this.j=[];t?.()}'+original.slice(b)
if(bundle.includes('odml.pa.googleapis.com'))throw Error('Unexpected logging endpoint.')
writeFileSync('web/vendor/vision_bundle.mjs','// Sahayak modification: discard diagnostics locally. See scripts/offline-vision.mjs and vendor/LICENSE.\n'+bundle)
