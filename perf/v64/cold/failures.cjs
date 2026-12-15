// Negative probes use only loopback HTTP. Never alter the staged release.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');
const config = require('./config.cjs');
const measure = require('../page.cjs');
async function test(work) {
  const browser = await chromium.launch({executablePath:config.executablePath});
  try {
    const donor = config.donor(path.join(work,'donor1.json'),browser.version());
    assert.throws(()=>config.donor(path.join(work,'donor1.json'),'incompatible'),/Incompatible donor/);
    const page = await browser.newPage({serviceWorkers:'block'});
    await page.goto(config.url);
    const checks = await page.evaluate(async ({pin,donor})=>{
      const {boot,disk} = await import('./runtime.mjs');
      const wrong = '0'.repeat(64);
      const root = new URL('/v64-0.1.0-rc.2/manifest.json',location);
      const result = {};
      async function rejected(name,pattern,promise) {
        try { await promise; } catch(e) {
          if (!pattern.test(e.message)) throw e;
          result[name]=true;
          return;
        }
        throw Error('Accepted '+name);
      }
      function read(name,size) {
        return new Promise((resolve,reject)=>{
          const drive = disk(root,name,{size,parts:[wrong]},262144,reject);
          drive.get(0,1,resolve);
        });
      }
      await rejected('wrongManifest',/SHA-256 mismatch/,boot(root,wrong,()=>{}));
      await rejected('missingManifest',/404/,boot('./missing.json',pin,()=>{}));
      await rejected('wrongChunk',/SHA-256 mismatch/,read('base',262144));
      await rejected('missingChunk',/404/,read('absent',262144));
      await rejected('incompleteChunk',/Wrong size/,read('base',262143));
      const controller = new AbortController();
      const stream = await fetch('./'+donor.id+'.bin?partial',{signal:controller.signal});
      const reader = stream.body.getReader();
      if ((await reader.read()).done) throw Error('Empty response');
      const start = performance.now();
      controller.abort();
      await rejected('interrupted',/abort/i,reader.read());
      result.abortMs=Math.round(performance.now()-start);
      return result;
    },{pin:config.pin,donor});
    for (const [name,patch,expected] of [['corrupt',{sha:'0'.repeat(64)},'Invalid state'],
        ['missing',{id:'donor9999'},'State unavailable']]) {
      const frame = await browser.newPage();
      await frame.exposeFunction('report',()=>{});
      await frame.goto(config.url);
      const result = await frame.evaluate(measure,{mode:{variant:'resume',donor:{...donor,...patch}},
        origin:Date.now(),timeout:10000});
      assert.equal(result.error,expected);
      assert(!result.files.some(([n])=>n.endsWith('.wasm')));
      checks[name+'State']=true;
      await frame.close();
    }
    const cancel = await browser.newPage();
    await cancel.goto(config.url);
    const started = cancel.waitForRequest(r=>r.url().endsWith('v86.wasm'));
    const launching = cancel.evaluate(async pin=>{
      const {boot}=await import('./runtime.mjs');
      await boot('/v64-0.1.0-rc.2/manifest.json',pin,()=>{});
    },config.pin).catch(()=>{});
    await started;
    const start=Date.now();
    await cancel.close();
    await launching;
    checks.cancelPageMs=Date.now()-start;
    console.log(JSON.stringify({...checks, incompatibleBrowser:true}));
  } finally { await browser.close(); }
}
test(process.argv[2]).catch(e=>{console.error(e);process.exitCode=1;});
