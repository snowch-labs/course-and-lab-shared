const {chromium} = require('playwright');

async function main(site) {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    const page = await browser.newPage({serviceWorkers: 'block'});
    page.on('console', message => console.log(message.text()));
    await page.goto(site);
    await page.evaluate(async () => {
      const {bootProfile} = await import('./profiles.mjs');
      await new Promise((resolve, reject) => {
        let line = '', sent = false;
        const timer = setTimeout(() => reject(Error('No successful namespace test')), 240000);
        bootProfile('base', './', reject).then(vm => {
          vm.add_listener('serial0-output-byte', byte => {
            line += String.fromCharCode(byte);
            if (byte === 10) {
              console.log(line.trim());
              if (line.trim() === 'NAMESPACE_OK') {
                clearTimeout(timer);
                vm.destroy();
                resolve();
              }
              if (line.trim() === 'NAMESPACE_FAILED') reject(Error(line));
              line = '';
            }
            if (!sent && /# $/.test(line)) {
              sent = true;
              vm.serial0_send("test ! -e /usr/bin/tini-static && tini --version && " +
                "unshare --pid --mount --fork --kill-child --mount-proc tini -s -- sh -c " +
                "'test \"$(cat /proc/1/comm)\" = tini' && echo NAME''SPACE_OK || echo NAME''SPACE_FAILED\n");
            }
          });
        }, reject);
      });
    });
  } finally {
    await browser.close();
  }
}
main(process.argv[2]).catch(e => { console.error(e); process.exitCode = 1; });
