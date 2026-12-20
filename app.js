const $=s=>document.querySelector(s)
const rules=['Notify customers of a security incident','Acknowledge customer complaints','Send loan disclosures to borrowers']
const manual=['OP-12|Acknowledge customer complaints in writing within 7 days.','CR-04|Send loan disclosures to new borrowers within 3 days.','IT-17|Notify affected customers of a security incident within 10 days.','IT-22|Update the internal incident register within 2 days.'].map(x=>x.split('|'))
const words=s=>s.toLowerCase().match(/[a-z]+/g).filter(x=>x.length>2)
function rank(rule){
 const docs=manual.map(d=>words(d[1])),avg=docs.reduce((a,b)=>a+b.length,0)/docs.length
 return docs.map((d,i)=>({i,value:words(rule).reduce((s,w)=>{
 const f=d.filter(t=>t===w).length,n=docs.filter(x=>x.includes(w)).length
 return s+Math.log(1+(docs.length-n+.5)/(n+.5))*f*2.2/(f+1.2*(.25+.75*d.length/avg))
 },0)})).sort((a,b)=>b.value-a.value)
}
const flags=new Set(),key=()=>$('#rule').selectedIndex+'-'+$('#limit').value
const daysText=n=>n+' day'+(n===1?'':'s')
function compare(){
 const i=$('#rule').selectedIndex,days=+$('#limit').value,ranking=rank(rules[i]),[code,quote]=manual[ranking[0].i],diff=parseInt(quote.match(/\d+/)[0])-days
 $('#days').textContent=daysText(days)
 $('#ref').textContent='Proposed rule R-'+(i+1)
 $('#clause').textContent=rules[i]+' within '+daysText(days)+'.'
 $('#policy').textContent='Closest policy · '+code
 $('#quote').textContent=quote
 const spans=revisions[i][days-1]
 $('#edit').textContent=diff>0?'Suggested edit · Replace “'+spans[0][0]+'” with “'+spans[0][1]+'”.':'No deadline edit needed.'
 $('#gap').textContent=diff>0?'Shorten the policy deadline by '+daysText(diff)+'.':diff<0?'The internal deadline is '+daysText(-diff)+' earlier.':'The two deadlines match.'
 $('#ranks').textContent='BM25 scores · '+ranking.map(r=>manual[r.i][0]+'  '+r.value.toFixed(2)).join('  /  ')
 $('#statusText').textContent=(flags.has(key())?'Flagged':'Unflagged')+' · '+flags.size+' in review'
 $('#clear').hidden=!flags.has(key());$('#review').hidden=flags.has(key())
}
$('#rule').onchange=$('#limit').oninput=compare
$('#review').onclick=()=>{flags.add(key());compare()}
$('#clear').onclick=()=>{flags.delete(key());compare()}
compare()
$('#exportReview').onclick=()=>{
 const data={edit:$('#edit').textContent,scope:'Fictional exercise',rule:$('#clause').textContent,policy:$('#policy').textContent,evidence:$('#quote').textContent,comparison:$('#gap').textContent,flagged:flags.has(key()),ranking:$('#ranks').textContent}
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 a.download='review.json'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
