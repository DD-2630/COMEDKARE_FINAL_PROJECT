// Issue fictional exercise cards once. Only public verification material ships.
import {writeFileSync} from 'node:fs'
const algorithm={name:'ECDSA',namedCurve:'P-256'}
const keys=await crypto.subtle.generateKey(algorithm,true,['sign','verify'])
const cards=[]
for(const [serial,profile] of [['DEMO-042','CAPF-FC6E214C'],['DEMO-085','CAPF-9E593522']]){
  const body=JSON.stringify({serial,profile,purpose:'SAHAYAK AI rehearsal'})
  const sig=await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},keys.privateKey,new TextEncoder().encode(body))
  cards.push({body,signature:Buffer.from(sig).toString('base64')})
}
const issuer=await crypto.subtle.exportKey('jwk',keys.publicKey)
writeFileSync(new URL('../web/cards.mjs',import.meta.url),'export const issuer='+JSON.stringify(issuer)+'\nexport const cards='+JSON.stringify(cards)+'\n')
