// Try the simulated GPU of the pinned runtime on a real phone, tablet or
// computer. One button does every step. The result stays on the device until
// the reader copies it. The page notes the step it is on, so that a tab which
// the browser ended for lack of memory can say so when it opens again.
import { openRuntimeFrame, readRuntimePin, statusMemory, within } from './shell/runtime-frame.mjs';

const PIN = new URL('../../runtime.json', import.meta.url).href;
const NOTE = 'gpu-check:step';
const el = id => document.getElementById(id);
const button = el('start'), list = el('steps'), report = el('report'), state = el('status');

const program = (kernel, main) => `#include <stdio.h>
#include "gpu.h"
${kernel}
int main() {
${main}
  cudaError_t e = cudaGetLastError();
  if (e != cudaSuccess) { printf("error: %s\\n", cudaGetErrorString(e)); return 1; }
  printf("%d %d\\n", out[0], out[N - 1]);
  return 0;
}
`;
const squares = stop => program(`#define N 1000
__global__ void squares(int *a) {
  int i = blockIdx.x * blockDim.x + threadIdx.x;
  ${stop}a[i] = i * i;
}`, `  static int out[N];
  int *gpu;
  cudaMalloc(&gpu, sizeof out);
  squares<<<4, 256>>>(gpu);
  cudaMemcpy(out, gpu, sizeof out, cudaMemcpyDeviceToHost);`);
const count = program(`#define N 5
__global__ void count(int *groups) {
  int row = blockIdx.x * blockDim.x + threadIdx.x;
  atomicAdd(&groups[row % N], 1);
}`, `  int out[N];
  int *gpu;
  cudaMalloc(&gpu, sizeof out);
  cudaMemset(gpu, 0, sizeof out);
  count<<<8, 128>>>(gpu);
  cudaMemcpy(out, gpu, sizeof out, cudaMemcpyDeviceToHost);`);

let runtime;
const run = async (script, input) => {
  const result = await within(runtime.call('run', input === undefined ? {script} : {script, input}), 300_000);
  if (result.expired) throw Error('Linux took too long for this step.');
  return result;
};
const said = ({status, out, err}) => `status ${status}: ${(out + err).trim().slice(0, 300) || 'no output'}`;
const build = (name, source) => async () => {
  const result = await run(`mkdir -p /tmp/check && cd /tmp/check && cat > ${name}.cu && /opt/gpu/gpucc ${name}.cu -o ${name}`, source);
  if (result.status || result.out || result.err) throw Error('The build gave ' + said(result));
};
const execute = (name, right) => async () => {
  const result = await run(`cd /tmp/check && ./${name}`);
  if (!right(result)) throw Error('The program gave ' + said(result));
};
const steps = [
  ['Start Linux', async () => {
    const pin = await readRuntimePin(PIN);
    runtime = openRuntimeFrame(pin.runtime_url, {timeoutMs: 120_000, title: 'Linux for this test'});
    const {restored} = await within(runtime.call('start'), 660_000);
    return restored ? 'fast start' : 'normal start';
  }],
  ['Add the simulated GPU', async () => {
    await within(runtime.call('add', {set: 'gpu'}), 300_000).catch(error => {
      if (error.detail?.frameCode === 'set-off') throw Error('The simulated GPU is switched off on this site for now.');
      throw error;
    });
  }],
  ['Build a first program', build('squares', squares('if (i < N) '))],
  ['Run it', execute('squares', ({status, out}) => !status && out === '0 998001\n')],
  ['Build a program that counts groups', build('count', count)],
  ['Run it', execute('count', ({status, out}) => !status && out === '205 204\n')],
  ['Build a program with a mistake', build('wrong', squares(''))],
  ['See the message about the mistake', execute('wrong', ({status, err}) => status === 1 && /wrote past the end of the array/.test(err))],
  ['Build the first program again', build('again', squares('if (i < N) '))],
];

// What the page last noted, for a tab that ended in the middle of the test.
const note = value => {
  try { if (value) localStorage.setItem(NOTE, JSON.stringify(value)); else localStorage.removeItem(NOTE); } catch { /* No storage: no note. */ }
};
const noted = () => { try { return JSON.parse(localStorage.getItem(NOTE)); } catch { return null; } };

const lines = [];
const show = (kind, text) => { state.dataset.state = kind; state.textContent = text; };
function finish(kind, text) {
  show(kind, text);
  report.value = [text, ...lines, `Screen: ${screen.width} x ${screen.height}, pixel ratio ${devicePixelRatio}`,
    `Processor threads: ${navigator.hardwareConcurrency ?? 'not told'}. Memory: ${navigator.deviceMemory ? navigator.deviceMemory + ' GB or more' : 'not told'}`,
    `Browser: ${navigator.userAgent}`].join('\n');
  el('result').hidden = false;
  button.textContent = 'Test again';
  button.disabled = false;
  button.onclick = () => location.reload();
}

async function test() {
  button.disabled = true;
  show('busy', 'The test is running. Keep this page open and in front.');
  let lock = null, hidden = document.hidden, at = 0, name = '', stopped = null;
  // Without this a phone may turn its screen off and pause the test.
  const keepAwake = async () => { try { lock = await navigator.wakeLock?.request('screen'); } catch { /* Not offered. */ } };
  const keep = () => note({step: name, hidden, time: Date.now()});
  const looked = () => {
    if (document.hidden) hidden = true; else keepAwake();
    if (name) keep();
  };
  // The browser may tell the page that it is hidden after it says that the reader left.
  const left = () => { name = ''; note(null); };
  document.addEventListener('visibilitychange', looked);
  addEventListener('pagehide', left);
  keepAwake();
  const began = performance.now();
  try {
    for (const [title, act] of steps) {
      name = `${++at}. ${title}`;
      keep();
      const row = document.createElement('li');
      row.textContent = title + ' …';
      list.append(row);
      const from = performance.now();
      const crash = runtime ? new Promise((resolve, reject) => { stopped = runtime.onEvent(event => { if (event.event === 'crash') reject(Error('Linux stopped by itself.')); }); }) : null;
      const said = await (crash ? Promise.race([act(), crash]) : act()).catch(error => {
        row.dataset.state = 'error';
        row.textContent = `${title}: failed. ${error.message}`;
        lines.push(`${name}: failed after ${seconds(from)}. ${error.message}${error.code ? ` (${error.code})` : ''}`);
        throw error;
      }).finally(() => { stopped?.(); stopped = null; });
      row.dataset.state = 'ready';
      row.textContent = `${title}: ${seconds(from)}${said ? ', ' + said : ''}`;
      lines.push(`${name}: ${seconds(from)}${said ? ', ' + said : ''}`);
    }
  } catch { /* The row and the report say why. */ }
  const good = lines.length === steps.length && lines.every(line => !line.includes(': failed'));
  const memory = runtime ? statusMemory(await within(runtime.call('status'), 10_000).catch(() => null)) : null;
  if (memory !== null) lines.push(`Memory of the virtual computer: ${Math.round(memory / 1e6)} MB`);
  if (hidden) lines.push('The page was not in front all the time, so the times may be too long.');
  lines.push(`Whole test: ${seconds(began)}`);
  document.removeEventListener('visibilitychange', looked);
  removeEventListener('pagehide', left);
  note(null);
  lock?.release().catch(() => {});
  finish(good ? 'ready' : 'error', good ? 'Everything works on this device.' : `The test stopped at step ${name}.`);
}
const seconds = from => ((performance.now() - from) / 1000).toFixed(1) + ' s';

el('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(report.value);
    el('copied').textContent = 'Copied.';
  } catch {
    report.focus();
    report.select();
    el('copied').textContent = 'The text is selected. Copy it with your browser.';
  }
});
// The link beside the button opens the closed block it leads to.
document.querySelector('[data-source-link]').addEventListener('click', () => { document.querySelector('.source-details').open = true; });
addEventListener('beforeprint', () => { document.querySelector('.source-details').open = true; });

// This page has no introduction, so it shows the two warnings beside its
// button (runtime release contract, "The two safety warnings").
el('safety').textContent = 'Use trusted code only. Keep secrets out of the guest. This page runs its own small test programs, in Linux in this tab.';
// A page that comes back from the browser's memory has lost its Linux.
addEventListener('pageshow', event => { if (event.persisted) location.reload(); });
const before = noted();
note(null);
if (before && typeof before.step === 'string') {
  lines.push(`The page ended by itself during step ${before.step}.`);
  if (before.hidden) lines.push('It was not in front all the time.');
  finish('error', `Last time the page ended by itself during step ${before.step}. This device or browser probably has too little memory for it.`);
  button.onclick = () => { lines.length = 0; el('result').hidden = true; test(); };
} else {
  show('', 'Ready.');
  button.disabled = false;
  button.onclick = test;
}
