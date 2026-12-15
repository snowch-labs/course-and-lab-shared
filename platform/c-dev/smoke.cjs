// Private Chromium integration test. Intercept every request in this context.
// No server, host file share or external network is needed.
const {diskPart} = require('./parts.cjs');
const chunkSize = 256 * 1024;
const {chromium} = require('playwright');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');

const [runtime, layer] = process.argv.slice(2);
assert(runtime && layer, 'Usage: node smoke.cjs EXTRACTED_BUNDLE LAYER_DIR');
require('node:child_process').execFileSync('python3', [
  '-c', 'import sys; from pathlib import Path; import layer; layer.verify(Path(sys.argv[1]))',
  require('node:path').resolve(layer),
], {cwd: __dirname});
const pins = new Map(readFileSync(join(__dirname, '../distribution/review.sha256'), 'utf8')
  .trim().split('\n').map(line => line.split('  ').reverse()));
const assets = new Map();
function add(dir, name, expected) {
  const bytes = readFileSync(join(dir, name));
  assert.equal(createHash('sha256').update(bytes).digest('hex'), expected, name);
  assets.set('/' + name.split('/').pop(), bytes);
}
for (const [path, hash] of pins) {
  if (path.startsWith('runtime/v64/') || /^runtime\/guest\/(base\.sqfs|linux\.bin|boot\.cpio)$/.test(path))
    add(runtime, path, hash);
}
add(layer, 'c-dev.sqfs', '1a86bd41536fdaed3cdca966333ed4925120880436298ac3f2eb773c32d51456');

async function test() {
  const browser = await chromium.launch({channel: 'chromium'});
  try {
    const page = await browser.newPage({serviceWorkers: 'block'});
    let transferred = 0, requests = 0;
    page.on('console', msg => console.log(msg.text().slice(0, 300),
      '| C disk', transferred, 'bytes', requests, 'requests'));
    page.on('pageerror', console.error);
    const origin = 'https://guest.invalid';
    // Guard byte counts, not wall times that vary with host load.
    await page.exposeFunction('checkDiskBudget', limitMiB => {
      assert(transferred > 0 && transferred <= limitMiB * 1024 * 1024,
        `C disk transferred ${transferred} bytes, budget ${limitMiB} MiB`);
    });
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== origin) return route.abort();
      const path = url.pathname;
      if (path === '/') return route.fulfill({contentType: 'text/html', body: '<title>C lab</title>'});
      if (path.startsWith('/c-dev-')) {
        const body = diskPart(assets.get('/c-dev.sqfs'), path, chunkSize);
        requests++;
        transferred += body.length;
        return route.fulfill({body, contentType: 'application/octet-stream'});
      }
      if (path === '/c-dev.sqfs') return route.abort();
      const bytes = assets.get(path);
      if (!bytes) return route.abort();
      const contentType = path.endsWith('.wasm') ? 'application/wasm' :
        path.endsWith('js') ? 'text/javascript' : 'application/octet-stream';
      return route.fulfill({body: bytes, contentType});
    });
    await page.goto(origin);
    console.log('Chromium', browser.version());
    await page.evaluate(async ({size, chunkSize}) => {
      const {V86} = await import('/libv86.mjs');
      const file = async path => ({buffer: await (await fetch(path)).arrayBuffer()});
      const started = performance.now();
      const opts = {
        wasm_path: '/v86.wasm', memory_size: 768 * 1024 * 1024,
        bios: await file('/seabios.bin'), vga_bios: await file('/vgabios.bin'),
        hda: await file('/base.sqfs'),
        hdb: {url: '/c-dev.sqfs', size, async: true, use_parts: true, fixed_chunk_size: chunkSize},
        machine_type: 'q35', cpu_type: 'x86_64', cpu_cores: 1, acpi: true,
        graphics_adapter: 'none', audio_device: 'none', uart1: true,
        disable_keyboard: true, disable_mouse: true, disable_speaker: true, autostart: true,
      };
      let vm, line, receive, seq = 0;
      const wait = (prefix, send, timeout = 360000) => new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(Error('Timeout waiting for ' + prefix)), timeout);
        receive = text => {
          if (text.startsWith(prefix)) { clearTimeout(timer); resolve(text); }
        };
        if (send) vm.serial_send_bytes(1, new TextEncoder().encode(send + '\n'));
      });
      async function start(state) {
        const boot = state ? {initial_state: {buffer: state}} : {
          bzimage: await file('/linux.bin'), initrd: await file('/boot.cpio'),
          cmdline: 'console=ttyS0 rdinit=/init tsc=reliable mitigations=off random.trust_cpu=on loglevel=5',
        };
        line = '';
        vm = new V86({...opts, ...boot});
        vm.add_listener('serial1-output-byte', byte => {
          if (byte === 10) { receive(line); line = ''; }
          else if (byte !== 13) line += String.fromCharCode(byte);
        });
        if (!state) await wait('AGENT-READY');
        else await new Promise((resolve, reject) => {
          const timer = setTimeout(() => reject(Error('Restore timed out')), 90000);
          vm.add_listener('emulator-ready', () => { clearTimeout(timer); resolve(); });
        });
        for (let i = 0; i < 10; i++) {
          const ping = 'P ready' + i;
          try { await wait(ping, ping, 3000); return; }
          catch (error) { if (i === 9) throw error; }
        }
      }
      async function run(label, script, pattern) {
        const id = 'check' + ++seq;
        console.log('Starting', label);
        const before = performance.now();
        for (const chunk of btoa('set -eu\ncd /tmp\n' + script).match(/.{1,1024}/g))
          await wait('A ' + id, 'S ' + id + ' ' + chunk);
        const [, , status, expired, out, err] = (await wait('R ' + id + ' ', 'X ' + id + ' 300')).split(' ');
        if (status !== '0' || expired !== '0' || !pattern.test(atob(out)) ||
            atob(err).includes('could not convert'))
          throw Error(label + ': ' + atob(out).slice(-600) + atob(err).slice(-600));
        console.log(label, 'passed', Math.round(performance.now() - before), 'ms');
      }
      console.log('Starting guest');
      await start();
      console.log('Guest agent ready', Math.round(performance.now() - started), 'ms');
      await window.checkDiskBudget(2);
      await run('amd64, Make, GCC and archives', `cat > value.c <<'C'
int value(void) {
    return 42;
}
C
cat > main.c <<'C'
#include <stdio.h>
#include <pthread.h>
#include <sys/socket.h>
#include <unistd.h>
_Static_assert(sizeof(void *) == 8, "LP64");
int value(void);
static void *worker(void *arg) {
    int fd = *(int *)arg;
    return write(fd, "C", 1) == 1 ? NULL : arg;
}
int main(void) {
    int pair[2];
    pthread_t thread;
    void *result;
    char reply;
    if (socketpair(AF_UNIX, SOCK_STREAM, 0, pair)) return 1;
    if (pthread_create(&thread, NULL, worker, &pair[0])) return 2;
    if (pthread_join(thread, &result) || result) return 3;
    if (read(pair[1], &reply, 1) != 1 || reply != 'C') return 4;
    printf("%d\\n", value());
    return 0;
}
C
cat > Makefile <<'MAKE'
CC = gcc
CFLAGS = -pthread -g
lab: main.o libvalue.a
\t$(CC) -pthread $^ -o $@
libvalue.a: value.o
\tar rcs $@ $<
MAKE
make
./lab`, /^42$/m);
      await window.checkDiskBudget(96);
      await run('Clang and POSIX headers', 'clang -pthread main.c value.c -o second\n./second', /^42$/m);
      await run('GDB breakpoint', 'gdb -nx -batch -ex "break value" -ex run -ex continue ./lab', /Breakpoint 1, value/);
      await run('diagnostic', 'echo "int x = ;" >bad.c\nif gcc -c bad.c 2>errors; then exit 1; fi\ncat errors', /bad.c:1:.*error:/);
      await run('edit', "sed -i 's/42/73/' value.c\ncat value.c", /return 73/);
      const saving = performance.now();
      const state = await vm.save_state();
      console.log('Snapshot', state.byteLength, 'bytes in', Math.round(performance.now() - saving), 'ms');
      await vm.destroy();
      const restoring = performance.now();
      await start(state);
      console.log('Restored in', Math.round(performance.now() - restoring), 'ms');
      await run('edit survives restore and rebuild', 'make -B\n./lab', /^73$/m);
      await run('incremental rebuild', `sed -i 's/73/81/' value.c
make > commands
if grep -q 'main.c' commands; then exit 1; fi
./lab`, /^81$/m);
      await window.checkDiskBudget(160);
      await vm.destroy();
    }, {size: assets.get('/c-dev.sqfs').length, chunkSize});
  } finally {
    await browser.close();
  }
}
test().catch(error => { console.error(error); process.exitCode = 1; });
