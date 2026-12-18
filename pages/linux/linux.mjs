import { connect } from './guest.mjs';

const el = id => document.getElementById(id);
const log = el('log'), cmd = el('command'), code = el('code');
const history = [];
let session, cursor = 0;

function status(message, state = 'off') {
  el('status').textContent = message;
  el('status').dataset.state = state;
  el('start').disabled = !!session;
  el('stop').disabled = !session;
  for (const id of ['compile', 'command', 'send']) el(id).disabled = state !== 'ready';
}

function print(text) {
  log.textContent = (log.textContent + text + '\n').slice(-32000);
  log.scrollTop = log.scrollHeight;
}

function reset(current, error) {
  if (!current || session !== current) return;
  session = undefined;
  el('versions').hidden = true;
  clearTimeout(current.timer);
  current.controller.abort();
  current.guest?.close()?.catch(() => {});
  log.textContent = '';
  history.length = cursor = 0;
  cmd.value = '';
  print(error ? 'Linux stopped. Check your connection and start again.\n' + error.message
              : 'Guest files cleared. Your editor text is unchanged.');
  status(error ? 'Unable to continue' : 'Stopped');
  el('start').focus();
}

el('start').onclick = async () => {
  const current = session = { controller: new AbortController() };
  const fail = error => reset(current, error);
  const { signal } = current.controller;
  current.timer = setTimeout(() => fail(Error('Startup timed out.')), 180000);
  log.textContent = '';
  status('Starting Linux…', 'busy');
  print('Loading the verified rc.4 runtime…');
  try {
    if (!window.DecompressionStream || !window.crypto?.subtle || !window.WebAssembly)
      throw Error('Use a current browser with WebAssembly, gzip and Web Crypto over HTTPS.');
    const source = await fetch('./complete-corresponding-source.tar.gz', {
      method: 'HEAD', cache: 'no-store', redirect: 'error', signal
    });
    if (source.status !== 200 || source.headers.get('content-type')?.includes('text/html'))
      throw Error('Source download unavailable. Please report this using the link below.');
    const { bootProfile } = await import('./site/profiles.mjs');
    const vm = await bootProfile('c-dev', './site/', fail, { signal });
    signal.throwIfAborted();
    const guest = current.guest = connect(vm);
    print('Starting Bash and preparing GCC…');
    await Promise.all([guest.ready, vm.prepareCompiler()]);
    signal.throwIfAborted();
    const result = await guest.run('mkdir -p /tmp/lab && uname -srm && bash --version | head -1 && gcc -dumpfullversion');
    if (result.status || !result.out.includes('6.1.195-lab-rc4')) throw Error('Guest check failed.');
    if (session !== current) return;
    clearTimeout(current.timer);
    const [kernel, bash, gcc] = result.out.trimEnd().split('\n');
    if (!bash || !gcc) throw Error('Could not read the guest versions.');
    const versions = [kernel, 'Bash ' + bash.split('version ')[1].split(' ')[0], 'GCC ' + gcc].join(' · ');
    el('versions').textContent = 'Running now · ' + versions;
    el('versions').hidden = false;
    print(versions);
    status('Linux is ready', 'ready');
    el('compile').focus({preventScroll:true});
  } catch (error) { fail(error); }
};

async function run(compile) {
  const current = session;
  const command = compile ? 'gcc -std=c17 -Wall -Wextra hello.c -o hello && ./hello' : cmd.value.trim();
  if (!command || !current?.guest || cmd.disabled) return;
  if (!compile) {
    history.push(command);
    cursor = history.length;
    cmd.value = '';
  }
  print('$ ' + command);
  status(compile ? 'Compiling and running…' : 'Running command…', 'busy');
  try {
    const script = 'cd /tmp/lab || exit 1\n' + (compile ? 'cat > hello.c || exit 1\n' : '') +
      "exec bash -c '" + command.replaceAll("'", "'\\''") + "'";
    const result = await current.guest.run(script, compile ? code.value + '\n' : '');
    if (session !== current) return;
    if (result.out) print(result.out.trimEnd());
    if (result.err) print(result.err.trimEnd());
    if (result.status || result.expired) print(result.expired ? 'Timed out' : 'Exit status ' + result.status);
    status(result.status || result.expired ? 'Check the terminal output' : 'Done', 'ready');
    (compile ? el('compile') : cmd).focus({preventScroll:true});
  } catch (error) { reset(current, error); }
}

el('stop').onclick = () => reset(session);
el('restore').onclick = () => { code.value = code.defaultValue; code.focus(); };
el('clear').onclick = () => { log.textContent = ''; };
el('compile').onclick = () => run(true);
document.querySelector('form').onsubmit = event => { event.preventDefault(); run(false); };
cmd.onkeydown = event => {
  if (!['ArrowUp','ArrowDown'].includes(event.key)) return;
  event.preventDefault();
  cursor = Math.min(history.length, Math.max(0, cursor + (event.key === 'ArrowUp' ? -1 : 1)));
  cmd.value = history[cursor] || '';
};
