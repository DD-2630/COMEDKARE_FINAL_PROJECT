// Explicitly launched helper. Serves only the signed demo APK for ten minutes.
import {createServer} from 'node:http'
import {readFileSync} from 'node:fs'
import {networkInterfaces} from 'node:os'
import {randomBytes,createHash} from 'node:crypto'
import {createRequire} from 'node:module'
import {dirname,join} from 'node:path'
const require=createRequire(import.meta.url)
const apk=readFileSync(new URL('../dist/Sahayak.apk',import.meta.url))
const path='/'+randomBytes(12).toString('hex')+'/Sahayak.apk'
const addresses=Object.values(networkInterfaces()).flat().filter(a=>a.family==='IPv4'&&!a.internal&&/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(a.address))
const ip=process.argv.includes('--test')?'127.0.0.1':addresses.find(a=>a.address.startsWith('192.168.'))?.address||addresses[0]?.address
if(!ip)throw Error('Connect to a private Wi-Fi or phone hotspot, or copy dist/Sahayak.apk by USB.')
const server=createServer((req,res)=>{
  if(!['GET','HEAD'].includes(req.method)||req.url!==path)return res.writeHead(404).end()
  res.writeHead(200,{'Content-Type':'application/vnd.android.package-archive','Content-Length':apk.length,'Content-Disposition':'attachment; filename="Sahayak.apk"','Cache-Control':'no-store'})
  res.end(req.method==='HEAD'?undefined:apk)
})
server.listen(0,ip,async()=>{
  const url='http://'+ip+':'+server.address().port+path
  console.log('On your own trusted Wi-Fi, scan or open this link on Android within 10 minutes.\n'+url)
  try{
    const qr=require(join(dirname(process.execPath),'node_modules/npm/node_modules/qrcode-terminal'))
    qr.generate(url,{small:true})
  }catch{console.log('QR unavailable. Use the address above.')}
  console.log('APK SHA-256',createHash('sha256').update(apk).digest('hex'))
  if(process.argv.includes('--test')){
    const result=await fetch(url)
    if(!apk.equals(Buffer.from(await result.arrayBuffer()))||(await fetch(new URL('/sample.json',url))).status!==404)
      throw Error('Transfer verification failed')
    console.log('Local transfer verified')
    server.close()
  }else{
    console.log('Press Ctrl+C to stop sharing sooner.')
    setTimeout(()=>server.close(),600000).unref()
  }
})
