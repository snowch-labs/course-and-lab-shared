// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const [url, name, mode] = process.argv.slice(2);
const pins = require('./course.json').exchange;
const token = fs.readFileSync(0,'utf8');
assert.match(token,/^[a-f0-9]{32}$/);
assert.match(url,/^http:\/\/127\.0\.0\.1:\d+\/$/);

async function main() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM});
  const record = {name, mode, chromium:browser.version(), peakKiB:0, ok:false};
  const cdp = await browser.newBrowserCDPSession();
  let busy = false;
  const timer = setInterval(async () => {
    if (busy) return;
    busy = true;
    try {
      let sum = 0;
      const {processInfo} = await cdp.send('SystemInfo.getProcessInfo');
      for (const {type,id} of processInfo) {
        if (type !== 'renderer') continue;
        try {
          const status = fs.readFileSync('/proc/'+id+'/status','utf8');
          sum += Number(status.match(/^VmRSS:\s+(\d+)/m)[1]);
        } catch { /* renderer closed */ }
      }
      record.peakKiB = Math.max(record.peakKiB,sum);
    } finally { busy = false; }
  },300);
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    page.on('console',m => {
      if (m.text().startsWith('stage ')) console.error(m.text());
    });
    const external = [];
    page.on('request',r => {
      if (!r.url().startsWith(url) && !r.url().startsWith('blob:')) external.push(r.resourceType());
    });
    await page.goto(url,{waitUntil:'domcontentloaded'});
    Object.assign(record,await page.evaluate(async ({pins,token,name,mode}) => {
      performance.setResourceTimingBufferSize(2500);
      const events = {}, bytes = {};
      const mark = k => {
        if (k in events) return;
        events[k] = Math.round(performance.now());
        console.debug('stage '+k+' '+events[k]);
      };
      const traffic = () => performance.getEntriesByType('resource')
        .reduce((s,r) => s + r.encodedBodySize,0);
      const {bootProfile} = await import('./profiles.mjs');
      const files = await Promise.all(Object.entries(pins).map(async ([key,pin]) => {
        const response = await fetch(token+'/'+key,{redirect:'error',credentials:'omit'});
        if (response.status !== 200) throw Error('Missing course input');
        const data = new Uint8Array(await response.arrayBuffer());
        const digest = new Uint8Array(await crypto.subtle.digest('SHA-256',data));
        if (Array.from(digest,b=>b.toString(16).padStart(2,'0')).join('') !== pin)
          throw Error('Course input digest mismatch');
        return [key,data];
      }));
      mark('inputs');
      let fatal, consoleText = '', agent = '';
      const vm = await bootProfile('c-dev','./',e=>{ fatal=e; });
      mark('vm');
      vm.add_listener('serial0-output-byte',n => {
        mark('serial');
        consoleText = (consoleText + String.fromCharCode(n)).slice(-32000);
        if (n===10 && !events.prompt) {
          if (consoleText.includes('v64-init: loading')) mark('init');
          if (consoleText.includes('v64-init: handing off')) mark('handoff');
        }
        if (consoleText.endsWith('# ')) mark('prompt');
      });
      vm.add_listener('serial1-output-byte',n => {
        agent = (agent + String.fromCharCode(n)).slice(-1024);
        if (agent.includes('AGENT-READY')) mark('agent');
      });
      async function wait(stage,test,ms=100000) {
        const stop = performance.now()+ms;
        while (!test()) {
          if (fatal || performance.now()>stop || /LAB_EXCHANGE_FAILED|v64-init: stopped|Kernel panic/.test(consoleText))
            throw Error(stage+' failed '+String(fatal || '')+' '+consoleText.slice(-380));
          await new Promise(r=>setTimeout(r,5));
        }
      }
      const ready = () => consoleText.endsWith('foundry:~# ');
      async function command(label,line,match,ms) {
        consoleText = '';
        vm.serial0_send(line+'; echo RESULT=$?\n');
        await wait(label,()=>ready() && /\nRESULT=\d+\r?\n/.test(consoleText),ms);
        const text = consoleText.replaceAll('\r','');
        if (!text.includes('\nRESULT=0\n') || !match.test(text))
          throw Error(label+' unexpected result '+text.slice(-380));
        mark(label);
        return text;
      }
      try {
        await wait('boot',()=>events.agent && events.prompt);
        bytes.shell = traffic();
        mark('install');
        for (const key of ['course.tgz','support.tar','start.sh']) {
          const input = files.find(([k])=>k===key);
          await vm.create_file('/'+key,input[1]);
        }
        mark('uploaded');
        vm.serial0_send('. /mnt/host/start.sh\n');
        await wait('workspace',()=>consoleText.includes('LAB_READY') && ready());
        mark('workspace');
        bytes.workspace = traffic();
        const example = 'make example EXAMPLE=first-program-1 RUN_ONLY=1';
        await command('first',example,/\nHello, C!\nRESULT=0\n/);
        bytes.first = traffic();
        await command('repeat',example,/\nHello, C!\nRESULT=0\n/);
        if (mode === 'extended') {
          await command('library','make example EXAMPLE=building-libraries-6',/PASS library lesson 6: abi=1 value=18/,140000);
          const batch = await command('examples','make check-examples PART=1',/PASS native example/,350000);
          if (new Set(Array.from(batch.matchAll(/^PASS native example (\S+)/gm),m=>m[1])).size !== 27)
            throw Error('Unexpected number of distinct examples');
          await command('policy','cat /proc/cmdline && cat /proc/sys/kernel/randomize_va_space',
            /mitigations=auto random.trust_cpu=off random.trust_bootloader=off.*\n[12]\n/);
          await command('entropy',`python3 -S -c 'import os; assert len(os.getrandom(32, os.GRND_NONBLOCK)) == 32; print("RANDOM_OK")'`,/\nRANDOM_OK\n/);
        }
        if (fatal) throw fatal;
        return {events,bytes};
      } finally { vm.destroy(); }
    },{pins,token,name,mode}));
    assert.deepEqual(external,[]);
    assert(record.peakKiB > 0);
    record.ok = true;
  } finally {
    clearInterval(timer);
    console.log(JSON.stringify(record));
    await browser.close();
  }
}
main().catch(e=>{ console.error(e.message); process.exitCode=1; });
