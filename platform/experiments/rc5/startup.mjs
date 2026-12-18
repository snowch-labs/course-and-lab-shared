// SPDX-License-Identifier: MIT
import {idleCompiler} from './idle.mjs';

export async function prepare(vm, {chapter, bytecode, prefetch, read, prompt, command, signal}) {
  signal.throwIfAborted();
  if(chapter && !['first-program','building-libraries'].includes(chapter)) throw Error('Unknown chapter');
  const compiler = () => vm.prepareCompiler();
  const early = prefetch && compiler();
  const archive = chapter ? chapter+'.tgz' : 'course.tgz';
  const files = [archive,'support.tar','start.sh'];
  if (bytecode) files.push('modules.tar');
  const data = Promise.all(files.map(file => read(file,signal)));
  const [,inputs] = await Promise.all([prompt(),data,early]);
  signal.throwIfAborted();
  if (!prefetch) await compiler();
  for (const [i,file] of files.entries()) {
    signal.throwIfAborted();
    await vm.create_file('/'+(i===0?'course.tgz':file),inputs[i]);
  }
  signal.throwIfAborted();
  const cache = 'mkdir /tmp/cache && tar xf /mnt/host/modules.tar -C /tmp/cache && export PYTHONPYCACHEPREFIX=/tmp/cache && ';
  await command('setup',(bytecode?cache:'')+'. /mnt/host/start.sh',/\nLAB_READY\n/);
}

async function readChecked(name, spec, signal) {
  const response = await fetch(name,{signal,redirect:'error',credentials:'omit'});
  if (response.status!==200 || Number(response.headers.get('content-length'))!==spec.bytes)
    throw Error('Wrong asset size');
  const bytes = new Uint8Array(await response.arrayBuffer());
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  if (bytes.length!==spec.bytes || Array.from(hash,b=>b.toString(16).padStart(2,'0')).join('')!==spec.sha256)
    throw Error('Wrong asset digest');
  return bytes;
}

export async function trial({mode,inventory}) {
  if(!/^(control|chapter|cache|both|combined|idle|cancel)(\/(first-program|building-libraries))?$/.test(mode))
    throw Error('Unknown trial');
  const [variant,lesson='first-program'] = mode.split('/');
  const library = lesson==='building-libraries';
  const chapter = ['chapter','both','combined','idle','cancel'].includes(variant) ? lesson : null;
  const bytecode = ['cache','both','combined','idle','cancel'].includes(variant);
  const prefetch = ['combined','idle','cancel'].includes(variant);
  const {bootProfile} = await import('./loader.mjs');
  const owner=new AbortController(), signal=owner.signal;
  const r={}, mark=k=>r[k]=Math.round(performance.now());
  let text='',agent='',fatal;
  const vm=await bootProfile('c-dev','./',e=>{fatal=e;},{signal});
  vm.add_listener('serial0-output-byte',n=>{text=(text+String.fromCharCode(n)).slice(-4096);});
  vm.add_listener('serial1-output-byte',n=>{agent=(agent+String.fromCharCode(n)).slice(-1024);});
  async function wait(label,test) {
    const limit=performance.now()+160000;
    while(!test()) {
      if(fatal || /LAB_EXCHANGE_FAILED|Kernel panic/.test(text) || performance.now()>limit)
        throw Error('Guest failed during '+label);
      await new Promise(resolve=>setTimeout(resolve,5));
    }
  }
  const ready=()=>text.endsWith('# ');
  async function command(label,line,pattern) {
    text='';
    vm.serial0_send(line+'; echo RESULT=$?\n');
    await wait(label,()=>ready() && /\nRESULT=\d+\r?\n/.test(text));
    const output=text.replaceAll('\r','');
    if(!output.includes('\nRESULT=0\n') || !pattern.test(output)) throw Error('Check failed during '+label);
    mark(label);
  }
  try {
    await prepare(vm,{chapter,bytecode,prefetch,signal,command,
      read:(name,s)=>readChecked(name,inventory['/'+name],s),
      prompt:async()=>{await wait('boot',()=>ready() && agent.includes('AGENT-READY'));mark('shell');}});
    if (variant==='idle' || variant==='cancel') {
      const beforeRun=idleCompiler({signal,delay:200,probe:async cancel=>{
        mark('probe');
        text='';
        vm.serial0_send("echo RC5_PROBE; printf 'int main(void){return 0;}' | cc -x c - -o /dev/null; echo PROBE_STATUS=$?\n");
        const interrupt=()=>{if (!ready() && !signal.aborted) vm.serial0_send('\x03');};
        cancel.addEventListener('abort',interrupt,{once:true});
        try {
          await wait('probe',()=>ready() && (cancel.aborted || /\nPROBE_STATUS=\d+\r?\n/.test(text)));
          if (!cancel.aborted && !/\nPROBE_STATUS=0\r?\n/.test(text)) throw Error('Probe failed');
          mark('settled');
        } finally {cancel.removeEventListener('abort',interrupt);}
      }});
      if (variant==='cancel') {
        await wait('probe start',()=>/\nRC5_PROBE\r?\n/.test(text));
        await new Promise(resolve=>setTimeout(resolve,150));
      } else await wait('probe finish',()=>r.settled);
      mark('request');
      await beforeRun();
    } else mark('request');
    const run='make example EXAMPLE='+(library?'building-libraries-6':'first-program-1 RUN_ONLY=1');
    const check=library?/PASS library lesson 6: abi=1 value=18/:/\nHello, C!\n/;
    await command('first',run,check);
    r.bytes=performance.getEntriesByType('resource').reduce((sum,e)=>sum+e.encodedBodySize,0);
    await command('repeat',run,check);
    return r;
  } finally {owner.abort();await vm.destroy();}
}
