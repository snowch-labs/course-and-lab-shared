// SPDX-License-Identifier: MIT
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const assert = require('node:assert/strict');
const src = fs.readFileSync(path.join(__dirname, 'ahead.js'),'utf8');
const run = new Function('name','parts','size','chunk','cache','root','read','fail',
                         'STARTUP_PARTS',src);

async function scenario({read, size = 35450880, hash = '7d967e7c18523b1b5922867e012cb4aa3cedff22b132b2c122ab3a548956a1dd'}) {
  const cache = new Map(), calls = [], errors = [];
  run('base',[hash,'expected'],size,262144,cache,'http://127.0.0.1/',(...args)=>{
    calls.push(args);
    return read(cache);
  },e=>errors.push(e.message), {base:[1]});
  await new Promise(resolve=>setImmediate(resolve));
  return {cache,calls,errors};
}

test('request uses the pinned hash and exact length', async ()=>{
  const {cache,calls,errors} = await scenario({read:()=>new Uint8Array([23])});
  assert.deepEqual(calls[0].slice(1), ['expected',262144]);
  assert.equal((await cache.get(1))[0],23);
  assert.deepEqual(errors,[]);
});

test('no plan on a different disk', async ()=>{
  for (const wrong of [{size:1},{hash:'unexpected'}])
    assert.equal((await scenario(wrong)).calls.length,0);
});

test('dropped speculation leaves the verified demand path open', async ()=>{
  const {cache,errors} = await scenario({read:()=>Promise.reject(Error('HTTP 503'))});
  assert.equal(cache.size,0);
  assert.deepEqual(errors,[]);
});

test('integrity and size errors are fatal', async ()=>{
  for (const error of ['SHA-256 mismatch for part','Wrong size for part']) {
    const {cache,errors} = await scenario({read:()=>Promise.reject(Error(error))});
    assert.deepEqual(errors,[error]);
    assert.equal(cache.size,0);
  }
});

test('an in-flight demand retains priority', async ()=>{
  const {cache} = await scenario({read:store=>{
    store.set(1,Promise.resolve(new Uint8Array([99])));
    return new Uint8Array([12]);
  }});
  assert.equal((await cache.get(1))[0],99);
});
