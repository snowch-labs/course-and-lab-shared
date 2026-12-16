// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');

async function main(url) {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    for (const variant of ['duplicate', 'reverse']) {
      const page = await browser.newPage({serviceWorkers: 'block'});
      await page.goto(url);
      const result = await page.evaluate(async variant => {
        const {bootProfile} = await import('./' + variant + '.mjs');
        return new Promise((resolve, reject) => {
          let text = '', sent = false;
          const timeout = setTimeout(() => reject(Error(text)), 240000);
          bootProfile('c-dev', './', reject).then(vm => {
            function finish(message) {
              clearTimeout(timeout);
              vm.destroy();
              resolve(message);
            }
            vm.add_listener('serial0-output-byte', byte => {
              text = (text + String.fromCharCode(byte)).slice(-2048);
              if (variant === 'duplicate' && text.includes('v64-init: stopped at unexpected or duplicate layer'))
                return finish('rejected duplicate');
              if (text.includes('v64-init: stopped at ') && byte === 10) reject(Error(text));
              if (!sent && /# $/.test(text)) {
                if (variant !== 'reverse') return reject(Error(text));
                sent = true;
                vm.serial0_send("test \"$(cat /run/lab/layers)\" = /layers/01-c-dev:/layers/00-base && " +
                  "test -e /run/lab/layer-00-base/etc/lab/layer.d/00-base && " +
                  "test -e /run/lab/layer-01-c-dev/etc/lab/layer.d/01-c-dev && " +
                  "echo yes >/tmp/test-write && pkg-config --version && echo MOUNT''ED_OK || echo MOUNT''ED_FAIL\n");
              }
              if (/\nMOUNTED_OK\r?\n/.test(text)) finish('mounted reversed disks in profile order');
              if (/\nMOUNTED_FAIL\r?\n/.test(text)) reject(Error(text));
            });
          }, reject);
        });
      }, variant);
      console.log(result);
      await page.close();
    }
  } finally { await browser.close(); }
}
main(process.argv[2]).catch(e => { console.error(e); process.exitCode = 1; });
