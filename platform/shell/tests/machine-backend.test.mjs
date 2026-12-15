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
