// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const [url, name, profile = 'c-dev'] = process.argv.slice(2);
assert.match(url, /^http:\/\/127\.0\.0\.1:\d+\/$/);

async function main() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  const result = {name, profile, chromium: browser.version(), peakKiB: 0};
  let busy = false, timer;
  try {
    const session = await browser.newBrowserCDPSession();
    timer = setInterval(async () => {
      if (busy) return;
      busy = true;
      try {
        const {processInfo} = await session.send('SystemInfo.getProcessInfo');
        let rss = 0;
        for (const {type, id} of processInfo) if (type === 'renderer') {
          try {
            const status = fs.readFileSync('/proc/' + id + '/status', 'utf8');
            rss += Number(status.match(/VmRSS:\s+(\d+)/)?.[1] || 0);
          } catch { /* already exited */ }
        }
        result.peakKiB = Math.max(result.peakKiB, rss);
      } catch { /* browser closing */ } finally { busy = false; }
    }, 300);
    const page = await browser.newPage({serviceWorkers: 'block'});
    const cpu = async () => (await session.send('SystemInfo.getProcessInfo')).processInfo
      .filter(p => p.type === 'renderer').reduce((n,p) => n+p.cpuTime,0);
    const start = await cpu();
    const samples = {};
    page.on('console', m => {
      if (['shell','first'].includes(m.text())) samples[m.text()] ??= cpu();
    });
    await page.goto(url, {waitUntil: 'domcontentloaded'});
    const measure = async round => page.evaluate(async ({profile,round}) => {
      performance.setResourceTimingBufferSize(2000);
      const origin = round ? performance.now() : 0;
      if (round) performance.clearResourceTimings();
      const now = () => Math.round(performance.now()-origin);
      const net = () => performance.getEntriesByType('resource').filter(x => x.name.startsWith(location.origin+'/'));
      const events = {}, stats = {};
      function mark(label) {
        if (label in events) return;
        events[label] = now();
        if (['init','handoff','shell','first','repeat'].includes(label)) {
          console.debug(label);
          stats[label] = vm.measureTier();
        }
      }
      const {bootProfile} = await import('./profiles.mjs');
      mark('loader');
      let serial = '', agent = '', fatal;
      const vm = await bootProfile('c-dev', './', e => { fatal = e; });
      mark('vm');
      vm.add_listener('serial0-output-byte', n => {
        mark('serial');
        serial = (serial + String.fromCharCode(n)).slice(-2200);
        if (n === 10) {
          const line = serial.trimEnd().split('\n').pop() || '';
          if (!events.shell) {
            if (line.includes('v64-init: loading')) mark('init');
            if (line.includes('v64-init: handing off')) mark('handoff');
            if (/^step [a-z]+$/.test(line)) mark(line.slice(5));
          }
        }
        if (serial.endsWith('# ')) mark('shell');
      });
      vm.add_listener('serial1-output-byte', n => {
        agent = (agent + String.fromCharCode(n)).slice(-512);
        if (agent.includes('AGENT-READY')) mark('agent');
      });
      async function wait(test) {
        const stop = now() + 95000;
        while (!test()) {
          if (fatal || now()>stop || serial.includes('v64-init: stopped'))
            throw Error(String(fatal)+' '+JSON.stringify(events)+' '+serial.slice(-400));
          await new Promise(r => setTimeout(r,5));
        }
      }
      async function command(line, match, status=0) {
        serial = '';
        const start = now();
        vm.serial0_send(line+'; echo EXIT=$?\n');
        await wait(() => /\nEXIT=\d+\r?\n/.test(serial) && serial.endsWith('# '));
        if (!match.test(serial) || !serial.includes('\nEXIT='+status+'\r\n'))
          throw Error(serial.slice(-400));
        return now()-start;
      }
      const traffic = () => net().reduce((n,e) => n+e.encodedBodySize,0);
      try {
        await wait(() => events.shell);
        const bytes = [traffic()];
        const shellBlocks = net().filter(x=>/\/(base|c-dev)\/\d+\.bin$/.test(x.name)).length;
        await command('cd /tmp && test -n "$BASH_VERSION" && echo OK',/\nOK\r?\n/);
        mark('interactive');
        await wait(() => events.agent);
        vm.serial_send_bytes(1,new TextEncoder().encode('P check\n'));
        await wait(() => agent.includes('P check'));
        mark('ping');
        if (profile==='double') {
          await command(round ? 'test ! -e /tmp/prior-boot && echo FRESH' :
            'touch /tmp/prior-boot && echo FRESH', /\nFRESH\r?\n/);
        }
        if (profile==='full') {
          vm.prepareCompiler?.();
          await command('cc --version', /Free Software Foundation/);
          mark('version');
          await command("echo '#include <stdio.h>' > lab.c",/EXIT=0/);
          await command("echo 'int main(void){puts(\"Hello, C!\");}' >> lab.c",/EXIT=0/);
          mark('source');
          await command('cc lab.c -o a1 && ./a1',/\nHello, C!\r?\n/);
          mark('first');
          bytes.push(traffic());
          await command('cc lab.c -o a2 && ./a2',/\nHello, C!\r?\n/);
          mark('repeat');
          await command("echo 'int main( {' > err.c && cc -fsyntax-only err.c",/error:/,1);
        }
        const blocks = net().filter(e=>e.name.endsWith('.bin') && /\/(base|c-dev)\//.test(e.name))
          .map(e=>[new URL(e.name).pathname.slice(1,-4),Math.round(e.startTime),Math.round(e.duration)]);
        if (fatal) throw fatal;
        return {events,bytes,blocks,stats,shellBlocks,module:vm.moduleStats,
          transferred:net().reduce((sum,x)=>sum+x.transferSize,0),
          cacheHits:net().filter(x=>x.transferSize===0 && x.encodedBodySize>0).length,
          prefetch:vm.aheadStats?.(), phases:vm.phaseStats?.()};
      } finally { vm.destroy(); }
    },{profile,round});
    Object.assign(result,await measure(0));
    if (profile==='double') {
      result.again = await measure(1);
      assert.equal(result.again.module[0],name==='reuse');
    }
    for (const [key, reading] of Object.entries(samples))
      result[key+'CpuMs'] = Math.round(((await reading)-start)*1000);
    assert(result.shellCpuMs > 0 && result.stats.shell[0] > 0);
    assert(result.peakKiB > 0);
    result.ok = true;
  } finally {
    clearInterval(timer);
    console.log(JSON.stringify(result));
    await browser.close();
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
