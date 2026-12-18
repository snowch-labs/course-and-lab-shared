// SPDX-License-Identifier: MIT
// Read only visible text on the remote page. Commands are original test inputs.
const {chromium} = require('playwright');
const {performance} = require('node:perf_hooks');
const {randomInt} = require('node:crypto');
const [kind, local, mode] = process.argv.slice(2);
const live = kind === 'public';
const upstream = 'https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256';
const delay = ms => new Promise(done => setTimeout(done,ms));

async function visit(context, browser, warm) {
  const page = await context.newPage();
  const r = {kind,mode,warm,chromium:browser.version(),ok:false};
  const cdp = await context.newCDPSession(page);
  const sys = await browser.newBrowserCDPSession();
  let bytes=0, complete=0, workers=0, failed=0, start=0;
  let phase='navigation';
  try {
    await cdp.send('Network.enable');
    cdp.on('Network.loadingFinished', e => {bytes+=e.encodedDataLength;complete++;});
    cdp.on('Network.loadingFailed', () => failed++);
    page.on('worker',()=>workers++);
    page.on('dialog', d=>d.dismiss().catch(()=>{}));
    const now = () => Math.round(performance.now()-start);
    const net = () => ({ms:now(),bytes,complete,failed,workers});
    async function cpu() {
      const {processInfo} = await sys.send('SystemInfo.getProcessInfo');
      return Object.fromEntries(processInfo.filter(p=>p.type==='renderer').map(p=>[p.id,p.cpuTime]));
    }
    const initial = await cpu();
    start = performance.now();
    await page.goto(live?upstream:local,{waitUntil:'domcontentloaded',timeout:45000});
    r.dom = now();
    if(live && page.url()!==upstream)throw Error('Unexpected location');
    phase='prompt';
    if (!live) {
      await page.evaluate(async trace => {
        const {bootProfile} = await import('./profiles.mjs');
        const state = {text:'', events:{}};
        const mark = key => {state.events[key] ??= Math.round(performance.now());};
        const vm = await bootProfile('c-dev','./',()=>{state.failed=true;});
        window.study = {vm,state};
        mark('vm');
        if(trace && typeof vm.get_instruction_counter==='function') {
          let count=0, last=vm.get_instruction_counter()>>>0, t=performance.now();
          const sample=()=>{
            const next=vm.get_instruction_counter()>>>0, time=performance.now();
            count+=(next-last)>>>0;
            state.events.maxGap=Math.max(state.events.maxGap||0,Math.ceil(time-t));
            last=next; t=time;
            return count;
          };
          state.sample=sample;
          state.timer=setInterval(sample,100);
        }
        for(const name of ['emulator-ready','emulator-started','emulator-loaded'])
          vm.add_listener(name,()=>mark(name));
        vm.add_listener('serial0-output-byte', n => {
          if(state.sample && !state.events.serial)state.events.serialCount=state.sample();
          mark('serial');
          state.text=(state.text+String.fromCharCode(n)).slice(-2000);
          if(n===10) {
            const line=state.text.trimEnd().split('\n').pop();
            for (const [key,word] of Object.entries({setup:'early console in setup',
                 kernel:'Linux version ',exec:'as init process',disk:'SCSI subsystem initialized',
                 init:'v64-init: loading',handoff:'v64-init: handing off'}))
              if(line.includes(word) && !(key in state.events)){
                mark(key);
                const stamp=line.match(/\[\s*(\d+\.\d+)\]/);
                if(trace && stamp)state.events[key+'GuestMs']=Math.round(Number(stamp[1])*1000);
                if(state.sample)state.events[key+'Count']=state.sample();
              }
          }
        });
        let agent='';
        vm.add_listener('serial1-output-byte',n=>{
          agent=(agent+String.fromCharCode(n)).slice(-100);
          if(agent.includes('AGENT-READY'))mark('agent');
        });
      },mode==='trace');
    }
    async function poll(line='', tag='') {
      let low=0;
      const limit=now()+105000;
      for (;;) {
        const before=now();
        const result=await page.evaluate(({live,line,tag})=>{
          const element=live?document.querySelector('#term_container'):null;
          if(!live && window.study.state.failed) throw Error('Guest stopped');
          const view=live?(element?.innerText||''):window.study.state.text;
          const text=view.replaceAll('\xa0',' ').replaceAll('\r','').trimEnd();
          const prompt=live?/localhost:(~|\/tmp)#$/.test(text):text.endsWith('#');
          const tail=line?text.slice(text.lastIndexOf(line)+line.length):'';
          const ok=prompt && (!line || (text.includes(line) && tail.includes('\n'+tag+'0\n')));
          return {ok, painted:text.length>0,
            boot:/Linux version|\[ *[0-9]+\.[0-9]+\]/.test(text),
            hello:tail.includes('\nHello, C!\n'),
            uptime:tail.match(/\nU([0-9]+\.[0-9]+)\n/)?.[1],
            release:tail.match(/\n(3\.\d+\.\d+)\n/)?.[1],
            gcc:tail.match(/\ncc [^\n]+ (\d+\.\d+\.\d+)/)?.[1]};
        },{live,line,tag});
        const after=now();
        if(result.painted)r.text ??= after;
        if(result.boot)r.bootText ??= after;
        if(result.ok) return {low,after,...result};
        if(after>limit)throw Error('Timed out');
        low=before;
        await delay(15);
      }
    }
    const prompt=await poll();
    r.prompt=[prompt.low,prompt.after];
    r.promptNet=net();
    const used=await cpu();
    r.rendererMs=Math.round(Object.entries(used).reduce((t,[id,x])=>t+x-(initial[id]||0),0)*1000);
    if(!live) r.events=await page.evaluate(()=>{
      const {events,timer,sample}=window.study.state;
      if(sample){clearInterval(timer);events.promptCount=sample();}
      return events;
    });
    // Reduce public resource timing to counts/bytes and timing extrema only.
    r.groups=await page.evaluate(()=>{
      const out={};
      for (const e of performance.getEntriesByType('resource')) {
        if (!e.name.startsWith('http'))continue;
        const path=new URL(e.name).pathname;
        const category=/\.wasm$/.test(path)?'wasm':/\.js$|\.mjs$/.test(path)?'js':
          /\/linux\.bin$|\/vmlinuz[^/]*$|\/bzImage[^/]*$/.test(path)?'kernelLabel':'other';
        const g=out[category]??={n:0,body:0,first:Math.round(e.startTime),last:0};
        g.n++;g.body+=e.encodedBodySize;g.first=Math.min(g.first,Math.round(e.startTime));
        g.last=Math.max(g.last,Math.round(e.responseEnd));
      }
      return out;
    });
    console.error("prompt",prompt.after);
    let seq=0;
    async function issue(label,cmd) {
      phase=label; console.error(phase);
      const tag="Q"+randomInt(100,999)+(++seq)+"=";
      const line=cmd+'; echo '+tag+'$?';
      if(line.length>64)throw Error('Long input');
      if(live) {
        await page.keyboard.type(line,{delay:12});
        await delay(200);
        const echo=await page.locator('#term_container').evaluate((el,line)=>
          el.innerText.replaceAll('\xa0',' ').trimEnd().endsWith(line),line);
        if(!echo) throw Error('Echo mismatch');
      }
      const begin=now();
      if(live)await page.keyboard.press('Enter');
      else await page.evaluate(s=>window.study.vm.serial0_send(s+'\n'),line);
      const result=await poll(line,tag);
      r[label]=result.after-begin;
      if(result.uptime)r[label+'Value']=Number(result.uptime);
      if(result.release)r.release=result.release;
      if(result.gcc)r.gcc=result.gcc;
      if(live)await delay(210);
      return result;
    }
    const uptime='read t rest </proc/uptime; echo U$t';
    r.usable=(await issue('uptime',uptime)).after;
    if(!r.uptimeValue)throw Error('Uptime missing');
    if(mode==='cold'){
      if(!live)await issue('cd','cd /tmp');
      await issue('head',"echo '#include <stdio.h>' > x.c");
      await issue('body',"echo 'int main(void){puts(\"Hello, C!\");}' >>x.c");
      const first=await issue('first','cc x.c -o a1 && ./a1');
      if(!first.hello) throw Error('Bad output');
      r.elapsed=first.after;
      r.firstNet=net();
      if(!(await issue('again','cc x.c -o a2 && ./a2')).hello)throw Error('Bad repeat');
      await issue('version','cc --version');
      if(!r.gcc)throw Error('Compiler missing');
    }
    if(mode==='cpu'){
      if(!live)await issue('cd','cd /tmp');
      // Same hot loop on x86-64. Validate the low 32 bits after 20M updates.
      const code=['.globl _start','_start: mov $1,%eax','mov $20000000,%ecx',
        '1: imul $1664525,%eax,%eax','add $1013904223,%eax','dec %ecx',
        'jnz 1b','xor %edi,%edi','cmp $654669057,%eax','setne %dil',
        'mov $60,%eax','syscall'];
      for(const [i,line] of code.entries())
        await issue('line'+i,"echo '"+line+"' "+(i?'>>':'>')+'x.s');
      await issue('build','cc -nostdlib -static x.s -o loop');
      for(let i=0;i<4;i++) {
        await issue('empty'+i,':');
        await issue('loop'+i,'./loop');
      }
    }
    if(live) {
      await issue('os','cat /etc/alpine-release');
      if(!r.release)throw Error('Release missing');
    }
    await issue('timeEnd',uptime);
    r.end=now();
    r.ok=true;
  } catch {r.failure=phase;}
  finally {
    console.log(JSON.stringify(r));
    if(!live)await page.evaluate(()=>window.study?.vm.destroy()).catch(()=>{});
    await page.close();
    await sys.detach();
  }
  if(!r.ok)throw Error('Incomplete trial');
}

(async()=>{
  if(!live && !/^http:\/\/127\.0\.0\.1:\d+\/$/.test(local)) throw Error('Expected loopback');
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM});
  try{
    const context=await browser.newContext({serviceWorkers:'block'});
    await visit(context,browser,false);
    if(mode==='pair'||mode==='cachepair')await visit(context,browser,true);
  } finally {await browser.close();}
})().catch(()=>{process.exitCode=1;});
