(()=>{
const form=document.querySelector('#liveSearch'),out=document.querySelector('#liveHits'),box=document.querySelector('#policyText')
let session,vocab,cache
function tokens(s){
 const pieces=[]
 const words=s.normalize('NFD').toLowerCase().replace(/[\u0300-\u036f]/g,'').match(/[a-z0-9]+|[^\sa-z0-9]/g)||[]
 for(const word of words){
  let start=0,chunk=[]
  while(start<word.length){
   let end=word.length,id
   for(;end>start;end--){
    id=vocab.get((start?'##':'')+word.slice(start,end))
    if(id!==undefined)break
   }
   if(end===start){chunk=[100];break}
   chunk.push(id);start=end
  }
  pieces.push(...chunk)
  if(pieces.length>=126)break
 }
 return [101,...pieces.slice(0,126),102]
}
async function embed(s){
 const ids=tokens(s),n=ids.length
 const tensor=a=>new ort.Tensor('int64',BigInt64Array.from(a,BigInt),[1,n])
 const feed={input_ids:tensor(ids),attention_mask:tensor(ids.map(()=>1)),token_type_ids:tensor(ids.map(()=>0))}
 const result=await session.run(feed)
 const hidden=result[session.outputNames[0]].data
 const v=new Float32Array(384)
 for(let i=0;i<hidden.length;i++)v[i%384]+=hidden[i]
 const norm=Math.hypot(...v)
 return v.map(x=>x/norm)
}
form.onsubmit=async event=>{
 event.preventDefault()
 const q=form.elements.query.value.trim(),raw=box.value.trim()
 const clauses=raw?raw.split(/\n+/).map(s=>s.trim()).filter(Boolean):sample
 if(!q||!clauses.length||clauses.length>24||clauses.some(t=>t.length>350)){out.textContent='Use a question and up to 24 clauses of 350 characters each.';return}
 const button=form.querySelector('button');button.disabled=true
 try{
  out.textContent='Loading MiniLM locally…'
  ort.env.wasm.numThreads=1
  if(!vocab){
   const res=await fetch('runtime/vocab.txt')
   if(!res.ok)throw Error('Vocabulary unavailable')
   vocab=new Map((await res.text()).split(/\r?\n/).map((w,i)=>[w,i]))
  }
  session??=await ort.InferenceSession.create('runtime/model_quint8_avx2.onnx',{executionProviders:['wasm']})
  if(!cache||cache.raw!==raw){
   const vectors=[]
   for(const s of clauses){
    out.textContent='Indexing clause '+(vectors.length+1)+' of '+clauses.length
    vectors.push(await embed(s))
   }
   cache={raw,vectors}
  }
  const query=await embed(q)
  const scores=cache.vectors.map((v,i)=>({t:clauses[i],score:v.reduce((a,b,k)=>a+b*query[k],0)})).sort((a,b)=>b.score-a.score)
  out.replaceChildren()
  for(const row of scores.slice(0,3)){
   const line=document.createElement('blockquote')
   line.textContent=row.score.toFixed(3)+' · '+row.t
   out.append(line)
  }
 }catch(e){out.textContent='Model unavailable. Serve over HTTP with runtime assets installed and retry.';console.error(e)}
 finally{button.disabled=false}
}
const sample=["IT-17 \u00b7 Notify affected customers of a security incident within 10 days.", "IT-22 \u00b7 Update the internal incident register within 2 days.", "OP-12 \u00b7 Acknowledge customer complaints in writing within 7 days.", "OP-13 \u00b7 Resolve a customer complaint and send a final decision within 30 days.", "CR-04 \u00b7 Send loan disclosures to new borrowers within 3 days.", "CR-08 \u00b7 Send the rejection notice for a declined credit application within 14 days.", "DS-02 \u00b7 Respond to a request for a copy of personal data within 15 days.", "DS-09 \u00b7 Erase personal data after a verified deletion request within 21 days.", "OP-21 \u00b7 Return a duplicate card payment to the customer within 5 days.", "IT-25 \u00b7 Revoke account access for departing staff within 1 day.", "IT-40 \u00b7 Notify the external regulator of a security incident within 4 days.", "CR-17 \u00b7 Provide an updated loan balance statement within 6 days."]
})()
