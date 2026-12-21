// SPDX-License-Identifier: MIT
// A fake runtime frame for the shell's browser tests. It answers the runtime
// frame protocol (runtime-linux offline/README.md, "Commands") without a
// guest. localStorage "fake-runtime-mode" makes it fail on purpose:
// withdrawn (start refused, with an address in the error), suspended
// (status warns), crash (run fails).
const mode = localStorage.getItem('fake-runtime-mode') || '';
const counts = globalThis.counts = {start: 0, stop: 0, run: 0, save: 0};
let running = false;
const saved = () => localStorage.getItem('fake-runtime-saved') || 'none';
const refused = (code, message) => Object.assign(new Error(message), {code});
const activated = () => navigator.userActivation ? navigator.userActivation.isActive : false;
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const handlers = {
  hello: async () => ({runtime: 'runtime-demo', version: 'v0.0.1', base: new URL('./', location.href).href, saved: saved()}),
  status: async () => mode === 'suspended'
    ? {reachable: true, entry: {state: 'suspended', reason: 'a source file is missing'}}
    : {reachable: true, entry: {state: 'hosted'}},
  async save(args, progress) {
    if (!activated()) throw refused('needs-user-action', 'Saving needs the learner to ask for it.');
    counts.save++;
    const total = 30;
    for (let done = 1; done <= total; done++) { await wait(40); progress(done, total); }
    localStorage.setItem('fake-runtime-saved', 'complete');
    return {files: total, reused: 0, fetched: total, replaced: 0, complete: true, errors: [], errorCount: 0};
  },
  verify: async () => ({saved: saved(), files: 30, ok: 30, missing: [], damaged: [], complete: true}),
  async remove() {
    if (!activated()) throw refused('needs-user-action', 'Removing the saved copy needs the learner to ask for it.');
    localStorage.removeItem('fake-runtime-saved');
    return {removed: true};
  },
  async start() {
    counts.start++;
    if (mode === 'withdrawn') throw refused('withdrawn', 'Refused at ' + new URL('runtime.mjs', location.href).href);
    await wait(150);
    running = true;
    return {version: 'v0.0.1', restored: true, saved: saved(), status: null};
  },
  async run({script, input}) {
    if (!running) throw refused('not-started', 'Start the runtime first.');
    counts.run++;
    if (mode === 'crash') throw new Error('guest died at ' + new URL('guest.mjs', location.href).href);
    await wait(30);
    return {status: 0, out: 'ran: ' + script + (input ? ' < ' + input.trim() : ''), err: '', expired: false};
  },
  async stop() { counts.stop++; const was = running; running = false; return {stopped: was}; },
  estimate: async () => ({usage: 271_000_000, quota: 10_000_000_000, persisted: true}),
};
addEventListener('message', event => {
  if (event.origin !== location.origin || event.source !== parent || event.data?.type !== 'connect' || !event.ports[0]) return;
  const port = event.ports[0];
  port.onmessage = async ({data: {id, cmd, args}}) => {
    if (!Object.hasOwn(handlers, cmd)) return port.postMessage({id, ok: false, code: 'unknown', error: 'Unknown command'});
    try {
      port.postMessage({id, ok: true, result: await handlers[cmd](args || {}, (done, total) => port.postMessage({id, progress: [done, total]}))});
    } catch (error) {
      port.postMessage({id, ok: false, code: error.code || 'failed', error: String(error.message), detail: null});
    }
  };
  port.postMessage({id: 0, ok: true, result: {connected: true, version: 'v0.0.1'}});
});
parent.postMessage({type: 'runtime-frame-ready', version: 'v0.0.1'}, location.origin);
