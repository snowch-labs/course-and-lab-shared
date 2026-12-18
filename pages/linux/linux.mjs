import { attachEditor } from './editor.mjs';
import { attachTerminal } from './terminal.mjs';
import { bashTools } from './bash.mjs';
import { connect } from './guest.mjs';

const el = id => document.getElementById(id);
const log = el('log'), cmd = el('command'), code = el('code');
let session;
const terminal = attachTerminal({
  panel: document.querySelector('.shell'), input: cmd, output: log,
  interrupt: () => session?.bash.interrupt(),
  async complete(prefix, command) {
    const current = session;
    const last = el('status').textContent;
    const reason = el('reason').textContent;
    status('Looking up matches…', 'busy');
    try {
      const matches = await current.bash.complete(prefix, command);
      if (session === current) status(last, 'ready', reason);
      return matches;
    } catch (error) {
      reset(current, error);
      return [];
    }
  }
});

function status(message, state = 'off', reason = '') {
  el('feedback').dataset.state = state;
  el('reason').textContent = reason;
  el('start').textContent = state === 'error' ? 'Try again' : 'Start Linux';
  el('status').textContent = message;
  el('status').dataset.state = state;
  el('start').disabled = !!session;
  el('stop').disabled = !session;
  for (const id of ['compile', 'command', 'send']) el(id).disabled = state !== 'ready';
  terminal.update();
}

function print(text) {
  log.textContent = (log.textContent + text + '\n').slice(-32000);
  log.scrollTop = log.scrollHeight;
}

function stage(current, title, reason) {
  if (session !== current) return;
  current.stage = title;
  status(title, 'busy', reason);
  print(title);
}

function seconds(current) {
  return Math.floor((performance.now() - current.started) / 1000);
}

function tick(current) {
  if (session !== current) return;
  // Only count completed same-origin runtime responses in this attempt.
  const root = new URL('./site/', document.baseURI).href;
  const bytes = performance.getEntriesByType('resource')
    .filter(entry => entry.startTime >= current.started && entry.name.startsWith(root))
    .reduce((total, entry) => total + (entry.decodedBodySize || 0), 0);
  el('elapsed').textContent = seconds(current) + ' s elapsed' +
    (bytes ? ' · ' + (bytes / 1048576).toFixed(1) + ' MiB loaded' : '');
}

function endStartup(current) {
  clearInterval(current.clock);
  clearTimeout(current.timer);
  el('elapsed').textContent = '';
}

function recovery(message, phase) {
  if (message.includes('This browser lacks')) return 'Open this page in an up-to-date browser with WebAssembly enabled.';
  if (/mismatch|oversized|truncated|pack length|pack overflow|unexpected runtime profile/i.test(message))
    return 'A runtime file failed verification. Reload to fetch a fresh copy. If it happens again, report the technical details below.';
  if (/out of memory|memory allocation|allocate memory|array buffer allocation/i.test(message))
    return 'The emulator could not reserve memory. Close other tabs or apps, then try again.';
  if (/timed out|stopped responding/i.test(message))
    return 'Keep this tab in the foreground and try again. If it stalls at the same step, report the technical details below.';
  if (phase === 'Checking source access')
    return 'Linux can start only while its matching source is available. Check your connection and the source link below.';
  if (/runtime response 404/.test(message))
    return 'The server could not find a file Linux needs. Reload the page. If it still fails, report the details below.';
  if (/runtime response 429/.test(message))
    return 'The server is limiting downloads. Wait a few minutes before trying again.';
  if (/runtime response 5\d\d/.test(message))
    return 'The server could not deliver a file Linux needs. Wait a moment and try again.';
  if (/WebAssembly|wasm|compileerror/i.test(message))
    return 'Try a current browser with WebAssembly enabled. Check whether a browser security setting blocks it.';
  if (/fetch|network|runtime response|load failed|offline/i.test(message))
    return 'Check your connection and try again. If the problem persists, report the technical details below.';
  return 'Try again. If it fails at the same step, include the technical details below when reporting it.';
}

function reset(current, error) {
  if (!current || session !== current) return;
  session = undefined;
  showDraft();
  el('versions').hidden = true;
  endStartup(current);
  current.controller.abort();
  current.guest?.close()?.catch(() => {});
  terminal.reset();
  if (error) {
    const message = String(error.message || error);
    const phase = current.stage || el('status').textContent;
    const problem = message.replace(/^Unexpected runtime response (\d+)$/, 'Runtime download returned HTTP $1.');
    const details = phase + ' · ' + seconds(current) + ' s since start · ' + (error.name || 'Error') + ' · ' + message;
    status(phase + ' failed', 'error', problem + ' ' + recovery(message, phase));
    el('detail').textContent = details;
    el('diagnostics').hidden = false;
    print(details);
  } else {
    log.textContent = '';
    print('Guest files cleared. Your editor text is unchanged.');
    status('Stopped');
  }
  el('start').focus();
}

el('start').onclick = async () => {
  const current = session = { controller: new AbortController(), started: performance.now() };
  el('diagnostics').hidden = true;
  el('diagnostics').open = false;
  el('detail').textContent = '';
  const fail = error => reset(current, error || Error('The emulator stopped without reporting a cause.'));
  const { signal } = current.controller;
  current.timer = setTimeout(() => fail(Error('Startup timed out after 3 minutes.')), 180000);
  current.clock = setInterval(() => tick(current), 1000);
  tick(current);
  log.textContent = '';
  stage(current, 'Checking browser support', 'Linux needs WebAssembly, gzip decompression and file verification.');
  try {
    const missing = [];
    if (!window.WebAssembly) missing.push('WebAssembly');
    if (!window.DecompressionStream) missing.push('gzip decompression');
    if (!window.crypto?.subtle) missing.push('Web Crypto');
    if (missing.length) throw Error('This browser lacks ' + missing.join(' and ') + '.');
    stage(current, 'Checking source access', 'Checking that you can get the matching source. This does not download the archive.');
    const source = await fetch('./complete-corresponding-source.tar.gz', {
      method: 'HEAD', cache: 'no-store', redirect: 'error', signal
    });
    if (source.status !== 200 || source.headers.get('content-type')?.includes('text/html'))
      throw Error('Source download unavailable (HTTP ' + source.status +
        (source.status === 200 ? ', received a web page' : '') + ').');
    stage(current, 'Loading v64 and Linux', 'Downloading and verifying the WebAssembly emulator, kernel and boot files.');
    const { bootProfile } = await import('./site/profiles.mjs');
    const vm = await bootProfile('c-dev', './site/', fail, { signal });
    signal.throwIfAborted();
    const guest = current.guest = connect(vm);
    current.bash = bashTools(vm, guest, () => {
      if (session === current) terminal.update(true);
    });
    stage(current, 'Booting Linux and loading GCC', 'Linux is starting inside v64 while the compiler files download and unpack.');
    let firstReady = false;
    function waiting(title, reason) {
      if (!firstReady) stage(current, title, reason);
      firstReady = true;
    }
    await Promise.all([
      guest.ready.then(() => waiting('Preparing GCC', 'Linux has started. Waiting for the compiler files to download and pass verification.')),
      vm.prepareCompiler().then(() => waiting('Waiting for Linux', 'Compiler files are ready. The guest is booting and starting its command service.'))
    ]);
    signal.throwIfAborted();
    stage(current, 'Checking Bash and GCC', 'Creating your workspace and asking Linux for the installed versions.');
    const result = await guest.run('mkdir -p /tmp/lab && uname -srm && bash --version | head -1 && gcc -dumpfullversion');
    if (result.expired) throw Error('Checking the installed tools timed out.');
    if (result.status) throw Error(result.err.trim() || 'Linux version check exited with status ' + result.status + '.');
    if (!result.out.includes('6.1.195-lab-rc4')) throw Error('The running kernel does not match rc.4.');
    if (session !== current) return;
    endStartup(current);
    const [kernel, bash, gcc] = result.out.trimEnd().split('\n');
    if (!bash || !gcc) throw Error('Could not read the guest versions.');
    const versions = [kernel, 'Bash ' + (bash.match(/version (\S+)/)?.[1] || bash), 'GCC ' + gcc].join(' · ');
    el('versions').textContent = 'Running now · ' + versions;
    el('versions').hidden = false;
    print(versions);
    current.stage = '';
    status('Linux is ready', 'ready', 'Started in ' + seconds(current) + ' s. Compile the example or enter a Bash command.');
    el('compile').focus({preventScroll:true});
  } catch (error) { fail(error); }
};

async function run(compile) {
  const current = session;
  const command = compile ? 'gcc -std=c17 -Wall -Wextra hello.c -o hello && ./hello' : cmd.value.trim();
  if (!command || !current?.guest || cmd.disabled) return;
  if (!compile) {
    terminal.remember(command);
  }
  const input = code.value;
  if (compile) {
    current.submitted = input;
    showDraft();
  }
  print('$ ' + command);
  status(compile ? 'Compiling and running…' : 'Running command…', 'busy');
  try {
    const result = await current.bash.run(command, compile ? input + '\n' : undefined);
    if (session !== current) return;
    if (result.out) print(result.out.trimEnd());
    if (result.err) print(result.err.trimEnd());
    if (result.status === 130 && result.interrupted) {
      print('Interrupted (Ctrl+C)');
      status('Interrupted', 'ready', 'Linux is still running. You can enter another command.');
      cmd.focus({preventScroll:true});
      return;
    }
    if (result.status || result.expired) print(result.expired ? 'Timed out' : 'Exit status ' + result.status);
    status(result.status || result.expired ? 'Check the terminal output' :
      changed() ? 'Editor changed' : 'Done', 'ready');
    (compile ? el('compile') : cmd).focus({preventScroll:true});
  } catch (error) { reset(current, error); }
}

el('stop').onclick = () => reset(session);
function changed() {
  return session?.submitted !== undefined && session.submitted !== code.value;
}

function showDraft() {
  el('draft').textContent = changed() ?
    'Editor changed. Compile and run to update hello.c and rebuild ./hello.' : '';
  el('past').hidden = !changed();
  if (['Done', 'Editor changed'].includes(el('status').textContent))
    el('status').textContent = changed() ? 'Editor changed' : 'Done';
}

const editor = attachEditor(code);
let previous;
code.oninput = () => {
  el('undo').hidden = true;
  showDraft();
};
el('restore').onclick = () => {
  if (code.value !== code.defaultValue) {
    previous = code.value;
    editor.setText(code.defaultValue);
    el('undo').hidden = false;
    showDraft();
  }
  code.focus();
};
el('undo').onclick = () => {
  editor.setText(previous);
  code.focus();
};
el('compile').onclick = () => run(true);
document.querySelector('form').onsubmit = event => { event.preventDefault(); run(false); };
