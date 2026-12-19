// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {initializeSession} from './session.mjs';

function fixture(reply) {
  let listener, seed, challenge, time;
  const vm = {
    add_listener(name,fn) { listener=fn; },
    remove_listener(name,fn) { assert.equal(listener,fn); listener=null; },
    async create_file(path,data) {
      if (path==='/fresh') {
        seed=Buffer.from(data.slice(0,32));
        challenge=Buffer.from(data.slice(32)).toString('hex');
      } else if (path==='/wall') {
        time=Number(new DataView(data.buffer).getBigInt64(0,true));
        queueMicrotask(()=>emit(reply(time,challenge)));
      }
    },
    serial0_send() { emit('SESSION_TIME'); },
  };
  function emit(line) { for (const ch of line+'\r\n') listener(ch.charCodeAt(0)); }
  const owner=new AbortController();
  return {owner,run:()=>initializeSession(vm,owner.signal,new Uint8Array()),
    state:()=>({listener,seed,challenge,time})};
}

test('fresh seed and independent challenge on every initialization',async()=>{
  const launch=async()=>{
    const f=fixture((time,nonce)=>'SESSION_OK '+time+' '+nonce);
    await f.run();
    assert.equal(f.state().listener,null);
    return f.state();
  };
  const a=await launch(), b=await launch();
  assert.equal(a.seed.length,32);
  assert.equal(a.challenge.length,32);
  assert.notDeepEqual(a.seed,b.seed);
  assert.notEqual(a.challenge,b.challenge);
});

test('stale time, wrong challenge, failure and cancellation deny admission',async()=>{
  for (const reply of [(t,n)=>'SESSION_OK '+(t-5000)+' '+n,
    t=>'SESSION_OK '+t+' '+'0'.repeat(32),()=>'SESSION_FAILED']){
    const f=fixture(reply);
    await assert.rejects(f.run(),/initialization/);
    assert.equal(f.state().listener,null);
  }
  const f=fixture();
  f.owner.abort();
  await assert.rejects(f.run(),{name:'AbortError'});
  assert.equal(f.state().seed,undefined);
});
