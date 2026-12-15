// Serve the exported tree with a plain static web server. No request routing.
const {chromium} = require('playwright');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const assert = require('node:assert/strict');
const [site, pin, fixture] = process.argv.slice(2);
assert(site?.endsWith('/') && /^[a-f0-9]{64}$/.test(pin), 'Usage: node static-smoke.cjs URL/ PIN [lesson.tar.gz]');
async function main() {
  const browser = await chromium.launch(process.env.CHROMIUM ?
    {executablePath: process.env.CHROMIUM} : {channel: 'chromium'});
  try {
    console.log('Chromium', browser.version());
    const page = await browser.newPage({serviceWorkers: 'block'});
    page.on('console', msg => console.log(msg.text().slice(0, 450)));
    page.on('pageerror', console.error);
    const requests = [];
    page.on('request', request => requests.push(request));
    await page.goto(site);
    await page.evaluate(async ({pin, lesson, warm}) => {
      const {boot} = await import('./runtime.mjs');
      let fatal;
      const failure = new Promise((_, reject) => { fatal = reject; });
      const lines = [];
      let receive, line = '', seq = 0;
      async function test() {
        const vm = await boot('./manifest.json', pin, fatal);
        vm.add_listener('serial1-output-byte', byte => {
          if (byte === 10) { receive?.(line); line = ''; }
          else if (byte !== 13) line += String.fromCharCode(byte);
        });
        vm.add_listener('serial0-output-byte', b => {
          lines.push(String.fromCharCode(b));
          if (lines.length > 2500) lines.shift();
        });
        const wait = (prefix, send, timeout = 600000) => new Promise((resolve, reject) => {
          const timer = setTimeout(() => reject(Error('Timeout ' + prefix + lines.join(''))), timeout);
          receive = value => {
            if (value.startsWith(prefix)) { clearTimeout(timer); resolve(value); }
          };
          if (send) vm.serial_send_bytes(1, new TextEncoder().encode(send + '\n'));
        });
        async function run(script, pattern) {
          const id = 'static' + ++seq;
          for (const chunk of btoa('set -eu\ncd /tmp\n' + script).match(/.{1,1024}/g))
            await wait('A ' + id, 'S ' + id + ' ' + chunk);
          const [, , code, expired, stdout, stderr] =
            (await wait('R ' + id + ' ', 'X ' + id + ' 480')).split(' ');
          if (code !== '0' || expired !== '0' || !pattern.test(atob(stdout)))
            throw Error('Guest failure ' + code + ': ' + atob(stdout).slice(-800) + atob(stderr).slice(-1400));
          console.log(atob(stdout).slice(-200));
        }
        await wait('AGENT-READY');
        // Loading the virtio-9p modules adds base reads to the offline profile's 8 MiB.
        const count = name => performance.getEntriesByType('resource')
          .filter(e => e.name.includes('/' + name + '/')).length;
        console.log('Ready. Base parts', count('base'), 'C parts', count('c-dev'));
        if (!count('base') || !count('c-dev') || count('base') > 40 || count('c-dev') > 8)
          throw Error('Unexpected cold start reads');
        await run(`pkgconf --version
pkg-config --version
mkdir -p lib/pkgconfig include
echo 'int answer(void);' > include/demo.h
echo 'int answer(void){return 42;}' > demo.c
gcc -shared -fPIC demo.c -o lib/libdemo.so
printf '%s\\n' 'prefix=/tmp' 'Name: demo' 'Description: test' 'Version: 1.2' 'Cflags: -I/tmp/include' 'Libs: -L/tmp/lib -ldemo' > lib/pkgconfig/demo.pc
export PKG_CONFIG_LIBDIR=/tmp/lib/pkgconfig
test "$(pkg-config --modversion demo)" = 1.2
if pkgconf --exists missing; then exit 1; fi
printf '%s\\n' '#include <demo.h>' 'int main(void){return answer()!=42;}' > client.c
gcc $(pkg-config --cflags demo) client.c $(pkg-config --libs demo) -o client
LD_LIBRARY_PATH=/tmp/lib ./client
echo PASS`, /^PASS$/m);
        if (lesson) {
          if (warm) await run(warm, /^WARM$/m);
          await vm.create_file('/lesson.tar.gz', Uint8Array.from(atob(lesson), c => c.charCodeAt(0)));
          await run('mkdir course && cd course\ntar xzf /mnt/host/lesson.tar.gz\nmake example EXAMPLE=building-libraries-6',
            /PASS library lesson 6: abi=1 value=18/);
        }
        await vm.destroy();
      }
      await Promise.race([test(), failure]);
    }, {
      pin, lesson: fixture && readFileSync(fixture).toString('base64'),
      warm: process.env.WARM_LIBRARY === '1' && readFileSync(join(__dirname, 'warm-library.sh'), 'utf8'),
    });
    for (const r of requests) {
      assert(!r.headers().range && !r.url().endsWith('.sqfs'));
      assert(r.url().startsWith(site) || r.url().startsWith('blob:'));
    }
    console.log('HTTP disk reads', requests.filter(r => r.url().endsWith('.bin') && /\/\d+\.bin$/.test(r.url())).length);
  } finally { await browser.close(); }
}
main().catch(e => { console.error(e); process.exitCode = 1; });
