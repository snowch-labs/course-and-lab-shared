// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {setTimeout as sleep} from 'node:timers/promises';
import {prepare} from './startup.mjs';
import {idleCompiler} from './idle.mjs';

function fixture() {
  const events=[], owner=new AbortController();
  const vm={
    async prepareCompiler(){events.push('compiler');},
    async create_file(name){events.push(name);},
  };
  const options={
    signal:owner.signal,
    async read(name){events.push(name);return new Uint8Array();},
    async prompt(){events.push('shell');},
    async command(_,line){events.push(line);},
  };
  return {events,vm,options,owner};
}

test('full default waits for shell, skips cache and mounts full course', async()=>{
  const {vm,options,events}=fixture();
  await prepare(vm,options);
  assert.ok(events.indexOf('compiler')>events.indexOf('shell'));
  assert.ok(events.includes('course.tgz'));
  assert.ok(!events.includes('modules.tar'));
  assert.equal(events.at(-1),'. /mnt/host/start.sh');
});

test('selected inputs prepare concurrently and launch only after upload', async()=>{
  const {vm,options,events}=fixture();
  await prepare(vm,{...options,chapter:'first-program',bytecode:true,prefetch:true});
  assert.equal(events[0],'compiler');
  assert.ok(events.includes('first-program.tgz'));
  assert.ok(!events.includes('course.tgz'));
  assert.deepEqual(events.slice(-5,-1),['/course.tgz','/support.tar','/start.sh','/modules.tar']);
  assert.match(events.at(-1),/PYTHONPYCACHEPREFIX=.*&& \. .*start.sh$/);
});

test('failed integrity and cancellation both prevent guest setup', async()=>{
  for (const cancel of [false,true]) {
    const {vm,options,owner,events}=fixture();
    options.read=async()=>{if(cancel)owner.abort();else throw Error('digest');};
    await assert.rejects(prepare(vm,options),cancel?/abort/i:/digest/);
    assert.ok(!events.includes('/course.tgz'));
  }
});

test('immediate run skips an idle probe', async()=>{
  const {options:{signal}}=fixture();
  let ran=false;
  const run=idleCompiler({signal,probe:()=>{ran=true;},delay:0});
  await run();
  await sleep(5);
  assert.equal(ran,false);
});

test('active probe releases terminal before run, including repeated cancellation', async()=>{
  const {options:{signal}}=fixture();
  const started=Promise.withResolvers();
  let ready=false;
  const run=idleCompiler({signal,delay:0,probe:async cancel=>{
    started.resolve();
    await new Promise(resolve=>cancel.addEventListener('abort',resolve,{once:true}));
    await sleep(5);
    ready=true;
  }});
  await started.promise;
  await Promise.all([run(),run()]);
  assert.equal(ready,true);
});

test('aborted guests and unknown chapters never start downloads', async()=>{
  for (const aborted of [false,true]) {
    const {vm,options,events,owner}=fixture();
    if(aborted) owner.abort();
    await assert.rejects(prepare(vm,{...options,chapter:'../other',prefetch:true}));
    assert.deepEqual(events,[]);
  }
});

test('an idle error cannot cause a silent learner command replay', async()=>{
  const {options:{signal}}=fixture();
  const failed=Promise.withResolvers();
  const run=idleCompiler({signal,delay:0,probe:()=>{failed.resolve();throw Error('no prompt');}});
  await failed.promise;
  await assert.rejects(run(),/no prompt/);
});

test('owner stop cancels an active probe and rejects the queued run', async()=>{
  const {options:{signal},owner}=fixture();
  const started=Promise.withResolvers();
  const run=idleCompiler({signal,delay:0,probe:async cancel=>{
    started.resolve();
    await new Promise(resolve=>cancel.addEventListener('abort',resolve,{once:true}));
  }});
  await started.promise;
  owner.abort();
  await assert.rejects(run(),/abort/i);
});
