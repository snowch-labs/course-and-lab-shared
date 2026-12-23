// SPDX-License-Identifier: MIT
// Unit tests for runtime-frame.mjs and the pure parts of runtime-offline.mjs.
// A fake frame window serves the runtime's frame protocol over a real
// MessageChannel, as runtime-linux's offline/frame.mjs does.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {capabilities, checkPin, failureText, frameMachine, knownCode, networkText, openRuntimeFrame, plainError, readRuntimePin, setMissingText,
  statusMemory, within} from '../src/runtime-frame.mjs';
import {describeStatus, megabytes, offerText, progressAnnouncer, readUsage, resumeAllowed, roundMegabytes, sameRuntime,
  savePlan, saveSummary, shortTitle, otherRelease, defaultRuntimeText} from '../src/runtime-offline.mjs';
import {machineBackend} from '../src/backends.mjs';
import {CodeRunner} from '../src/code-runner.mjs';

const ORIGIN = 'https://snowch-labs.github.io';
const RUNTIME = ORIGIN + '/runtime-linux/v0.2.0-rc.1/';
const PIN = {runtimes: [{repository: 'snowch-labs/runtime-linux', tag: 'runtime-linux-v0.2.0-rc.1', commit: 'e'.repeat(40),
  inventory_sha256: 'a'.repeat(64), runtime_url: RUNTIME}]};

// A page with one document and window, and a frame whose window serves the
// given handlers: {cmd: async (args, progress) => result}. Before the frame's
// own ready message, another same-origin window and the frame from another
// origin send one too; the frame's window is not serving yet, so a connect
// sent on either is recorded in early and never answered. version: what the
// frame's ready message names. load: the frame fires load without a ready
// message (frame.html missing). emit(event) sends an id-less event.
function fakePage(handlers, {ready = true, version = 'v0.2.0-rc.1', load = false} = {}) {
  const listeners = new Set(), ports = [], early = [];
  let serving = false;
  const win = {
    location: {origin: ORIGIN, href: ORIGIN + '/c-foundry/'},
    addEventListener: (type, fn) => listeners.add(fn),
    removeEventListener: (type, fn) => listeners.delete(fn),
  };
  const frameWindow = {
    postMessage(data, origin, [port]) {
      assert.equal(origin, ORIGIN);
      assert.equal(data.type, 'connect');
      if (!serving) { early.push(data); return void port.close(); }
      ports.push(port);
      port.onmessage = async ({data: {id, cmd, args}}) => {
        if (!Object.hasOwn(handlers, cmd)) return port.postMessage({id, ok: false, code: 'unknown', error: 'Unknown command'});
        try {
          const result = await handlers[cmd](args, (done, total) => port.postMessage({id, progress: [done, total]}));
          port.postMessage({id, ok: true, result});
        } catch (error) {
          port.postMessage({id, ok: false, code: error.code || 'failed', error: String(error.message), detail: error.detail ?? null});
        }
      };
      port.postMessage({id: 0, ok: true, result: {connected: true}});
    },
  };
  const appended = [];
  const send = data => { for (const fn of [...listeners]) fn(data); };
  const doc = {
    body: {append(frame) {
      appended.push(frame);
      if (load) setTimeout(() => frame.loaded?.(), 5);
      if (ready) setTimeout(() => {
        send({source: {}, origin: ORIGIN, data: {type: 'runtime-frame-ready', version}});
        send({source: frameWindow, origin: 'https://example.org', data: {type: 'runtime-frame-ready', version}});
        serving = true;
        send({source: frameWindow, origin: ORIGIN, data: {type: 'runtime-frame-ready', version}});
      }, 5);
    }},
    createElement: () => ({style: {}, attributes: {}, remove() { this.removed = true; }, setAttribute(name, value) { this.attributes[name] = value; },
      addEventListener(type, fn) { if (type === 'load') this.loaded = fn; }, contentWindow: frameWindow}),
  };
  return {win, doc, appended, early, emit: event => ports.forEach(port => port.postMessage(event)),
    close: () => ports.forEach(port => port.close())};
}

test('checkPin accepts the pinned runtime and refuses anything else', () => {
  assert.equal(checkPin(PIN, ORIGIN).version, 'v0.2.0-rc.1');
  const bad = [
    null, {}, {runtimes: []}, {runtimes: [PIN.runtimes[0], PIN.runtimes[0]]},
    {runtimes: [{...PIN.runtimes[0], tag: 'runtime-linux-latest'}]},
    {runtimes: [{...PIN.runtimes[0], runtime_url: 'http://snowch-labs.github.io/runtime-linux/v0.2.0-rc.1/'}]},
    {runtimes: [{...PIN.runtimes[0], runtime_url: RUNTIME.slice(0, -1)}]},
    {runtimes: [{...PIN.runtimes[0], runtime_url: ORIGIN + '/runtime-linux/v0.1.0/'}]},
    {runtimes: [{...PIN.runtimes[0], runtime_url: RUNTIME + '?x=1'}]},
    {runtimes: [{...PIN.runtimes[0], runtime_url: 'not a url'}]},
  ];
  for (const data of bad) assert.equal(checkPin(data, ORIGIN), null, JSON.stringify(data));
  assert.equal(checkPin(PIN, 'https://example.org'), null, 'the runtime is on another site');
  // Plain http is refused on any host but this machine, whatever the page's origin.
  const http = {runtimes: [{...PIN.runtimes[0], runtime_url: 'http://example.org/runtime-linux/v0.2.0-rc.1/'}]};
  assert.equal(checkPin(http, 'http://example.org'), null);
  assert.equal(checkPin(http, undefined), null);
  const local = {runtimes: [{...PIN.runtimes[0], runtime_url: 'http://127.0.0.1:8156/runtime-linux/v0.2.0-rc.1/'}]};
  assert.equal(checkPin(local, 'http://127.0.0.1:8156').version, 'v0.2.0-rc.1');
});

test('readRuntimePin reports failures in plain words', async () => {
  const pinned = version => ({origin: ORIGIN, fetcher: async () => ({ok: true, json: async () => JSON.parse(JSON.stringify(PIN).replaceAll('v0.2.0-rc.1', version))})});
  assert.equal((await readRuntimePin('/runtime.json', pinned('v0.2.0-rc.2'))).version, 'v0.2.0-rc.2');
  // Not with this shell: a paused save of rc.1 would hold few notices.
  const error = console.error, said = [];
  console.error = message => said.push(message);
  try {
    await assert.rejects(readRuntimePin('/runtime.json', pinned('v0.2.0-rc.1')),
      failure => failure.message === failureText.outdated && !/connection/.test(failure.message) &&
        failure.reload === false && failure.detail.reason === 'pin-refused');
  } finally { console.error = error; }
  assert.match(said[0], /does not run runtime-linux-v0\.2\.0-rc\.1: its paused save keeps runtime files without their notices/);
  const ok = await readRuntimePin('/runtime.json', {...pinned('v0.2.0-rc.1'), allowRefused: true});
  assert.equal(ok.runtime_url, RUNTIME);
  for (const fetcher of [
    async () => { throw new TypeError('Failed to fetch https://snowch-labs.github.io/c-foundry/runtime.json'); },
    async () => ({ok: false, status: 404}),
    async () => ({ok: true, json: async () => ({runtimes: []})}),
    async () => ({ok: true, json: async () => { throw new SyntaxError('bad'); }}),
  ]) {
    await assert.rejects(readRuntimePin('/runtime.json', {origin: ORIGIN, fetcher}),
      error => error.code === 'frame-load' && error.message === failureText['frame-load']);
  }
});

test('plainError never carries an address and maps unknown codes to a plain failure', () => {
  for (const code of Object.keys(failureText)) {
    const error = plainError(code, {frameError: 'https://x/y/runtime.mjs failed'});
    assert.equal(error.message, failureText[code]);
    assert.doesNotMatch(error.message, /https?:|\.mjs|\.js\b|Error:/);
  }
  assert.equal(plainError('something-new').code, 'failed');
  // Only the table's own codes: names every object inherits are unknown.
  for (const code of ['toString', 'constructor', '__proto__', 'hasOwnProperty']) {
    assert.equal(plainError(code).code, 'failed', code);
    assert.equal(plainError(code).message, failureText.failed, code);
  }
  assert.equal(plainError('offline-missing').reload, false, 'reloading offline cannot fetch the missing file');
  // The frame's own words stay in detail, never in the message.
  const framed = plainError('failed', {error: 'Linux stopped at https://x/v86.wasm'});
  assert.equal(framed.message, failureText.failed);
  assert.equal(plainError('crash', 'at https://x/runtime.mjs').message, failureText.failed);
});

// Every failure code in a frame's source: new Refused('x', code: 'x', code = 'x'.
const codesIn = source => [...new Set([...source.matchAll(/Refused\(\s*['"]([a-z-]+)['"]|\bcode\s*[:=]\s*['"]([a-z-]+)['"]/g)]
  .map(match => match[1] ?? match[2]))].sort();
// What codesIn finds in frame.mjs of runtime-linux v0.2.0-rc.3. rc.1 and rc.2 have fewer.
const FRAME_CODES = ['bad-request', 'bad-version', 'crash', 'damaged', 'needs-user-action', 'network', 'not-hosted', 'not-started',
  'offline-missing', 'quota', 'stopped', 'storage-blocked', 'unknown', 'withdrawn'];

test('the shell has words for every code that a runtime frame sends', () => {
  // failed is what the frame sends for an error without a code.
  for (const code of [...FRAME_CODES, 'failed']) assert.ok(knownCode(code), `no words for the frame's code ${code}`);
  assert.equal(knownCode('something-new'), false);
  assert.equal(knownCode('toString'), false);
  assert.deepEqual(codesIn("throw new Refused('one', x); return {code: 'two'}; e.code = 'three'; const other = 'four';"), ['one', 'three', 'two']);
});

// Against real frames: RUNTIME_LINUX_ROOT as in runtime-real.test.mjs. It need
// not be a published release, so a new version can be held against the shell.
test('the shell has words for every code in the frame files of RUNTIME_LINUX_ROOT',
  {skip: !process.env.RUNTIME_LINUX_ROOT && 'RUNTIME_LINUX_ROOT is not set'}, async () => {
    const {readdir, readFile} = await import('node:fs/promises');
    const base = process.env.RUNTIME_LINUX_ROOT + '/runtime-linux/';
    const versions = (await readdir(base)).filter(name => /^v\d/.test(name));
    assert.ok(versions.length);
    for (const version of versions) {
      let found = 0;
      for (const name of (await readdir(base + version)).filter(name => /\.m?js$/.test(name))) {
        for (const code of codesIn(await readFile(`${base}${version}/${name}`, 'utf8'))) {
          found++;
          assert.ok(knownCode(code), `${version}/${name}: no words for ${code}`);
          assert.ok(FRAME_CODES.includes(code), `${version}/${name}: add ${code} to FRAME_CODES`);
        }
      }
      assert.ok(found > 5, `${version}: codes were found`);
    }
  });

test('a file that does not arrive is named as the cause of a failed start, run or save', async t => {
  const refuse = async () => { throw Object.assign(new Error('https://x/runtime.mjs did not come'), {code: 'network'}); };
  const page = fakePage({start: refuse, run: refuse, save: refuse});
  t.after(page.close);
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win});
  for (const [cmd, words] of [['save', networkText.save], ['run', failureText.network], ['start', networkText.start]])
    await assert.rejects(runtime.call(cmd), error => error.code === 'network' && error.message === words, cmd);
  // The browser may keep a module that failed, so the next try gets a new frame.
  const before = runtime.frame;
  await runtime.retry();
  assert.notEqual(runtime.frame, before);
  // The crash event of a running Linux has the words of a run.
  assert.equal(plainError('network', {missing: ['x']}).message, failureText.network);
  for (const words of [...Object.values(networkText), failureText.network]) {
    assert.match(words, /Check your connection/);
    assert.doesNotMatch(words, /^Linux stopped|https?:|\.mjs/);
  }
});

test('the frame connects once per document and answers commands with progress', async t => {
  const page = fakePage({
    hello: async () => ({runtime: 'runtime-linux', version: 'v0.2.0-rc.1', saved: 'none'}),
    save: async (args, progress) => { progress(1, 2); progress(2, 2); return {complete: true}; },
    start: async () => { throw Object.assign(new Error('https://x/runtime-linux/v0.2.0-rc.1/runtime.mjs: notice'), {code: 'withdrawn'}); },
  });
  t.after(page.close);
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win, timeoutMs: 3000});
  assert.equal(openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win}), runtime, 'one frame per document');
  assert.throws(() => openRuntimeFrame(ORIGIN + '/runtime-linux/v0.3.0/', {document: page.doc, window: page.win}));
  assert.equal(page.appended.length, 1);
  assert.equal(runtime.frame.src, RUNTIME + 'frame.html');
  assert.equal(runtime.frame.attributes['aria-hidden'], 'true');
  assert.notEqual(runtime.frame.style.display, 'none');
  assert.deepEqual(await runtime.ready, {connected: true});
  assert.equal(page.early.length, 0, 'ready messages from another window or origin are ignored');
  assert.equal((await runtime.call('hello')).saved, 'none');
  const seen = [];
  assert.deepEqual(await runtime.call('save', {}, (done, total) => seen.push([done, total])), {complete: true});
  assert.deepEqual(seen, [[1, 2], [2, 2]]);
  await assert.rejects(runtime.call('start'), error => error.code === 'withdrawn' && error.message === failureText.withdrawn
    && error.detail.frameCode === 'withdrawn');
  await assert.rejects(runtime.call('nonsense'), error => error.code === 'unknown');
});

test('a frame on another site, or one that never answers, fails in plain words', async () => {
  const page = fakePage({}, {ready: false});
  assert.throws(() => openRuntimeFrame('https://example.org/runtime-linux/v0.2.0-rc.1/', {document: page.doc, window: page.win}),
    error => error.code === 'frame-origin');
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win, timeoutMs: 20});
  await assert.rejects(runtime.ready, error => error.code === 'frame-load' && error.message === failureText['frame-load']);
});

test('a frame that loads without saying ready fails soon, not at the timeout', async () => {
  const page = fakePage({}, {ready: false, load: true});
  const begun = Date.now();
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win, timeoutMs: 60000, loadGraceMs: 30});
  await assert.rejects(runtime.ready, error => error.code === 'frame-load' && error.detail.reason === 'no-ready');
  assert.ok(Date.now() - begun < 5000);
});

test('a frame whose ready message names another version than the pin is refused', async t => {
  const page = fakePage({}, {version: 'v0.3.0'});
  t.after(page.close);
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win, timeoutMs: 2000});
  await assert.rejects(runtime.ready, error => error.code === 'frame-load' && error.detail.reason === 'version');
});

test('an rc.2 frame: events without an id reach listeners, and a damaged reply is remembered', async t => {
  let saves = 0;
  const page = fakePage({
    start: async () => { throw Object.assign(new Error('damaged'), {code: 'damaged'}); },
    save: async () => ({complete: ++saves > 1}),
  });
  t.after(page.close);
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win});
  await runtime.ready;
  const events = [];
  const stop = runtime.onEvent(event => events.push(event));
  page.emit({event: 'crash', code: 'crash', error: 'Linux stopped unexpectedly (x).', detail: {cause: 'x'}});
  await assert.rejects(runtime.call('start'), error => error.code === 'damaged');
  assert.equal(runtime.damaged, true);
  await runtime.call('save');
  assert.equal(runtime.damaged, true, 'an incomplete save leaves the copy damaged');
  await runtime.call('save');
  assert.equal(runtime.damaged, false, 'a complete save repairs it');
  stop();
  page.emit({event: 'crash', code: 'crash', error: 'again', detail: {}});
  await new Promise(resolve => setTimeout(resolve, 10));
  assert.deepEqual(events.map(event => event.event), ['crash', 'damaged']);
});

// A fake runtime object, recording the commands it receives.
function fakeRuntime({start = async () => ({restored: true, saved: 'none'}), hello = RC1_HELLO, status = null} = {}) {
  const calls = [], listeners = new Set();
  let running = false;
  return {
    calls,
    emit: event => listeners.forEach(listener => listener(event)),
    onEvent(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    ready: Promise.resolve(),
    async call(cmd, args) {
      calls.push(cmd);
      if (cmd === 'start') { const started = await start(); running = true; return started; }
      if (cmd === 'hello') return hello;
      if (cmd === 'status') return typeof status === 'function' ? status() : status;
      if (cmd === 'run') return {status: 0, out: 'ran ' + args.script, err: ''};
      // As rc.1 and rc.2: nothing to stop while it starts.
      if (cmd === 'type' && hello?.features) return {state: 'wait', out: 'typed ' + args.line};
      if (cmd === 'stop') { const stopped = running; running = false; return {stopped}; }
      throw Object.assign(new Error('?'), {code: 'unknown'});
    },
  };
}
const context = (controller = new AbortController(), crashes = []) =>
  ({signal: controller.signal, stage: () => {}, crash: error => crashes.push(error)});
// hello as v0.2.0-rc.1 sends it, and as runtime-linux main (rc.2) sends it.
const RC1_HELLO = {runtime: 'runtime-linux', version: 'v0.2.0-rc.1', base: RUNTIME, saved: 'none'};
const RC2_HELLO = {runtime: 'runtime-linux', version: 'v0.2.0-rc.2', base: RUNTIME, saved: 'partial',
  kept: {files: 40, bytes: 61_000_000}, keep: true, tinycc: {command: '/tmp/tiny/tcc -B/tmp/tiny', libraries: ' -lc'},
  sets: {core: true, clang: false}};
const NONE = {keep: false, sets: false, kept: null, tinycc: null, memory: false, features: false, console: false};
const tasks = {echo: async (guest, request) => ({stdout: (await guest.run(request.script)).out})};

test('frameMachine starts, runs course tasks and stops through the frame', async () => {
  const runtime = fakeRuntime();
  let started = null;
  const machine = frameMachine(runtime, tasks, {onStart: result => { started = result; }})();
  await machine.boot(context());
  assert.equal(machine.restored, true);
  assert.deepEqual(started, {restored: true, saved: 'none'});
  assert.deepEqual(machine.capabilities, NONE);
  assert.deepEqual(await machine.exec({task: 'echo', script: 'gcc'}, context()), {stdout: 'ran gcc'});
  await assert.rejects(machine.exec({task: 'other'}, context()), /Unknown course task/);
  for (const task of ['toString', 'constructor', '__proto__', 'hasOwnProperty']) {
    await assert.rejects(machine.exec({task}, context()), /Unknown course task/, task);
  }
  assert.equal(machine.memoryBytes(), null, 'Unavailable until the frame reports memory');
  await machine.destroy();
  await machine.destroy();
  assert.deepEqual(runtime.calls, ['start', 'hello', 'run', 'stop'], 'stop is sent once');
});

test('frameMachine on an rc.2 frame reads its capabilities and the emulator memory', async () => {
  const runtime = fakeRuntime({hello: RC2_HELLO, status: {reachable: true, entry: null, memory: {guest: 268435456, emulator: 301989888}}});
  const machine = frameMachine(runtime, tasks)();
  await machine.boot(context());
  assert.deepEqual(machine.capabilities, {keep: true, sets: true, kept: {files: 40, bytes: 61_000_000},
    tinycc: RC2_HELLO.tinycc, memory: true, features: false, console: false});
  await machine.exec({task: 'echo', script: 'x'}, context());
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(machine.memoryBytes(), 301989888);
  assert.deepEqual(runtime.calls, ['start', 'hello', 'run', 'status']);
});

test('a course task types into a program, and an older runtime says plainly that it cannot', async () => {
  const typing = {answer: async (guest, request) => ({turn: await guest.console.type({line: request.line})})};
  for (const [features, expected] of [
    [['console', 'interrupt', 'network'], {turn: {state: 'wait', out: 'typed 5'}}],
    [undefined, {error: failureText['no-typing'], programError: true}]]) {
    const runtime = fakeRuntime({hello: {...RC2_HELLO, features}});
    const machine = frameMachine(runtime, typing)();
    await machine.boot(context());
    assert.equal(machine.capabilities.console, Boolean(features), 'a page can know before it builds');
    // programError: Linux stays, for the lessons that need no typing.
    assert.deepEqual(await machine.exec({task: 'answer', line: '5'}, context()), expected);
    assert.equal(runtime.calls.includes('stop'), false);
  }
  assert.doesNotMatch(failureText['no-typing'], /reload/i);
});

// CodeRunner on an rc.2-shaped frame whose status reply the test controls.
// run() resolves with the final reply; a run that waits longer than 1 s fails
// as the runner's own time limit.
function runnerOn(status) {
  const runtime = fakeRuntime({hello: RC2_HELLO, status});
  const runner = new CodeRunner({createBackend: machineBackend(frameMachine(runtime, tasks)), timeoutMs: 1000});
  const run = script => new Promise(resolve => runner.execute({}, '', {task: 'echo', script, runId: script},
    reply => { if ('stdout' in reply || reply.error) resolve(reply); }));
  return {runtime, runner, run};
}

test('a slow status does not hold a result; its memory reaches the runner later', async () => {
  const answers = [];
  const {runtime, runner, run} = runnerOn(() => new Promise(resolve => answers.push(resolve)));
  assert.equal((await run('one')).stdout, 'ran one');
  assert.equal(runner.state, 'ready');
  assert.equal(runner.wasmBytes, null, 'unavailable until status answers');
  let changes = 0;
  runner.addEventListener('change', () => changes++);
  answers[0]({reachable: true, entry: null, memory: {guest: 1, emulator: 301989888}});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(runner.wasmBytes, 301989888);
  assert.equal(changes, 1, 'the panel is told');
  assert.equal(runner.state, 'ready');

  // An answer that arrives after a stop changes nothing.
  assert.equal((await run('two')).stdout, 'ran two');
  runner.release('Stopped.');
  answers[1]({memory: {guest: 1, emulator: 999}});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(runner.state, 'stopped');
  assert.equal(runner.wasmBytes, 0);
  assert.equal(runtime.calls.filter(cmd => cmd === 'stop').length, 1);
});

test('a status that never answers holds no result, times nothing out and leaves Linux running', async () => {
  const {runtime, runner, run} = runnerOn(() => new Promise(() => {}));
  assert.equal((await run('one')).stdout, 'ran one');
  assert.equal((await run('two')).stdout, 'ran two');
  await new Promise(resolve => setTimeout(resolve, 1200));
  assert.equal(runner.state, 'ready');
  assert.deepEqual(runtime.calls, ['start', 'hello', 'run', 'status', 'run'], 'asked once, and never stopped');
  runner.release('Done.');
});

test('a status that fails leaves the memory unavailable and the runner ready', async () => {
  const {runner, run} = runnerOn(async () => { throw plainError('failed'); });
  assert.equal((await run('one')).stdout, 'ran one');
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual([runner.state, runner.wasmBytes], ['ready', null]);
  runner.release('Done.');
});

test('frameMachine on an rc.1 frame asks for no status after a run', async () => {
  const runtime = fakeRuntime({status: {reachable: true, entry: null}});
  const machine = frameMachine(runtime, tasks)();
  await machine.boot(context());
  await machine.exec({task: 'echo', script: 'x'}, context());
  assert.equal(machine.memoryBytes(), null);
  assert.deepEqual(runtime.calls, ['start', 'hello', 'run']);
});

test('a crash event while Linux runs reaches the runner in plain words; after a stop it is ignored', async () => {
  const runtime = fakeRuntime({hello: RC2_HELLO});
  const crashes = [];
  const machine = frameMachine(runtime, tasks)();
  await machine.boot(context(new AbortController(), crashes));
  runtime.emit({event: 'other'});
  runtime.emit({event: 'crash', code: 'offline-missing', error: 'Linux stopped. It needs a file (usr/lib/x.so) at https://x/',
    detail: {missing: ['usr/lib/x.so'], cause: 'x'}});
  assert.equal(crashes.length, 1);
  assert.equal(crashes[0].message, failureText['offline-missing']);
  assert.equal(crashes[0].detail.missing[0], 'usr/lib/x.so');
  runtime.emit({event: 'crash', code: 'crash', error: 'again', detail: {}});
  assert.equal(crashes.length, 1, 'one report per start');
  await machine.destroy();
  assert.ok(!runtime.calls.includes('stop'), 'the frame already stopped Linux');

  const next = frameMachine(runtime, tasks)();
  const later = [];
  await next.boot(context(new AbortController(), later));
  runtime.emit({event: 'crash', code: 'crash', error: 'x', detail: {cause: 'x'}});
  assert.equal(later[0].message, failureText.failed);
  runtime.setTitles = {gdb: 'GDB and Python 3.11'};
  const named = [];
  await frameMachine(runtime, tasks)().boot(context(new AbortController(), named));
  runtime.emit({event: 'crash', code: 'offline-missing', error: 'x', detail: {set: 'gdb'}});
  assert.equal(named[0].message, setMissingText('GDB and Python 3.11'), 'the add-on by its title');
  const stopped = frameMachine(runtime, tasks)();
  const none = [];
  await stopped.boot(context(new AbortController(), none));
  await stopped.destroy();
  runtime.emit({event: 'crash', code: 'crash', error: 'x', detail: {}});
  assert.deepEqual(none, [], 'no report after Stop');
});

test('a crash event reaches CodeRunner through machineBackend as an error', async () => {
  const runtime = fakeRuntime({hello: RC2_HELLO});
  const port = machineBackend(frameMachine(runtime, tasks))();
  const errors = [];
  port.onerror = event => errors.push(event.message);
  await new Promise(resolve => {
    port.onmessage = ({data}) => { if ('stdout' in data) resolve(); };
    port.postMessage({type: 'run', task: 'echo', script: 'x', runId: 'r'});
  });
  runtime.emit({event: 'crash', code: 'crash', error: 'Linux stopped unexpectedly (at https://x/v86.wasm).', detail: {}});
  assert.deepEqual(errors, [failureText.failed]);
});

test('Stop startup during a start stops the runtime once the start returns', async () => {
  let finish;
  const runtime = fakeRuntime({start: () => new Promise(resolve => { finish = resolve; })});
  const controller = new AbortController();
  const machine = frameMachine(runtime, tasks)();
  const booting = machine.boot(context(controller));
  await new Promise(resolve => setImmediate(resolve));
  controller.abort();
  await machine.destroy();
  assert.deepEqual(runtime.calls, ['start', 'stop'], 'at once, for a runtime that can end a start');
  finish({restored: true});
  await assert.rejects(booting);
  assert.deepEqual(runtime.calls, ['start', 'stop', 'stop'], 'and again for one that has started Linux all the same');
});

test('a failed start is reported in plain words, with the frame code kept', async () => {
  const failing = code => fakeRuntime({start: async () => { throw plainError(code, {frameError: 'at https://x/loader.mjs:1'}); }});
  await assert.rejects(frameMachine(failing('failed'), tasks)().boot(context()),
    error => error.message === failureText.start && !/https?:/.test(error.message));
  await assert.rejects(frameMachine(failing('damaged'), tasks)().boot(context()), error => error.message === failureText.damaged);
  const broken = {ready: Promise.reject(new Error('https://x/frame.html did not load')), call() {}};
  broken.ready.catch(() => {});
  await assert.rejects(frameMachine(broken, tasks)().boot(context()), error => error.message === failureText['frame-load']);
});

test('machineBackend on a frame: prepare starts once, Free memory stops it, the next run starts again', async () => {
  const runtime = fakeRuntime();
  const factory = machineBackend(frameMachine(runtime, tasks));
  const run = async port => {
    const replies = [];
    const done = new Promise(resolve => { port.onmessage = ({data}) => { replies.push(data); if ('stdout' in data || data.error) resolve(); }; });
    port.postMessage({type: 'run', task: 'echo', script: 'make', runId: 'r1'});
    await done;
    return replies.at(-1);
  };
  const first = factory();
  assert.equal((await run(first)).stdout, 'ran make');
  first.terminate();
  await new Promise(resolve => setImmediate(resolve));
  const second = factory();
  assert.equal((await run(second)).stdout, 'ran make');
  assert.deepEqual(runtime.calls, ['start', 'hello', 'run', 'stop', 'start', 'hello', 'run']);
});

test('a start that a runtime can end lets the next run start as soon as it has ended', async () => {
  let end = null, starts = 0;
  const runtime = fakeRuntime({start: () => ++starts > 1 ? Promise.resolve({restored: true})
    : new Promise((resolve, reject) => { end = () => reject(plainError('stopped')); })});
  const call = runtime.call;
  runtime.call = async (cmd, args) => { const reply = await call(cmd, args); if (cmd === 'stop') end(); return reply; };
  const first = frameMachine(runtime, tasks)(), second = frameMachine(runtime, tasks)(), stages = [];
  const controller = new AbortController();
  const booting = first.boot(context(controller));
  await new Promise(resolve => setImmediate(resolve));
  controller.abort();
  await first.destroy();
  await second.boot({...context(), stage: (...args) => stages.push(args)});
  await assert.rejects(booting);
  assert.deepEqual(runtime.calls, ['start', 'stop', 'start', 'hello']);
  assert.deepEqual(stages.map(([text, , options]) => [text.split(' ')[0], options?.waiting === true]),
    [['Starting', false], ['Stopping', true], ['Starting', false]]);
  await second.destroy();
  assert.equal(runtime.calls.at(-1), 'stop');
});

test('a start failure reaches the runner in plain words; only one a reload can fix offers the reload', async () => {
  const startFailure = async code => {
    const runtime = fakeRuntime({start: async () => { throw plainError(code); }});
    const port = machineBackend(frameMachine(runtime, tasks))();
    return new Promise(resolve => {
      port.onmessage = ({data}) => { if (data.error) resolve(data); };
      port.postMessage({type: 'run', task: 'echo', script: 'x', runId: 'r'});
    });
  };
  for (const [code, text, runtimeLoad] of [['failed', failureText.start, true], ['frame-load', failureText['frame-load'], true],
    ['withdrawn', failureText.withdrawn, false], ['damaged', failureText.damaged, false]]) {
    const reply = await startFailure(code);
    assert.equal(reply.error, text, code);
    assert.equal(reply.runtimeLoad, runtimeLoad, code);
  }
});

test('capabilities are read from the shape of hello and default to none', () => {
  assert.deepEqual(capabilities(undefined), NONE);
  assert.deepEqual(capabilities(RC1_HELLO), NONE);
  assert.deepEqual(capabilities({capabilities: ['keep', 'sets', 'memory', 'cancel']}), NONE, 'no capabilities list');
  assert.deepEqual(capabilities(RC2_HELLO), {keep: true, sets: true, kept: {files: 40, bytes: 61_000_000},
    tinycc: {command: '/tmp/tiny/tcc -B/tmp/tiny', libraries: ' -lc'}, memory: true, features: false, console: false});
  assert.equal(capabilities({...RC2_HELLO, keep: false}).keep, true, 'keep reports the setting; the capability is there');
  assert.deepEqual(capabilities({keep: 'yes', sets: ['core'], kept: {files: 1.5, bytes: 0}, tinycc: {command: 1}}), NONE);
  assert.equal(statusMemory({memory: {guest: 1, emulator: 2}}), 2);
  for (const status of [null, {memory: null}, {memory: 5}, {memory: {guest: 1}}, {memory: {emulator: -1}}]) {
    assert.equal(statusMemory(status), null, JSON.stringify(status));
  }
});

test('no reason repeats what a course says first, that Linux stopped', () => {
  // A course may write "Linux stopped. " before the reason.
  for (const detail of [{set: 'gdb'}, null]) {
    const {message} = plainError('offline-missing', detail);
    assert.doesNotMatch(message, /^Linux stopped/);
    assert.match(message, /^[A-Z].* needs? .*not saved on this device|^This needs the add-on/);
  }
});

test('a start that failed in the frame gets a new frame at the next try, unless work is still going on in it', {timeout: 20_000}, async t => {
  let code = 'failed', finish = null;
  const page = fakePage({
    start: () => { if (code) throw Object.assign(new Error('no'), {code}); return {restored: true}; },
    save: () => new Promise(resolve => { finish = () => resolve({complete: true}); }),
  });
  t.after(() => page.close());
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win, timeoutMs: 2000});
  t.after(() => runtime.close());
  const first = runtime.frame;
  await runtime.retry();
  assert.equal(runtime.frame, first, 'a frame that works is kept');
  const saving = runtime.call('save');
  await assert.rejects(runtime.call('start'), {code: 'failed'});
  await runtime.retry();
  assert.equal(runtime.frame, first, 'a save still runs in it');
  finish();
  await saving;
  await runtime.retry();
  assert.notEqual(runtime.frame, first);
  assert.equal(first.removed, true, 'one frame at a time');
  const second = runtime.frame;
  code = 'damaged';
  await assert.rejects(runtime.call('start'), {code: 'damaged'});
  await runtime.retry();
  assert.equal(runtime.frame, second, 'a new frame does not mend damaged files');
  code = null;
  assert.deepEqual(await runtime.call('start'), {restored: true});
});

test('save progress is announced at the start, each tenth, every 20 s and the end', () => {
  let time = 0;
  const announce = progressAnnouncer({now: () => time});
  const said = [];
  for (let done = 1; done <= 1216; done++) { time += 2; if (announce(done, 1216)) said.push(done); }
  assert.equal(said[0], 1);
  assert.equal(said.at(-1), 1216);
  assert.ok(said.length >= 11 && said.length <= 13, String(said));
  const slow = progressAnnouncer({now: () => time});
  const slowSaid = [];
  for (let done = 1; done <= 20; done++) { time += 12000; if (slow(done, 1000)) slowSaid.push(done); }
  assert.deepEqual(slowSaid, [1, 3, 5, 7, 9, 11, 13, 15, 17, 19], 'about every 20 s when a tenth takes longer');
});

test('runtime panel text: sizes, the offer, status warnings and save results', () => {
  assert.equal(roundMegabytes(316_500_000), 320);
  assert.equal(roundMegabytes(88_300_000), 90);
  assert.equal(roundMegabytes(1_000_000), 10);
  assert.equal(offerText(88_300_000), 'Save this course for offline use? About 90 MB more.');
  assert.equal(describeStatus(null), null);
  assert.equal(describeStatus({state: 'hosted'}), null);
  const withdrawn = describeStatus({state: 'retired', withdrawn: true, notice: 'a rights claim'});
  assert.equal(withdrawn.level, 'withdrawn');
  assert.match(withdrawn.text, /withdrawn: a rights claim\. It will not start/);
  assert.equal(describeStatus({state: 'retired', superseded: true}).level, 'update');
  const suspended = describeStatus({state: 'suspended', reason: 'a source file is missing', correction: 'c', source: 's'});
  assert.equal(suspended.level, 'warn');
  assert.match(suspended.text, /suspended: a source file is missing\. It still runs/);
  assert.deepEqual([suspended.correction, suspended.source, suspended.update], ['c', 's', true]);
  assert.equal(saveSummary({complete: true}), defaultRuntimeText.savedAll);
  assert.match(saveSummary({complete: false, errorCount: 3, errors: ['x 503']}), /3 files could not be saved/);
  assert.equal(saveSummary({complete: false, errorCount: 1, errors: ['QuotaExceededError']}), failureText.quota);
});

test('quota reads as the offline design words it', () => {
  assert.match(failureText.quota, /^Offline download stopped: not enough storage on this device\./);
  assert.equal(saveSummary({complete: false, code: 'quota', errorCount: 1, errors: ['x']}), failureText.quota);
});

test('an offline failure that names an add-on set says which one, in plain words', () => {
  const titled = plainError('offline-missing', {set: 'gdb', missing: ['usr/bin/gdb']}, {gdb: 'GDB and Python 3.11'});
  assert.equal(titled.message, setMissingText('GDB and Python 3.11'));
  assert.equal(titled.reload, false);
  assert.match(plainError('offline-missing', {set: 'gdb'}).message, /add-on "gdb"/, 'the name when no title is known');
  for (const set of ['<b>', '../x', 'A', '', 7]) {
    assert.equal(plainError('offline-missing', {set}).message, failureText['offline-missing'], String(set));
  }
  assert.equal(plainError('offline-missing', {set: 'gdb'}, {toString: 'x'}).message, setMissingText('gdb'));
  assert.equal(plainError('crash', {set: 'gdb'}, {gdb: 'GDB'}).message, failureText.failed, 'only offline-missing');
});

test('a run refused offline for a set reaches the course with the set title the panel read', async () => {
  const page = fakePage({
    run: async () => { throw Object.assign(new Error('Linux stopped at ' + RUNTIME), {code: 'offline-missing',
      detail: {set: 'gdb', missing: ['usr/bin/gdb']}}); },
  });
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win, timeoutMs: 2000});
  await runtime.ready;
  await assert.rejects(runtime.call('run', {script: 'gdb'}), {message: setMissingText('gdb'), code: 'offline-missing'});
  runtime.setTitles = {gdb: 'GDB and Python 3.11'};
  await assert.rejects(runtime.call('run', {script: 'gdb'}), {message: setMissingText('GDB and Python 3.11')});
  page.close();
});

const USAGE = {version: 'v0.2.0-rc.2', saved: 'none', kept: {files: 300, bytes: 37_000_000},
  total: {files: 1270, bytes: 330_000_000}, keep: true, chosen: null,
  sets: {
    core: {title: 'Linux with GCC', files: 600, bytes: 126_500_000, kept: {files: 290, bytes: 36_000_000}, saved: false},
    gdb: {title: 'GDB and Python 3.11', files: 156, bytes: 40_000_000, kept: {files: 0, bytes: 0}, saved: false},
    other: {title: 'Everything else', files: 10, bytes: 9_000_000, kept: {files: 10, bytes: 9_000_000}, saved: true},
  },
  others: [
    {version: 'v0.2.0-rc.1', base: ORIGIN + '/runtime-linux/v0.2.0-rc.1/', files: 1215, bytes: 316_000_000},
    {version: 'v0.1.0', base: ORIGIN + '/runtime-other/v0.1.0/', files: 3, bytes: null},
    {version: '../x', base: ORIGIN + '/x/', files: 1, bytes: 1},
  ]};

test('readUsage: core first, kept never counts as saved, other versions checked', () => {
  const usage = readUsage(USAGE);
  assert.deepEqual(usage.sets.map(set => set.name), ['core', 'gdb', 'other']);
  assert.deepEqual(usage.sets[0], {name: 'core', title: 'Linux with GCC', bytes: 126_500_000, missing: 90_500_000,
    present: false, saved: false});
  const {core, gdb} = USAGE.sets;
  assert.deepEqual(readUsage({...USAGE, sets: {gdb, core}}).sets.map(set => set.name), ['core', 'gdb'], 'whatever their order');
  const other = usage.sets.find(set => set.name === 'other');
  assert.equal(other.present, true, 'every file kept: its commands work offline');
  assert.equal(other.saved, false, 'kept files alone are never saved (save rule 11)');
  assert.deepEqual(usage.others.map(o => o.version), ['v0.2.0-rc.1', 'v0.1.0']);
  assert.equal(usage.others[1].bytes, null);
  assert.equal(readUsage({...USAGE, chosen: ['other']}).sets.find(set => set.name === 'other').saved, true);
  assert.equal(readUsage({...USAGE, chosen: 'all'}).sets.find(set => set.name === 'other').saved, true);
  assert.equal(readUsage({...USAGE, chosen: []}).sets.find(set => set.name === 'other').saved, false);
  assert.equal(readUsage({...USAGE, keep: false}).keep, false);
  for (const bad of [null, 'x', {}, {saved: 'yes'}]) assert.equal(readUsage(bad), null);
  const odd = readUsage({...USAGE, sets: {core: USAGE.sets.core, 'Bad Name': USAGE.sets.gdb, gdb: {title: 1, bytes: -1}}});
  assert.deepEqual(odd.sets.map(set => set.name), ['core']);
});

test('savePlan: core first when the version has add-ons, else every file', () => {
  assert.deepEqual(savePlan(readUsage(USAGE)),
    {args: {sets: []}, sets: [], bytes: 126_500_000, missing: 90_500_000, withLinux: false, upTo: false});
  const whole = readUsage({...USAGE, sets: {}});
  assert.deepEqual(savePlan(whole),
    {args: {}, sets: 'all', bytes: 330_000_000, missing: 293_000_000, withLinux: false, upTo: false});
  assert.deepEqual(savePlan(readUsage({...USAGE, sets: {core: USAGE.sets.core}})).args, {}, 'core alone is everything');
  assert.equal(savePlan(null), null);
  assert.equal(savePlan(readUsage({...USAGE, sets: {}, total: null})), null);
});

test('savePlan: an add-on brings the core files still missing and every add-on asked for before', () => {
  const sizes = (usage, names) => {
    const {sets, missing, withLinux, upTo} = savePlan(readUsage(usage), names);
    return {sets, missing, withLinux, upTo};
  };
  assert.deepEqual(sizes(USAGE, ['gdb']), {sets: ['gdb'], missing: 130_500_000, withLinux: true, upTo: false});
  assert.deepEqual(savePlan(readUsage(USAGE), ['gdb']).args, {sets: ['gdb']});
  const {core, gdb} = USAGE.sets;
  const have = {...USAGE, sets: {core: {...core, kept: {files: 600, bytes: core.bytes}, saved: true}, gdb,
    clang: {title: 'Clang', files: 5, bytes: 60_000_000, kept: {files: 0, bytes: 0}, saved: false}}};
  assert.deepEqual(sizes(have, ['gdb']), {sets: ['gdb'], missing: 40_000_000, withLinux: false, upTo: false});
  assert.deepEqual(sizes({...have, chosen: ['clang']}, ['gdb']),
    {sets: ['clang', 'gdb'], missing: 100_000_000, withLinux: false, upTo: true}, 'an earlier add-on comes too');
  assert.deepEqual(sizes({...have, chosen: ['clang']}, []), {sets: ['clang'], missing: 60_000_000, withLinux: false, upTo: false});
  assert.deepEqual(sizes({...have, chosen: 'all'}, ['gdb']),
    {sets: 'all', missing: 293_000_000, withLinux: false, upTo: false}, 'everything was asked for before');
  assert.equal(sizes({...have, chosen: ['clang'], total: {files: 1270, bytes: 100_000_000}}, ['gdb']).missing, 63_000_000,
    'never more than the version lacks');
  assert.equal(savePlan(readUsage(USAGE), ['nope']), null);
});

test('resumeAllowed: only the sets agreed to, for no more than the size agreed to', () => {
  const plan = {sets: ['gdb'], missing: 90_000_000};
  assert.equal(resumeAllowed({sets: ['gdb'], bytes: 170_000_000}, plan), true);
  assert.equal(resumeAllowed({sets: 'all', bytes: 320_000_000}, plan), true);
  assert.equal(resumeAllowed({sets: ['gdb'], bytes: 60_000_000}, plan), false, 'more than agreed');
  assert.equal(resumeAllowed({sets: [], bytes: 170_000_000}, plan), false, 'another set');
  assert.equal(resumeAllowed({sets: ['gdb'], bytes: 400_000_000}, {sets: 'all', missing: 1}), false);
  for (const agreed of [null, {}, {version: 'v0.0.1'}, {sets: ['gdb']}, {bytes: 170_000_000}]) {
    assert.equal(resumeAllowed(agreed, plan), false, JSON.stringify(agreed));
  }
  assert.equal(resumeAllowed({sets: 'all', bytes: 320_000_000}, null), false);
});

test('within: the result in time, else a plain failure', async () => {
  assert.equal(await within(Promise.resolve(7), 50), 7);
  await assert.rejects(within(new Promise(() => {}), 5), {code: 'no-answer', message: failureText['no-answer']});
  await assert.rejects(within(Promise.reject(new Error('x')), 50), {message: 'x'});
});

test('sameRuntime: only sibling version folders of the same runtime', () => {
  const base = ORIGIN + '/runtime-linux/v0.2.0-rc.2/';
  assert.equal(sameRuntime(base, ORIGIN + '/runtime-linux/v0.2.0-rc.1/'), true);
  assert.equal(sameRuntime(base, base), false);
  assert.equal(sameRuntime(base, ORIGIN + '/runtime-other/v0.1.0/'), false);
  assert.equal(sameRuntime(base, 'https://example.org/runtime-linux/v0.2.0-rc.1/'), false);
  assert.equal(sameRuntime(base, 'not a url'), false);
});

test('megabytes: whole megabytes for what is kept', () => {
  assert.equal(megabytes(31_400_000), '31 MB');
  assert.equal(megabytes(3000), 'less than 1 MB');
  assert.equal(megabytes(1_214_000_000), '1,214 MB');
});

test('an older version’s release page comes from the page’s own release link', () => {
  const release = 'https://github.com/snowch-labs/runtime-linux/releases/tag/runtime-linux-v0.2.0-rc.2';
  const page = ['https://example.org/index.html', release.replace('/tag/', '/download/') + '/a.tar', release];
  const base = 'https://example.org/runtime-linux/v0.2.0-rc.2/';
  assert.equal(otherRelease(page, base, 'v0.2.0-rc.1'), release.replace('rc.2', 'rc.1'));
  assert.equal(otherRelease(page, base.replace('rc.2', 'rc.3'), 'v0.2.0-rc.1'), null, 'a link to another release is not used');
  // Two runtimes on one page may share a version number, and one name may end in the other.
  for (const name of ['runtime-riscv', 'my-runtime-linux']) {
    const both = [release.replaceAll('runtime-linux', name), ...page];
    assert.equal(otherRelease(both, base, 'v0.2.0-rc.1'), release.replace('rc.2', 'rc.1'), name);
    assert.equal(otherRelease(both.slice(0, 1), base, 'v0.2.0-rc.1'), null, 'another runtime’s release is never linked');
  }
  assert.equal(otherRelease([], base, 'v0.2.0-rc.1'), null);
  assert.equal(otherRelease(page, null, 'v0.2.0-rc.1'), null);
});

test('the add-ons’ closed line uses short names, and says what is saved or being saved', () => {
  assert.deepEqual(['GCC extras: sanitizers, OpenMP', 'GDB and Python 3.11', 'Everything else on the disk, such as C++ headers', ': odd']
    .map(shortTitle), ['GCC extras', 'GDB and Python 3.11', 'Everything else on the disk', ': odd']);
  const {setsLine, setsState} = defaultRuntimeText;
  assert.equal(setsLine(['A', 'B', 'C']), 'Add-on tools: A, B, C');
  assert.equal(setsLine(['A', 'B', 'C', 'D', 'E']), 'Add-on tools: A, B, C, and 2 more');
  assert.deepEqual([setsState([], []), setsState(['A'], []), setsState(['A'], ['B', 'C'])],
    ['', 'Saving: A.', 'Saving: A. Saved: B, C.']);
});

test('a frame is in use from a start until its stop or failure, and a late stop says nothing about a newer start', async () => {
  const stops = [];
  let broken = false;
  const {win, doc, emit} = fakePage({
    start: async () => { if (broken) throw new Error('x'); return {restored: true}; },
    stop: () => new Promise(resolve => stops.push(resolve)),
  });
  const runtime = openRuntimeFrame(RUNTIME, {document: doc, window: win});
  assert.equal(runtime.inUse, false);
  await runtime.call('start');
  const first = runtime.call('stop');
  const again = runtime.call('start');
  await again;
  stops[0]({stopped: true});
  await first;
  assert.equal(runtime.inUse, true, 'the newer Linux runs');
  const last = runtime.call('stop');
  while (!stops[1]) await new Promise(resolve => setTimeout(resolve, 1));
  stops[1]({stopped: true});
  await last;
  assert.equal(runtime.inUse, false);
  broken = true;
  await assert.rejects(runtime.call('start'));
  assert.equal(runtime.inUse, false, 'a start that failed left no Linux');
  broken = false;
  await runtime.call('start');
  emit({event: 'crash', code: 'crash', error: 'x', detail: null});
  await new Promise(resolve => setTimeout(resolve, 20));
  assert.equal(runtime.inUse, false, 'Linux stopped by itself');
  runtime.close();
});

test('a command that a new frame ends says what was stopped', async () => {
  const {win, doc} = fakePage({save: () => new Promise(() => {}), start: () => new Promise(() => {}), run: () => new Promise(() => {})});
  const runtime = openRuntimeFrame(RUNTIME, {document: doc, window: win});
  await runtime.ready;
  const ended = ['save', 'start', 'run'].map(cmd => runtime.call(cmd).catch(error => [error.code, error.message]));
  await new Promise(resolve => setTimeout(resolve, 5));
  await runtime.retry({force: true});
  assert.deepEqual(await Promise.all(ended), [['stopped', 'Saving stopped. Save again to finish; the files already here stay.'],
    ['stopped', 'The start of Linux was stopped.'], ['stopped', 'That was stopped.']]);
  runtime.close();
});
