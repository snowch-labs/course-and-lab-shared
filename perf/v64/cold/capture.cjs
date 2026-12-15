// Private lab-only donor from an empty browser, before any course or user input.
const fs = require('node:fs');
const {join} = require('node:path');
const {createHash} = require('node:crypto');
const {chromium} = require('playwright');
const {url, pin, fingerprint, executablePath} = require('./config.cjs');
async function capture(dir, id, mode) {
  const start = Date.now();
  const browser = await chromium.launch({executablePath});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    await page.goto(url);
    if (mode === 'epoch') await page.clock.setFixedTime(new Date(1767225600000));
    const download = page.waitForEvent('download', {timeout: 480000});
    download.catch(()=>{});
    const marks = await page.evaluate(async ({pin,mode}) => {
      const {boot} = await import('./'+mode+'.mjs');
      let fail;
      const failure = new Promise((_, reject) => fail = reject);
      const vm = await boot('/v64-0.1.0-rc.2/manifest.json', pin, fail);
      const start = performance.now();
      await Promise.race([failure, new Promise(resolve => {
        if (mode === 'early') return vm.add_listener('emulator-ready',resolve);
        let agent = '', tty = '';
        function ready() {
          if (agent.includes('AGENT-READY') && /# $/.test(tty)) resolve();
        }
        vm.add_listener('serial1-output-byte', b => {agent += String.fromCharCode(b); ready();});
        vm.add_listener('serial0-output-byte', b => {tty = (tty + String.fromCharCode(b)).slice(-100); ready();});
      })]);
      if (mode !== 'early') await vm.stop();
      const stopped = performance.now();
      const bytes = await vm.save_state();
      const saved = performance.now();
      const second = await vm.save_state();
      const digest = async data => String(new Uint8Array(await crypto.subtle.digest('SHA-256', data)));
      const stable = (await digest(bytes)) === (await digest(second));
      const blob = new Blob([bytes]);
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = 'private-state.bin';
      link.click();
      return {stable,bootMs:Math.round(stopped-start), saveMs:Math.round(saved-stopped), size:bytes.byteLength};
    }, {pin,mode:mode === 'epoch' ? 'early' : mode});
    const path = join(dir,'sites/course/linux', id+'.bin');
    await (await download).saveAs(path);
    const sha = createHash('sha256').update(fs.readFileSync(path)).digest('hex');
    const meta = {id, ...marks, sha, fingerprint:mode === 'runtime' ? fingerprint : fingerprint+':'+mode, browser:browser.version(), totalMs:Date.now()-start};
    fs.writeFileSync(join(dir,id+'.json'), JSON.stringify(meta), {flag:'wx',mode:0o600});
    console.log(meta);
  } finally { await browser.close(); }
}
const [dir,id] = process.argv.slice(2);
if (!/^donor[0-9]+$/.test(id) || fs.existsSync(join(dir,'sites/course/linux',id+'.bin'))) throw Error('Use a new donor ID');
const mode = process.argv[4] || 'normal';
if (!['normal','fixed','early','epoch'].includes(mode)) throw Error('Unknown capture mode');
capture(dir,id,mode === 'normal' ? 'runtime' : mode).catch(e => {console.error(e); process.exitCode=1;});
