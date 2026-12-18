// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,copyFile,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';

async function fixture(t, bytes) {
  const dir=await mkdtemp(join(tmpdir(),'rc5-profile-'));
  t.after(()=>rm(dir,{recursive:true,force:true}));
  await copyFile(new URL('./loader.mjs',import.meta.url),join(dir,'loader.mjs'));
  const meta={bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')};
  await writeFile(join(dir,'profile-data.mjs'),
    'export const inventory={"/c-dev.json":'+JSON.stringify(meta)+'}, packs={boot:[],gcc:[]};');
  const {bootProfile,profileVersion}=await import(pathToFileURL(join(dir,'loader.mjs')));
  assert.equal(profileVersion,1);
  globalThis.document={baseURI:'https://example.invalid/'};
  t.after(()=>{delete globalThis.document;});
  return bootProfile;
}

test('profile v1 fails closed before starting a guest',async t=>{
  const boot=await fixture(t,'{}');
  const fail=()=>assert.fail('No active session');
  await assert.rejects(boot('unknown','./',fail),/Invalid boot/);
  await assert.rejects(boot('c-dev','./',fail,{compilerEvents:'yes'}),/capability/);
  await assert.rejects(boot('c-dev','./',fail,{signal:AbortSignal.abort()}),{name:'AbortError'});
  const fetch=t.mock.method(globalThis,'fetch',async()=>new Response('[]'));
  await assert.rejects(boot('c-dev','./',fail),/SHA-256/);
  for(const [body,reason] of [['x',/Truncated/],['abc',/Oversized/],['{}',/Unexpected runtime profile/]]){
    fetch.mock.mockImplementation(async()=>new Response(body));
    await assert.rejects(boot('c-dev','./',fail),reason);
  }
});

test('owner cancellation aborts an in-flight manifest read',async t=>{
  const boot=await fixture(t,'{}');
  const owner=new AbortController();
  t.mock.method(globalThis,'fetch',async(_,options)=>new Promise((resolve,reject)=>{
    options.signal.addEventListener('abort',()=>reject(options.signal.reason));
  }));
  const pending=boot('c-dev','./',()=>assert.fail(),{signal:owner.signal});
  owner.abort();
  await assert.rejects(pending,{name:'AbortError'});
});
