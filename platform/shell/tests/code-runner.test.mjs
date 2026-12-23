// Copyright © 2026 Christopher Snow.
import test from 'node:test';
import assert from 'node:assert/strict';
import {CodeRunner,replyOutcome,replyOutcomes} from '../src/code-runner.mjs';
import {elapsedTime} from '../src/code-runner-settings.mjs';
function fixture(options={}){
 let now=0,id=0;const jobs=new Map(),workers=[];
 const runner=new CodeRunner({makeWorker:()=>{const worker={sent:[],postMessage(data){this.sent.push(data);},terminate(){this.dead=true;},reply(data){this.onmessage({data});}};workers.push(worker);return worker;},idleMs:300_000,...options,now:()=>now,later:(fn,ms)=>{jobs.set(++id,{fn,at:now+ms});return id;},cancel:id=>jobs.delete(id)});
 return {runner,workers,advance:ms=>{now+=ms;for(const [id,job]of [...jobs])if(jobs.has(id)&&job.at<=now){jobs.delete(id);job.fn();}}};
}
test('reuses one worker across clients, while messages/results belong to each current run',()=>{
 const {runner:r,workers:w}=fixture(),a=[],b=[],first={};
 r.execute(first,'worker',{source:'one'},data=>a.push(data));w[0].reply({stage:'Compiling',ready:true});w[0].reply({stdout:'1'});
 r.detach(first);assert.equal(r.state,'ready');assert.equal(w[0].dead,undefined);
 r.execute({},'worker',{source:'two'},data=>b.push(data));w[0].reply({stdout:'2'});
 assert.equal(w.length,1);assert.equal(r.boots,1);assert.equal(a.at(-1).stdout,'1');assert.equal(b.at(-1).stdout,'2');
});
test('idle release counts from completion and never interrupts a running job',()=>{
 const {runner:r,workers:w,advance}=fixture();r.timeoutMs=900_000;
 r.execute({},'worker',{},()=>{});advance(300_001);assert.equal(w[0].dead,undefined);
 w[0].reply({stdout:'done'});advance(299_999);assert.equal(r.state,'ready');advance(1);assert.equal(r.state,'stopped');assert.ok(w[0].dead);
});
test('explicit stop cancels the owner, ignores late replies and allows a fresh worker',()=>{
 const {runner:r,workers:w}=fixture(),a=[],b=[];r.execute({},'worker',{},d=>a.push(d));r.release();assert.equal(a.at(-1).cancelled,true);
 r.execute({},'worker',{},d=>b.push(d));w[0].reply({stdout:'stale'});assert.equal(b.length,0);w[1].reply({stdout:'new'});assert.equal(b.at(-1).stdout,'new');assert.equal(r.boots,2);
});
test('timeout and crashes release memory and next run can start again',()=>{
 const {runner:r,workers:w,advance}=fixture(),replies=[];r.execute({},'worker',{},d=>replies.push(d));advance(90_000);assert.match(replies.at(-1).error,/timed out/);assert.equal(r.worker,null);
 r.execute({},'worker',{},d=>replies.push(d));w[1].onerror({message:'crashed'});assert.equal(replies.at(-1).error,'crashed');assert.equal(r.state,'stopped');
});
test('a second client cannot replace the busy job, and detaching another client cannot cancel it',()=>{
 const {runner:r,workers:w}=fixture(),owner={},other={},a=[],b=[];r.execute(owner,'worker',{},d=>a.push(d));r.execute(other,'worker',{},d=>b.push(d));assert.match(b[0].error,/in progress/);r.detach(other);assert.equal(w[0].dead,undefined);w[0].reply({stdout:'owner'});assert.equal(a.at(-1).stdout,'owner');
});
test('manual startup prepares without running code, and compile errors keep the toolchain ready',()=>{
 const {runner:r,workers:w}=fixture();r.configure('worker',{assets:{verified:true}});r.start();assert.equal(w[0].sent[0].type,'prepare');w[0].reply({prepared:true});assert.equal(r.state,'ready');assert.equal(r.reason,'Ready to compile and run your code.');assert.equal(r.completedRuns,0);assert.equal(r.lastRunMs,null);
 r.execute({},'worker',{},()=>{});w[0].reply({compileError:true,diagnostics:'bad source'});assert.equal(r.state,'ready');assert.equal(r.boots,1);
});

test('Compile during manual startup waits, then runs automatically on the same worker',()=>{
 const {runner:r,workers:w}=fixture(),client={},replies=[];r.configure('worker',{assets:{}});r.start();
 r.execute(client,'worker',{source:'queued'},d=>replies.push(d));assert.equal(w[0].sent.length,1);assert.match(replies[0].stage,/Waiting/);
 w[0].reply({prepared:true});assert.equal(w[0].sent.length,2);assert.equal(w[0].sent[1].source,'queued');assert.equal(r.boots,1);
 w[0].reply({stdout:'7'});assert.equal(replies.at(-1).stdout,'7');assert.equal(r.state,'ready');
});
test('stopping or detaching a queued compile cancels startup without running that code',()=>{
 for(const detach of [false,true]){
  const {runner:r,workers:w}=fixture(),client={},replies=[];r.configure('worker',{});r.start();r.execute(client,'worker',{source:'never run'},d=>replies.push(d));
  if(detach)r.detach(client);else r.release();assert.equal(replies.at(-1).cancelled,true);assert.equal(w[0].sent.length,1);assert.equal(r.state,'stopped');
 }
});
test('startup errors reach the queued compile without leaving an editor waiting',()=>{
 const {runner:r,workers:w}=fixture(),replies=[];r.configure('worker',{});r.start();r.execute({},'worker',{source:'queued'},d=>replies.push(d));w[0].reply({error:'missing binary'});
 assert.equal(replies.at(-1).error,'missing binary');assert.equal(r.state,'stopped');assert.equal(r.pending,null);
});

test('default idle policy is thirty minutes and settings keep the last completion as the deadline origin',()=>{
 assert.equal(new CodeRunner().idleMs,1800000);
 const {runner:r,workers:w,advance}=fixture();r.execute({},'worker',{},()=>{});w[0].reply({stdout:'done'});advance(240000);
 r.setIdleMinutes(30);advance(1560000-1);assert.equal(r.state,'ready');advance(1);assert.equal(r.state,'stopped');
});
test('shortening an expired idle policy releases memory; changing it during a run does not interrupt code',()=>{
 const {runner:r,workers:w,advance}=fixture({idleMs:1800000,timeoutMs:3600000});r.execute({},'worker',{},()=>{});r.setIdleMinutes(5);advance(600000);assert.equal(w[0].dead,undefined);
 w[0].reply({stdout:'done'});r.setIdleMinutes(30);advance(600000);r.setIdleMinutes(5);assert.equal(r.state,'stopped');assert.equal(r.wasmBytes,0);
});
test('telemetry updates allocation without completing a job; elapsed time includes queued startup and survives memory release',()=>{
 const {runner:r,workers:w,advance}=fixture();r.configure('worker',{});r.start();advance(1000);r.execute({},'worker',{source:'queued'},()=>{});advance(2000);
 w[0].reply({telemetry:{wasmBytes:67108864}});assert.ok(r.busy);assert.equal(r.wasmBytes,67108864);assert.equal(r.lastRunMs,null);
 w[0].reply({prepared:true,wasmBytes:67108864});advance(1500);w[0].reply({stdout:'done',wasmBytes:67108864});assert.equal(r.lastRunMs,3500);assert.equal(r.completedRuns,1);
 r.release();assert.equal(r.wasmBytes,0);assert.equal(r.lastRunMs,3500);
});
test('Python program errors keep the toolchain and do not count as completed runs',()=>{
 const {runner:r,workers:w}=fixture(),replies=[];
 r.execute({},'',{},reply=>replies.push(reply));w[0].reply({error:'SyntaxError',programError:true});
 assert.equal(r.state,'ready');assert.equal(r.boots,1);assert.equal(r.completedRuns,0);assert.equal(r.lastRunMs,null);assert.equal(replies.at(-1).error,'SyntaxError');
 r.execute({},'',{},()=>{});w[0].reply({stdout:'recovered'});assert.equal(r.boots,1);assert.equal(r.completedRuns,1);
});
test('only infrastructure download failures emit runtime recovery',()=>{
 const {runner:r,workers:w}=fixture(),seen=[];r.addEventListener('runtime-load-error',event=>seen.push(event.detail));
 r.execute({},'worker',{},()=>{});w[0].reply({error:'name is not defined',programError:true});assert.equal(seen.length,0);
 r.execute({},'worker',{},()=>{});w.at(-1).reply({error:'archive unavailable',runtimeLoad:true});assert.equal(seen.length,1);assert.equal(seen[0].error,'archive unavailable');
});

test('a worker import failure during startup opens infrastructure recovery',()=>{
 const {runner:r,workers:w}=fixture(),seen=[];r.addEventListener('runtime-load-error',event=>seen.push(event.detail));r.execute({},'worker',{},()=>{});w[0].onerror({message:'Worker import failed'});assert.equal(seen.length,1);assert.equal(seen[0].runtimeLoad,true);
});

test('availability follows actual lifecycle, not normal program results',()=>{
 const {runner:r,workers:w}=fixture();assert.equal(r.availability,'neutral');
 r.execute({},'worker',{},()=>{});assert.equal(r.availability,'busy');
 w[0].reply({stage:'Running'});assert.equal(r.availability,'busy');
 w[0].reply({stdout:'done'});assert.equal(r.availability,'ready');
 r.execute({},'worker',{},()=>{});w[0].reply({error:'SyntaxError',programError:true});assert.equal(r.availability,'ready');
 r.execute({},'worker',{},()=>{});w[0].onerror({message:'Crash'});assert.equal(r.availability,'unavailable');
 r.execute({},'worker',{},()=>{});assert.equal(r.availability,'busy');
 w[1].reply({stdout:'recovered'});assert.equal(r.availability,'ready');r.release();assert.equal(r.availability,'neutral');
 r.execute({},'worker',{},()=>{});r.release();assert.equal(r.availability,'neutral');
});

// Added in the shared component: configured text and derived timeout wording.
import {cudaPythonLab} from '../presets/cuda-python-lab.mjs';
test('configured messages replace lifecycle text; the cuda-python-lab preset keeps its Python wording',()=>{
 const {runner:r,workers:w}=fixture({messages:cudaPythonLab.runner.messages});
 r.configure('worker',{mode:'python'});r.start();w[0].reply({prepared:true});assert.equal(r.reason,'Ready to run Python.');
 r.release();r.configure('worker',{mode:'cuda'});r.start();w[1].reply({prepared:true});assert.equal(r.reason,'Ready to compile and run your code.');
 const custom=fixture({messages:{ready:'Machine ready.',idle:'Run a command to start the machine.'}});
 assert.equal(custom.runner.reason,'Run a command to start the machine.');
 custom.runner.execute({},'',{},()=>{});custom.workers[0].reply({stdout:'ok'});assert.equal(custom.runner.reason,'Machine ready.');
});
test('the timeout message states the configured limit; 90 s reproduces the original text exactly',()=>{
 const {runner:r,advance}=fixture(),replies=[];r.execute({},'',{},d=>replies.push(d));advance(90_000);
 assert.equal(replies.at(-1).error,'The run timed out after 90 seconds. Your code and previous results are kept.');
 const short=fixture({timeoutMs:30_000}),seen=[];short.runner.configure('',{});short.runner.start();short.runner.execute({},'',{},d=>seen.push(d));short.advance(30_000);
 assert.equal(seen.at(-1).error,'The code runner could not finish starting within 30 seconds. Your code and previous results are kept.');
});
test('createBackend is accepted as the backend factory name',()=>{
 let made=0;const r=new CodeRunner({createBackend:()=>{made++;return {postMessage(){},terminate(){}};}});
 r.execute({},'',{},()=>{});assert.equal(made,1);assert.equal(r.boots,1);r.release();
});

test('late timeout and synchronous shutdown errors cannot stop a replacement port',()=>{
 const timers=[],ports=[];
 const r=new CodeRunner({later:fn=>timers.push(fn),cancel:()=>{},createBackend:()=>{
   const worker={postMessage(){},terminate(){this.onerror({message:'shutdown'});}};
   ports.push(worker);return worker;
 }});
 const first=[],next=[];
 r.execute({},'',{},reply=>first.push(reply));r.release();
 assert.deepEqual(first.map(x=>x.cancelled),[true]);
 r.execute({},'',{},reply=>next.push(reply));
 timers[0]();
 assert.equal(r.worker,ports[1]);assert.deepEqual(next,[]);
 ports[1].onmessage({data:{stdout:'fresh'}});
 assert.equal(next.at(-1).stdout,'fresh');r.release();
});

test('the outcome of a start or run follows the reply the lesson gets',()=>{
 const run=(reply,options)=>{const f=fixture(options);f.runner.execute({},'worker',{},()=>{});assert.equal(f.runner.outcome,null,'nothing has ended yet');reply(f);return f;};
 assert.equal(run(({workers:w})=>w[0].reply({stdout:'1'})).runner.outcome,'finished','a reply that says nothing about the end is no success');
 assert.equal(run(({workers:w})=>w[0].reply({stdout:'1',outcome:'done'})).runner.outcome,'done');
 assert.equal(run(({workers:w})=>w[0].reply({compileError:true})).runner.outcome,'build-failed');
 assert.equal(run(({workers:w})=>w[0].reply({error:'x',programError:true})).runner.outcome,'run-failed');
 const running=w=>w[0].reply({stage:'Running',phase:'running'});
 assert.equal(run(({workers:w})=>w[0].reply({error:'x'})).runner.outcome,'start-failed');
 assert.equal(run(({workers:w})=>{running(w);w[0].reply({error:'x'});}).runner.outcome,'failed');
 assert.equal(run(({workers:w})=>w[0].onerror({message:'x'})).runner.outcome,'start-failed');
 assert.equal(run(({workers:w})=>{running(w);w[0].onerror({message:'x'});}).runner.outcome,'failed');
 assert.equal(run(({advance})=>advance(90_000)).runner.outcome,'start-failed');
 assert.equal(run(({workers:w,advance})=>{running(w);advance(90_000);}).runner.outcome,'failed');
 assert.equal(run(({runner:r})=>r.release()).runner.outcome,'stopped');
 const thrown=new CodeRunner({makeWorker(){throw new Error('no');}});thrown.execute({},'worker',{},()=>{});assert.equal(thrown.outcome,'start-failed');
});
test('an idle release keeps the outcome of a run, but a prepared environment is no longer ready',()=>{
 let {runner:r,workers:w}=fixture();r.execute({},'worker',{},()=>{});w[0].reply({stdout:'1',outcome:'done'});r.release();assert.equal(r.outcome,'done');
 ({runner:r,workers:w}=fixture());r.configure('worker',{});r.start();w[0].reply({prepared:true});assert.equal(r.outcome,'prepared');r.release();assert.equal(r.outcome,'stopped');
 ({runner:r,workers:w}=fixture());r.configure('worker',{});r.start();w[0].reply({prepared:true});w[0].onerror({message:'x'});assert.equal(r.outcome,'failed');
});
test('the outcome is set before anyone is told that the run ended',()=>{
 const {runner:r,workers:w}=fixture(),seen=[];r.addEventListener('change',()=>{if(!r.busy)seen.push(r.outcome);});
 r.execute({},'worker',{},()=>seen.push(r.outcome));w[0].reply({stdout:'1',outcome:'done'});assert.deepEqual(seen,['done','done']);
});
test('the course says how a run ended, and success is never taken from anything else',t=>{
 const warned=[];t.mock.method(console,'warn',message=>warned.push(message));
 for(const outcome of replyOutcomes)assert.equal(replyOutcome({outcome}),outcome);
 assert.deepEqual(replyOutcomes,['done','program-failed','timed-out','build-failed','no-compiler','stopped']);
 // An error flag beats a claim of success, and a plainer failure beats the flag.
 assert.equal(replyOutcome({outcome:'done',compileError:true}),'build-failed');
 assert.equal(replyOutcome({outcome:'done',error:'x',programError:true}),'run-failed');
 assert.equal(replyOutcome({outcome:'stopped',error:'x',programError:true}),'stopped');
 assert.deepEqual(warned,[]);
 for(const outcome of ['ok','prepared','failed',0,null])assert.equal(replyOutcome({outcome}),'finished',String(outcome));
 assert.equal(warned.length,5);assert.match(warned[0],/unknown reply outcome: ok\. Use one of done, program-failed/);
 // The shell reads no output and no exit status: it does not know the course's fields.
 assert.equal(replyOutcome({run:{status:139},stdout:'crash'}),'finished');
});
test('an outcome is cleared when the next run begins, and a run that never ran has no time',()=>{
 const {runner:r,workers:w,advance}=fixture();
 for(const outcome of ['no-compiler','build-failed','stopped']){r.execute({},'worker',{},()=>{});assert.equal(r.outcome,null,'before '+outcome);advance(10);w[0].reply({outcome});assert.equal(r.outcome,outcome);assert.equal(r.completedRuns,0);assert.equal(r.lastRunMs,null);}
 r.execute({},'worker',{},()=>{});advance(10);w[0].reply({outcome:'done'});assert.equal(r.lastRunMs,10);assert.equal(r.completedRuns,1);
});
test('a failed run keeps the last successful time',()=>{
 const {runner:r,workers:w,advance}=fixture();
 const run=(ms,reply)=>{r.execute({},'worker',{},()=>{});advance(ms);w[0].reply(reply);};
 run(10,{outcome:'program-failed'});assert.equal(r.lastRunMs,null,'no success yet');assert.equal(elapsedTime(r.lastRunMs),'No successful run yet');
 run(20,{outcome:'done'});assert.equal(r.lastRunMs,20);
 for(const reply of [{outcome:'program-failed',status:3},{outcome:'timed-out'},{outcome:'build-failed'},{outcome:'no-compiler'},{outcome:'stopped'},{compileError:true},{error:'x',programError:true}]){
  run(500,reply);assert.equal(r.lastRunMs,20,JSON.stringify(reply));
 }
 // A course that sends no outcome keeps its time as before: the shell cannot tell.
 run(30,{stdout:'done'});assert.equal(r.lastRunMs,30);
 run(40,{outcome:'done'});assert.equal(r.lastRunMs,40);
});
