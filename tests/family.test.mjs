import {test} from 'node:test'
import assert from 'node:assert/strict'
import {randomUUID} from 'node:crypto'
import {handle} from '../netlify/functions/family.mjs'
import {memoryStore} from './store.mjs'

const password=randomUUID()
const origin='https://example.org'
function setup(store=memoryStore()){
 let cookie=''
 return async (action,fields={},site=origin)=>{
   const req=new Request(origin+'/api',{method:'POST',headers:{origin:site,cookie,'Content-Type':'application/json'},body:JSON.stringify({action,...fields})})
   const res=await handle(req,password,()=>store)
   if(res.headers.has('set-cookie'))cookie=res.headers.get('set-cookie').split(';')[0]
   return res
 }
}
test('require session and same origin, clear cookie on sign-out',async()=>{
 const send=setup()
 assert.equal((await send('read')).status,401)
 assert.equal((await send('login',{password:'wrong'})).status,401)
 assert.equal((await send('login',{password})).status,200)
 assert.equal((await send('read',{},'https://other.example')).status,403)
 assert.equal((await send('logout')).status,200)
 assert.equal((await send('edit',{changes:[]})).status,401)
})
test('concurrent edits survive, imports fill gaps and invalid batches fail atomically',async()=>{
 const send=setup()
 await send('login',{password})
 const score=(person,value)=>({kind:'score',id:'argo-2012',person,value})
 const edit=(...changes)=>send('edit',{changes})
 await Promise.all([edit(score(0,5)),edit(score(1,4))])
 await send('import',{changes:[score(0,2),score(2,3)]})
 assert.equal((await edit(score(1,1),score(0,9))).status,400)
 const read=async()=> (await (await send('read')).json()).ratings['argo-2012']
 assert.deepEqual(await read(),{0:5,1:4,2:3})
 await edit(score(1,null))
 assert.deepEqual(await read(),{0:5,2:3})
})

test('two independent sessions share scores using Netlify Blobs local server',async t=>{
 const {BlobsServer}=await import('@netlify/blobs/server')
 const {getStore}=await import('@netlify/blobs')
 const {mkdtemp,rm}=await import('node:fs/promises')
 const directory=await mkdtemp('/tmp/family-blobs-')
 const token=randomUUID()
 const server=new BlobsServer({directory,token,logger:()=>{}})
 const {port}=await server.start()
 t.after(async()=>{await server.stop();await rm(directory,{recursive:true})})
 const edgeURL='http://127.0.0.1:'+port
 const store=getStore({name:'family-movies',siteID:randomUUID(),token,edgeURL,uncachedEdgeURL:edgeURL,consistency:'strong'})
 const first=setup(store),second=setup(store)
 for (const send of [first,second])assert.equal((await send('login',{password})).status,200)
 const id='argo-2012'
 await first('edit',{changes:[{kind:'score',id,person:'family',value:4}]})
 await second('edit',{changes:[{kind:'score',id,person:2,value:3}]})
 const data=await (await first('read')).json()
 assert.equal(data.groupRatings[id],4)
 assert.equal(data.ratings[id][2],3)
})

test('a ten-character shared password works and missing configuration stays locked',async()=>{
 const secret=randomUUID().slice(0,10)
 const request=()=>new Request(origin+'/api',{method:'POST',headers:{origin,'Content-Type':'application/json'},body:JSON.stringify({action:'login',password:secret})})
 assert.equal((await handle(request(),secret,memoryStore)).status,200)
 assert.equal((await handle(request(),undefined,memoryStore)).status,503)
 assert.equal((await handle(request(),secret.slice(0,7),memoryStore)).status,503)
})

test('repeated imports and unchanged scores avoid additional storage writes', async()=>{
 const storage=memoryStore()
 let writes=0
 const send=setup({...storage,setJSON(...args){
   writes++
   return storage.setJSON(...args)
 }})
 await send('login',{password})
 const changes=[{kind:'score',id:'argo-2012',person:1,value:5}]
 for(const action of ['import','import','edit']){
   assert.equal((await send(action,{changes})).status,200)
 }
 assert.equal(writes,1)
})
