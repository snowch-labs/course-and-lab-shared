// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM, headless:true});
  try {
    for (const mode of ['legacy', 'packs', 'fallback', 'corrupt']) {
      const page = await browser.newPage();
      let requested = 0;
      await page.route('**/packs/*.gz', route => {
        requested++;
        if (mode === 'fallback') return route.fulfill({status:404});
        if (mode === 'corrupt') return route.fulfill({status:200,body:'bad'});
        return route.continue();
      });
      await page.goto(process.argv[2]+'site/index.html');
      const result = await page.evaluate(async mode => {
        const api = await import(mode === 'legacy' ? './profiles.mjs' : './loader.mjs');
        const {connect} = await import('./guest.mjs');
        if ('tryPrepared' in api) throw Error('Unexpected restore API');
        const owner = new AbortController();
        let error;
        const boot = () => api.bootProfile('c-dev','./',e=>{error=e;}, {signal:owner.signal});
        if (mode === 'corrupt') {
          try { await boot(); } catch (e) { return e.message; }
          throw Error('Corruption accepted');
        }
        const vm = await boot();
        const guest = connect(vm);
        try {
          await guest.ready;
          await Promise.all([vm.prepareCompiler(), vm.prepareCompiler()]);
          const command = 'gcc -x c -pthread -o /tmp/test - && /tmp/test';
          const program = '#include <stdio.h>\n#include <pthread.h>\nvoid *f(void *p){puts("thread-ok"); return p;}\nint main(void){pthread_t t; return pthread_create(&t,0,f,0)||pthread_join(t,0);}';
          const bad = await guest.run(command, 'int main(');
          const ok = await guest.run(command, program);
          if (error) throw error;
          return [bad.status !== 0, ok.status, ok.out.trim()];
        } finally {
          await guest.close();
          if (mode !== 'legacy' && !vm.sessionSignal.aborted) throw Error('Cleanup failed');
        }
      },mode);
      if (mode === 'corrupt') assert.match(result,/Truncated|SHA-256/);
      else assert.deepEqual(result,[true,0,'thread-ok']);
      assert.ok(requested > 0);
      console.log(mode, requested, result);
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
