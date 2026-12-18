// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {setTimeout as sleep} from 'node:timers/promises';
import {compilerChannel} from './compiler-channel.mjs';

function fixture() {
  const owner=new AbortController(), sent=[], states=[];
  const vm={
    add_listener(name,fn){assert.equal(name,'serial2-output-byte');this.receive=fn;},
    remove_listener(name,fn){assert.equal(this.receive,fn);delete this.receive;},
    serial_send_bytes(port,bytes){assert.equal(port,2);sent.push(String.fromCharCode(...bytes));}
  };
  const channel=compilerChannel(vm,owner.signal,{delay:0,observe:s=>states.push(s)});
  return {vm,sent,states,owner,channel};
}
test('run before idle prevents this and all later warmups',async()=>{
  const {channel,sent,vm}=fixture();
  channel.ready();channel.cancel();channel.ready();
  await sleep(5);
  assert.deepEqual(sent,[]);
  assert.equal(vm.receive,undefined);
});
test('an active compile gets one interrupt on run or teardown',async()=>{
  for(const run of [true,false]){
    const {owner,vm,channel,sent,states}=fixture();
    channel.ready();channel.ready();
    await sleep(5);
    vm.receive(83);vm.receive(82);
    if(run)channel.cancel();
    owner.abort();channel.cancel();
    assert.deepEqual(sent,['W','C']);
    assert.deepEqual(states,['started']);
    assert.equal(vm.receive,undefined);
  }
});
test('completed and failed probes never block Run',async()=>{
  for(const [byte,status] of [[68,'done'],[70,'failed'],[88,'interrupted']]){
    const {vm,channel,sent,states}=fixture();
    channel.ready();
    await sleep(5);
    vm.receive(byte);channel.cancel();
    assert.deepEqual(sent,['W']);
    assert.deepEqual(states,[status]);
  }
});
