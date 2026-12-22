// SPDX-License-Identifier: MIT
// The runtime section of App status on a fake runtime object, for the
// shell's browser tests of what the panel shows. harness.mount(id, options)
// adds an App status dialog and mounts the section in it.
import {plainError} from './runtime-frame.mjs';
import {mountRuntimeOffline} from './runtime-offline.mjs';

// A runtime object as openRuntimeFrame returns it, answering from options:
// saved, entry (status.json row), verify (its result), total (files a save
// reports, one progress message each), damaged and usage (its reply, from a
// frame that keeps files). fails: commands that fail with no code of their
// own. calls lists the commands it received.
function fakeRuntime({saved = 'none', entry = {state: 'hosted'}, verify = null, total = 3, damaged = false, usage = null, fails = []} = {}) {
  const listeners = new Set();
  return {
    ready: Promise.resolve(),
    damaged,
    onEvent(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    emit(event) { for (const listener of listeners) listener(event); },
    calls: [],
    async call(cmd, args, progress) {
      this.calls.push(cmd);
      if (fails.includes(cmd)) throw plainError('failed');
      if (cmd === 'hello') return {runtime: 'runtime-demo', version: 'v0.0.1', saved, ...(usage ? {keep: true} : {})};
      if (cmd === 'usage' && usage) return usage;
      if (cmd === 'stop') return {stopped: true};
      if (cmd === 'remove') { saved = 'none'; return {removed: true}; }
      if (cmd === 'status') return {reachable: true, entry};
      if (cmd === 'estimate') return null;
      if (cmd === 'verify') return verify;
      if (cmd === 'save') {
        for (let done = 1; done <= total; done++) {
          progress(done, total);
          if (done % 50 === 0) await new Promise(resolve => setTimeout(resolve, 0));
        }
        saved = 'complete';
        return {complete: true, errors: [], errorCount: 0};
      }
      throw Object.assign(new Error('unknown'), {code: 'unknown'});
    },
  };
}

globalThis.harness = {
  mount(id, {runtime = {}, ...options} = {}) {
    document.body.insertAdjacentHTML('beforeend',
      `<dialog id="${id}"><h2>App status</h2><section id="course-status"><p>Online only.</p></section></dialog>`);
    const fake = fakeRuntime(runtime);
    const api = mountRuntimeOffline({runtime: () => fake, label: 'runtime-demo v0.0.1', bytes: 316_500_000,
      report: './report', dialog: '#' + id, control: '#app-status-open', ...options});
    return {fake, api};
  },
};
