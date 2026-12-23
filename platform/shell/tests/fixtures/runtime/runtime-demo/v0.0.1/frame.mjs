// SPDX-License-Identifier: MIT
// A fake runtime frame for the shell's browser tests. It answers the runtime
// frame protocol (runtime-linux offline/README.md, "Commands") without a
// guest. localStorage "fake-runtime-mode" makes it fail on purpose:
// withdrawn (start refused, with an address in the error, and status says
// so), suspended (status warns), crash (run fails), damaged (start refused as
// damaged), rc2 (hello and status as runtime-linux main sends them),
// crash-event (rc2, and a run stops Linux with an id-less crash event first),
// crash-idle (rc2, and Linux stops by itself just after a build, with only
// the event), keep (rc2 with keep as you go: usage, keep, sets and other
// versions, kept in localStorage "fake-keep-state"), typing (rc2 with the
// commands of v0.2.0-rc.3 for a program that asks for input). Two more settings, read
// at each command: "fake-hold" names commands that wait until the test calls
// letGo() in this frame, once for each. Its word save-files holds a save that
// has begun, before its first file; "fake-hang" names commands, joined by commas, that never
// answer; "fake-site" set to unreachable, unlisted or
// suspended changes the status reply.
const mode = localStorage.getItem('fake-runtime-mode') || '';
// A page may hold two of these frames: Linux in one, a save in the other. They
// share what they were asked, so a test looks in either.
const shared = parent.fakeRuntime ??= {counts: {start: 0, stop: 0, run: 0, save: 0}, calls: [], held: []};
const counts = globalThis.counts = shared.counts;
// Commands in order, with their args, for the keep as you go tests.
let running = false;
const saved = () => localStorage.getItem('fake-runtime-saved') || 'none';
const hangs = cmd => (localStorage.getItem('fake-hang') || '').split(',').includes(cmd);
const holds = cmd => (localStorage.getItem('fake-hold') || '').split(',').includes(cmd);
const held = shared.held;
globalThis.letGo = () => held.shift()();
globalThis.holding = () => held.length;
// Linux stops by itself, as v0.2.0-rc.3 does when a file does not arrive.
globalThis.loseFile = () => {
  running = false;
  for (const port of ports) port.postMessage({event: 'crash', code: 'network', error: 'Not delivered: ' + location.href, detail: null});
};
const site = () => localStorage.getItem('fake-site');
// fake-storage set to blocked: as v0.2.0-rc.3 where the browser blocks storage.
// Linux starts and nothing can be saved.
const noStorage = () => localStorage.getItem('fake-storage') === 'blocked';
const refused = (code, message) => Object.assign(new Error(message), {code});
const ports = new Set();
const rc2 = ['rc2', 'crash-event', 'crash-idle', 'keep', 'typing'].includes(mode);
const keeping = mode === 'keep';
const base = new URL('./', location.href).href;
// Keep as you go: core is 100 MB, 30 MB of it kept from visits; gdb is an
// add-on of 40 MB; v0.0.0 is an earlier version's cache of 50 MB.
const keepState = () => ({keep: true, kept: 30_000_000, chosen: null, others: true,
  ...JSON.parse(localStorage.getItem('fake-keep-state') || '{}')});
const setKeepState = patch => localStorage.setItem('fake-keep-state', JSON.stringify({...keepState(), ...patch}));
const coreBytes = 100_000_000, gdbBytes = 40_000_000;
function usage() {
  const state = keepState();
  const chosen = state.chosen;
  const has = name => chosen === 'all' || Array.isArray(chosen) && (name === 'core' || chosen.includes(name));
  const coreKept = has('core') && saved() === 'complete' ? coreBytes : Math.min(state.kept, coreBytes);
  // gdbKept in the state: its files are here from visits, never asked for.
  const gdbKept = has('gdb') && saved() === 'complete' || state.gdbKept ? gdbBytes : 0;
  return {version: 'v0.0.1', saved: saved(), keep: state.keep, chosen,
    kept: {files: coreKept + gdbKept ? 300 : 0, bytes: coreKept + gdbKept}, total: {files: 900, bytes: coreBytes + gdbBytes},
    sets: {core: {title: 'Linux with GCC', files: 600, bytes: coreBytes, kept: {files: coreKept === coreBytes ? 600 : localStorage.getItem('fake-save') === 'lost' ? 10 : 300, bytes: coreKept}, saved: coreKept === coreBytes},
      gdb: {title: 'GDB and Python 3.11', files: 300, bytes: gdbBytes, kept: {files: gdbKept ? 300 : 0, bytes: gdbKept},
        saved: gdbKept === gdbBytes}},
    others: state.others ? [{version: 'v0.0.0', base: new URL('../v0.0.0/', base).href, files: 500, bytes: state.others === 'unsized' ? null : 50_000_000},
      {version: 'v1.0.0', base: new URL('../../runtime-other/v1.0.0/', base).href, files: 5, bytes: 5_000_000}] : []};
}
globalThis.calls = shared.calls;
const activated = () => navigator.userActivation ? navigator.userActivation.isActive : false;
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
// The program that a page types into. It asks for a number from 1 to 10 until
// it gets one, then for a name, and ends. "go" as a name prints for ever.
let program = null;
const turn = (state, out, status = 0) => { program = state === 'wait' || state === 'run' ? program : null; return {state, status, ms: 5, out}; };
const typing = {
  async open({directory, seconds}) {
    if (!running) throw refused('not-started', 'Start the runtime first.');
    program = {directory, seconds, asks: 'number', left: 1};
    return turn('run', 'Welcome.\n');
  },
  async more() {
    if (!program) return turn('gone', '');
    await wait(20);
    if (program.asks === 'nothing') return turn('run', 'again\n');
    return turn('wait', 'Number from 1 to 10: ');
  },
  async type({line}) {
    if (!program) return turn('gone', '');
    await wait(20);
    if (program.asks === 'number') {
      if (!(Number(line) >= 1 && Number(line) <= 10)) return turn('wait', 'Not from 1 to 10.\nNumber from 1 to 10: ');
      program.asks = 'name';
      return turn('wait', 'Your name: ');
    }
    if (line !== 'go') return turn('exit', 'Hello, ' + line + '.\n');
    program.asks = 'nothing';
    return turn('run', 'again\n');
  },
  end: async () => turn(program ? 'exit' : 'gone', 'No more input.\n', 1),
  close: async () => turn(program ? 'stop' : 'gone', ''),
  check: async ({sets}) => sets.map(() => ({state: 'exit', status: 0, ms: 5, out: '', err: '', turns: ['']})),
};
const handlers = {
  hello: async () => ({runtime: 'runtime-demo', version: 'v0.0.1', base: new URL('./', location.href).href, saved: saved(),
    ...(rc2 ? {kept: {files: 3, bytes: 3000}, keep: true, tinycc: {command: 'tcc', libraries: ' -lc'}, sets: {core: true}} : {}),
    ...(keeping ? {kept: usage().kept, keep: usage().keep, sets: Object.fromEntries(Object.entries(usage().sets)
      .map(([name, set]) => [name, set.saved]))} : {}),
    ...(noStorage() ? {storage: 'blocked', keep: false} : {}),
    ...(mode === 'typing' || localStorage.getItem('fake-features') ? {features: ['console', 'interrupt', 'network']} : {})}),
  ...(mode === 'typing' ? typing : {}),
  ...(keeping ? {
    // fake-misread: this many answers fail, or say that nothing is here.
    async usage() {
      const left = Number(localStorage.getItem('fake-misread') || 0);
      if (!left) return usage();
      localStorage.setItem('fake-misread', left - 1);
      return {...usage(), saved: 'none', chosen: null};
    },
    async keep({on}) {
      if (!activated()) throw refused('needs-user-action', 'Changing the keep setting needs the learner to ask for it.');
      setKeepState({keep: on});
      return {keep: on};
    },
  } : {}),
  status: async () => ({reachable: site() !== 'unreachable',
    entry: ['unreachable', 'unlisted'].includes(site()) ? null : mode === 'suspended' || site() === 'suspended' ? {state: 'suspended', reason: 'a source file is missing'}
      : mode === 'withdrawn' ? {state: 'retired', withdrawn: true, notice: 'a rights claim'} : {state: 'hosted'},
    ...(rc2 ? {memory: running ? {guest: 268435456, emulator: 301989888} : null} : {})}),
  async save(args, progress) {
    if (noStorage()) throw refused('storage-blocked', 'This browser does not let this page keep files.');
    // As rc.2: a recent click makes any save a new request, and one that names
    // no sets then asks for everything; only without a click does it resume.
    const resumed = keeping && !activated() && args.resume === true && args.sets === undefined && saved() === 'partial';
    if (!activated() && !resumed) throw refused('needs-user-action', 'Saving needs the learner to ask for it.');
    counts.save++;
    let lateChoice = null;
    if (keeping) {
      const before = keepState().chosen;
      const sets = resumed ? before : args.sets === undefined || before === 'all' ? 'all' : [...new Set([...(before ?? []), ...args.sets])];
      // As rc.2, which notes them only once its notices are here: with
      // fake-late-choice, after 15 files. A complete core set is complete until then.
      if (localStorage.getItem('fake-late-choice')) lateChoice = sets; else setKeepState({chosen: sets});
    }
    // Files are stored one at a time, so a save cut off leaves a partial copy,
    // and the next one reuses it. fake-save: quota (the device is full after 10
    // files), failed (2 files could not be fetched), lost (only 10 arrive, and all are counted), stall (none ends),
    // ask (nothing starts for 1.2 seconds, as while Firefox asks) or
    // stall-later (a pause of 1.5 seconds after 12 files).
    const total = 30, fault = localStorage.getItem('fake-save'), before = Number(localStorage.getItem('fake-files') || 0);
    if (!lateChoice || saved() !== 'complete') localStorage.setItem('fake-runtime-saved', 'partial');
    if (holds('save-files')) await new Promise(resolve => { held.push(resolve); });
    if (fault === 'ask') await wait(1200);
    if (fault === 'stall') await new Promise(() => {});
    for (let done = 1; done <= total; done++) {
      if (fault === 'quota' && done > 10) return {files: total, complete: false, errors: ['QuotaExceededError'], errorCount: 1};
      if (fault === 'stall-later' && done === 13) await wait(1500);
      if (done === 16 && lateChoice) {
        setKeepState({chosen: lateChoice});
        localStorage.setItem('fake-runtime-saved', 'partial');
      }
      if (done > before) { await wait(40); localStorage.setItem('fake-files', done); }
      progress(done, total);
    }
    if (fault === 'lost') return {files: total, complete: false, errors: ['a network'], errorCount: 20};
    if (fault === 'failed') return {files: total, complete: false, errors: ['a 503', 'b 503'], errorCount: 2};
    // Another tab removed the files while this save ran.
    if (keepState().gone) {
      setKeepState({kept: 0, chosen: null});
      localStorage.removeItem('fake-runtime-saved');
      return {files: total, complete: true, errors: [], errorCount: 0, persisted: false, resumed};
    }
    localStorage.setItem('fake-runtime-saved', 'complete');
    return {files: total, reused: 0, fetched: total, replaced: 0, complete: true, errors: [], errorCount: 0,
      ...(keeping ? {persisted: false, resumed} : {})};
  },
  verify: async () => ({saved: saved(), files: 30, ok: 30, missing: [], damaged: [], complete: true}),
  async remove({version} = {}) {
    if (!activated()) throw refused('needs-user-action', 'Removing the saved copy needs the learner to ask for it.');
    if (version === 'v0.0.0') { setKeepState({others: false}); return {removed: true}; }
    // A running Linux would keep what it reads next again (runtime-linux).
    if (running) setKeepState({keptWhileRunning: true});
    if (keeping) setKeepState({kept: 0, chosen: null});
    localStorage.removeItem('fake-runtime-saved');
    localStorage.removeItem('fake-files');
    return {removed: true};
  },
  async start() {
    counts.start++;
    if (mode === 'withdrawn') throw Object.assign(refused('withdrawn', 'Refused at ' + new URL('runtime.mjs', location.href).href),
      {detail: {start: false, state: 'retired', withdrawn: true, notice: 'a rights claim', update: true}});
    if (mode === 'damaged') throw refused('damaged', 'Damaged: ' + new URL('runtime.mjs', location.href).href);
    await wait(150);
    running = true;
    return {version: 'v0.0.1', restored: true, saved: saved(), status: mode !== 'suspended' ? null
      : {start: true, state: 'suspended', warn: true, notice: 'a source file is missing', update: true}};
  },
  async run({script, input}) {
    if (!running) throw refused('not-started', 'Start the runtime first.');
    counts.run++;
    if (mode === 'crash') throw new Error('guest died at ' + new URL('guest.mjs', location.href).href);
    if (mode === 'crash-event' && script === './program') {
      running = false;
      const error = 'Linux stopped. It needs a file that is not on this device (usr/lib/x.so) at ' + location.href;
      for (const port of ports) port.postMessage({event: 'crash', code: 'offline-missing', error, detail: {missing: ['usr/lib/x.so']}});
      throw refused('offline-missing', error);
    }
    await wait(30);
    if (mode === 'crash-idle' && script === './program') setTimeout(() => {
      running = false;
      for (const port of ports) port.postMessage({event: 'crash', code: 'crash', error: 'Linux stopped unexpectedly (at ' +
        location.href + ').', detail: {cause: 'x'}});
    }, 300);
    return {status: 0, out: 'ran: ' + script + (input ? ' < ' + input.trim() : ''), err: '', expired: false};
  },
  async stop() { counts.stop++; const was = running; running = false; return {stopped: was}; },
  estimate: async () => ({usage: 271_000_000, quota: Number(localStorage.getItem('fake-quota')) || 10_000_000_000, persisted: Boolean(localStorage.getItem('fake-persisted')) || !keeping}),
};
addEventListener('message', event => {
  if (event.origin !== location.origin || event.source !== parent || event.data?.type !== 'connect' || !event.ports[0]) return;
  const port = event.ports[0];
  ports.add(port);
  port.onmessage = async ({data: {id, cmd, args}}) => {
    if (!Object.hasOwn(handlers, cmd)) return port.postMessage({id, ok: false, code: 'unknown', error: 'Unknown command'});
    calls.push({cmd, args: args ?? null, running});
    if (hangs(cmd)) return;
    // fake-break: these commands fail without a reason of their own.
    if ((localStorage.getItem('fake-break') || '').split(',').includes(cmd)) return port.postMessage({id, ok: false, code: 'failed', error: 'NotSupportedError', detail: null});
    // fake-code: this command fails with this code, as in "run=network".
    const [failing, failure] = (localStorage.getItem('fake-code') || '').split('=');
    if (failing === cmd) return port.postMessage({id, ok: false, code: failure, error: 'Not delivered: ' + location.href, detail: {missing: ['usr/lib/x.so']}});
    if (holds(cmd)) await new Promise(resolve => { held.push(resolve); });
    try {
      port.postMessage({id, ok: true, result: await handlers[cmd](args || {}, (done, total) => port.postMessage({id, progress: [done, total]}))});
    } catch (error) {
      port.postMessage({id, ok: false, code: error.code || 'failed', error: String(error.message), detail: error.detail ?? null});
    }
  };
  port.postMessage({id: 0, ok: true, result: {connected: true, version: 'v0.0.1'}});
});
parent.postMessage({type: 'runtime-frame-ready', version: 'v0.0.1'}, location.origin);
