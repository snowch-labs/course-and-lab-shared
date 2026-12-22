// SPDX-License-Identifier: MIT
// One lesson whose program asks for input, for the shell's browser tests: the
// smallest page that uses program-input.mjs with a runtime frame.
import {mountCodeRunner} from './code-runner-host.mjs';
import {machineBackend} from './backends.mjs';
import {frameMachine, openRuntimeFrame, readRuntimePin} from './runtime-frame.mjs';
import {followProgram, mountProgramInput} from './program-input.mjs';

const runtime = () => readRuntimePin(new URL('runtime.json', import.meta.url).href).then(pin => openRuntimeFrame(pin.runtime_url));
const tasks = {
  async open(guest, request) {
    const compile = await guest.run('cc main.c');
    if (compile.status) return {compileError: true};
    return {turn: await followProgram(guest, guest.console.open({directory: '/tmp/lesson', seconds: 10}), request)};
  },
  turn: async (guest, request) => ({turn: await followProgram(guest, guest.console[request.action]({line: request.line}), request)}),
  plain: async guest => ({stdout: (await guest.run('./program')).out}),
};
const runner = mountCodeRunner({appId: 'typing-test', createBackend: machineBackend(frameMachine(runtime, tasks)), headerTargets: ['.site-nav']});
const client = {}, $ = id => document.getElementById(id);
const status = $('status');
let stopping = false, busy = false;
const input = mountProgramInput($('output'), {name: 'the test lesson', keyboard: 'auto', stop: $('stop'),
  onLine: line => act('type', line), onEnd: () => act('end'),
  onStop: () => { stopping = true; if (!busy) act('close'); }});

function act(action, line) {
  busy = true;
  runner.execute(client, '', {task: action === 'open' ? 'open' : 'turn', action, line, runId: crypto.randomUUID(),
    heard: (out, running) => { input.wrote(out); if (running) input.running(); }, stopping: () => stopping}, reply => {
    if (reply.stage && !reply.cancelled) { status.textContent = reply.stage; return; }
    busy = false;
    if (reply.turn?.state === 'wait') {
      const asked = input.ask();
      if (asked) status.textContent = asked.words + ' ' + asked.question;
      return;
    }
    input.ended($('build'));
    status.textContent = reply.error ?? 'The program ended: ' + reply.turn.state + ' ' + reply.turn.status;
  });
}
$('build').addEventListener('click', event => {
  stopping = false;
  input.begin(event.currentTarget);
  act('open');
});
$('plain').addEventListener('click', () => runner.execute(client, '', {task: 'plain', runId: crypto.randomUUID()}, reply => {
  if (!reply.stage) status.textContent = reply.error ?? reply.stdout;
}));
