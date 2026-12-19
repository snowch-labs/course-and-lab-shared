// SPDX-License-Identifier: MIT
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {mkdtempSync,writeFileSync,rmSync,symlinkSync}=require('node:fs');
const {tmpdir}=require('node:os');
const {join}=require('node:path');
const {adapter}=require('./adapter.cjs');

test('external files are namespaced and require a flat pinned module', t=>{
  const root=mkdtempSync(join(tmpdir(),'rc5-'));
  t.after(()=>rmSync(root,{recursive:true,force:true}));
  const pin='a'.repeat(64);
  const inventory=files=>writeFileSync(join(root,'inventory.json'),JSON.stringify(files));
  writeFileSync(join(root,'trial.mjs'),'demo');
  for (const files of [{},{'trial.mjs':'invalid'},{'../loader.mjs':pin,'trial.mjs':pin}]) {
    inventory(files);
    assert.throws(()=>adapter(root,()=>assert.fail()),/Missing|Invalid/);
  }
  inventory({'trial.mjs':pin});
  const calls=[];
  adapter(root,(path,data,digest)=>calls.push([path,String(data),digest]));
  assert.deepEqual(calls,[['experiment/trial.mjs','demo',pin]]);
  symlinkSync('trial.mjs',join(root,'other'));
  inventory({'trial.mjs':pin,other:pin});
  assert.throws(()=>adapter(root,()=>{}),/regular/);
});
