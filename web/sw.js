const cache='sahayak-v7'
const files=['./','index.html','app.mjs','app.webmanifest','style.css','engine.mjs','icons.mjs','field.mjs','cards.mjs','field.css','briefing.jpg','insignia.svg','signal.mjs','vault.mjs','sample.json','icon-192.png','icon-512.png','vendor/inter.woff2','vendor/manrope.woff2','vendor/vision_bundle.mjs','vendor/vision_wasm_internal.js','vendor/vision_wasm_internal.wasm','vendor/face_landmarker.task']
self.oninstall=e=>e.waitUntil(caches.open(cache).then(c=>c.addAll(files)).then(()=>self.skipWaiting()))
self.onactivate=e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('sahayak-')&&k!==cache).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))
self.onfetch=e=>{
  if(e.request.method==='GET'&&new URL(e.request.url).origin===location.origin)
    e.respondWith(caches.open(cache).then(async c=>(await c.match(e.request))||fetch(e.request)))
}
