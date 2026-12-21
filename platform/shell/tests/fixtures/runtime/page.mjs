// SPDX-License-Identifier: MIT
// A two-lesson course on a runtime frame, for the shell's browser tests. The
// lessons swap inside main; the header, footer and the runtime frame stay.
import {mountCodeRunner} from './code-runner-host.mjs';
import {machineBackend} from './backends.mjs';
import {frameMachine, openRuntimeFrame, readRuntimePin} from './runtime-frame.mjs';
import {mountRuntimeOffline, openSourceBlock} from './runtime-offline.mjs';
import {mountHeaderControls} from './header-controls.mjs';

let opened = null;
const pinned = readRuntimePin(new URL('runtime.json', import.meta.url).href);
const runtime = () => opened ??= pinned.then(pin => openRuntimeFrame(pin.runtime_url));
globalThis.runtimeTest = {starts: []};

const tasks = {
  async build(guest, {source}, {stage}) {
    stage('Compiling…', 'compiling');
    const compile = await guest.run('cc main.c', source);
    stage('Running…', 'running');
    const run = await guest.run('./program');
    return {stdout: compile.out + '\n' + run.out};
  },
};
const runner = mountCodeRunner({
  appId: 'runtime-test',
  createBackend: machineBackend(frameMachine(runtime, tasks, {onStart: started => runtimeTest.starts.push(started)})),
  headerTargets: ['.site-nav'],
});

const lessons = {one: 'Lesson one', two: 'Lesson two'};
const main = document.querySelector('main');
let client = null;
function show(page) {
  if (client) runner.detach(client);
  const owner = client = {};
  main.innerHTML = `<h1 tabindex="-1">${lessons[page]}</h1>
<textarea id="source">int main(void) { return 0; } /* ${page} */</textarea>
<p><button type="button" id="build">Build and run</button></p>
<p id="build-status" role="status"></p><pre id="build-output"></pre>`;
  const status = main.querySelector('#build-status'), output = main.querySelector('#build-output');
  main.querySelector('#build').addEventListener('click', () => {
    output.textContent = '';
    runner.execute(owner, '', {task: 'build', source: main.querySelector('#source').value, runId: crypto.randomUUID()}, reply => {
      if (reply.stage && !reply.cancelled) { status.textContent = reply.stage; return; }
      status.textContent = reply.error ? 'Stopped with an error.' : 'Finished.';
      output.textContent = reply.error || reply.stdout || '';
    });
  });
}
const route = () => show(Object.hasOwn(lessons, location.hash.slice(1)) ? location.hash.slice(1) : 'one');
addEventListener('hashchange', event => {
  if (location.hash === '#source-and-licences') return;
  route();
});
route();

// The header link opens the collapsed block (HC-35, RRC-16).
document.addEventListener('click', event => {
  const link = event.target.closest?.('a[data-source-link]');
  if (!link || link.closest('#app-status-dialog') || event.button !== 0) return;
  event.preventDefault();
  openSourceBlock(document);
});

const dialog = document.getElementById('app-status-dialog');
document.getElementById('app-status-open').addEventListener('click', () => dialog.showModal());
document.getElementById('app-status-close').addEventListener('click', () => dialog.close());
mountRuntimeOffline({
  runtime,
  label: 'runtime-demo v0.0.1',
  bytes: 316_500_000,
  report: new URL('report', import.meta.url).href,
  archive: {url: new URL('archive.tar', import.meta.url).href, size: 1_110_272_000, sha256: '3b02'.padEnd(64, '0')},
});
mountHeaderControls({});
