// The Linux demo page. Linux runs in the frame of the runtime-linux release
// that runtime.json pins, through the shared shell (platform/shell). The page
// loads that runtime from its own site, not from this one.
import { attachEditor } from './shell/editor.mjs';
import { attachTerminal } from './shell/terminal.mjs';
import { mountCodeRunner } from './shell/code-runner-host.mjs';
import { machineBackend } from './shell/backends.mjs';
import { mountHeaderControls } from './shell/header-controls.mjs';
import { frameMachine, openRuntimeFrame, readRuntimePin } from './shell/runtime-frame.mjs';
import { mountRuntimeOffline } from './shell/runtime-offline.mjs';
import { mountSettings } from './status.mjs';

// The build puts this file in a folder named after its content, below the page.
const PIN = new URL('../../runtime.json', import.meta.url).href;
const REPORT = 'https://github.com/snowch-labs/course-and-lab-shared/blob/main/docs/licence-compliance-and-remediation.md#report-a-concern';
// The pinned release's offline archive, for Settings. pages/runtime_pin.py
// checks it against runtime.json and the published file.
const ARCHIVE = {
  url: 'https://github.com/snowch-labs/runtime-linux/releases/download/runtime-linux-v0.2.0-rc.2/runtime-linux-v0.2.0-rc.2-offline.tar',
  size: 1_110_814_720,
  sha256: '907988ee22e72b85f597dde73ba39aed1ca4e84a6a8f08c24bb2718ba8dda84d',
};
const LIMIT = 60, GCC_LIMIT = 120;
const START_LIMIT = 360_000;
const DRAFT = 'linux-demo:draft';

const el = id => document.getElementById(id);
const log = el('log'), cmd = el('command'), code = el('code');

// The one runtime frame, opened at the first start or when Settings opens.
let opened = null;
function runtime() {
  opened ??= readRuntimePin(PIN)
    .then(pin => openRuntimeFrame(pin.runtime_url, {timeoutMs: 120_000, title: 'Linux for this page'}))
    .catch(error => { opened = null; throw error; });
  return opened;
}

// The guest limits each file a command writes to 48 KB. Only the compiler step
// may write more, and only up to 1 MB.
const COMPILE = `mkdir -p /tmp/lab && cd /tmp/lab || exit 1
cat > hello.c || exit 1
ulimit -f 2048 2>/dev/null
exec timeout -k 5 ${GCC_LIMIT} gcc -std=c17 -Wall -Wextra hello.c -o hello`;
const PROGRAM = `cd /tmp/lab || exit 1
exec timeout -k 5 ${LIMIT} ./hello`;
const quote = text => "'" + text.replaceAll("'", "'\\''") + "'";

// One step with its time limit in seconds. A program may itself end with 124 or
// 137, the statuses of the timeout command, so the time it took decides.
async function timed(guest, limit, script, input) {
  const from = performance.now();
  const result = await guest.run(script, input);
  const full = performance.now() - from >= limit * 900;
  return {...result, limit, late: result.expired || full && [124, 137].includes(result.status)};
}
const ended = result => ({result, outcome: result.late ? 'timed-out' : result.status ? 'program-failed' : 'done'});

// What the learner reads when a step did not end well.
const MEANINGS = {
  134: 'the program stopped itself with abort()',
  136: 'the program made an arithmetic error, such as dividing by zero',
  137: 'Linux ended the program, for example because memory ran out',
  139: 'the program crashed, for example by using memory that is not its own',
  153: 'the program was stopped because it wrote more than 48 KB',
};
function ending({late, limit, status, gcc}) {
  if (late) return `Stopped: the time limit${gcc ? ' for GCC' : ''} is ${limit} seconds.` +
    (status === 137 ? ' It ignored the first signal to stop, so Linux ended it.' : '');
  if (!status) return '';
  return `Exit status ${status}` + (!gcc && MEANINGS[status] ? `. This usually means ${MEANINGS[status]}.` : '');
}

const tasks = {
  async versions(guest) {
    const result = await guest.run('mkdir -p /tmp/lab && uname -srm && bash --version | head -1 && gcc -dumpfullversion');
    if (result.expired || result.status) throw Error('Linux started, but its tools did not answer. Try again.');
    const [kernel, bash, gcc] = result.out.trimEnd().split('\n');
    if (!bash || !gcc) throw Error('Linux started, but its tools did not answer. Try again.');
    return {versions: [kernel, 'Bash ' + (bash.match(/version ([\d.]+)/)?.[1] || bash), 'GCC ' + gcc].join(' · ')};
  },
  async compile(guest, {source}) {
    const built = {...await timed(guest, GCC_LIMIT, COMPILE, source + '\n'), gcc: true};
    if (built.late || built.status) return {result: built, outcome: built.late ? 'timed-out' : 'build-failed'};
    const ran = await timed(guest, LIMIT, PROGRAM);
    return ended({...ran, out: built.out + ran.out, err: built.err + ran.err});
  },
  async command(guest, {command}) {
    return ended(await timed(guest, LIMIT, `cd /tmp/lab || exit 1\nexec timeout -k 5 ${LIMIT} bash -c ${quote(command)}`));
  },
  // The typed text goes in on stdin, never as shell syntax. Only simple words
  // come back, so a match can be put in a command line unquoted.
  async complete(guest, {prefix, first}) {
    const result = await guest.run(`cd /tmp/lab || exit 1
exec bash -c 'IFS= read -r prefix
compgen ${first ? '-c' : '-f'} -- "$prefix" | while IFS= read -r word; do
  if [[ -d "$word" && "${first ? '-c' : '-f'}" == -f ]]; then word+=/; fi
  echo "$word"
done'`, prefix + '\n');
    const words = result.out.split('\n').filter(word => word.startsWith(prefix) && /^[a-zA-Z0-9_./+-]+$/.test(word));
    // compileError keeps a lookup out of the runner's count of runs.
    return {matches: [...new Set(words)].sort(), compileError: true};
  },
};

let versions = '', stage = '', failure = null, activity = '', outcome = null, started = 0, submitted;

const newMachine = frameMachine(runtime, tasks, {startText: 'Loading Linux…'});
function createMachine() {
  const machine = newMachine();
  const {boot, exec} = machine;
  machine.boot = async context => {
    // Keep what went wrong, for Technical details.
    const watched = {...context, crash(error) { failure = error; context.crash(error); }};
    try {
      await boot(watched);
      context.stage('Checking Bash and GCC…', 'starting');
      ({versions} = await exec({task: 'versions'}, watched));
      context.signal.throwIfAborted();
    } catch (error) {
      if (!context.signal.aborted) failure = error;
      throw error;
    }
  };
  return machine;
}

const again = 'Start Linux again. Your code is kept.';
const runner = mountCodeRunner({
  appId: 'linux-demo',
  createBackend: machineBackend(createMachine, {stages: {booting: 'Loading Linux…', running: 'Working…'}}),
  headerTargets: ['header .header-actions'],
  editorSelector: '#code',
  runLabel: 'Compile and run',
  timeoutMs: START_LIMIT,
  // The introduction carries the links of the Source and licences block, and
  // the two safety warnings. The page holds those only in that block. Version
  // 1 of the introduction had no warnings, so everyone sees it once more.
  sources: true,
  introVersion: 2,
  // The recovery dialog calls this before it reloads the page.
  save: async () => sessionStorage.setItem(DRAFT, code.value),
  text: {
    memoryLabel: 'Emulator memory allocated',
    timeLabel: 'Last successful command or program',
    measureNote: 'Memory is what the emulator reports, without the rest of the browser. Time is measured on this device.',
    keepReady: 'Keep Linux ready between commands',
    timeoutHelp: 'Linux stops after this time without a command, and its files are cleared. Saved in this browser.',
    start: 'Start Linux', stopRun: 'Stop Linux', stopStartup: 'Stop startup', free: 'Stop Linux',
    stopNote: 'Stopping clears the files in Linux. The text in the editor is kept.',
    introPurpose: 'Linux and the C compiler run in this browser tab, on your device’s processor and memory.',
    introPolicy: label => `Linux stops after <span data-intro-minutes></span> minutes without a command, and its files are cleared. Use <strong>${label}</strong> in the header to change the time or stop it sooner. The text in the editor is kept.`,
    introBack: 'Back to the page',
    introStatus: {
      preparing: () => 'Linux is starting. This does not run your program.',
      starting: 'Linux is starting. Your program runs next.',
      building: 'Linux is working…',
      running: 'Linux is working…',
      done: 'Done. Go back to the page to see the output.',
      'build-failed': 'GCC did not build the program. Go back to the page to see why.',
      'program-failed': 'It ended with an error. Go back to the page to read it.',
      'run-failed': 'It ended with an error. Go back to the page to read it.',
      'timed-out': 'It was stopped at its time limit. Go back to the page to see the output.',
      finished: 'Finished. Go back to the page to see the result.',
      'start-failed': 'Linux could not start. Go back to the page to see why.',
      failed: 'Linux stopped before it finished. Go back to the page to see why.',
      stopped: 'Linux stopped. The text in the editor is kept.',
      prepared: 'Linux is ready. Go back to the page to compile the example.',
    },
    busyRestart: () => 'Wait for Linux to finish, or stop it, then try again.',
    recoveryTitle: 'Linux could not be loaded',
  },
  messages: {
    idle: 'Linux is not running.',
    startFailed: error => 'Linux could not start. ' + String(error).slice(0, 400),
    waiting: 'Waiting for Linux…',
    busy: 'Linux is busy. Wait for it to finish, then try again.',
    idleStopped: minutes => `Linux stopped after ${minutes} minutes without a command. Its files are cleared. Your code is kept.`,
    released: 'Linux stopped and its files are cleared. Your code is kept.',
    runStopped: 'Linux stopped and its files are cleared. Your code is kept.',
    failed: 'Linux stopped. ' + again,
    prepared: () => 'Linux is ready.',
    ready: 'Linux is ready.',
    crashed: 'Linux stopped unexpectedly. ' + again,
    crashError: 'Linux stopped unexpectedly.',
    timeLimit: 'Linux did not answer within 6 minutes, so it was stopped. ' + again,
    timedOut: () => 'Linux did not answer within 6 minutes, so it was stopped.',
    startTimedOut: () => 'Linux did not start within 6 minutes.',
    cannotStart: 'Linux could not start. Try again.',
  },
});

const terminal = attachTerminal({
  panel: document.querySelector('.shell'), input: cmd, output: log,
  // The runtime has no command that interrupts a program, so the key is hidden.
  interrupt() {},
  async complete(prefix, first) {
    const reply = await request({task: 'complete', prefix, first}, 'Looking up matches…');
    return reply.matches ?? [];
  }
});
[...document.querySelectorAll('.terminal-keys button')].find(key => key.textContent === 'Ctrl+C').hidden = true;
// Someone who presses Ctrl+C anyway is told what works. With text selected it copies.
const message = document.querySelector('.terminal-message');
const NO_INTERRUPT = 'Ctrl+C cannot stop this. Wait for the time limit, or use Stop and reset.';
document.addEventListener('keydown', event => {
  const field = document.activeElement;
  if (!event.ctrlKey || event.altKey || event.metaKey || event.shiftKey || event.key.toLowerCase() !== 'c' ||
      !runner.busy || runner.state === 'starting' || String(getSelection()) || field?.selectionStart !== field?.selectionEnd) return;
  message.textContent = NO_INTERRUPT;
});

function print(text) {
  log.textContent = (log.textContent + text + '\n').slice(-32000);
  log.scrollTop = log.scrollHeight;
}

const put = (node, text) => { if (node.textContent !== text) node.textContent = text; };
const changed = () => submitted !== undefined && submitted !== code.value;
let clock = null, shown = 'stopped';

function render() {
  const {state} = runner;
  const failed = state === 'stopped' && runner.failed;
  const kind = runner.busy ? 'busy' : state === 'ready' ? 'ready' : failed ? 'error' : 'off';
  el('feedback').dataset.state = el('status').dataset.state = kind;
  if (state === 'starting' && !clock) {
    started = performance.now();
    failure = null;
    outcome = null;
    clock = setInterval(tick, 1000);
  } else if (state !== 'starting' && clock) {
    clearInterval(clock);
    clock = null;
    tick();
  }
  if (state === 'stopped' && shown !== 'stopped') {
    // Linux and its files are gone, however it stopped.
    submitted = undefined;
    versions = stage = activity = '';
    outcome = null;
    terminal.reset();
    if (!failed) log.textContent = '';
    print(failed ? failure?.message || runner.reason : 'Linux stopped. Its files are cleared. Your editor text is unchanged.');
  }
  if (versions && shown === 'starting' && state !== 'starting') print(versions);
  shown = state;
  put(el('versions'), versions && state !== 'starting' ? 'Running now · ' + versions : '');
  el('versions').hidden = !el('versions').textContent;
  let title, reason = '';
  if (state === 'starting') {
    title = stage || 'Loading Linux…';
    reason = 'The first start downloads Linux and can take a few minutes on a slow connection.';
  } else if (runner.busy) title = activity || 'Working…';
  else if (state === 'ready') [title, reason = ''] = outcome ?? ['Linux is ready', 'Compile the example or enter a Bash command.'];
  else if (failed) {
    title = 'Linux is not running';
    reason = failure && !runner.reason.includes(failure.message) ? failure.message : runner.reason;
  } else {
    title = runner.boots ? 'Stopped' : 'Ready to start';
    reason = runner.boots ? runner.reason : '';
  }
  if (changed() && title === 'Done') title = 'Editor changed';
  put(el('status'), title);
  put(el('reason'), reason);
  const detail = failed && [failure?.code, failure?.detail?.reason, failure?.detail?.frameCode, runner.reason,
    Math.round((performance.now() - started) / 1000) + ' s since start'].filter(Boolean).join(' · ');
  if (detail && el('diagnostics').hidden) el('detail').textContent = detail;
  el('diagnostics').hidden = !failed;
  put(el('start'), failed ? 'Try again' : 'Start Linux');
  el('start').disabled = state !== 'stopped';
  el('stop').disabled = state === 'stopped';
  el('compile').disabled = runner.busy;
  cmd.disabled = el('send').disabled = state !== 'ready';
  put(el('draft'), changed() ? 'Editor changed. Compile and run to update hello.c and rebuild ./hello.' : '');
  el('past').hidden = !changed();
  terminal.update();
  if (!runner.busy && message.textContent === NO_INTERRUPT) message.textContent = '';
}
function tick() {
  el('elapsed').textContent = clock ? Math.floor((performance.now() - started) / 1000) + ' s elapsed' : '';
}

// One request to Linux. It starts Linux first when it is not running.
const client = {};
function request(data, doing) {
  return new Promise(resolve => {
    if (runner.busy) return resolve({busy: true});
    activity = doing;
    stage = '';
    runner.execute(client, '', data, reply => {
      if (reply.stage && !reply.cancelled) {
        if (runner.state === 'starting') stage = reply.stage;
        render();
        return;
      }
      activity = '';
      if (reply.error && !failure) failure = Error(reply.error);
      resolve(reply);
      render();
    });
  });
}

async function run(compile) {
  const command = compile ? 'gcc -std=c17 -Wall -Wextra hello.c -o hello && ./hello' : cmd.value.trim();
  if (!command || runner.busy || !compile && cmd.disabled) return;
  const source = code.value;
  if (!compile) terminal.remember(command);
  if (runner.state === 'stopped') log.textContent = '';
  else print('$ ' + command);
  const cold = runner.state === 'stopped';
  const {result} = await request(compile ? {task: 'compile', source} : {task: 'command', command},
    compile ? 'Compiling and running…' : 'Running command…');
  if (!result) return;
  if (cold) print('$ ' + command);
  if (compile) submitted = source;
  if (result.out) print(result.out.trimEnd());
  if (result.err) print(result.err.trimEnd());
  const end = ending(result);
  if (end) print(end);
  outcome = [end ? 'Check the terminal output' : 'Done'];
  render();
  if (document.querySelector('dialog[open]:not(.terminal-screen,.edit-screen)')) return;
  if (compile) { if (!document.querySelector('.edit-screen[open]')) el('compile').focus({preventScroll: true}); }
  else cmd.focus({preventScroll: true});
}

el('start').onclick = async () => {
  log.textContent = '';
  const reply = await request({type: 'prepare'}, '');
  if (reply.prepared && !document.querySelector('dialog[open]')) el('compile').focus({preventScroll: true});
};
el('stop').onclick = () => {
  runner.release();
  el('start').focus();
};
el('compile').onclick = () => run(true);
document.querySelector('form').onsubmit = event => { event.preventDefault(); run(false); };

// The editor. A draft is here only when the recovery dialog reloaded the page.
try {
  const draft = sessionStorage.getItem(DRAFT);
  if (draft !== null) code.value = draft;
  sessionStorage.removeItem(DRAFT);
} catch { /* No storage: the example shows. */ }
const editor = attachEditor(code);
let previous;
code.oninput = () => {
  el('undo').hidden = true;
  render();
};
el('restore').onclick = () => {
  if (code.value !== code.defaultValue) {
    previous = code.value;
    editor.setText(code.defaultValue);
    el('undo').hidden = false;
    render();
  }
  code.focus();
};
el('undo').onclick = () => {
  editor.setText(previous);
  code.focus();
};

// Source and licences. Every link to the block opens it, and closes whatever
// covers the page first. A cancel event runs each full-screen view's own exit.
const block = el('source-and-licences'), box = block.closest('details');
function openSources() {
  document.querySelector('#code-runner-dialog [data-runner-close]')?.click();
  for (const dialog of document.querySelectorAll('dialog[open]')) {
    dialog.dispatchEvent(new Event('cancel', {cancelable: true}));
    if (dialog.open) dialog.close();
  }
  box.open = true;
  block.scrollIntoView({block: 'start'});
  block.focus({preventScroll: true});
}
document.addEventListener('click', event => {
  const link = event.target.closest?.('a[data-source-link]');
  if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  event.stopPropagation();
  openSources();
}, true);
const named = () => { if (location.hash === '#source-and-licences') openSources(); };
addEventListener('hashchange', named);
let printing = [];
addEventListener('beforeprint', () => {
  printing = [...document.querySelectorAll('main > details:not([open])')];
  for (const details of printing) details.open = true;
});
addEventListener('afterprint', () => { for (const details of printing.splice(0)) details.open = false; });

function sourceLink(className) {
  const link = document.createElement('a');
  link.href = '#source-and-licences';
  link.dataset.sourceLink = '';
  link.className = className;
  link.textContent = 'Source and licences';
  return link;
}
document.querySelector('.shell').append(sourceLink('view-sources'));
document.querySelector('.code-editor').append(sourceLink('view-sources'));
const note = document.createElement('p');
note.className = 'runner-setting-note runner-sources-link';
note.append('Linux and GCC: ', sourceLink(''));
el('code-runner-dialog').append(note);

// Settings: the theme, and the runtime's own section with what this device
// keeps, saving, removing, and the same source links.
const status = mountSettings(document.querySelector('header .header-actions'));
readRuntimePin(PIN).then(pin => {
  mountRuntimeOffline({runtime, label: pin.tag.replace(/-(v\d.*)$/, ' $1'), report: REPORT, archive: ARCHIVE,
    text: {saved: {none: 'Linux is not saved on this device. This page downloads the files it needs when Linux starts.'}},
    appId: 'linux-demo', after: '#runtime-pin-status', stop: () => runner.release()});
  put(status.querySelector('#offline-status'), 'This page needs a connection. The Linux files below can stay on this device, so they do not download again.');
}).catch(error => put(status.querySelector('#runtime-pin-status'), error.message));
mountHeaderControls({baseMeta: 'linux-demo-base', statusOnly: true});

runner.addEventListener('change', render);
render();
named();
