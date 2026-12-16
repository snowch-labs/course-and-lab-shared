// Boot the verified base profile. Supply private test files only through virtio-9p.
const {chromium} = require('playwright');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const site = 'http://127.0.0.1:8432/';
async function main(dir) {
  const files = ['busybox','tini-static','libc.so.6'].map(name=>[name,readFileSync(join(dir,name),'base64')]);
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium'});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    await page.goto(site);
    const result = await page.evaluate(async inputs=>{
      const {bootProfile} = await import('./profiles.mjs');
      return new Promise((resolve,reject)=>{
        const timer = setTimeout(()=>reject(Error('Guest timeout '+log)),360000);
        let log = '', sent = false;
        bootProfile('base','./',reject).then(vm=>{
          vm.add_listener('serial0-output-byte',byte=>{
            log = (log+String.fromCharCode(byte)).slice(-3000);
            if (!sent && /# $/.test(log)) {
              sent = true;
              (async ()=>{
                for (const [name,body] of inputs)
                  await vm.create_file('/'+name,Uint8Array.from(atob(body),c=>c.charCodeAt(0)));
                vm.serial0_send([
                  'mkdir /tmp/probe && cd /tmp/probe',
                  'cp /mnt/host/busybox /mnt/host/tini-static /mnt/host/libc.so.6 .',
                  'chmod +x busybox tini-static',
                  './busybox echo works',
                  './tini-static --version',
                  'export LC_ALL=C',
                  '/bin/busybox cat /missing-probe 2>&1 | grep -q "No such file or directory"',
                  'LD_LIBRARY_PATH=$PWD /bin/busybox cat /missing-probe 2>&1 | grep -q "Private replacement libc!"',
                  '/bin/busybox cat /missing-probe 2>&1 | grep -q "No such file or directory"'
                ].join(' && ')+" && echo PRO''BE_OK || echo PRO''BE_FAILED\n");
              })().catch(reject);
            }
            if (/\nPROBE_FAILED\r?\n/.test(log)) reject(Error(log));
            if (/\nPROBE_OK\r?\n/.test(log)) {
              clearTimeout(timer);
              vm.destroy();
              if ((log.match(/private libc replacement/g)||[]).length!==2 ||
                  !log.includes('tini version') || !/\nworks\r?\n/.test(log)) reject(Error(log));
              else resolve('Both static replacements ran. Dynamic control, replacement and restored control passed.');
            }
          });
        },reject);
      });
    },files);
    console.log(result);
  } finally { await browser.close(); }
}
main(process.argv[2]).catch(e=>{console.error(e);process.exitCode=1;});
