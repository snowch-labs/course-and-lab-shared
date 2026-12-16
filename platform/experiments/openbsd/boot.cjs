// Run only on the private site directory created by build.py.
const { chromium } = require('playwright');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');

// The kernel can report a late device probe after sh displays its prompt.
// Only match the start of a line in the fixed, controlled command transcript.
const prompt = /^# /m;

async function measure({diskPin, bridge, chunk, skipFloppy, prefetch, onCompile, debug, prompt, trial, jit, sectors, probes, profile, syncJit, interactive}) {
  performance.setResourceTimingBufferSize(10000);
  const start = performance.now();
  const seconds = () => Math.round(performance.now() - start) / 1000;
  let serial = '', fatal;
  const fail = error => { fatal = error; interactive?.fail(error); };
  // Union of intervals between a guest read and its completion. Exclude
  // speculative requests. This is an upper bound on I/O stalls.
  let offsets, milestones, origin;
  let reads = 0, active = 0, since = 0, readMs = 0, readBytes = 0;
  const mark = () => {
    const resources = performance.getEntriesByType('resource').filter(e => e.initiatorType === 'fetch');
    return {s: seconds(), reads, readBytes,
      readMs: Math.round(readMs + (active ? performance.now() - since : 0)),
      bytes: resources.reduce((n, e) => n + e.encodedBodySize, 0),
      chunks: resources.filter(e => /\/\d+\.bin$/.test(e.name)).length};
  };
  async function read(file, pin) {
    const response = await fetch(file, {redirect: 'error', credentials: 'omit'});
    if (response.status !== 200) throw Error(file);
    const data = await response.arrayBuffer();
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
    if (Array.from(digest, x => x.toString(16).padStart(2, '0')).join('') !== pin)
      throw Error('Digest mismatch for ' + file);
    return data;
  }
  async function moduleFrom(bytes) {
    const url = URL.createObjectURL(new Blob([bytes], {type: 'text/javascript'}));
    try { return await import(url); } finally { URL.revokeObjectURL(url); }
  }
  const profiles = await moduleFrom(await read('profiles.mjs',
    '4942982624ae2c9ef5e9d5546314b2cbf325706e80d359da7595b1ba20912f57'));
  let symbolTable = false, startReadAhead;
  async function openbsd() {
    const json = async (...args) => JSON.parse(new TextDecoder().decode(await read(...args)));
    const [manifest, cd] = await Promise.all([
      json('c-dev.json', '90554de165301ea5e4105935060c0e01f8dc8da981ed52808a87db4ab3128b87'),
      json('iso.json', diskPin)
    ]);
    async function prepareKernel() {
      const adapter = await moduleFrom(bridge);
      const compressed = await read('kernel.bin',
        'e81fb97b5f9987c5abf2e91dd7b5a4422f29a01154d59d5f1e9e3363bc639d09');
      const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
      const kernel = await new Response(stream).arrayBuffer();
      return adapter.multiboot(new Uint8Array(kernel), skipFloppy);
    }
    const [js, wasm, bios, vga, payload] = await Promise.all(
      ['libv86.mjs', 'v86.wasm', 'seabios.bin', 'vgabios.bin'].map(n => read(n, manifest.files[n]))
        .concat(bridge ? prepareKernel() : null));
    const { V86 } = await moduleFrom(js);
    const disk = profiles.disk(new URL(location.href), 'cd', cd, chunk, fail);
    const get = disk.get.bind(disk);
    const serve = sectors
      ? (await moduleFrom(sectors)).sectorReader(get, cd.size, chunk) : get;
    disk.get = (offset, length, done) => {
      if (offsets) offsets.push([offset, length]);
      reads++;
      readBytes += length;
      if (!active++) since = performance.now();
      serve(offset, length, data => {
        if (!--active) readMs += performance.now() - since;
        done(data);
      });
    };
    if (prefetch) {
      if (prefetch.pin !== diskPin || !Array.isArray(prefetch.order) ||
          prefetch.order.length > cd.parts.length ||
          new Set(prefetch.order).size !== prefetch.order.length ||
          prefetch.order.some(i => !Number.isInteger(i) || i < 0 || i >= cd.parts.length))
        throw Error('Invalid disk trace');
      let i = 0;
      function next() {
        if (fatal || i >= prefetch.order.length) return;
        const offset = chunk * prefetch.order[i++];
        get(offset, 1, next);
      }
      startReadAhead = () => {
        for (let n = 0; n < 4; n++) next();
      };
      if (!onCompile) startReadAhead();
    }
    return new V86({
      jit_switches: jit, ir_sync_publication: syncJit,
      ...(payload ? {multiboot: {buffer: payload}} : {}),
      wasm_fn: async imports => (await WebAssembly.instantiate(wasm, imports)).instance.exports,
      bios: {buffer: bios}, vga_bios: {buffer: vga},
      cdrom: disk,
      memory_size: 768 * 1024 * 1024, machine_type: 'q35', cpu_type: 'x86_64', cpu_cores: 1,
      acpi: true, net_device: {type: 'none'}, graphics_adapter: 'none', audio_device: 'none',
      uart1: true, disable_keyboard: true, disable_mouse: true, disable_speaker: true, autostart: true
    });
  }
  const profiler = profile && await moduleFrom(profile);
  const vm = await openbsd();
  let connected = false;
  interactive?.status('Booting OpenBSD…');
  const result = {created: mark()};
  const monitor = debug && setInterval(() => console.debug(seconds(), serial.slice(-150)), 5000);
  vm.add_listener('emulator-error', fail);
  vm.add_listener('serial0-output-byte', b => {
    if (connected) return interactive.write(b);
    if (b !== 13) serial += String.fromCharCode(b);
    if (b === 10 && milestones) {
      const line = serial.slice(serial.lastIndexOf('\n', serial.length - 2) + 1).trim();
      const tag = line.match(/ld.so loading|examining:|dynamic loading done|entry point:|doing (?:ctors|initarray|finiarray|dtors)|protect RELRO|OpenBSD clang version|^LLD/);
      if (tag) milestones.push([tag[0], Math.round((seconds() - origin) * 1000),
        vm.get_instruction_counter() >>> 0, reads]);
    }
    if (b === 10 && !symbolTable && serial.includes('using 4917936 bytes of bsd ELF symbol table'))
      symbolTable = true;
    if (b === 10 && !result.kernelBanner && serial.includes('OpenBSD 8.0 (GENERIC)'))
      result.kernelBanner = mark();
  });
  async function wait(re) {
    while (!re.test(serial)) {
      if (fatal || seconds() > 600) throw fatal || Error('Timeout ' + serial.slice(-500));
      await new Promise(resolve => setTimeout(resolve, 25));
    }
    if (fatal) throw fatal;
  }
  async function command(line) {
    serial = '';
    vm.serial0_send(line + '\n');
    await wait(prompt);
    return serial;
  }
  try {
    if (skipFloppy) {
      await wait(/UKC> /);
      serial = '';
      vm.serial0_send('disable fdc0\n');
      await wait(/UKC> /);
      if (!serial.includes('disabled')) throw Error(serial);
      vm.serial0_send('quit\n');
    }
    await wait(/Enter pathname of shell or RETURN for sh: /);
    result.init = mark();
    if (bridge && (!symbolTable || !serial.includes('root on cd0a')))
      throw Error('Unexpected kernel symbols or root device');
    interactive?.status('Preparing the memory filesystem…');
    await command('');
    await command('export PATH=/bin:/usr/bin:/sbin');
    const setup = 'mount_mfs -s 131072 swap /tmp && ';
    if (!/\nREADY\n/.test(await command(setup + "cd /tmp && echo RE''ADY"))) throw Error(serial);
    result.ready = mark();
    await command("echo '#include <stdio.h>' > hello.c");
    await command("echo 'int main(void){puts(\"Hello, C!\");}' >> hello.c");
    if (interactive) {
      if (fatal) throw fatal;
      connected = true;
      return await interactive.connect(line => vm.serial0_send(line));
    }
    result.source = mark();
    if (onCompile) startReadAhead();
    const steps = result.steps = [];
    async function step(label, line, expected, contains, status = 0) {
      if (probes) offsets = [];
      const finish = profiler && profiler.start(vm.v86.cpu);
      const before = mark(), count = vm.get_instruction_counter();
      if (trial === 'loader') {
        origin = before.s;
        milestones = [['start', 0, count >>> 0, reads]];
      }
      const log = await command(line + '; echo EXIT=$?');
      const after = mark();
      if (!log.includes('\nEXIT=' + status + '\n') || (expected && !log.includes('\n' + expected + '\nEXIT=0\n')))
        throw Error(label + ': ' + log);
      if (contains && !log.includes(contains)) throw Error(label + ': ' + log);
      if (label === 'recipe' && !log.split('\n').some(line => line.trim() === contains))
        throw Error('Linker command differs from the pinned recipe');
      const tier = vm.get_jit_info()?.ir?.page_tier;
      const data = {label, jitFunctions: tier?.functions, ms: Math.round((after.s - before.s) * 1000),
        instructions: (vm.get_instruction_counter() - count) >>> 0,
        reads: after.reads - before.reads, readBytes: after.readBytes - before.readBytes,
        readMs: after.readMs - before.readMs, bytes: after.bytes - before.bytes,
        chunks: after.chunks - before.chunks, elapsed: after.s};
      if (offsets) {
        data.disk = offsets;
        offsets = null;
      }
      if (milestones) {
        data.milestones = milestones;
        milestones = null;
      }
      if (finish) data.cpu = finish();
      steps.push(data);
      if (debug) console.debug(JSON.stringify({...data, disk: undefined, cpu: undefined}));
      return after;
    }
    if (probes) {
      for (const probe of probes) await step(...probe);
    }
    if (trial === 'init') {
      await step('version', 'cc --version');
      await step('check', 'cc -fsyntax-only hello.c');
    }
    if (trial === 'prepare') {
      // A separate trivial build simulates work a course might start once a
      // learner explicitly requests C. Include this in the elapsed time.
      await step('prepare', "echo 'int main(void){return 0;}' > prime.c && cc prime.c -o prime && ./prime");
    }
    for (const name of ['first', 'again']) {
      if (trial === 'split') {
        await step(name + '-cc', 'cc -c hello.c -o ' + name + '.o');
        await step(name + '-ld', 'cc ' + name + '.o -o ' + name);
        result[name] = await step(name, './' + name, 'Hello, C!');
      } else {
        result[name] = await step(name, 'cc hello.c -o ' + name + ' && ./' + name, 'Hello, C!');
      }
    }
    if (trial === 'lesson') {
      await step('write', "echo '#include <stdio.h>' > main.c");
      await step('main', `echo 'int value(void); int main(void){printf("%d%c",value(),10);}' >> main.c`);
      await step('original', "echo 'int value(void){return 21;}' > value.c");
      await step('objects', 'cc -c main.c && cc -c value.c && cc main.o value.o -o pair && ./pair', '21');
      await step('edit', "echo 'int value(void){return 42;}' > value.c");
      await step('incremental', 'cc -c value.c && cc main.o value.o -o edited && ./edited', '42');
      await step('rebuild', 'cc main.c value.c -o full && ./full', '42');
      await step('invalid', "echo 'int value(void){return missing;}' > value.c");
      const startError = seconds();
      const log = await command('cc -fsyntax-only value.c; echo EXIT=$?');
      if (!/value\.c:1:\d+: error: .*undeclared identifier 'missing'/.test(log) ||
          !/\nEXIT=1\n/.test(log)) throw Error(log);
      result.diagnosticMs = Math.round((seconds() - startError) * 1000);
      await step('repair', "echo 'int value(void){return 63;}' > value.c");
      await step('corrected', 'cc -c value.c && cc main.o value.o -o repaired && ./repaired', '63');
    }
    result.output = 'Hello, C!';
    result.os = (await command('uname -sr')).split('\n')[1];
    result.compiler = (await command('cc --version')).split('\n')[1];
    if (result.os !== 'OpenBSD 8.0' || result.compiler !== 'OpenBSD clang version 22.1.6')
      throw Error('Unexpected OS or compiler');
    result.chunks = performance.getEntriesByType('resource')
      .map(e => e.name.match(/\/cd\/(\d+)\.bin$/)).filter(Boolean).map(match => Number(match[1]));
    return result;
  } finally { clearInterval(monitor); vm.destroy(); }
}

async function main([site, ...guests]) {
  const manifests = {
    direct: '98b88652f249397e06a5f313dd11e3d86c8180bcaab68291505354380c193818',
    small: '15a18583f8a94dc5499b2598f18268e40cf38a740d1b65157c2199906526133c',
    raw: '1efb9f189e34f69f2bfa21934f9a7a9ac587cc1e4e7513d57d32255b6590c510',
    gzip: 'a021a9659d53cd858c4e23fe2aa1f797205f0aa16a3d81296fc679cb8c74b80b',
  };
  if (!site || !guests.length || guests.some(g => !Object.hasOwn(manifests, g)))
    throw Error('Expected SITE and matching raw, gzip, direct or small image type');
  const plan = process.env.PREFETCH ? fs.readFileSync(process.env.PREFETCH) : null;
  const prefetch = plan ? JSON.parse(plan.toString('utf8')) : null;
  if (plan && !prefetch) throw Error('Invalid disk trace');
  const onCompile = process.env.ON_COMPILE === '1';
  if (onCompile && !prefetch) throw Error('ON_COMPILE needs a PREFETCH trace');
  if (process.env.TRACE && (prefetch || guests.length !== 1))
    throw Error('Record a single demand run per trace');
  const delay = Number(process.env.CD_DELAY_MS || 0);
  if (!Number.isInteger(delay) || delay < 0 || delay > 1000) throw Error('Invalid delay');
  const sectors = process.env.SECTORS === '1'
    ? fs.readFileSync(path.join(__dirname, 'sector-cache.mjs'), 'utf8') : null;
  const trial = process.env.TRIAL || 'normal';
  const jit = process.env.JIT || undefined;
  if (jit && jit !== 'x64_recompile_misses=4096') throw Error('Unknown JIT trial');
  const plans = require('./initialisation.cjs');
  const probes = Object.hasOwn(plans, trial) ? plans[trial] : null;
  if (probes && (guests.length !== 1 || guests[0] !== 'direct')) throw Error('Expected one direct CD');
  if (!probes && !['normal', 'split', 'init', 'prepare', 'lesson'].includes(trial)) throw Error('Unknown trial');
  const syncJit = process.env.SYNC_JIT === "1";
  const profile = process.env.CPU_PROFILE && fs.readFileSync(path.join(__dirname, 'cpu.mjs'), 'utf8');
  if (profile && (guests.length !== 1 || guests[0] !== 'direct')) throw Error('Profile one direct guest');
  const compress = process.env.HTTP_GZIP === '1';
  const server = http.createServer((req, res) => {
    res.setHeader('Cache-Control', 'no-store');
    if (req.url === '/favicon.ico') return res.writeHead(204).end();
    if (req.url === '/') return res.end('<!doctype html><title>Private boot test</title>');
    if (!/^\/(?:cd\/\d+\.bin|[a-z0-9-]+\.(?:mjs|json|bin|wasm|cpio))$/.test(req.url))
      return res.writeHead(404).end();
    fs.readFile(path.join(site, req.url), (error, bytes) => {
      if (error) return res.writeHead(404).end();
      const disk = req.url.startsWith('/cd/');
      if (compress && disk) {
        res.setHeader('Content-Encoding', 'gzip');
        bytes = require('node:zlib').gzipSync(bytes, {level: 3});
      }
      if (disk && delay) return setTimeout(() => res.end(bytes), delay);
      res.end(bytes);
    });
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    for (const guest of guests) {
      const start = Date.now();
      const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
      const skipFloppy = process.env.NO_FLOPPY === '1';
      const record = {guest, syncJit, sectors: Boolean(sectors), diskPin: manifests[guest], trial, jit,
        compress, delay, readAhead: Boolean(prefetch), prefetchHash: plan && hash(plan), onCompile, skipFloppy,
        browser: browser.version(), launchMs: Date.now() - start};
      const cdp = await browser.newBrowserCDPSession();
      let sampling = false;
      const sample = setInterval(async () => {
        if (sampling) return;
        sampling = true;
        try {
          const {processInfo} = await cdp.send('SystemInfo.getProcessInfo');
          let kib = 0;
          for (const {type, id} of processInfo) {
            if (type !== 'renderer') continue;
            const status = fs.readFileSync('/proc/' + id + '/status', 'utf8');
            kib += Number(status.match(/^VmRSS:\s+(\d+)/m)[1]);
          }
          if (kib) record.peakRendererKiB = Math.max(record.peakRendererKiB || 0, kib);
        } catch {
          // The browser or a renderer can exit between samples.
        } finally { sampling = false; }
      }, 1000);
      const limit = setTimeout(() => browser.close(), 620000);
      try {
        const page = await browser.newPage({serviceWorkers: 'block'});
        if (process.env.DEBUG_GUEST) page.on('console', m => console.error(m.text()));
        await page.goto('http://127.0.0.1:' + server.address().port);
        const direct = guest === 'direct' || guest === 'small';
        const bridge = direct ? fs.readFileSync(path.join(__dirname, 'multiboot.mjs'), 'utf8') : null;
        const result = await page.evaluate(measure, {
          diskPin: manifests[guest], bridge, prompt, trial, jit, sectors, probes, profile, syncJit, chunk: guest === 'small' ? 65536 : 262144,
          skipFloppy: direct && skipFloppy, prefetch, onCompile, debug: Boolean(process.env.DEBUG_GUEST)
        });
        if (profile) {
          const raw = JSON.stringify(result.steps.map(({label, cpu}) => ({label, ...cpu})));
          fs.writeFileSync(process.env.CPU_PROFILE, raw, {flag: 'wx', mode: 0o600});
          record.cpuHash = hash(raw);
          for (const step of result.steps) delete step.cpu;
        }
        if (probes) {
          if (process.env.READS) {
            const trace = JSON.stringify(result.steps.map(({label, disk}) => ({label, disk})));
            record.readsHash = hash(trace);
            fs.writeFileSync(process.env.READS, trace, {flag: 'wx', mode: 0o600});
          }
          for (const step of result.steps) delete step.disk;
        }
        if (process.env.TRACE) {
          const trace = JSON.stringify({pin: manifests[guest], order: result.chunks});
          record.traceHash = hash(trace);
          fs.writeFileSync(process.env.TRACE, trace);
        }
        delete result.chunks;
        Object.assign(record, result);
      } catch (error) {
        record.error = error.message;
        process.exitCode = 1;
      } finally {
        clearInterval(sample);
        clearTimeout(limit);
        await browser.close();
        console.log(JSON.stringify(record));
      }
    }
  } finally { server.close(); }
}
if (require.main === module) {
  main(process.argv.slice(2)).catch(error => { console.error(error); process.exitCode = 1; });
}
module.exports = {prompt, measure};
