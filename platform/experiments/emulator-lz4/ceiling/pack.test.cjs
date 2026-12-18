// SPDX-License-Identifier: MIT
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path');
const {createHash}=require('node:crypto');
const {gzipSync}=require('node:zlib');
const body=fs.readFileSync(path.join(__dirname,'pack.js'),'utf8');
const sha = b => createHash('sha256').update(b).digest('hex');
const bytes = gzipSync(Buffer.from('ABCDEF'));
const spec={keys:['base/0','base/1'],bytes:bytes.length,raw:6,sha256:sha(bytes),path:'packs/test.gz'};
const manifest={base:{size:6,parts:[sha('ABCD'),sha('EF')]},chunk:4};
const funcs=fetch=>new Function('fetch',body+';return {install,unpack}')(fetch);
const {unpack}=funcs();
test('full and partial blocks have independent pins',async()=>{
  const items=await unpack(bytes,spec,manifest);
  assert.equal(Buffer.from(items.get('base/1')).toString(),'EF');
  for(const changes of [{bytes:4},{raw:4},{raw:8},{sha256:sha('bad')},
    {keys:['base/0','base/0']},{keys:['base/1','base/0']},{keys:['base/0']}]){
    await assert.rejects(unpack(bytes,{...spec,...changes},manifest));
  }
});
test('no partial install if the last block fails',async()=>{
  const held=new Map();
  const {install}=funcs(async()=>new Response(bytes));
  const bad={...manifest,base:{size:6,parts:[sha('ABCD'),sha('ZZ')]}};
  await assert.rejects(install('https://example.invalid/',spec,bad,held,{}),/SHA-256/);
  assert.equal(held.size,0);
});
test('missing pack permits demand, redirect fails closed',async()=>{
  for(const status of [404,503,302]){
    const marks={unavailable:0};
    const task=funcs(async()=>new Response(null,{status})).install(
      'https://example.invalid/',spec,manifest,new Map(),marks);
    if(status===302) await assert.rejects(task,/Pack response/);
    else {await task;assert.equal(marks.unavailable,1);}
  }
});
