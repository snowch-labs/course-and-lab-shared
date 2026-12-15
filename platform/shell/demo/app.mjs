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

// Theme: the page owns the preference; header-controls only decorates the button.
const theme = document.querySelector('#theme');
const prefersDark = matchMedia('(prefers-color-scheme: dark)');
let choice = null;
try { choice = localStorage.getItem(`${appId}-theme`); } catch { /* This visit only. */ }
function applyTheme() {
  document.documentElement.dataset.theme = choice ?? (prefersDark.matches ? 'dark' : 'light');
  theme.textContent = document.documentElement.dataset.theme === 'dark' ? 'Light theme' : 'Dark theme';
}
if (choice !== 'light' && choice !== 'dark') choice = null;
applyTheme();
prefersDark.addEventListener('change', applyTheme);
theme.addEventListener('click', () => {
  choice = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  applyTheme();
  try { localStorage.setItem(`${appId}-theme`, choice); } catch { /* This visit only. */ }
});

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
// "terminal" is a log that records each command it is sent.
const options = new URLSearchParams(location.search);
const terminal = document.querySelector('#terminal-log');
mountManuals({
  ...shell.manuals,
  references: options.get('manuals') === '0' ? undefined : shell.manuals.references,
  getRoute: routeName,
  runInTerminal: options.get('terminal') === '0' ? undefined : command => {
    terminal.hidden = false;
    terminal.textContent += `$ ${command}\n`;
  },
});
