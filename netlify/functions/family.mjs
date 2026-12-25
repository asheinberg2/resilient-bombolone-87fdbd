import { getStore } from '@netlify/blobs'
import { createHmac, timingSafeEqual } from 'node:crypto'

const cookie = '__Host-filmclub'
const lifetime = 7 * 86400
const key = 'household'
const sign = (value, password) => createHmac('sha256', password).update(value).digest('hex')
const equal = (a,b) => {
  const x = Buffer.from(a), y = Buffer.from(b)
  return x.length === y.length && timingSafeEqual(x,y)
}
function authenticated(request, password) {
  const token = request.headers.get('cookie')?.split(/; */).find(c=>c.startsWith(cookie+'='))
  if (!token) return false
  const [expires, signature] = token.slice(cookie.length+1).split('.')
  return Number(expires)>Date.now() && !!signature && equal(signature, sign(expires,password))
}
function reply(data,status=200,token) {
  const headers = {'Cache-Control':'private, no-store'}
  if (token!==undefined) headers['Set-Cookie'] =
    cookie+'='+token+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+(token?lifetime:0)
  return Response.json(data,{status,headers})
}

const validId = id => typeof id==='string' && /^[a-z0-9-]{0,120}-\d{4}$/.test(id)
const validName = n => typeof n==='string' && n.trim() && n.length<=30
function check(test) { if(!test) throw new RangeError('Invalid family update') }

function apply(data, change, importing) {
  if (change.kind==='name') {
    check(Number.isInteger(change.person) && change.person>=0 && change.person<5 && validName(change.value))
    if (!importing || !data.names[change.person]) data.names[change.person]=change.value
    return
  }
  const {id, person, value} = change
  check(validId(id))
  if (change.kind==='movie') {
    const {title,year,genre,tags}=value
    check(typeof title==='string' && title.trim() && title.length<=100 &&
      Number.isInteger(year) && year>=1920 && year<=2030 && validName(genre) &&
      Array.isArray(tags) && tags.length<=12 && tags.every(validName))
    check(id===title.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')+'-'+year)
    if (!data.custom.some(m=>m.id===id)) data.custom.push({id,title,year,genre,tags,
      summary:'Added to your family movie list.',runtime:0,source:'custom',editorial:1000})
    return
  }
  check(change.kind==='score' && (person==='family'||Number.isInteger(person)&&person>=0&&person<5))
  check((!importing && value===null) || (Number.isInteger(value)&&value>=1&&value<=5))
  const target=person==='family'? data.groupRatings : (data.ratings[id]??={})
  const field=person==='family'? id : person
  if (importing && target[field]) return
  if (value===null) delete target[field]
  else target[field]=value
}

export async function handle(request, password, getStorage) {
  if (request.method!=='POST'|| request.headers.get('content-type')!=='application/json' ||
      request.headers.get('origin')!==new URL(request.url).origin) return reply({},403)
  const raw=await request.text()
  if(raw.length>250000) return reply({},413)
  let body
  try { body=JSON.parse(raw) } catch { return reply({},400) }
  const action=body?.action
  if(action==='logout') return reply({},200,'')
  if(!password || password.length<8) return reply({},503)
  let token
  if(action==='login'){
    if(typeof body.password!=='string'|| !equal(body.password,password)) return reply({},401)
    const expiry=String(Date.now()+lifetime*1000)
    token=expiry+'.'+sign(expiry,password)
  } else if(!authenticated(request,password)) return reply({},401)

  const store=getStorage()
  // Reapply only the requested fields if another phone wins a simultaneous write.
  for(let attempt=0;attempt<4;attempt++){
    const record=await store.getWithMetadata(key,{type:'json'})
    const data=record?.data ?? {names:{},groupRatings:{},ratings:{},custom:[]}
    if(action==='login'||action==='read') return reply(data,200,token)
    if(!['edit','import'].includes(action)|| !Array.isArray(body.changes)) return reply({},400)
    const before=JSON.stringify(data)
    try {
      for(const change of body.changes) apply(data,change,action==='import')
    } catch { return reply({},400) }
    const after=JSON.stringify(data)
    if(before===after) return reply(data)
    if(after.length>750000) return reply({},413)
    const result=await store.setJSON(key,data,record?{onlyIfMatch:record.etag}:{onlyIfNew:true})
    if(result.modified) return reply(data)
  }
  return reply({},409)
}

export default async request => handle(request,process.env.FAMILY_PASSWORD,
  ()=>getStore({name:'family-movies',consistency:'strong'}))
