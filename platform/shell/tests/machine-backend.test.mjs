// Copyright © 2026 Christopher Snow.
// The machine adapter, driven by CodeRunner, with a fake machine. The real
// emulator backend is separate work; this checks the contract only.
import test from 'node:test';
import assert from 'node:assert/strict';
import {CodeRunner} from '../src/code-runner.mjs';
import {machineBackend,workerBackend} from '../src/backends.mjs';

const tick=()=>new Promise(resolve=>setImmediate(resolve));
async function settle(){for(let i=0;i<10;i++)await tick();}
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return {promise,resolve,reject};}

function fakeMachines({restore=true}={}){
 const machines=[];
 const create=async()=>{
  const machine={boots:0,restores:0,execs:[],destroyed:0,memory:64*1048576,gate:null,
   async boot(context){this.boots++;this.context=context;context.stage('Booting the guest…','starting');},
   async exec(request,context){this.execs.push(request);if(this.gate)await this.gate.promise;context.signal.throwIfAborted();
    if(request.source==='fail')throw new Error('guest kernel panic');
    if(request.source==='exit 1')return {stdout:'',error:'exit status 1',programError:true};
    return {stdout:`ran ${request.source}`,launched:false};},
   destroy(){this.destroyed++;},memoryBytes(){return this.memory;}};
  if(restore)machine.restore=async function(context){this.restores++;this.context=context;};
  machines.push(machine);return machine;
 };
 return {machines,create};
}
function harness(options){
 const {machines,create}=fakeMachines(options);
 const runner=new CodeRunner({createBackend:machineBackend(create),timeoutMs:60_000});
 return {runner,machines};
}

test('prepare restores the machine once without running anything; runs reuse it with per-run replies',async()=>{
 const {runner,machines}=harness(),a=[],b=[];
 runner.configure('',{mode:'shell'});runner.start();assert.equal(runner.state,'starting');
 await settle();
 assert.equal(runner.state,'ready');assert.equal(machines.length,1);assert.equal(machines[0].restores,1);assert.equal(machines[0].boots,0);
 assert.equal(machines[0].execs.length,0);assert.equal(runner.completedRuns,0);assert.equal(runner.wasmBytes,64*1048576);
 runner.execute({},'',{source:'one',runId:'r1'},d=>a.push(d));await settle();
 runner.execute({},'',{source:'two',runId:'r2'},d=>b.push(d));await settle();
 assert.equal(a.at(-1).stdout,'ran one');assert.equal(a.at(-1).runId,'r1');assert.equal(b.at(-1).stdout,'ran two');
 assert.equal(runner.boots,1);assert.equal(machines.length,1);assert.equal(runner.completedRuns,2);
 assert.ok(a.some(reply=>reply.stage==='Running…'));
 runner.release();
});

test('without restore the adapter boots, and the machine\'s own stage text reaches the client',async()=>{
 const {runner,machines}=harness({restore:false}),replies=[];
 runner.execute({},'',{source:'x'},d=>replies.push(d));await settle();
 assert.equal(machines[0].boots,1);assert.ok(replies.some(r=>r.stage==='Booting the guest…'));assert.equal(replies.at(-1).stdout,'ran x');
 runner.release();
});

test('a program error keeps the machine; an exec rejection stops it and the next run starts a fresh one',async()=>{
 const {runner,machines}=harness(),replies=[];
 runner.execute({},'',{source:'exit 1'},d=>replies.push(d));await settle();
 assert.equal(replies.at(-1).programError,true);assert.equal(runner.state,'ready');assert.equal(machines[0].destroyed,0);
 runner.execute({},'',{source:'fail'},d=>replies.push(d));await settle();
 assert.equal(replies.at(-1).error,'guest kernel panic');assert.equal(runner.state,'stopped');assert.equal(runner.availability,'unavailable');
 assert.equal(machines[0].destroyed,1);
 runner.execute({},'',{source:'again'},d=>replies.push(d));await settle();
 assert.equal(machines.length,2);assert.equal(replies.at(-1).stdout,'ran again');assert.equal(runner.boots,2);
 runner.release();
});

test('stop destroys the machine, cancels the client and ignores the late result',async()=>{
 const {runner,machines}=harness(),replies=[];
 runner.execute({},'',{source:'slow'},d=>replies.push(d));await settle();
 machines[0].gate=deferred();runner.release();
 // The first exec already finished; start a held one on a fresh machine.
 runner.execute({},'',{source:'held'},d=>replies.push(d));await settle();
 machines[1].gate=deferred();
 const held=[];runner.release();runner.execute({},'',{source:'next'},d=>held.push(d));
 machines[1].gate.resolve();await settle();
 assert.equal(machines[1].destroyed,1);
 assert.ok(!held.some(r=>r.stdout==='ran held'),'a stopped machine cannot complete another job');
 assert.equal(held.at(-1).stdout,'ran next');assert.equal(machines.length,3);
 runner.release();
});

test('a failed restore is a runtime-load failure that opens recovery; idle release destroys the machine',async()=>{
 let now=0;const jobs=new Map();let id=0;
 const create=async()=>({restore:async()=>{throw new Error('snapshot missing');},exec:async()=>({}),destroy(){}});
 const failing=new CodeRunner({createBackend:machineBackend(create)}),seen=[],replies=[];
 failing.addEventListener('runtime-load-error',e=>seen.push(e.detail));
 failing.execute({},'',{source:'x'},d=>replies.push(d));await settle();
 assert.equal(replies.at(-1).runtimeLoad,true);assert.equal(seen.length,1);assert.equal(failing.state,'stopped');
 const {machines,create:make}=fakeMachines();
 const r=new CodeRunner({createBackend:machineBackend(make),idleMs:300_000,now:()=>now,later:(fn,ms)=>{jobs.set(++id,{fn,at:now+ms});return id;},cancel:t=>jobs.delete(t)});
 r.execute({},'',{source:'x'},()=>{});await settle();assert.equal(r.state,'ready');
 now+=300_000;for(const [key,job] of [...jobs])if(job.at<=now){jobs.delete(key);job.fn();}
 assert.equal(r.state,'stopped');assert.equal(machines[0].destroyed,1);assert.equal(r.wasmBytes,0);
});

test('a machine crash while idle is reported like a worker error',async()=>{
 const {runner,machines}=harness();runner.configure('',{});runner.start();await settle();
 runner.execute({},'',{source:'x'},()=>{});await settle();
 const replies=[];runner.execute({},'',{source:'y'},d=>replies.push(d));machines[0].gate=deferred();
 machines[0].context.crash(new Error('emulator out of memory'));
 assert.equal(replies.at(-1).error,'emulator out of memory');assert.equal(runner.state,'stopped');assert.equal(machines[0].destroyed,1);
});

test('the worker backend constructs a module worker for the given URL',()=>{
 const made=[];const saved=globalThis.Worker;
 globalThis.Worker=class{constructor(url,options){made.push([String(url),options]);}};
 try{workerBackend(new URL('https://example.org/run-worker.mjs'))();}finally{globalThis.Worker=saved;}
 assert.deepEqual(made,[['https://example.org/run-worker.mjs',{type:'module'}]]);
});

function lessonFixture(options={}) {
  const machines=[],events=[];
  function create(){
    const machine={
      key:'a'.repeat(64), disk:null, builds:0, execs:[], destroyed:0,
      async boot(){events.push('boot');},
      preparation:{
        async fingerprint(id){events.push('fingerprint '+id);return machine.key;},
        async build(id,{stage,signal}){
          events.push('build '+id);
          const receipt=id+'-'+(++machine.builds);
          stage('Installing '+id,'starting');
          await options.build?.(machine,signal);
          machine.disk=receipt;
          return receipt;
        },
        async verify(id,receipt){
          events.push('verify '+id);
          return options.verify ? options.verify(machine) : receipt===machine.disk;
        },
      },
      async exec(request){
        machine.execs.push(request);
        return {stdout:request.source};
      },
      destroy(){machine.destroyed++;},
    };
    machines.push(machine);
    return machine;
  }
  const runner=new CodeRunner({createBackend:machineBackend(create),...options.clock});
  runner.configure('',{source:'never execute on Start'});
  const run=source=>{
    const replies=[];
    runner.execute({},'',{source},reply=>replies.push(reply));
    return replies;
  };
  return {runner,machines,events,run};
}

test('selection is lazy, preparation reports progress and every submission executes fresh',async t=>{
  const {runner:r,machines,events,run}=lessonFixture();
  t.after(()=>r.release());
  const messages=[];
  r.addEventListener('change',()=>messages.push(r.reason));
  assert.throws(()=>r.prepareLesson('../lib'),TypeError);
  r.prepareLesson('lib');await settle();
  assert.equal(machines.length,0);
  r.start();await settle();
  const [m]=machines;
  assert.equal(r.completedRuns,0);assert.equal(r.lastRunMs,null);
  assert.equal(m.execs.length,0);
  assert.ok(messages.includes('Installing lib'));
  const first=run('one');await settle();
  r.prepareLesson(null);
  r.prepareLesson('lib');await settle();
  const next=run('edited');await settle();
  assert.equal(first.at(-1).stdout,'one');assert.equal(next.at(-1).stdout,'edited');
  assert.equal(m.builds,1);assert.equal(m.execs.length,2);
  assert.equal(events.filter(e=>e==='verify lib').length,4);
  assert.equal(r.boots,1);assert.equal(r.completedRuns,2);
});

test('a direct Run prepares, repairs damaged output and rebuilds changed inputs per VM',async t=>{
  const {runner:r,machines,run}=lessonFixture();
  t.after(()=>r.release());
  r.prepareLesson('lib');run('cold');await settle();
  const [m]=machines;
  m.disk='damaged';run('repair');await settle();
  assert.equal(m.builds,2);
  m.key='b'.repeat(64);run('changed');await settle();
  assert.equal(m.builds,3);assert.equal(m.execs.length,3);
  r.release();run('reset');await settle();
  assert.equal(machines[1].builds,1);assert.equal(m.destroyed,1);
});

test('navigation coalesces, a waiting Run keeps its own recipe, later selection prepares next',async t=>{
  const hold=deferred();
  const {runner:r,machines,events,run}=lessonFixture({build:()=>hold.promise});
  t.after(()=>r.release());
  r.prepareLesson('first');r.start();await settle();
  r.prepareLesson('unused');r.prepareLesson('second');
  const replies=run('mine');
  assert.match(run('other')[0].error,/in progress/);
  r.prepareLesson('third');hold.resolve();await settle();
  assert.equal(replies.at(-1).stdout,'mine');
  assert.deepEqual(events.filter(e=>e.startsWith('build')),['build first','build second','build third']);
  assert.equal(machines[0].execs[0].preparationId,'second');
  assert.equal(machines[0].execs.length,1);assert.equal(r.completedRuns,1);
});

test('stop during background work aborts the installation and queued Run',async()=>{
  const hold=deferred();let signal;
  const {runner:r,machines,events,run}=lessonFixture({build:(_,s)=>{signal=s;return hold.promise;}});
  r.start();await settle();r.prepareLesson('lib');await settle();
  const replies=run('cancel');r.release();hold.resolve();await settle();
  assert.equal(signal.aborted,true);assert.equal(replies.at(-1).cancelled,true);
  assert.equal(machines[0].destroyed,1);assert.equal(machines[0].execs.length,0);
  assert.ok(!events.includes('verify lib'));assert.equal(r.state,'stopped');
});

test('failure, unstable inputs or unverifiable builds fail closed and allow a fresh retry',async()=>{
  for(const failure of [
    {build:()=>{throw Error('install failed');}},
    {build:m=>{m.key='f'.repeat(64);}},
    {verify:()=>false},{verify:()=>undefined},{verify:()=>{throw Error('bad signature');}},
  ]){
    const {runner:r,machines,run}=lessonFixture(failure);
    r.prepareLesson('lib');r.start();const waiting=run('blocked');await settle();
    assert.ok(waiting.at(-1).error);assert.equal(r.state,'stopped');
    assert.equal(machines[0].destroyed,1);assert.equal(machines[0].execs.length,0);
    delete failure.build;delete failure.verify;
    const retry=run('retry');await settle();
    assert.equal(retry.at(-1).stdout,'retry');assert.equal(r.boots,2);r.release();
  }
});

test('machine without preparation cannot accidentally execute a dependent request',async()=>{
  const {runner:r,machines}=harness(),replies=[];
  r.prepareLesson('unknown');r.execute({},'',{source:'blocked'},reply=>replies.push(reply));await settle();
  assert.match(replies.at(-1).error,/cannot prepare/);
  assert.equal(machines[0].execs.length,0);assert.equal(r.state,'stopped');
});

test('a speculative install keeps the old idle deadline and times out safely',async()=>{
  let now=0;
  const clock={idleMs:1000,now:()=>now};
  const {runner:r,machines}=lessonFixture({clock});
  r.start();await settle();now=800;r.prepareLesson('lib');await settle();
  assert.equal(r.deadline,1000);
  now=1000;r.checkIdle();assert.equal(machines[0].destroyed,1);
  const hold=deferred();
  const {runner,run}=lessonFixture({build:()=>hold.promise,clock:{timeoutMs:20}});
  runner.prepareLesson('lib');runner.start();const replies=run('never');
  await new Promise(resolve=>setTimeout(resolve,40));
  assert.match(replies.at(-1).error,/within/);assert.equal(runner.state,'stopped');
  hold.resolve();await settle();assert.equal(runner.completedRuns,0);
});

test('a reused installation cannot change inputs while being checked',async t=>{
  const options={};
  const {runner:r,run,machines}=lessonFixture(options);
  t.after(()=>r.release());
  r.prepareLesson('lib');r.start();await settle();
  options.verify=machine=>{machine.key='e'.repeat(64);return true;};
  const denied=run('blocked');await settle();
  assert.match(denied.at(-1).error,/changed during verification/);
  assert.equal(machines[0].execs.length,0);
  assert.equal(machines[0].destroyed,1);
  delete options.verify;
  const retry=run('edited');await settle();
  assert.equal(retry.at(-1).stdout,'edited');
  assert.equal(machines[1].builds,1);
});

test('a request cannot smuggle a recipe into a plain route or replace the selected recipe',async t=>{
  const {runner:r,events,machines}=lessonFixture();
  t.after(()=>r.release());
  const request={source:'client',preparationId:'unselected'};
  const plain={source:'original'};
  r.execute({},'',plain,()=>{});
  plain.preparationId='late';plain.source='later';
  await settle();
  assert.equal(machines[0].execs[0].source,'original');
  r.execute({},'',request,()=>{});await settle();
  assert.deepEqual(events,['boot']);
  assert.equal(machines[0].execs[0].preparationId,undefined);
  r.prepareLesson('selected');
  r.execute({},'',request,()=>{});await settle();
  assert.equal(machines[0].execs[2].preparationId,'selected');
  assert.equal(request.preparationId,'unselected');
  assert.ok(events.every(e=>!e.includes('unselected')));
});

test('a suspended tab cannot revive an expired machine by navigating or running',async t=>{
  let now=0;
  const {runner:r,machines,run}=lessonFixture({clock:{now:()=>now,idleMs:5000}});
  t.after(()=>r.release());
  r.start();await settle();now=5001;
  r.prepareLesson('lib');await settle();
  assert.equal(r.state,'stopped');assert.equal(machines[0].builds,0);
  assert.equal(machines[0].destroyed,1);
  run('resume');await settle();now+=5001;
  const result=run('after sleep');await settle();
  assert.equal(machines[1].destroyed,1);
  assert.equal(machines[2].builds,1);
  assert.equal(result.at(-1).stdout,'after sleep');
});

test('a route change during the first ready notification inherits the idle deadline',async t=>{
  let now=10;
  const {runner:r,machines}=lessonFixture({clock:{now:()=>now,idleMs:5000}});
  t.after(()=>r.release());
  let moved=false;
  r.addEventListener('change',()=>{
    if(!moved&&r.state==='ready'){moved=true;now+=100;r.prepareLesson('lib');}
  });
  r.start();await settle();
  assert.equal(machines[0].builds,1);
  assert.equal(r.deadline,5010);
  now=5010;r.checkIdle();assert.equal(r.state,'stopped');
});

test('stopping in a boot progress callback prevents boot, including during rapid retry',async t=>{
  const {runner:r,machines}=harness({restore:false});
  t.after(()=>r.release());
  const second=[];
  let once=false;
  r.addEventListener('change',()=>{
    if(!once&&machines.length&&r.busy){
      once=true;r.release();r.execute({},'',{source:'fresh'},msg=>second.push(msg));
    }
  });
  r.configure('',{});r.start();await settle();
  assert.equal(machines[0].boots,0);assert.equal(machines[0].destroyed,1);
  assert.equal(second.at(-1).stdout,'ran fresh');
  assert.equal(second.filter(msg=>msg.stage==='Starting the machine…').length,1);
});
