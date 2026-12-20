const assert=require('node:assert/strict'),fs=require('fs'),nodes={}
global.document={querySelector:id=>nodes[id]??={selectedIndex:0,value:id==='#limit'?3:70,getContext:()=>({createImageData:()=>({data:new Uint8ClampedArray(480*384*4)}),putImageData(){},strokeRect(){}})}}
require('node:vm').runInThisContext(fs.readFileSync('changes.js','utf8')+fs.readFileSync('app.js','utf8'))
assert.deepEqual(rules.map(r=>rank(r)[0].i),[2,0,1])
for(const [n,expected] of [[1,'Shorten'],[10,'match'],[12,'earlier']]){document.querySelector('#limit').value=n;compare();assert.ok(document.querySelector('#gap').textContent.includes(expected))}
document.querySelector('#review').onclick();assert.equal(flags.size,1);document.querySelector('#clear').onclick();assert.equal(flags.size,0)

document.querySelector('#limit').value=3;compare()
assert.ok(document.querySelector('#edit').textContent.includes('within 3 days'))