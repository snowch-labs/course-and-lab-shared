// SPDX-License-Identifier: MIT
// A two-lesson course on a runtime frame, for the shell's browser tests. The
// lessons swap inside main; the header, footer and the runtime frame stay.
import {mountCodeRunner} from './code-runner-host.mjs';
import {machineBackend} from './backends.mjs';
import {frameMachine, openRuntimeFrame, readRuntimePin} from './runtime-frame.mjs';
import {mountRuntimeOffline, openSourceBlock} from './runtime-offline.mjs';
import {mountHeaderControls} from './header-controls.mjs';
import {mountSettingsChoice} from './settings-choice.mjs';
import {mountSlowBuildOffer} from './slow-build-offer.mjs';
import {mountManuals} from './manuals.mjs';
import {mountCourseReset} from './course-reset.mjs';

// Browser storage may be blocked, and then even naming it throws.
const kept = name => { try { return localStorage.getItem(name); } catch { return null; } };
let opened = null;
const pinned = readRuntimePin(new URL('runtime.json', import.meta.url).href);
pinned.catch(() => {}); // The run and Settings each report it.
const runtime = () => opened ??= pinned.then(pin => openRuntimeFrame(pin.runtime_url));
// courseMissing, courseSaveFails and courseRemoveFails change what the
// course's own offline copy does. courseDelay: how long its count of the
// missing bytes takes; courseCountFails: how many counts fail next.
// courseCounts and courseMostAtOnce: the counts so far, and the most at once.
globalThis.runtimeTest = {starts: [], offers: [], courseSaves: 0, courseRemoves: 0, courseMissing: 5_000_000,
  courseDelay: 0, courseCountFails: 0, courseCounts: 0, courseCounting: 0, courseMostAtOnce: 0};
let offline = null;

const tasks = {
  async build(guest, {source}, {stage}) {
    stage('Compiling…', 'compiling');
    const compile = await guest.run('cc main.c', source);
    if (/not C/.test(source)) return {compileError: true, stdout: 'main.c:1: error'};
    stage('Running…', 'running');
    const run = await guest.run('./program');
    if (/abort/.test(source)) return {error: 'The program stopped itself.', programError: true};
    // "outcome: x" in the source is what this course says about the run.
    const outcome = /outcome: ([a-z-]+)/.exec(source)?.[1];
    if (outcome) return {stdout: 'The run was: ' + outcome, outcome};
    return {stdout: compile.out + '\n' + run.out};
  },
};
// ?header-link: the older place of the link, until every course has moved it.
if (location.search.includes('header-link')) document.querySelector('.site-nav').insertAdjacentHTML('afterbegin',
  '<a href="#source-and-licences" id="header-source-link" data-source-link>Source and licences</a>');

const runner = mountCodeRunner({
  appId: 'runtime-test',
  createBackend: machineBackend(frameMachine(runtime, tasks, {onStart: started => runtimeTest.starts.push(started),
    ...(kept('test-wait') ? {stopWaitMs: 400} : {})})),
  headerTargets: ['.site-nav'],
  ...(location.search.includes('course-text') ? {text: {introRunning: 'Old words', introStatus: {
    starting: 'Linux is starting.', done: 'All done.'}}} : {}),
  // ?course-text: the course's own words, and one old option name.
  // ?labels: the course names a file itself; ?plain: no source links in the introduction.
  sources: location.search.includes('plain') ? undefined : {labels: location.search.includes('labels') ? {'frame.html': 'Notices for the demo system'} : {}},
});

const lessons = {one: 'Lesson one', two: 'Lesson two'};
const main = document.querySelector('main');
let client = null;
function show(page) {
  if (client) runner.detach(client);
  const owner = client = {};
  main.innerHTML = `<h1 tabindex="-1">${lessons[page]}</h1>
<textarea id="source">int main(void) { return 0; } /* ${page} */</textarea>
<p class="run-row"><button type="button" id="build">Build and run</button> <a href="#source-and-licences" class="run-source-link" id="run-source-link" data-source-link>Source and licences</a> <button type="button" id="debug">Debug</button></p>
<p id="build-status" role="status"></p><pre id="build-output"></pre>`;
  // A command whose files are in the gdb add-on: offline and not saved, the
  // lesson does not offer it (OU-18).
  main.querySelector('#debug').addEventListener('click', async () => {
    runtimeTest.debugReady = null;
    const {ready} = await offline.needSet('gdb');
    main.querySelector('#debug').hidden = !ready;
    runtimeTest.debugReady = ready;
  });
  const status = main.querySelector('#build-status'), output = main.querySelector('#build-output');
  main.querySelector('#build').addEventListener('click', () => {
    output.textContent = '';
    runner.execute(owner, '', {task: 'build', source: main.querySelector('#source').value, runId: crypto.randomUUID()}, reply => {
      if (reply.stage && !reply.cancelled) { status.textContent = reply.stage; return; }
      status.textContent = reply.error ? 'Stopped with an error.' : 'Finished.';
      output.textContent = reply.error || reply.stdout || '';
      // After a successful build, the offer for offline use (OU-15).
      if (!reply.error) offline.built().then(shown => { runtimeTest.offers.push(shown); });
    });
  });
}
const route = () => show(Object.hasOwn(lessons, location.hash.slice(1)) ? location.hash.slice(1) : 'one');
addEventListener('hashchange', event => {
  if (location.hash === '#source-and-licences') return;
  route();
});
route();

// Every link to the block opens it (HC-35, RRC-16).
document.addEventListener('click', event => {
  const link = event.target.closest?.('a[data-source-link]');
  if (!link || link.closest('#app-status-dialog') || event.button !== 0) return;
  event.preventDefault();
  openSourceBlock(document);
});

const dialog = document.getElementById('app-status-dialog');
document.getElementById('app-status-open').addEventListener('click', () => dialog.showModal());
document.getElementById('app-status-close').addEventListener('click', () => dialog.close());
offline = runtimeTest.offline = mountRuntimeOffline({
  runtime,
  appId: 'runtime-test',
  stop: () => runner.release(),
  offerAfter: '#build-status',
  exportsWork: Boolean(kept('test-exports')),
  addons: !kept('test-no-addons'),
  // The course's own offline copy: 5 MB still missing.
  course: {
    // test-whole: the lessons and the runtime are one copy in Settings.
    whole: Boolean(kept('test-whole')),
    missingBytes: () => {
      const test = runtimeTest;
      test.courseCounts++;
      test.courseMostAtOnce = Math.max(test.courseMostAtOnce, ++test.courseCounting);
      const fails = test.courseCountFails > 0 && test.courseCountFails--;
      // What is missing when the count starts, as a count that looks at the device.
      const missing = test.courseMissing;
      const answer = () => { test.courseCounting--; if (fails) throw new Error('Not counted'); return missing; };
      return test.courseDelay ? new Promise(resolve => setTimeout(resolve, test.courseDelay)).then(answer) : answer();
    },
    save: async () => {
      runtimeTest.courseSaves++;
      runtimeTest.savedNote = localStorage.getItem('runtime-test:runtime:saved');
      runtimeTest.savedAfter = kept('fake-runtime-saved');
      if (runtimeTest.courseSaveFails) throw new Error('No room');
      if (kept('test-whole')) runtimeTest.courseMissing = 0;
    },
    remove: async () => {
      runtimeTest.courseRemoves++;
      if (runtimeTest.courseRemoveFails) throw new Error('Refused');
    },
  },
  // Short waits, for the tests in which the frame never answers.
  ...(kept('test-wait') ? {waitMs: 400, countMs: 3000, checkMs: 400, stallMs: 400, askMs: 200, recountMs: 100} : {}),
  label: 'runtime-demo v0.0.1',
  bytes: 316_500_000,
  report: new URL('report', import.meta.url).href,
  archive: {url: new URL('archive.tar', import.meta.url).href, size: 1_110_272_000, sha256: '3b02'.padEnd(64, '0')},
});
mountManuals({appId: 'runtime-test', headerTargets: ['.site-nav'],
  references: {one: [{tool: 'cc', docs: 'https://gcc.gnu.org/onlinedocs/', version: 'demo'}]}});
// ?theme-key: the course names its own storage key. ?old-text: an option from
// before Settings.
mountHeaderControls({
  ...(location.search.includes('theme-key') ? {themeKey: 'runtime-test-theme'} : {}),
  ...(location.search.includes('old-text') ? {text: {offline: 'Old words'}} : {}),
});

// ?compiler: the course's own choice in Settings, kept by the course, and the
// offer to switch after slow builds. The tests report the times of builds.
if (location.search.includes('compiler')) {
  const KEY = 'runtime-test:compiler';
  const chosen = () => kept(KEY) === 'tinycc' ? 'tinycc' : 'gcc';
  const choose = value => {
    if (runtimeTest.refuse) return false;
    try { if (value === 'tinycc') localStorage.setItem(KEY, value); else localStorage.removeItem(KEY); } catch { return false; }
  };
  runtimeTest.compiler = mountSettingsChoice({id: 'compiler', label: 'Compiler', value: chosen(), onChange: choose,
    options: [
      {value: 'gcc', label: 'GCC', description: 'The usual choice. Points out more mistakes in your code.'},
      {value: 'tinycc', label: 'TinyCC', description: 'Builds faster. Points out fewer mistakes.'},
    ],
    note: 'GCC 12.2 and TinyCC run on Linux in this browser. A lesson that needs GCC uses GCC.'});
  runtimeTest.slow = mountSlowBuildOffer({appId: 'runtime-test', after: () => document.querySelector('#build-output'),
    available: () => chosen() === 'gcc' && !runtimeTest.needsGcc,
    onSwitch: () => { if (choose('tinycc') === false) return false; runtimeTest.compiler.set('tinycc'); }});
}

// Start the course again. A lesson's record is work, unless it is only the mark of a restart.
runtimeTest.reset = mountCourseReset({appId: 'runtime-test', name: 'Demo Course', home: new URL('./', location.href).href,
  isWork: (key, value) => key.startsWith('runtime-test:lesson:') && value !== 'again', mark: key => key.endsWith(':plain') ? null : 'again'});
