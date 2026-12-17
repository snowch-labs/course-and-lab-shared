// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const [url, step] = process.argv.slice(2);
assert.match(url, /^http:\/\/127\.0\.0\.1:\d+\/$/);

async function main() {
  const context = await chromium.launchPersistentContext(process.env.PROFILE,
    {executablePath:process.env.CHROMIUM,serviceWorkers:'block'});
  try {
    const page = context.pages()[0];
    const external = [];
    page.on('request', r => {
      if (!r.url().startsWith(url) && !r.url().startsWith('blob:')) external.push(r.resourceType());
    });
    const session = await context.newCDPSession(page);
    await session.send('Network.enable');
    await session.send('Network.emulateNetworkConditions', {
      offline:false, latency:286, downloadThroughput:-1, uploadThroughput:-1
    });
    await page.goto(url);
    const result = await page.evaluate(async step => {
      const {bootProfile,marks,enableReuse,clearReuse,reuse} = await import('./profiles.mjs');
      const names = async () => (await caches.keys()).filter(k=>k.startsWith('v64-fast-v1-'));
      const ensure = condition => { if (!condition) throw Error('Cache invariant failed at '+step); };
      if (step==='clear') {
        await caches.open('unrelated');
        await clearReuse();
        ensure(await caches.has('unrelated'));
      }
      const disabled = step==='disabled' || step==='clear';
      if (disabled || step==='cold') ensure(!(await names()).length);
      if (!disabled) ensure(await enableReuse());
      if (step==='repair' || step==='eviction') {
        const cache = await caches.open((await names())[0]);
        const key = (await cache.keys()).find(k=>k.url.includes('/758fb4a7ded244b3cb'));
        ensure(key);
        if (step==='repair') {
          const response = await cache.match(key);
          const bad = new Uint8Array(await response.arrayBuffer());
          bad[0] ^= 1;
          await cache.put(key,new Response(bad,{headers:response.headers}));
        } else ensure(await cache.delete(key));
      }
      const events = {};
      const mark = key => events[key] ??= Math.round(performance.now());
      let serial='', fatal;
      const vm = await bootProfile('c-dev','./',e=>{fatal=e;});
      vm.add_listener('serial0-output-byte',n=>{serial=(serial+String.fromCharCode(n)).slice(-4096);});
      const wait = async pattern => {
        const end = performance.now()+100000;
        while (!pattern.test(serial.replaceAll('\r','')) || !serial.endsWith('# ')) {
          if (fatal || performance.now()>end || /Kernel panic|v64-init: stopped/.test(serial))
            throw Error('Guest failed at '+JSON.stringify(events));
          await new Promise(r=>setTimeout(r,5));
        }
      };
      async function command(line,pattern) {
        serial='';
        vm.serial0_send(line+'; echo RESULT=$?\n');
        await wait(pattern);
      }
      try {
        await wait(/# $/);
        mark('prompt');
        vm.measureTier();
        await command('cd /tmp && test -n "$BASH_VERSION" && test ! -e previous && touch previous && echo OK',
          /\nOK\nRESULT=0\n/);
        mark('interactive');
        await marks.compiler();
        const run = 'cc hello.c -o hello && ./hello';
        const ok = /\nHello, C!\nRESULT=0\n/;
        await command(`printf '%s\\n' '#include <stdio.h>' 'int main(void){puts("Hello, C!");}' > hello.c && `+run,ok);
        mark('first');
        await command(run,ok);
        mark('repeat');
        ensure(!fatal && !marks.unavailable && marks.bootCount===27 && marks.compilerCount===113);
        const resources = performance.getEntriesByType('resource');
        const bundles = resources.filter(r=>r.name.endsWith('.gz')).length;
        if (disabled) ensure(!(await names()).length && !reuse.hits && !reuse.writes);
        if (step==='repair' || step==='eviction') ensure(bundles===1 && reuse.hits>=10 && reuse.writes>=1);
        if (disabled || step==='cold') ensure(bundles===5);
        ensure(reuse.rejected===Number(step==='repair'));
        return {events,reuse,bundles,blocks:marks.misses.length,
          bytes:resources.reduce((n,r)=>n+r.encodedBodySize,0)};
      } finally { vm.destroy(); }
    },step);
    assert.deepEqual(external,[]);
    console.log(JSON.stringify({ok:true,chromium:context.browser().version(),name:step,...result}));
  } finally { await context.close(); }
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
