import {boot} from './machine.mjs';

const byId = id => document.getElementById(id);
const input = byId('cmd'), output = byId('transcript');
const status = message => { byId('status').textContent = message; };
const reset = byId('reset'), start = byId('start');
let send;
function enable(value) {
  for (const control of [input, byId('run'), byId('interrupt')]) control.disabled = !value;
}
function fail(error) {
  enable(false);
  send = null;
  status('Stopped. ' + error.message);
}
let pending = '';
function write(b) {
  if (b === 13) return;
  if (!pending) requestAnimationFrame(() => {
    output.textContent = (output.textContent + pending).slice(-65536);
    pending = '';
    output.scrollTop = output.scrollHeight;
  });
  pending += String.fromCharCode(b);
}
start.onclick = async () => {
  start.disabled = true;
  reset.disabled = false;
  output.textContent = '';
  status('Verifying runtime…');
  try {
    await boot({status, write, fail, connect(fn) {
      send = fn;
      enable(true);
      status('Ready in /tmp');
      output.textContent = '# ';
      input.focus();
      return new Promise(resolve => window.addEventListener('pagehide', resolve, {once: true}));
    }});
  } catch (error) { fail(error); }
};
document.querySelector('form').onsubmit = event => {
  event.preventDefault();
  if (!send) return;
  send(input.value + '\n');
  input.value = '';
  input.focus();
};
byId('interrupt').onclick = () => { send?.('\x03'); input.focus(); };
reset.onclick = () => location.reload();
if (location.hostname !== '127.0.0.1' && location.hostname !== 'localhost') {
  start.disabled = true;
  status('Private evaluation requires loopback.');
}
