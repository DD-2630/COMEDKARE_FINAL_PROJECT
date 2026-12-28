// Single-device demonstration. Anyone can submit, only a holder of the
// passphrase can read sealed entries. Does not protect against hostile app code.
const name='sahayak-inbox-v1'
const enc=new TextEncoder(),dec=new TextDecoder()
const bytes=n=>crypto.getRandomValues(new Uint8Array(n))
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b)))
const raw=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
const rsa={name:'RSA-OAEP',hash:'SHA-256'}
const read=()=>JSON.parse(localStorage.getItem(name)||'null')
export const enabled=()=>!!read()
let key=null
export const locked=()=>enabled()&&!key
export function lock(){key=null}
async function derive(pass,salt){
  const material=await crypto.subtle.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveKey'])
  return crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt,iterations:600000},material,
    {name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
async function seal(pub,entry){
  return b64(await crypto.subtle.encrypt(rsa,pub,enc.encode(JSON.stringify(entry))))
}
export async function setup(pass,entries){
  if(enabled()||pass.length<10)throw Error('Use at least 10 characters.')
  const salt=bytes(16),iv=bytes(12)
  const pair=await crypto.subtle.generateKey({...rsa,modulusLength:3072,publicExponent:new Uint8Array([1,0,1])},true,['encrypt','decrypt'])
  const wrapped=await crypto.subtle.encrypt({name:'AES-GCM',iv},await derive(pass,salt),await crypto.subtle.exportKey('pkcs8',pair.privateKey))
  const events=await Promise.all(entries.map(e=>seal(pair.publicKey,e)))
  localStorage.setItem(name,JSON.stringify({salt:b64(salt),iv:b64(iv),wrapped:b64(wrapped),pub:await crypto.subtle.exportKey('jwk',pair.publicKey),events}))
  lock()
}
export async function append(entry){
  if(!enabled())return
  const db=read()
  const pub=await crypto.subtle.importKey('jwk',db.pub,rsa,false,['encrypt'])
  const event=await seal(pub,entry)
  const latest=read()
  if(latest.wrapped!==db.wrapped)throw Error('Inbox changed.')
  latest.events.push(event)
  localStorage.setItem(name,JSON.stringify(latest))
}
export async function unlock(pass){
  const db=read()
  const secret=await crypto.subtle.decrypt({name:'AES-GCM',iv:raw(db.iv)},await derive(pass,raw(db.salt)),raw(db.wrapped))
  const privateKey=await crypto.subtle.importKey('pkcs8',secret,rsa,false,['decrypt'])
  const events=await Promise.all(db.events.map(async e=>JSON.parse(dec.decode(await crypto.subtle.decrypt(rsa,privateKey,raw(e))))))
  key=privateKey
  return events
}
export function erase(){
  if(locked())throw Error('Unlock welfare first.')
  localStorage.removeItem(name)
  lock()
}
