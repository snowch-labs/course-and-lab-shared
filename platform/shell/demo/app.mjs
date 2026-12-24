// A two-lesson hash-routed course. Each lesson has an editor and Run/Stop; the
// reading window owns one environment, shared by both lessons.
import {mountCodeRunner} from './code-runner-host.mjs';
import {workerBackend} from './backends.mjs';
import {shell} from './shell.config.mjs';
import {participant} from './state.mjs';
import {mountManuals} from './manuals.mjs';

const {appId} = shell;
const lessons = {
  one: {title: 'Lesson one', starter: 'print one'},
  two: {title: 'Lesson two', starter: 'print two'},
  three: {title: 'Lesson three', starter: 'print three'},
};
const draftKey = page => `${appId}:draft:${page}`;

const runner = mountCodeRunner({
  ...shell.runner,
  createBackend: workerBackend(new URL('./demo-worker.mjs', import.meta.url)),
  save: participant.saveReadingState,
});

const main = document.querySelector('main');
let client = null;
function show(page) {
  dispatchEvent(new Event(`${appId}:lesson-changed`));
  if (client) runner.detach(client);
  client = {};
  const lesson = lessons[page];
  let draft = null;
  try { draft = localStorage.getItem(draftKey(page)); } catch { /* Starter only. */ }
  main.innerHTML = `<h1 tabindex="-1">${lesson.title}</h1>
<label for="source">Program</label>
<textarea id="source" spellcheck="false"></textarea>
<p><button type="button" class="primary" id="run">Run</button> <button type="button" id="stop" hidden>Stop</button></p>
<p id="run-status" role="status"></p>
<pre id="run-output" hidden></pre>
<details id="notes-${page}"><summary>Notes</summary><p>Commands: print, sleep, fail, crash, missing-runtime.</p></details>`;
  const source = main.querySelector('#source'), run = main.querySelector('#run'), stop = main.querySelector('#stop');
  const status = main.querySelector('#run-status'), output = main.querySelector('#run-output');
  source.value = draft ?? lesson.starter;
  source.addEventListener('input', () => { try { localStorage.setItem(draftKey(page), source.value); } catch { /* Kept in the editor. */ } });
  runner.configure('', {mode: 'demo'});
  const owner = client;
  // As in a course's lesson runner: keep keyboard focus on a usable control.
  const setBusy = busy => {
    const focused = document.activeElement;
    run.disabled = busy; stop.hidden = !busy;
    if (busy && focused === run) stop.focus({preventScroll: true});
    if (!busy && focused === stop) run.focus({preventScroll: true});
  };
  run.addEventListener('click', () => {
    setBusy(true); status.textContent = 'Starting…';
    runner.execute(owner, '', {source: source.value, runId: crypto.randomUUID(), mode: 'demo'}, reply => {
      if (reply.stage && !reply.cancelled) { status.textContent = reply.stage; return; }
      setBusy(false);
      if (reply.cancelled) { status.textContent = reply.stage; return; }
      output.hidden = false;
      output.textContent = [reply.stdout, reply.error].filter(Boolean).join('\n\n');
      status.textContent = reply.error ? 'Execution stopped with an error.' : 'Finished.';
    });
  });
  stop.addEventListener('click', () => runner.detach(owner));
}
const routeName = () => Object.hasOwn(lessons, location.hash.slice(1)) ? location.hash.slice(1) : 'one';
function route() { show(routeName()); }
route();
participant.registerReadingState({flush: async () => {}});
participant.restoreReadingState();
addEventListener('hashchange', () => { route(); main.querySelector('h1').focus(); });

// Manuals. ?manuals=0 shows a course without references; ?terminal=0 shows a
// course without a terminal, where commands are copyable text. The demo's
// "terminal" is a log that records each command it is sent. ?manuals=calls shows a
// short reference of calls in place of the references, and &count= how many it has.
const options = new URLSearchParams(location.search);
const terminal = document.querySelector('#terminal-log');
const calls = [
  {id: 'ls', group: 'Look at files', name: 'ls', what: 'Lists the files in a folder.', example: 'ls -l', note: 'The option -l shows the size of each file.', first: 'lesson one', manual: 'GNU coreutils', docs: 'https://www.gnu.org/software/coreutils/manual/html_node/ls-invocation.html', words: 'directory'},
  {id: 'sleep', group: 'Wait', name: 'sleep seconds', what: 'Waits for some seconds.', example: 'sleep 2', first: 'lesson two', manual: 'GNU coreutils', docs: 'https://www.gnu.org/software/coreutils/manual/html_node/sleep-invocation.html'},
  {id: 'wc', group: 'Look at files', name: 'wc', what: 'Counts lines, words and bytes.', example: 'wc -l notes.txt', first: 'lesson two', manual: 'GNU coreutils', docs: 'https://www.gnu.org/software/coreutils/manual/html_node/wc-invocation.html'},
];
for (let i = 1; calls.length < Number(options.get('count') || 0); i++) calls.push({...calls[1], id: `more-${i}`, group: 'More', name: `demo-${i}`, what: 'One more entry, so that the list is long.'});
if (options.get('manuals') === 'calls') mountManuals({
  text: {here: route => route === 'three' ? 'In this chapter' : 'In this lesson'},
  appId: shell.appId, getRoute: routeName,
  reference: {calls, manuals: [{name: 'GNU coreutils', version: '9.4', docs: 'https://www.gnu.org/software/coreutils/manual/'}], lessons: {one: ['ls'], two: ['ls', 'sleep', 'wc'], three: []},
    limits: {title: 'What does not work in this demo', items: ['Nothing runs here.']}},
});
else mountManuals({
  ...shell.manuals,
  references: options.get('manuals') === '0' ? undefined : shell.manuals.references,
  getRoute: routeName,
  runInTerminal: options.get('terminal') === '0' ? undefined : command => {
    terminal.hidden = false;
    terminal.textContent += `$ ${command}\n`;
  },
});
