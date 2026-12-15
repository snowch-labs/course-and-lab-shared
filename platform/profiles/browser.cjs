const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {manifests} = require('./rc2.lock.json');

async function main(site) {
  const browser = await chromium.launch(process.env.CHROMIUM ?
    {executablePath: process.env.CHROMIUM} : {channel: 'chrome'});
  try {
    for (const profile of Object.keys(manifests)) {
      const page = await browser.newPage({serviceWorkers: 'block'});
      const requests = [];
      page.on('request', r => requests.push(r.url()));
      await page.goto(site);
      const result = await page.evaluate(async profile => {
        const {bootProfile, disk} = await import('./profiles.mjs');
        for (const name of ['cuda', '__proto__', '../base']) {
          let rejected = false;
          try { await bootProfile(name, './', () => {}); }
          catch (e) { rejected = e.message === 'Unknown profile'; }
          if (!rejected) throw Error('Unexpected profile accepted');
        }
        // Deliberately use the wrong trusted hash with an actual HTTP response.
        await new Promise((resolve, reject) => {
          const drive = disk(location.href, 'base', {size: 262144, parts: ['0'.repeat(64)]},
            262144, e => e.message.includes('SHA-256 mismatch') ? resolve() : reject(e));
          drive.get(0, 1, () => reject(Error('Unverified data')));
        });
        return new Promise((resolve, reject) => {
          const timer = setTimeout(() => reject(Error('Guest timeout')), 600000);
          bootProfile(profile, './', reject).then(vm => {
            let output = '', sent = false;
            vm.add_listener('serial0-output-byte', byte => {
              output = (output + String.fromCharCode(byte)).slice(-2048);
              if (!sent && /# $/.test(output)) {
                sent = true;
                const test = profile === 'base' ?
                  '! command -v gcc && test ! -e /dev/sdb' :
                  "pkg-config --version && printf 'int main(void){return 0;}' >/tmp/x.c && gcc /tmp/x.c -o /tmp/x && /tmp/x";
                vm.serial0_send('(' + test + ") && echo PRO''FILE_OK || echo PRO''FILE_FAILED\n");
              }
              if (/\nPROFILE_FAILED\r?\n/.test(output)) reject(Error(output));
              if (/\nPROFILE_OK\r?\n/.test(output)) {
                clearTimeout(timer);
                vm.destroy();
                resolve('passed');
              }
            });
          }, reject);
        });
      }, profile);
      const count = name => requests.filter(url => url.startsWith(site + name + '/')).length;
      assert(requests.every(u => u.startsWith(site) || u.startsWith('blob:')));
      assert(requests.includes(site + profile + '.json'));
      assert(count('base') > 1);
      assert.equal(count('c-dev') > 0, profile === 'c-dev');
      if (profile === 'c-dev') assert(count('c-dev') < 400);
      console.log(profile, result, 'disk requests including integrity probe', count('base'), count('c-dev'));
      await page.close();
    }
  } finally { await browser.close(); }
}
main(process.argv[2]).catch(e => { console.error(e); process.exitCode = 1; });
