// A trivial backend that speaks the run protocol. Programs are lines of:
//   print TEXT    append TEXT to the output
//   sleep MS      wait (keeps the run busy)
//   fail TEXT     a program error: the runtime stays loaded
//   crash         the worker dies (an infrastructure failure)
//   missing-runtime  fetch a runtime file that is not published (runtime-load failure)
let runtime = null;
const bytes = () => runtime ? runtime.heap.byteLength : null;
const status = (stage, phase) => postMessage({stage, phase, wasmBytes: bytes()});
async function load() {
  // The runtime is a real published file, so offline runs need the saved copy.
  const response = await fetch(new URL('./demo-runtime.json', import.meta.url));
  if (!response.ok) throw Object.assign(new Error('The demo runtime could not be loaded.'), {runtimeLoad: true});
  const data = await response.json();
  return {greeting: data.greeting, heap: new ArrayBuffer(data.heapBytes)};
}
self.onmessage = async ({data: {type, source = '', runId}}) => {
  try {
    if (!runtime) {
      status('Loading the demo runtime…', 'starting');
      runtime = await load().catch(error => { throw Object.assign(error, {runtimeLoad: true}); });
    }
    if (type === 'prepare') { postMessage({prepared: true, wasmBytes: bytes()}); return; }
    status('Running the program…', 'running');
    const output = [];
    for (const line of source.split('\n').map(text => text.trim()).filter(Boolean)) {
      const [command, ...rest] = line.split(' '), argument = rest.join(' ');
      if (command === 'print') output.push(argument || runtime.greeting);
      else if (command === 'sleep') await new Promise(resolve => setTimeout(resolve, Number(argument) || 0));
      else if (command === 'fail') { postMessage({runId, stdout: output.join('\n'), error: argument || 'Program error', programError: true, outcome: 'program-failed', wasmBytes: bytes()}); return; }
      else if (command === 'crash') { setTimeout(() => { throw new Error('The demo worker crashed.'); }); return; }
      else if (command === 'missing-runtime') {
        const response = await fetch(new URL('./absent-runtime.json', import.meta.url));
        if (!response.ok) throw Object.assign(new Error('A runtime file is missing (HTTP ' + response.status + ').'), {runtimeLoad: true});
      } else { postMessage({runId, stdout: output.join('\n'), error: 'Unknown command: ' + command, programError: true, wasmBytes: bytes()}); return; }
    }
    postMessage({runId, stdout: output.join('\n'), programError: false, outcome: 'done', wasmBytes: bytes()});
  } catch (error) {
    postMessage({runId, error: error.message, runtimeLoad: Boolean(error.runtimeLoad), wasmBytes: bytes()});
  }
};
