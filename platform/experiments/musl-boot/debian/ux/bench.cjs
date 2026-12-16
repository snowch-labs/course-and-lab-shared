// SPDX-License-Identifier: MIT
// Browser-only measurements. No request interception or injected VM state.
const {chromium} = require('playwright');
const {performance} = require('node:perf_hooks');
const assert = require('node:assert/strict');

async function trial(browser, context, site, profile, editing) {
  const page = await context.newPage();
  try {
    await page.goto(site);
    const session = await context.newCDPSession(page);
    await session.send('Performance.enable');
    let peak = 0;
    const sample = async () => {
      const info = await browser.newBrowserCDPSession();
      try {
        const {processInfo} = await info.send('SystemInfo.getProcessInfo');
        const rss = processInfo.filter(p => p.type.toLowerCase()==='renderer').reduce((total,p) => {
          try {
            const raw = require('node:fs').readFileSync('/proc/'+p.id+'/status','utf8');
            return total + Number(raw.match(/VmRSS:\s+(\d+)/)?.[1]||0);
          } catch {return total;}
        },0);
        peak = Math.max(peak,rss);
      } finally { await info.detach(); }
    };
    const poll = setInterval(() => sample().catch(()=>{}),1000);
    try {
      const data = await page.evaluate(async ({profile,editing}) => {
        performance.setResourceTimingBufferSize(1500);
        const start=performance.now(), now=()=>Math.round(performance.now()-start);
        const result={};
        const traffic=() => {
          const entries=performance.getEntriesByType('resource').filter(e => e.startTime>=start && e.name.startsWith(location.origin));
          return [entries.reduce((n,e)=>n+e.transferSize,0),entries.filter(e=>e.name.endsWith('.bin') && /\/(base|c-dev)\//.test(e.name)).length];
        };
        const {bootProfile}=await import('./profiles.mjs');
        let fatal, log='', agent='', prompts=0;
        const vm=await bootProfile(profile,'./',e=>{fatal=e;});
        result.vm=now();
        vm.add_listener('serial1-output-byte',b=>{
          agent=(agent+String.fromCharCode(b)).slice(-400);
          if(!result.agent && agent.includes('AGENT-READY')) result.agent=now();
        });
        vm.add_listener('serial0-output-byte',b=>{
          log=(log+String.fromCharCode(b)).slice(-3000);
          if (!result.serial) result.serial=now();
          if(log.endsWith('# ')) prompts++;
        });
        const wait=async (test,timeout=180000)=>{
          const t=now();
          while(!test()) {
            if(fatal) throw fatal;
            if(now()-t>timeout || log.includes('v64-init: stopped')) throw Error(log.slice(-500));
            await new Promise(r=>setTimeout(r,20));
          }
        };
        async function line(text,expected) {
          log='';
          const before=prompts;
          vm.serial0_send(text+'\n');
          await wait(()=>prompts>before);
          return expected.test(log);
        }
        try {
          await wait(()=>prompts>0);
          result.prompt=now();
          result.shellNet=traffic();
          if(!await line('test -f /run/lab/sysinit && echo RO'+"''"+'OT_OK',/\nROOT_OK\r?\n/)) throw Error('Root missing: '+log);
          result.ready=now();
          if(profile==='c-dev') {
            const compile="gcc /tmp/a.c -o /tmp/a && /tmp/a && echo C_''OK";
            if(!await line("echo 'int main(void){return 0;}' >/tmp/a.c && "+compile,/\nC_OK\r?\n/)) throw Error(log);
            result.first=now();
            result.firstNet=traffic();
            if(!await line(compile,/\nC_OK\r?\n/)) throw Error(log);
            result.repeat=now()-result.first;
          }
          if(editing) {
            result.backspace=await line('echo ABX\x7fC',/\nABC\r?\n/);
            result.left=await line('echo AC\x1b[DB',/\nABC\r?\n/);
            await line('echo HISSAMPLE',/\nHISSAMPLE\r?\n/);
            result.history=await line('\x1b[A',/\nHISSAMPLE\r?\n/);
            await line('touch /tmp/uniqueFile123',/.*/);
            result.tab=await line('echo /tmp/uniqueFi\t',/\n\/tmp\/uniqueFile123 *\r?\n/);
            result.cwd=await line('cd /tmp && pwd',/\n\/tmp\r?\n/)&&log.includes('/tmp# ');
            log='';
            const previous=prompts;
            vm.serial0_send('sleep 10\n');
            await new Promise(r=>setTimeout(r,800));
            const sent=now();
            vm.serial0_send('\x03');
            await wait(()=>prompts>previous,30000);
            result.interrupt=now()-sent;
            result.recover=await line("echo BACK''_OK",/\nBACK_OK\r?\n/);
          }
          return result;
        } finally { vm.destroy(); }
      },{profile,editing});
      return {...data,peakKiB:peak};
    } finally { clearInterval(poll); }
  } finally { await page.close(); }
}

async function main() {
  const [site,profile,mode] = process.argv.slice(2);
  assert(['base','c-dev'].includes(profile));
  const start=performance.now();
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM});
  const launch=Math.round(performance.now()-start);
  try {
    const context=await browser.newContext({serviceWorkers:'block'});
    for(const cache of (mode==='edit'?['cold']:['cold','warm'])) {
      const row={profile,cache,launch:cache==='cold'?launch:0};
      try { Object.assign(row,await trial(browser,context,site,profile,mode==='edit')); }
      catch(error){row.error=String(error);process.exitCode=1;}
      console.log(JSON.stringify(row));
    }
  } finally {await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
