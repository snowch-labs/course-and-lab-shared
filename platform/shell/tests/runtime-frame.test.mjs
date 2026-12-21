// SPDX-License-Identifier: MIT
// Unit tests for runtime-frame.mjs and the pure parts of runtime-offline.mjs.
// A fake frame window serves the runtime's frame protocol over a real
// MessageChannel, as runtime-linux's offline/frame.mjs does.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {capabilities, checkPin, failureText, frameMachine, openRuntimeFrame, plainError, readRuntimePin}
  from '../src/runtime-frame.mjs';
import {describeStatus, offerText, roundMegabytes, saveSummary, defaultRuntimeText} from '../src/runtime-offline.mjs';
import {machineBackend} from '../src/backends.mjs';

const ORIGIN = 'https://snowch-labs.github.io';
const RUNTIME = ORIGIN + '/runtime-linux/v0.2.0-rc.1/';
const PIN = {runtimes: [{repository: 'snowch-labs/runtime-linux', tag: 'runtime-linux-v0.2.0-rc.1', commit: 'e'.repeat(40),
  inventory_sha256: 'a'.repeat(64), runtime_url: RUNTIME}]};

// A page with one document and window, and a frame whose window serves the
// given handlers: {cmd: async (args, progress) => result}.
function fakePage(handlers, {ready = true} = {}) {
  const listeners = new Set(), ports = [];
  const win = {
    location: {origin: ORIGIN, href: ORIGIN + '/c-foundry/'},
    addEventListener: (type, fn) => listeners.add(fn),
    removeEventListener: (type, fn) => listeners.delete(fn),
  };
  const frameWindow = {
    postMessage(data, origin, [port]) {
      assert.equal(origin, ORIGIN);
      assert.equal(data.type, 'connect');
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
  const doc = {
    body: {append(frame) {
      appended.push(frame);
      if (ready) queueMicrotask(() => {
        // A message from another window is ignored; then the frame's own.
        for (const fn of [...listeners]) fn({source: {}, origin: ORIGIN, data: {type: 'runtime-frame-ready'}});
        for (const fn of [...listeners]) fn({source: frameWindow, origin: 'https://example.org', data: {type: 'runtime-frame-ready'}});
        for (const fn of [...listeners]) fn({source: frameWindow, origin: ORIGIN, data: {type: 'runtime-frame-ready'}});
      });
    }},
    createElement: () => ({style: {}, attributes: {}, setAttribute(name, value) { this.attributes[name] = value; },
      contentWindow: frameWindow}),
  };
  return {win, doc, appended, close: () => ports.forEach(port => port.close())};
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
});

test('readRuntimePin reports failures in plain words', async () => {
  const ok = await readRuntimePin('/runtime.json', {origin: ORIGIN, fetcher: async () => ({ok: true, json: async () => PIN})});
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
});

test('the frame connects once per document and answers commands with progress', async t => {
  const page = fakePage({
    hello: async () => ({runtime: 'runtime-linux', version: 'v0.2.0-rc.1', saved: 'none'}),
    save: async (args, progress) => { progress(1, 2); progress(2, 2); return {complete: true}; },
    start: async () => { throw Object.assign(new Error('https://x/runtime-linux/v0.2.0-rc.1/runtime.mjs: notice'), {code: 'withdrawn'}); },
  });
  t.after(page.close);
  const runtime = openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win});
  assert.equal(openRuntimeFrame(RUNTIME, {document: page.doc, window: page.win}), runtime, 'one frame per document');
  assert.throws(() => openRuntimeFrame(ORIGIN + '/runtime-linux/v0.3.0/', {document: page.doc, window: page.win}));
  assert.equal(page.appended.length, 1);
  assert.equal(runtime.frame.src, RUNTIME + 'frame.html');
  assert.equal(runtime.frame.attributes['aria-hidden'], 'true');
  assert.notEqual(runtime.frame.style.display, 'none');
  assert.deepEqual(await runtime.ready, {connected: true});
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

// A fake runtime object, recording the commands it receives.
function fakeRuntime({start = async () => ({restored: true, saved: 'none'}), hello = {capabilities: []}, status = null} = {}) {
  const calls = [];
  return {
    calls,
    ready: Promise.resolve(),
    async call(cmd, args) {
      calls.push(cmd);
      if (cmd === 'start') return start();
      if (cmd === 'hello') return hello;
      if (cmd === 'status') return status;
      if (cmd === 'run') return {status: 0, out: 'ran ' + args.script, err: ''};
      if (cmd === 'stop') return {stopped: true};
      throw Object.assign(new Error('?'), {code: 'unknown'});
    },
  };
}
const context = (controller = new AbortController()) => ({signal: controller.signal, stage: () => {}, crash: () => {}});
const tasks = {echo: async (guest, request) => ({stdout: (await guest.run(request.script)).out})};

test('frameMachine starts, runs course tasks and stops through the frame', async () => {
  const runtime = fakeRuntime();
  let started = null;
  const machine = frameMachine(runtime, tasks, {onStart: result => { started = result; }})();
  await machine.boot(context());
  assert.equal(machine.restored, true);
  assert.deepEqual(started, {restored: true, saved: 'none'});
  assert.deepEqual(machine.capabilities, {keep: false, sets: false, memory: false, cancel: false});
  assert.deepEqual(await machine.exec({task: 'echo', script: 'gcc'}, context()), {stdout: 'ran gcc'});
  await assert.rejects(machine.exec({task: 'other'}, context()), /Unknown course task/);
  assert.equal(machine.memoryBytes(), null, 'Unavailable until the frame reports memory');
  await machine.destroy();
  await machine.destroy();
  assert.deepEqual(runtime.calls, ['start', 'hello', 'run', 'stop'], 'stop is sent once');
});

test('frameMachine reads memory when the frame offers it', async () => {
  const runtime = fakeRuntime({hello: {capabilities: ['memory']}, status: {memory: 123456}});
  const machine = frameMachine(runtime, tasks)();
  await machine.boot(context());
  await machine.exec({task: 'echo', script: 'x'}, context());
  assert.equal(machine.memoryBytes(), 123456);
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
  assert.deepEqual(runtime.calls, ['start'], 'nothing to stop before the start returns');
  finish({restored: true});
  await assert.rejects(booting);
  assert.deepEqual(runtime.calls, ['start', 'stop']);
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

test('capabilities are read from hello and default to none', () => {
  assert.deepEqual(capabilities(undefined), {keep: false, sets: false, memory: false, cancel: false});
  assert.deepEqual(capabilities({capabilities: ['keep', 'sets', 'cancel', 'other']}), {keep: true, sets: true, memory: false, cancel: true});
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
