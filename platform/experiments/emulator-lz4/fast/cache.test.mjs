// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createStore} from './cache.mjs';

const hash = data => createHash('sha256').update(data).digest('hex');
const body = Buffer.from('good');
const pin = hash(body);
const scope = hash('manifest');
const verify = async bytes => {
  if (hash(Buffer.from(bytes))!==pin) throw Error('Digest mismatch');
  return Buffer.from(bytes).toString();
};
const load = async () => body;
function mock(t, hooks={}) {
  const values = new Map();
  const old = globalThis.caches;
  t.after(()=>{globalThis.caches=old;});
  globalThis.caches = {
    open: async name => ({
      match: async key => values.get(name+key)?.clone(),
      delete: async key => values.delete(name+key),
      put: async (key,value) => values.set(name+key,value),
      ...hooks
    }),
    delete: async name => {
      for (const key of values.keys()) if (key.startsWith(name+'/')) values.delete(key);
    }
  };
  return values;
}
const fail = async () => { throw Error('Unexpected request'); };

test('disabled or unavailable storage still requires valid bytes',async t=>{
  mock(t);
  globalThis.caches.open=fail;
  const store=createStore(scope);
  assert.equal(await store.verified(pin,4,load,verify),'good');
  assert.equal(store.stats.errors,0);
  assert.equal(await store.enable(),false);
  assert.equal(await store.verified(pin,4,load,verify),'good');
  await assert.rejects(store.verified(pin,4,async()=>Buffer.from('nope'),verify),/Digest/);
  assert.equal(store.stats.writes,0);
  assert.equal(store.stats.errors,1);
});

test('every cached response is authenticated again and scoped to its manifest',async t=>{
  const data=mock(t);
  const a=createStore(scope), b=createStore(hash('new manifest'));
  await a.enable();
  await b.enable();
  assert.equal(await a.verified(pin,4,load,verify),'good');
  let checks=0;
  for (let i=0;i<2;i++) await a.verified(pin,4,fail,bytes=>{checks++;return verify(bytes);});
  assert.equal(checks,2);
  await assert.rejects(b.verified(pin,4,fail,verify),/Unexpected/);
  await b.verified(pin,4,load,verify);
  assert.equal(data.size,2);
  await a.clear();
  assert.equal(data.size,1);
  assert.equal(await b.verified(pin,4,fail,verify),'good');
  await a.verified(pin,4,load,verify);
  assert.equal(data.size,1);
});

test('a bad cache entry followed by bad network data cannot become a hit',async t=>{
  const data=mock(t);
  const a=createStore(scope);
  await a.enable();
  for(const response of [
    new Response('nope',{headers:{'Content-Length':'4'}}),
    new Response('good',{status:206,headers:{'Content-Length':'4'}}),
    new Response('good'),new Response('b',{headers:{'Content-Length':'4'}})
  ]) {
    await a.verified(pin,4,load,verify);
    data.set([...data.keys()][0],response);
    await assert.rejects(a.verified(pin,4,async()=>Buffer.from('bad!'),verify),/Digest/);
    assert.equal(data.size,0);
  }
  assert.equal(a.stats.rejected,4);
  assert.equal(a.stats.hits,0);
});

test('read and quota errors do not block authenticated network fallback',async t=>{
  mock(t,{match:fail,put:fail});
  const a=createStore(scope);
  await a.enable();
  assert.equal(await a.verified(pin,4,load,verify),'good');
  assert.equal(a.stats.errors,2);
  assert.equal(a.stats.writes,0);
});

test('only immutable inputs, absent pack fallback, and clear during a request',async t=>{
  const data=mock(t);
  assert.throws(()=>createStore('unknown'));
  const a=createStore(scope);
  await a.enable();
  await assert.rejects(a.verified('unknown',4,load,verify),/Unpinned/);
  await assert.rejects(a.verified(pin,0,load,verify),/Unpinned/);
  await assert.rejects(a.verified(pin,3,load,verify),/length/);
  assert.equal(await a.verified(pin,4,async()=>null,fail),null);
  assert.equal(await a.verified(pin,4,async()=>{await a.clear();return body;},verify),'good');
  assert.equal(data.size,0);
});
