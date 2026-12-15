// Copyright © 2026 Christopher Snow.
// Backend factories for CodeRunner. A factory returns a "port": an object with
// postMessage(data), terminate(), and the handlers onmessage({data}) and
// onerror({message}) that CodeRunner assigns. A dedicated Worker is a port.

// A module worker that implements the run protocol (for example the GPU
// device's run-worker.mjs). CodeRunner posts each message unchanged.
export function workerBackend(url, options = {type: 'module'}) {
  return () => new Worker(url, options);
}

const defaultStages = {
  booting: 'Starting the machine…',
  restoring: 'Restoring the machine…',
  running: 'Running…',
};

// Adapts an emulated machine to the port interface. createMachine() returns:
//   boot(context) -> Promise         cold start; resolve when exec can run
//   restore(context) -> Promise      optional; used instead of boot when present
//   exec(request, context) -> Promise<result>
//   destroy()                        release the machine; called at most once
//   memoryBytes() -> number|null     optional; current allocation in bytes
// context = {signal, stage(text, phase), crash(error)}. signal aborts when the
// environment is stopped. stage reports progress text. crash reports a failure
// that happens outside a request (the machine died while idle).
// exec resolves with the final reply fields (stdout, error, programError, ...).
// A rejection is an infrastructure failure, not a program error: CodeRunner
// then stops the environment and the next run starts a fresh machine.
export function machineBackend(createMachine, {stages = {}} = {}) {
  const text = {...defaultStages, ...stages};
  return () => new MachinePort(createMachine, text);
}

class MachinePort {
  constructor(createMachine, text) {
    this.createMachine = createMachine;
    this.text = text;
    this.controller = new AbortController();
    this.queue = Promise.resolve();
    this.machine = null;
    this.started = null;
    this.destroyed = false;
    this.onmessage = null;
    this.onerror = null;
  }
  get context() {
    return {
      signal: this.controller.signal,
      stage: (stage, phase) => this.post({stage, phase: phase ?? 'running', wasmBytes: this.memory()}),
      crash: error => { if (!this.controller.signal.aborted) this.onerror?.({message: String(error?.message ?? error)}); },
    };
  }
  post(reply) {
    // Nothing reaches CodeRunner after terminate(); it also checks identity.
    if (!this.controller.signal.aborted) this.onmessage?.({data: reply});
  }
  memory() {
    try {
      const bytes = this.machine?.memoryBytes?.();
      return Number.isSafeInteger(bytes) && bytes >= 0 ? bytes : null;
    } catch { return null; }
  }
  start() {
    if (this.started) return this.started;
    this.started = (async () => {
      this.machine = await this.createMachine();
      if (this.controller.signal.aborted) { this.destroy(); return; }
      const restoring = typeof this.machine.restore === 'function';
      this.post({stage: restoring ? this.text.restoring : this.text.booting, phase: 'starting', wasmBytes: this.memory()});
      await (restoring ? this.machine.restore(this.context) : this.machine.boot(this.context));
    })();
    return this.started;
  }
  postMessage(data) {
    // Requests are serial, as in a worker: CodeRunner sends one at a time.
    this.queue = this.queue.then(() => this.handle(data));
  }
  async handle(data) {
    if (this.controller.signal.aborted) return;
    const {type, runId} = data ?? {};
    try { await this.start(); }
    catch (error) {
      this.post({error: String(error?.message ?? error), runId, runtimeLoad: true, wasmBytes: this.memory()});
      return;
    }
    if (this.controller.signal.aborted) return;
    if (type === 'prepare') { this.post({prepared: true, wasmBytes: this.memory()}); return; }
    this.post({stage: this.text.running, phase: 'running', wasmBytes: this.memory()});
    let result;
    try {
      result = await this.machine.exec(data, this.context);
    } catch (error) {
      this.post({error: String(error?.message ?? error), runId, runtimeLoad: false, wasmBytes: this.memory()});
      return;
    }
    this.post({...result, runId, wasmBytes: this.memory()});
  }
  destroy() {
    if (this.destroyed || !this.machine) return;
    this.destroyed = true;
    try { Promise.resolve(this.machine.destroy?.()).catch(() => {}); } catch { /* Already gone. */ }
  }
  terminate() {
    this.controller.abort();
    this.destroy();
  }
}
