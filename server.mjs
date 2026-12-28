import {createServer} from 'node:http'
import {readFile} from 'node:fs/promises'
import {extname} from 'node:path'
const types={'.svg':'image/svg+xml','.jpg':'image/jpeg','.mjs':'text/javascript','.js':'text/javascript','.css':'text/css','.html':'text/html','.json':'application/json','.wasm':'application/wasm','.png':'image/png','.webmanifest':'application/manifest+json','.woff2':'font/woff2'}
const port=Number(process.env.PORT||4174)
createServer(async(req,res)=>{
  const path=new URL(req.url,'http://localhost').pathname
  const file=path==='/'?'index.html':path.slice(1)
  if(!/^(vendor\/)?[\w.-]+$/.test(file)||file.includes('..'))return res.writeHead(404).end()
  try{
    const body=await readFile(new URL('./web/'+file,import.meta.url))
    res.writeHead(200,{'Content-Type':types[extname(file)]||'application/octet-stream','X-Content-Type-Options':'nosniff','Cache-Control':'no-cache','Permissions-Policy':'camera=(self), microphone=(self)'}).end(body)
  }catch{res.writeHead(404).end()}
}).listen(port,'127.0.0.1',()=>console.log('Sahayak at http://127.0.0.1:'+port))
