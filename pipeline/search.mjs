import {PGlite} from '@electric-sql/pglite'
import {vector} from '@electric-sql/pglite/vector'
import {readFileSync} from 'node:fs'
const {policies,queries}=JSON.parse(readFileSync(0,'utf8'))
const db=new PGlite({extensions:{vector}})
await db.exec(`CREATE EXTENSION vector;
CREATE TABLE clauses(id text PRIMARY KEY, body text, embedding vector(384),
terms tsvector GENERATED ALWAYS AS (to_tsvector('english',body)) STORED);`)
for (const [id,text,v] of policies)
 await db.query('INSERT INTO clauses(id,body,embedding) VALUES($1,$2,$3::vector)',[id,text,JSON.stringify(v)])
const results=[]
for(const [question,embedding] of queries){
 const lexical=await db.query(`SELECT id FROM clauses,plainto_tsquery('english',$1) q
 WHERE terms @@ q ORDER BY ts_rank_cd(terms,q) DESC,id LIMIT 6`,[question])
 const dense=await db.query('SELECT id FROM clauses ORDER BY embedding <=> $1::vector,id LIMIT 6',[JSON.stringify(embedding)])
 results.push([lexical,dense].map(a=>a.rows.map(r=>r.id)))
}
await db.close()
console.log(JSON.stringify(results))
