// SPDX-License-Identifier: MIT
// A two-lesson course on the real runtime-linux v0.2.0-rc.1 frame, for
// tests/runtime-real.test.mjs. Lessons build C with GCC, or with TinyCC when
// the box is ticked. globalThis.realTest counts the frame commands the shell
// sends and records each start and build, for the test's timings.
import {mountCodeRunner} from './code-runner-host.mjs';
import {machineBackend} from './backends.mjs';
import {frameMachine, openRuntimeFrame, readRuntimePin} from './runtime-frame.mjs';
import {mountRuntimeOffline, openSourceBlock} from './runtime-offline.mjs';
import {mountHeaderControls} from './header-controls.mjs';

const test = globalThis.realTest = {calls: {}, starts: [], builds: [], done: 0, last: null};
let opened = null;
const pinned = readRuntimePin(new URL('runtime.json', import.meta.url).href);
const runtime = () => opened ??= pinned.then(pin => {
  const frame = openRuntimeFrame(pin.runtime_url, {timeoutMs: 120_000});
  const call = frame.call.bind(frame);
  frame.call = (cmd, ...rest) => {
    test.calls[cmd] = (test.calls[cmd] ?? 0) + 1;
    return call(cmd, ...rest);
  };
  return frame;
});

// The TinyCC call from the `tinycc` export of runtime.mjs at rc.1. A course
// carries this string; it never imports runtime.mjs into its page.
const LIB = '/usr/lib/x86_64-linux-gnu';
const TINYCC = '/tmp/tiny/tcc -B/tmp/tiny -Wall -nostdlib -nostdinc -I/tmp/tiny/include ' +
  '-I/usr/include/x86_64-linux-gnu -I/usr/include ' + LIB + '/crt1.o ' + LIB + '/crti.o';
const TINYCC_LIBRARIES = ' -lc /tmp/tiny/libtcc1.a ' + LIB + '/crtn.o';

const tasks = {
  async build(guest, {source, compiler, lesson}, {stage}, machine) {
    if (!/^[a-z]+$/.test(lesson)) throw new Error('Unknown lesson.');
    if (compiler === 'tinycc' && !machine.restored) return {error: 'TinyCC is not available: Linux started without its fast start.'};
    const directory = '/tmp/shell-test/' + lesson;
    const command = compiler === 'tinycc' ? TINYCC + ' -o program main.c' + TINYCC_LIBRARIES
      : 'gcc -std=c17 -Wall -Wextra main.c -o program';
    stage(`Compiling with ${compiler === 'tinycc' ? 'TinyCC' : 'GCC'}…`, 'compiling');
    const started = performance.now();
    const compile = await guest.run(`mkdir -p ${directory} && cd ${directory} || exit 1\n` +
      `cat > main.c && timeout -s TERM -k 5 120 ${command}`, source + '\n');
    test.builds.push({compiler, lesson, ms: Math.round(performance.now() - started), status: compile.status});
    if (compile.status || compile.expired) return {error: 'The build failed.\n' + compile.err};
    stage('Running…', 'running');
    const run = await guest.run(`cd ${directory} && timeout -s TERM -k 5 30 ./program`);
    return {stdout: run.out};
  },
};
const runner = mountCodeRunner({
  appId: 'runtime-real-test',
  timeoutMs: 300_000,
  createBackend: machineBackend(frameMachine(runtime, tasks, {
    onStart: started => test.starts.push({restored: started.restored, saved: started.saved, checked: started.checked,
      fallback: started.fallback}),
  })),
  headerTargets: ['.site-nav'],
});

const lessons = {
  one: '#include <stdio.h>\nint main(void) { puts("Hello, C!"); return 0; }',
  two: '#include <stdio.h>\nint main(void) { puts("First"); puts("Second"); return 0; }',
};
const main = document.querySelector('main');
let client = null;
function show(page) {
  if (client) runner.detach(client);
  const owner = client = {};
  main.innerHTML = `<h1 tabindex="-1">Lesson ${page}</h1>
<textarea id="source"></textarea>
<p><button type="button" id="build">Build and run</button></p>
<p id="build-status" role="status"></p><pre id="build-output"></pre>`;
  main.querySelector('#source').value = lessons[page];
  const status = main.querySelector('#build-status'), output = main.querySelector('#build-output');
  main.querySelector('#build').addEventListener('click', () => {
    output.textContent = '';
    const compiler = document.querySelector('#tinycc').checked ? 'tinycc' : 'gcc';
    runner.execute(owner, '', {task: 'build', lesson: page, compiler, source: main.querySelector('#source').value,
      runId: crypto.randomUUID()}, reply => {
      if (reply.stage && !reply.cancelled) { status.textContent = reply.stage; return; }
      status.textContent = reply.error ? 'Stopped with an error.' : 'Finished.';
      output.textContent = reply.error || reply.stdout || '';
      test.last = {...reply};
      test.done++;
    });
  });
}
const route = () => show(Object.hasOwn(lessons, location.hash.slice(1)) ? location.hash.slice(1) : 'one');
addEventListener('hashchange', () => {
  if (location.hash !== '#source-and-licences') route();
});
route();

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
  label: 'runtime-linux v0.2.0-rc.1',
  // The sum of the sizes in the version's offline-manifest.json.
  bytes: 316_485_922,
  report: new URL('report', import.meta.url).href,
  archive: {
    url: 'https://github.com/snowch-labs/runtime-linux/releases/download/runtime-linux-v0.2.0-rc.1/runtime-linux-v0.2.0-rc.1-offline.tar',
    size: 1_110_272_000,
    sha256: '3b02911da7f8a287733f2f6c4b8c77929fb674fe59f5724ca135772c91d39e3d',
  },
});
mountHeaderControls({});
