// Copyright © 2026 Christopher Snow.
import test from 'node:test';
import assert from 'node:assert/strict';
import {defineShell,storageNames} from '../src/config.mjs';
import {preferenceKeys} from '../src/code-runner-settings.mjs';
import {cudaPythonLab} from '../presets/cuda-python-lab.mjs';

const networkLab=defineShell({appId:'network-lab',appName:'Network Lab',runner:{label:'Lab machine'}});

test('the cuda-python-lab preset reproduces that course\'s storage names exactly',()=>{
 const names=storageNames(cudaPythonLab,'https://example.org/cuda-python-lab/');
 assert.deepEqual(names.localStorage,['cuda-python-lab:code-runner-idle-minutes','cuda-python-lab:code-runner-intro:3']);
 assert.equal(names.sessionStoragePrefix,'cuda-python-lab:restart:');
 assert.equal(names.cachePrefix,'cuda-python-lab:https://example.org/cuda-python-lab/:');
 assert.equal(names.downloadIdPrefix,'cuda-python-lab-');
 assert.deepEqual(names.events,['cuda-python-lab:runner-ready','cuda-python-lab:lesson-changed','cuda-python-lab:before-restart']);
 assert.equal(names.globalName,'cudaPythonCodeRunner');
});

test('two app configurations share no storage key, cache prefix, event or global, even at one base URL',()=>{
 const base='https://example.org/labs/';
 const a=storageNames(cudaPythonLab,base),b=storageNames(networkLab,base);
 const flat=n=>[...n.localStorage,n.sessionStoragePrefix,n.cachePrefix,n.downloadIdPrefix,...n.events,n.globalName];
 for(const name of flat(a))for(const other of flat(b))assert.ok(!name.startsWith(other)&&!other.startsWith(name),`${name} overlaps ${other}`);
 assert.equal(b.globalName,'networkLabCodeRunner');
});

test('every section receives appId; invalid identities are rejected',()=>{
 for(const section of ['runner','appStatus','restart','offline'])assert.equal(networkLab[section].appId,'network-lab');
 assert.equal(networkLab.offline.appName,'Network Lab');
 for(const appId of ['','Network Lab','net/lab','-x',undefined])assert.throws(()=>defineShell({appId,appName:'x'}));
 assert.throws(()=>defineShell({appId:'x'}),/appName/);
 assert.throws(()=>preferenceKeys({}),/appId/);
 assert.deepEqual(preferenceKeys({idle:'a',intro:'b'}),{idle:'a',intro:'b'});
});

test('the restart participant stores snapshots under its own app key',async()=>{
 const listeners=new Map(),session=new Map();
 const saved={...globalThis};
 Object.assign(globalThis,{location:new URL('https://example.org/labs/?download=1&gpu-release=x#lesson/one'),
  addEventListener:(type,fn)=>listeners.set(type,fn),dispatchEvent:()=>true,
  sessionStorage:{getItem:k=>session.get(k)??null,setItem:(k,v)=>session.set(k,String(v)),removeItem:k=>session.delete(k)},
  document:{readyState:'complete',querySelectorAll:()=>[],querySelector:()=>null},scrollX:0,scrollY:0,
  CustomEvent:class{constructor(type,init){this.type=type;this.detail=init.detail;}}});
 try{
  const {createRestartParticipant}=await import('../src/restart-participant.mjs');
  for(const config of [cudaPythonLab.restart,networkLab.restart]){
   const participant=createRestartParticipant(config);participant.registerReadingState({flush:async()=>{}});
   await participant.saveReadingState();
  }
  assert.deepEqual([...session.keys()].sort(),['cuda-python-lab:restart:/labs/:reading-v2','network-lab:restart:/labs/:reading-v2']);
 }finally{for(const key of ['location','addEventListener','dispatchEvent','sessionStorage','document','scrollX','scrollY','CustomEvent'])if(key in saved)globalThis[key]=saved[key];else delete globalThis[key];}
});

test('the recovery page reads the theme under the key Settings uses, unless the course names another',()=>{
  const course=extra=>defineShell({appId:'network-lab',appName:'Network Lab',...extra}).offline.recoveryPage;
  assert.equal(course({}),undefined);
  assert.deepEqual(course({header:{themeKey:'kept'},offline:{recoveryPage:{lang:'en-GB'}}}),{themeKey:'kept',lang:'en-GB'});
  assert.equal(course({header:{themeKey:'kept'},offline:{recoveryPage:{themeKey:'other'}}}).themeKey,'other');
});
