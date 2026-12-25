import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'

const page=readFileSync(new URL('../index.html',import.meta.url),'utf8')
const block=page.split('const MORE_MOVIES = [\n')[1].split('\n];')[0]
const additions=block.split('\n').map(line=>JSON.parse(line.trim().slice(0,-1)))
test('expanded catalog has unique film IDs, usable filters and metadata',()=>{
 const ids=new Set([...page.matchAll(/id:'(tt\d+)'/g)].map(match=>match[1]))
 const genres=page.match(/id="genreFilter">(.*?)<\/select>/)[1]
 const titles=new Set()
 assert.ok(additions.length>=325)
 for(const [title,year,genre,summary,tags,minutes,id,score,director] of additions){
   assert.match(id,/^tt\d{7,8}$/)
   assert.ok(!ids.has(id),title)
   ids.add(id)
   assert.ok(!titles.has(title),title)
   titles.add(title)
   assert.ok(genres.includes('>'+genre+'</option>'),title)
   assert.ok(Number.isInteger(year)&&year>=1900&&Number.isInteger(minutes)&&minutes>0,title)
   assert.ok(summary && tags && director && score>=1 && score<=10,title)
 }
})
