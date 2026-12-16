// Serialized by Playwright. Do not route browser requests or replace guest images.
module.exports = async function measure({mode, origin, timeout}) {
  const start = performance.timeOrigin - origin;
  const now = () => start + performance.now();
  performance.setResourceTimingBufferSize(6000);
  let hashes = 0, hashMs = 0, requests = 0, generated = 0, firstConsole = false;
  const marks = {};
  let inspect, sampler;
  function mark(name, extra = {}) {
    if (marks[name]) return;
    marks[name] = now();
    if (inspect && sampler) extra.jit = inspect();
    window.report({name, t: Math.round(marks[name]), hashMs: +hashMs.toFixed(1), hashes, requests,
      generated, ...extra});
  }
  mark('page');
  const stalls = [];
  let lastTick = performance.now();
  const timer = setInterval(() => {
    const tick = performance.now();
    stalls.push(Math.round(tick-lastTick-50));
    lastTick = tick;
  }, 50);
  const digest = crypto.subtle.digest.bind(crypto.subtle);
  crypto.subtle.digest = async (alg, data) => {
    const before = performance.now();
    const result = await digest(alg, data);
    hashMs += performance.now() - before;
    hashes++;
    if (data.byteLength === performance.getEntriesByType('resource').find(e => e.name.endsWith('/manifest.json'))?.decodedBodySize)
      mark('manifest');
    return result;
  };
  const instantiate = WebAssembly.instantiate;
  WebAssembly.instantiate = async (...args) => {
    if (!(args[0] instanceof WebAssembly.Module) && args[0].byteLength > 1000000) {
      mark('wasmStart');
      const result = await instantiate(...args);
      mark('wasmEnd');
      return result;
    }
    generated++;
    return instantiate(...args);
  };
  const send = window.fetch.bind(window);
  window.fetch = (...args) => {
    const path = String(args[0]);
    if (/\/(base|c-dev)\/\d+\.bin$/.test(path)) {
      requests++;
      if (!path.endsWith('/0.bin')) mark('firstNonHeader');
    }
    return send(...args);
  };
  let reject, vm, line = '', serial = '', agent = '', signal, alarm;
  const failure = new Promise((_, fail) => { reject = fail; });
  const wait = (pattern, cmd) => new Promise((resolve, fail) => {
    serial = '';
    signal = () => {
      if (pattern.test(serial)) {
        clearTimeout(alarm);
        signal = null;
        resolve(serial);
      }
    };
    alarm = setTimeout(() => fail(Error('Timeout: ' + pattern.source)), timeout);
    if (cmd) vm.serial0_send(cmd + '\n');
  });
  const course = mode.course;
  async function run() {
    if (mode.variant === 'extended') {
      // Keep the private adapter byte-identical. Only extend its startup watchdog.
      const schedule = window.setTimeout.bind(window);
      const cancel = window.clearTimeout.bind(window);
      let deadline, diagnostic;
      window.setTimeout = (fn, ms, ...args) => {
        if (ms !== 240000) return schedule(fn, ms, ...args);
        deadline = schedule(() => mark('deadline'), ms);
        diagnostic = schedule(fn, timeout, ...args);
        return diagnostic;
      };
      window.clearTimeout = id => {
        if (id === diagnostic) cancel(deadline);
        cancel(id);
      };
    }
    if (mode.variant==='breakdown') window.onDiskDemand = () => mark('demand');
    const profiled = ['combined','boot','gcc'].includes(mode.variant);
    const loader = profiled ? 'profiles' : mode.donor ? 'sparseRestore' : mode.variant === 'courseCandidate' ? 'courseCandidate' : course ? 'machine' : ['base','breakdown','trace','prefetch','planned','candidate','sync','mounts','sparse'].includes(mode.variant) ? mode.variant : 'runtime';
    const module = await import('./' + loader + '.mjs');
    mark('loader');
    const url = '/v64-0.1.0-rc.2/manifest.json';
    const pin = '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a';
    if (mode.donor) {
      const response = await fetch('./' + mode.donor.id + '.bin', {redirect:'error', credentials:'omit'});
      if (response.status !== 200) throw Error('State unavailable');
      const bytes = await response.arrayBuffer();
      mark('downloaded');
      const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
      if (bytes.byteLength !== mode.donor.size ||
          Array.from(digest, x => x.toString(16).padStart(2,'0')).join('') !== mode.donor.sha)
        throw Error('Invalid state');
      mark('verified');
      vm = await module.boot(url, pin, reject, bytes);
    } else vm = course ? await module.startMachine(message => {
      if (message.startsWith('Preparing')) mark('install');
    }, reject) : await module.boot(url, pin, reject, profiled ? mode.variant : undefined);
    if (mode.diagnostic) {
      let retired=0, native=0, last=0, previous=0;
      inspect = () => {
        const total = vm.get_instruction_counter();
        const page = vm.get_jit_info()?.ir?.page_tier;
        if (!page) return null;
        retired += (total-last) >>> 0;
        native += (page.native_instructions-previous) >>> 0;
        last = total;
        previous = page.native_instructions;
        return {retired, native, functions:page.functions, activations:page.activations};
      };
    }
    mark('constructed');
    if (inspect) vm.add_listener('emulator-started', () => {
      sampler = setInterval(inspect, 200);
    });
    for (const event of ['emulator-ready','emulator-started']) vm.add_listener(event, () => mark(event));
    vm.add_listener('serial1-output-byte', byte => {
      if (byte === 10) {
        if (agent === 'AGENT-READY') mark('agent');
        agent = '';
      } else if (byte !== 13) agent += String.fromCharCode(byte);
    });
    vm.add_listener('serial0-output-byte', byte => {
      if (!firstConsole) { firstConsole = true; mark('console'); }
      const c = String.fromCharCode(byte);
      serial = (serial + c).slice(-6000);
      if (byte === 10) {
        if (['mounts','breakdown'].includes(mode.variant)) {
          const marker = line.match(/PERF_([A-Za-z]+)/);
          if (marker) mark(marker[1]);
        }
        if (['trace','breakdown'].includes(mode.variant)) {
          for (const [name, text] of Object.entries({decompress: 'Decompressing Linux',
            kernel: 'Linux version', clock: 'clocksource: Switched', pci: 'PCI: Using',
            rootfs: 'Unpacking initramfs', init: 'Run /init as init process', squash: 'squashfs:',
            disk: 'Attached SCSI disk', overlay: 'overlayfs:', userspace: 'Freeing unused kernel image'})) {
            if (line.includes(text)) mark(name);
          }
        }
        if (/Linux version/.test(line)) mark('kernel');
        if (/Run \/init as init process/.test(line)) mark('init');
        if (/FOUNDRY_NATIVE_WORKER_LAUNCH/.test(line)) {
          mark('worker');
          if (mode.variant === 'baseline' && mode.probeWorker) {
            const poll = async () => {
              try {
                const data = await vm.read_file('/foundry-native-example-v4.ready');
                if (data?.length === 1 && data[0] === 52) {
                  mark('workerReady');
                  return;
                }
              } catch { /* The marker is absent during Python imports. */ }
              if (!marks.end) setTimeout(poll, 200);
            };
            void poll();
          }
        }
        if (/LAB_READY/.test(line)) mark('workspace');
        if (/LAB_EXCHANGE_FAILED/.test(line)) reject(Error('Workspace install failed'));
        line = '';
      } else line += c;
      signal?.();
    });
    if (mode.donor) await new Promise(resolve => vm.add_listener('emulator-started', resolve));
    else await wait(course ? /LAB_READY[\s\S]*foundry:~# / : /(?:^|\n)[^\n]{0,60}# $/);
    mark('prompt');
    await wait(/\nPONG\r?\n/, "echo PO''NG");
    mark('shell', vm.readStats ? {parts:vm.readStats()} : {});
    if (mode.base) return;
    if (mode.variant === 'extract') {
      const input = await (await fetch('../assets/c-foundry-browser.tar.gz')).arrayBuffer();
      const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', input));
      if (Array.from(digest, x => x.toString(16).padStart(2,'0')).join('') !==
          'a6af3b9c2c536c51c649bc47cf28863eeba8996c51d7d5c587dc5a103164a679')
        throw Error('Unexpected workspace digest');
      await vm.create_file('/probe.tgz', new Uint8Array(input));
      mark('copied');
      await wait(/\nEXTRACTED\r?\n/, "mkdir /tmp/course && tar xzf /mnt/host/probe.tgz -C /tmp/course && echo EX''TRACTED");
      mark('extracted');
      await wait(/\nDUPLICATED\r?\n/, "cp -R /tmp/course/c-foundry/native /tmp/starter && echo DUP''LICATED");
      mark('duplicated');
      const tar = await new Response(new Blob([input]).stream()
        .pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      await vm.create_file('/probe.tar', new Uint8Array(tar));
      mark('expanded', {bytes: tar.byteLength});
      await wait(/\nUNTARRED\r?\n/, "mkdir /tmp/plain && tar xf /mnt/host/probe.tar -C /tmp/plain && echo UN''TARRED");
      mark('plain');
      await wait(/\nREPEATED\r?\n/, "mkdir /tmp/again && tar xzf /mnt/host/probe.tgz -C /tmp/again && echo REP''EATED");
      mark('compressedAgain');
      return;
    }
    let reset;
    if (['reuse','sparse'].includes(mode.variant)) {
      await vm.stop();
      const state = await vm.save_state();
      mark('capture', {bytes: state.byteLength});
      const fingerprint = async () => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',state))).join(',');
      const expected = await fingerprint();
      mark('retained');
      reset = async () => {
        mark('restoreStart');
        await vm.stop();
        if (await fingerprint() !== expected) throw Error('Reset state mismatch');
        await vm.restore_state(state);
        await vm.run();
        mark('restored', {clearedBytes: globalThis.clearedBytes});
        await wait(/\nCLEAN\r?\n/, "test ! -e /tmp/main.c && test ! -e /tmp/hello && echo CL''EAN");
        mark('resume');
      };
      await vm.run();
    }
    if (['early','snapshot','handoff','sparseHandoff'].includes(mode.variant)) {
      const restore = await import(mode.variant === 'sparseHandoff' ? './sparseRestore.mjs' : './restore.mjs');
      const compress = (buffer, stream) => new Response(new Blob([buffer]).stream().pipeThrough(stream)).arrayBuffer();
      const sha = async bytes => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))).join(',');
      await vm.stop();
      const state = await vm.save_state();
      mark('capture', {bytes: state.byteLength});
      const bytes = await compress(state, new CompressionStream('gzip'));
      const expected = await sha(bytes);
      mark('packed', {bytes: bytes.byteLength});
      await vm.destroy();
      mark('restoreStart');
      if (await sha(bytes) !== expected) throw Error('Snapshot verification failed');
      const restored = await compress(bytes, new DecompressionStream('gzip'));
      mark('unpacked');
      vm = await restore.boot(url, pin, reject, restored);
      // emulator-ready precedes initial_state application. Retain the early
      // variant as a negative control for input sent to the pre-restore UART.
      const gate = mode.variant === 'early' ? 'emulator-ready' : 'emulator-started';
      await new Promise(resolve => vm.add_listener(gate, resolve));
      mark('restored', {clearedBytes: globalThis.clearedBytes});
      vm.add_listener('serial0-output-byte', b => {
        serial = (serial + String.fromCharCode(b)).slice(-6000);
        signal?.();
      });
      await wait(/\nRESTORED\r?\n/, "echo RES''TORED");
      mark('resume');
    }
    if (['handoff','sparseHandoff','resumeCourse'].includes(mode.variant)) {
      mark('courseStart');
      const inputs = [
        ['../assets/c-foundry-browser.tar.gz','/course.tgz','a6af3b9c2c536c51c649bc47cf28863eeba8996c51d7d5c587dc5a103164a679'],
        ['./support.tar','/support.tar','21ab5bcea3a7a3bc67deacbba88c2ddc4258ade338070fe8a2adcd7787de4eea'],
        ['./start.sh','/start.sh','f96078f75b60f8c039ab2fa14b5c2cf06ad5375ec19c4faceee380c1d61c1a2a']
      ];
      const files = await Promise.all(inputs.map(async ([path, target, pin]) => {
        const bytes = new Uint8Array(await (await fetch(path)).arrayBuffer());
        const sha = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
        if (Array.from(sha,x=>x.toString(16).padStart(2,'0')).join('') !== pin)
          throw Error('Unexpected handoff input');
        return [target,bytes];
      }));
      for (const [target,bytes] of files) await vm.create_file(target,bytes);
      mark('install');
      await wait(/LAB_READY[\s\S]*foundry:~# /, '. /mnt/host/start.sh');
      await wait(/\nPONG\r?\n/, "echo PO''NG");
      mark('courseShell');
    } else if (!course) {
      await wait(/\nSAVED\r?\n/, "cd /tmp && echo '#include <stdio.h>' >main.c && echo 'int main(void){puts(\"Hello, C!\");}' >>main.c && echo SA''VED");
      mark('minimal');
    }
    if (profiled || ['planned','candidate','courseCandidate'].includes(mode.variant)) vm.prepareGcc();
    const cmd = (course || ['handoff','sparseHandoff','resumeCourse'].includes(mode.variant)) ? 'make example EXAMPLE=first-program-1 RUN_ONLY=1' : 'gcc main.c -o hello && ./hello';
    for (const name of (reset ? ['first','repeat','afterReset'] : ['first','repeat'])) {
      if (name === 'afterReset') {
        await reset();
        await wait(/\nSAVED\r?\n/, "cd /tmp && echo '#include <stdio.h>' >main.c && echo 'int main(void){puts(\"Hello, C!\");}' >>main.c && echo SA''VED");
      }
      const result = await wait(/\nFINISHED[0-9]+\r?\n/, cmd + " >/tmp/pout 2>&1; rc=$?; echo BE''GIN; base64 /tmp/pout; echo FIN''ISHED$rc");
      const encoded = result.replace(/\r/g, '').split('\nBEGIN\n').at(-1).split('\nFINISHED')[0].replaceAll('\n','');
      if (!result.includes('FINISHED0') || !atob(encoded).trimEnd().endsWith('Hello, C!'))
        throw Error('Unexpected program output ' + name + ' ' + result.match(/FINISHED\d+/)?.[0]);
      mark(name, vm.readStats ? {parts:vm.readStats()} : {});
    }
    if (mode.cases) {
      const put = (target, text) => vm.create_file('/'+target, new TextEncoder().encode(text));
      async function command(script) {
        const output = await wait(/\nDONE[0-9]+\r?\n/,
          '(' + script + ") >/tmp/checklog 2>&1; rc=$?; echo B''ATCH; base64 /tmp/checklog; echo; echo DO''NE$rc");
        if (!output.includes('DONE0')) throw Error('Course command failed');
        return atob(output.replaceAll('\r','').split('\nBATCH\n').at(-1).split('\nDONE')[0]);
      }
      await command("make check-examples PART=1 >/tmp/examples 2>&1 && test $(grep -c '^PASS native example ' /tmp/examples) = 27");
      mark('examples', {passed:27});
      let tests=0;
      for (const {name, solution, expected} of mode.cases) {
        await put(name+'.c',solution);
        const task = 'make exercise EXERCISE='+name;
        await command("! "+task+" >/tmp/starter 2>&1 && grep -Eq 'TRY AGAIN|Build failed' /tmp/starter");
        const output = await command('cp /mnt/host/'+name+'.c native/exercises/'+name+'.c && '+task);
        if (JSON.stringify(output.trimEnd().split('\n').slice(1)) !== JSON.stringify(expected))
          throw Error('Reference checks failed');
        tests+=expected.length;
        mark('exercise'+tests,{passed:tests});
      }
      mark('part1',{passed:tests, exercises:mode.cases.length});
    }
  }
  let error;
  try { await Promise.race([run(), failure]); }
  catch (e) { error = e.message; }
  clearTimeout(alarm);
  const files = performance.getEntriesByType('resource').filter(e => e.name.startsWith(location.origin))
    .map(e => [new URL(e.name).pathname.split('/').slice(-2).join('/'), Math.round(e.startTime + start),
      Math.round(e.responseEnd + start), e.encodedBodySize, e.transferSize]);
  mark('end');
  clearInterval(timer);
  clearInterval(sampler);
  stalls.sort((a,b)=>a-b);
  return {files, error, tick:{p95:stalls[Math.floor(stalls.length*.95)], max:stalls.at(-1),
    over100:stalls.filter(x=>x>100).length}};

};
