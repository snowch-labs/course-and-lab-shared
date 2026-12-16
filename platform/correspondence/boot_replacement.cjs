// The companion script serves a freshly hashed, private test initramfs.
const {chromium} = require('playwright');
async function main() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium'});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    await page.goto('http://127.0.0.1:'+Number(process.argv[2])+'/');
    console.log(await page.evaluate(async ()=>{
      const {bootProfile} = await import('./profiles.mjs');
      return new Promise((resolve,reject)=>{
        let log = '', count = 0, sent = false;
        const timer = setTimeout(()=>reject(Error('Timeout '+log)),360000);
        bootProfile('base','./',reject).then(vm=>{
          vm.add_listener('serial0-output-byte',byte=>{
            log = (log+String.fromCharCode(byte)).slice(-1600);
            if (log.endsWith('private libc replacement')) count++;
            if (!sent && log.endsWith('# ')) {
              sent = true;
              if (!count) return reject(Error('Missing initramfs marker '+log));
              vm.serial0_send("test -x /usr/bin/tini && /bin/busybox echo RE''LINK_OK || echo RE''LINK_FAILED\n");
            }
            if (/\nRELINK_FAILED\r?\n/.test(log)) reject(Error(log));
            if (/\nRELINK_OK\r?\n/.test(log)) {
              clearTimeout(timer);
              vm.destroy();
              resolve('Modified initramfs booted to Debian shell, marker count '+count);
            }
          });
        },reject);
      });
    }));
  } finally { await browser.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
