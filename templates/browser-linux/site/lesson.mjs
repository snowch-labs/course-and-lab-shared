import {boot} from './runtime.mjs';
import {connect} from './guest.mjs';

const get = id => document.getElementById(id);
const source = get('source'), minutes = get('minutes'), log = get('log');
const controls = document.querySelectorAll('[data-command],#check,#write,#send');
const key = 'browser-linux:rc2:' + location.pathname;
const manifest = '../v64-0.1.0-rc.2/manifest.json';
const pin = '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a';
let guest, generation = 0, busy = false, last, previous, watchdog, started, currentSession;
const status = text => { get('status').textContent = text; };
const feedback = text => { get('feedback').textContent = text; };
function print(text) {
  log.textContent = (log.textContent + text + '\n').slice(-32000);
  log.scrollTop = log.scrollHeight;
}
function save() {
  try {
    localStorage.setItem(key, JSON.stringify({text:source.value, minutes:minutes.value}));
    get('saved').textContent = 'Editor saved in this browser.';
  } catch { get('saved').textContent = 'Storage unavailable. Copy your work before leaving.'; }
}
try {
  const state = JSON.parse(localStorage.getItem(key));
  if (typeof state?.text === 'string') source.value = state.text.slice(0,8192);
  if (['5','15','30','60'].includes(state?.minutes)) minutes.value = state.minutes;
} catch { save(); }
source.oninput = () => { save(); feedback(''); get('undo').hidden = true; };
get('restore').onclick = () => {
  if (get('undo').hidden) previous = source.value;
  source.value = source.defaultValue;
  get('undo').hidden = false;
  feedback(''); save();
};
get('undo').onclick = () => { source.value = previous; source.oninput(); };
get('theme').onclick = () => get('theme').setAttribute('aria-pressed',
  String(document.documentElement.classList.toggle('dark')));

function update() {
  get('elapsed').textContent = '';
  get('start').disabled = Boolean(guest || busy);
  get('stop').disabled = !get('start').disabled;
  for (const control of controls) control.disabled = !guest || busy;
  get('warning').hidden = true;
}
function stop(reason) {
  generation++;
  currentSession = null;
  clearTimeout(watchdog);
  const old = guest;
  guest = null;
  busy = false;
  old?.close();
  update();
  status(reason + ' Start again to load your editor into a fresh guest.');
  print('[Linux stopped]');
  feedback('');
}
get('stop').onclick = () => stop('Guest files reset.');
function tick() {
  if (busy) {
    get('elapsed').textContent = Math.floor((Date.now() - started) / 1000) + ' seconds elapsed';
    return;
  }
  if (!guest) return;
  const left = Math.ceil((last + Number(minutes.value) * 60000 - Date.now()) / 1000);
  if (left <= 0) return stop('Linux stopped after inactivity.');
  get('warning').hidden = left > 60;
  get('remaining').textContent = left + ' seconds remaining.';
}
minutes.onchange = () => { save(); tick(); };
get('keep').onclick = () => { last = Date.now(); tick(); };
setInterval(tick, 1000);
document.addEventListener('visibilitychange', tick);

const directory = 'cd /tmp/lesson || exit 1\n';
const write = 'mkdir -p /tmp/lesson || exit 1\n' + directory + 'cat >hello.c';
const check = 'cmp -s - hello.c || exit 42\n./hello';
async function perform(mode, command) {
  tick();
  if (busy || (mode !== 'start' && !guest)) return;
  const token = ++generation;
  const text = source.value;
  started = Date.now();
  busy = true;
  feedback('');
  update();
  try {
    if (mode === 'start') {
      status('Checking the runtime and downloading boot files…');
      watchdog = setTimeout(() => stop('Startup timed out.'), 540000);
      currentSession = token;
      const vm = await boot(manifest, pin, error => {
        if (currentSession === token) stop('Runtime error. ' + error.message);
      });
      if (token !== generation) { await vm.destroy(); return; }
      guest = connect(vm);
      status('Booting Linux and mounting the C tools…');
      await guest.ready;
      if (generation !== token) return;
      clearTimeout(watchdog);
    }
    const writing = mode === 'start' || mode === 'write';
    const checking = mode === 'check';
    status(writing ? 'Copying hello.c…' : 'Running in Linux… Stop and reset cancels this command.');
    if (!writing) print('$ ' + (checking ? './hello (exercise check)' : command));
    const result = await guest.run(writing ? write : directory + (checking ? check : command),
      writing || checking ? text : '');
    if (token !== generation) return;
    const ok = !result.expired && result.status === 0;
    if (writing && !ok) throw Error('Could not save hello.c. ' + result.err);
    print(writing ? 'Copied hello.c to /tmp/lesson.' :
      result.out + result.err + (result.expired ? '[time limit reached]' : '[exit ' + result.status + ']'));
    if (checking && source.value === text) {
      feedback(result.status === 42 ? 'Save your current editor to Linux first.' :
        ok && result.out === 'Linux\n' && !result.err ? 'Correct. Your executable printed Linux.' :
        'Expected one line containing Linux. Check the message, save and compile again.');
    }
    busy = false;
    last = Date.now();
    update();
    status('Linux ready. Guest files last until reset or idle release.');
  } catch (error) {
    if (token === generation) stop('Linux error. ' + error.message);
  }
}
get('start').onclick = () => perform('start');
get('write').onclick = () => perform('write');
get('check').onclick = () => perform('check');
for (const button of document.querySelectorAll('[data-command]'))
  button.onclick = () => perform('command', button.dataset.command);
document.querySelector('form').onsubmit = event => {
  event.preventDefault();
  perform('command', get('cmd').value);
};
