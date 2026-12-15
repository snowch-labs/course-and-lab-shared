// Headless harness for the lab guest, in Node, for two targets behind one
// interface:
//
//   'v86-i386'   npm v86 (32-bit x86), Debian i386 guest      (default)
//   'v64-amd64'  v64 (x86-64, several vCPUs, NUMA, PCIe tree), Debian amd64 guest
//
//   const m = await boot({ target: 'v64-amd64', layers: ['base', 'gpu-infra'] });
//   const r = await m.exec('lscpu');                 // {stdout, stderr, status, timedOut, ms}
//   await m.writeFile('/tmp/x', bytes); const b = await m.readFile('/tmp/x');
//   const state = await m.save();                   // ArrayBuffer (emulator state)
//   const m2 = await restore(state, { target: 'v64-amd64', layers: [...] });
//
// Boot: the emulator loads Debian's kernel and a small initramfs (boot.cpio)
// that mounts the squashfs layers from emulated disks (hda = base, hdb = the
// course layer) under a tmpfs overlay. The disks are read lazily, block by
// block, as a browser would fetch them with HTTP range requests; a saved
// state contains RAM and device state, not the disks, so restore needs the
// same disk files and the same machine configuration.
//
// Commands travel over the guest's second serial port (ttyS1) to
// /usr/local/sbin/lab-agent, which runs them as root in the root namespaces
// and returns stdout, stderr and exit status, base64-encoded on one line. The
// first serial port (ttyS0) carries kernel messages and the learner's shell
// and is only recorded here (machine.console).
//
// Paths (environment): PLATFORM_GUEST_BUILD (build directory),
// PLATFORM_GUEST_OUT / PLATFORM_GUEST_OUT_AMD64 (image directories),
// PLATFORM_V64_DIR (a v64 build: build/libv86.mjs, wasm, plug-ins, bios/;
// default: the copy made by v64-import.py).

import { appendFileSync } from 'node:fs';
import { readFile, stat } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { gpuServer } from './machines.mjs';

const here = dirname(fileURLToPath(import.meta.url));
export const buildDir = resolve(process.env.PLATFORM_GUEST_BUILD ?? resolve(here, '../../../../platform-build/guest'));
export const outDir = resolve(process.env.PLATFORM_GUEST_OUT ?? resolve(buildDir, 'out'));

export const DEFAULT_CMDLINE = 'console=ttyS0 rdinit=/init tsc=reliable mitigations=off random.trust_cpu=on loglevel=4';

export const TARGETS = {
  'v86-i386': {
    out: outDir,
    emulator: resolve(buildDir, 'npm/node_modules/v86/build'),
    bios: dir => resolve(dir.out, 'seabios.bin'),
    vgaBios: dir => resolve(dir.out, 'vgabios.bin'),
    memoryMB: 256,
    maxDisks: 2,
    machine: () => ({ vga_memory_size: 2 * 1024 * 1024 }),
  },
  'v64-amd64': {
    out: resolve(process.env.PLATFORM_GUEST_OUT_AMD64 ?? resolve(buildDir, 'out-amd64')),
    emulator: resolve(process.env.PLATFORM_V64_DIR ?? resolve(buildDir, 'v64'), 'build'),
    bios: dir => resolve(dir.emulator, '../bios/seabios.bin'),
    vgaBios: dir => resolve(dir.emulator, '../bios/vgabios.bin'),
    memoryMB: 512,
    maxDisks: 2,
    // v64 requires graphics_adapter and rejects vga_memory_size. Without
    // experimental_smp_jit, v64 interprets (no JIT) whenever cpu_cores > 1: the
    // kernel then takes minutes to decompress and boot reaches the agent in
    // about 15 minutes. The spike ran with it on (see the report).
    machine: memoryMB => ({ graphics_adapter: 'bochs_vga', cpu_type: 'x86_64', acpi: true, experimental_smp_jit: true,
      ...gpuServer(memoryMB) }),
  },
};

const emulators = new Map();
async function loadEmulator(target) {
  const dir = TARGETS[target].emulator;
  if (!emulators.has(dir)) emulators.set(dir, (await import(pathToFileURL(resolve(dir, 'libv86.mjs')).href)).V86);
  return emulators.get(dir);
}

const fileCache = new Map();
async function file(path) {
  if (!fileCache.has(path)) {
    const data = await readFile(path);
    fileCache.set(path, data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength));
  }
  return fileCache.get(path);
}

async function disk(out, layer, lazy) {
  const path = resolve(out, `${layer}.sqfs`);
  if (lazy) return { url: path, async: true, size: (await stat(path)).size };
  return { buffer: await file(path) };
}

async function options({ target = 'v86-i386', memoryMB, layers = ['base'], cmdline = DEFAULT_CMDLINE, filesystem = false,
  lazyDisks = true, machine, state } = {}) {
  const t = TARGETS[target];
  if (!t) throw new Error(`unknown target ${target}; one of ${Object.keys(TARGETS).join(', ')}`);
  memoryMB ??= t.memoryMB;
  const V86 = await loadEmulator(target);
  if (layers.length > t.maxDisks) throw new Error(`${target}: at most ${t.maxDisks} disk layers (hda, hdb)`);
  const opts = {
    wasm_path: resolve(t.emulator, 'v86.wasm'),
    memory_size: memoryMB * 1024 * 1024,
    bios: { buffer: await file(t.bios(t)) },
    vga_bios: { buffer: await file(t.vgaBios(t)) },
    hda: await disk(t.out, layers[0], lazyDisks),
    uart1: true,
    autostart: true,
    disable_keyboard: true,
    disable_mouse: true,
    disable_speaker: true,
    ...(machine ?? t.machine(memoryMB)),
  };
  if (layers[1]) opts.hdb = await disk(t.out, layers[1], lazyDisks);
  if (filesystem) opts.filesystem = {};
  if (state) {
    opts.initial_state = { buffer: state };
  } else {
    opts.bzimage = { buffer: await file(resolve(t.out, 'linux.bin')) };
    opts.initrd = { buffer: await file(resolve(t.out, 'boot.cpio')) };
    opts.cmdline = cmdline;
  }
  return { V86, opts };
}

/** Quote a string for POSIX sh. */
export const quote = s => `'${String(s).replaceAll("'", `'\\''`)}'`;

export class Machine {
  constructor(emulator) {
    this.emulator = emulator;
    this.console = '';
    this.line = '';
    this.waiters = [];
    this.sequence = 0;
    this.queue = Promise.resolve();
    this.diskBytesRead = 0;
    emulator.add_listener('ide-read-end', ([, bytes]) => { this.diskBytesRead += bytes; });
    const log = process.env.PLATFORM_GUEST_CONSOLE_LOG;     // debugging: copy ttyS0 to a file as it arrives
    emulator.add_listener('serial0-output-byte', byte => {
      this.console += String.fromCharCode(byte);
      if (log) appendFileSync(log, Buffer.of(byte));
      if (this.console.length > 400000) this.console = this.console.slice(-200000);
    });
    emulator.add_listener('serial1-output-byte', byte => {
      if (byte === 10) {
        const line = this.line;
        this.line = '';
        for (const waiter of [...this.waiters]) {
          if (waiter.test(line)) {
            this.waiters.splice(this.waiters.indexOf(waiter), 1);
            waiter.resolve(line);
          }
        }
      } else if (byte !== 13) {
        this.line += String.fromCharCode(byte);
      }
    });
  }

  /** Resolve with the first ttyS1 line matching `test`. */
  waitLine(test, timeoutMs, what = 'agent reply') {
    return new Promise((resolvePromise, reject) => {
      const waiter = { test, resolve: line => { clearTimeout(timer); resolvePromise(line); } };
      const timer = setTimeout(() => {
        this.waiters.splice(this.waiters.indexOf(waiter), 1);
        reject(new Error(`timed out after ${timeoutMs} ms waiting for ${what}\n--- console ---\n${this.console.slice(-2000)}`));
      }, timeoutMs);
      this.waiters.push(waiter);
    });
  }

  #send(text) {
    this.emulator.serial_send_bytes(1, new TextEncoder().encode(text));
  }

  /** Round trip to the agent. */
  async ping(timeoutMs = 5000) {
    const nonce = `n${Date.now()}${this.sequence++}`;
    const reply = this.waitLine(line => line === `P ${nonce}`, timeoutMs, 'agent ping');
    this.#send(`P ${nonce}\n`);
    return reply;
  }

  /** Wait until the agent answers pings (after boot or restore). */
  async ready(timeoutMs = 120000) {
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      try {
        return await this.ping(Math.min(2000, Math.max(1, deadline - Date.now())));
      } catch (error) {
        if (Date.now() >= deadline) throw new Error(`guest agent not ready after ${timeoutMs} ms\n--- console ---\n${this.console.slice(-3000)}`);
      }
    }
  }

  /**
   * Run a shell script as root in the guest's root namespaces.
   * Resolves {stdout, stderr, status, timedOut, ms}. Calls are serialised.
   * `raw: true` returns stdout and stderr as Buffers.
   */
  exec(script, { stdin, timeout = 60, raw = false } = {}) {
    const run = async () => {
      const id = `c${++this.sequence}`;
      const started = performance.now();
      const chunks = data => Buffer.from(data).toString('base64').match(/.{1,1024}/gs) ?? [];
      const send = async (kind, chunk) => {
        const ack = this.waitLine(line => line === `A ${id}`, 30000, 'chunk ack');
        this.#send(`${kind} ${id} ${chunk}\n`);
        await ack;
      };
      for (const chunk of chunks(script)) await send('S', chunk);
      if (stdin !== undefined) for (const chunk of chunks(stdin)) await send('I', chunk);
      const reply = this.waitLine(line => line.startsWith(`R ${id} `), (timeout + 30) * 1000, `result of ${id}`);
      this.#send(`X ${id} ${timeout}\n`);
      const fields = (await reply).split(' ');
      const decode = b64 => raw ? Buffer.from(b64, 'base64') : Buffer.from(b64, 'base64').toString('utf8');
      return {
        status: Number(fields[2]),
        timedOut: fields[3] === '1',
        stdout: decode(fields[4] ?? ''),
        stderr: decode(fields[5] ?? ''),
        ms: performance.now() - started,
      };
    };
    const result = this.queue.then(run, run);
    this.queue = result.catch(() => {});
    return result;
  }

  /** exec() that throws on a non-zero status and returns stdout. */
  async sh(script, opts) {
    const r = await this.exec(script, opts);
    if (r.status !== 0) {
      throw new Error(`exit ${r.status}${r.timedOut ? ' (timed out)' : ''}: ${script.slice(0, 300)}\nstdout: ${r.stdout.slice(-3000)}\nstderr: ${r.stderr.slice(-3000)}`);
    }
    return r.stdout;
  }

  /** Read a guest file (Buffer), through the agent. */
  async readFile(path) {
    const r = await this.exec(`cat ${quote(path)}`, { raw: true, timeout: 300 });
    if (r.status !== 0) throw new Error(`readFile ${path}: ${r.stderr.toString()}`);
    return r.stdout;
  }

  /** Write a guest file (string or bytes), through the agent. */
  async writeFile(path, data, { mode } = {}) {
    const r = await this.exec(`cat > ${quote(path)}${mode ? ` && chmod ${mode.toString(8)} ${quote(path)}` : ''}`,
      { stdin: data, timeout: 600 });
    if (r.status !== 0) throw new Error(`writeFile ${path}: ${r.stderr}`);
  }

  async save() {
    await this.queue;
    return this.emulator.save_state();
  }

  async destroy() {
    await this.emulator.destroy();
  }
}

function construct(V86, opts, target) {
  return new Promise((resolvePromise, reject) => {
    const emulator = new V86(opts);
    const machine = new Machine(emulator);
    machine.target = target;
    const timer = setTimeout(() => reject(new Error('emulator did not load')), 60000);
    emulator.add_listener('emulator-ready', () => { clearTimeout(timer); resolvePromise(machine); });
  });
}

/** Boot from kernel + boot initramfs + disk layers. Resolves when the agent answers. */
export async function boot(config = {}) {
  const started = performance.now();
  const { V86, opts } = await options(config);
  const machine = await construct(V86, opts, config.target ?? 'v86-i386');
  await machine.waitLine(line => line === 'AGENT-READY', config.timeoutMs ?? 300000, 'AGENT-READY');
  await machine.ready();
  machine.bootMs = performance.now() - started;
  return machine;
}

/** Start a new emulator from a saved state. Resolves when the agent answers. */
export async function restore(state, config = {}) {
  const started = performance.now();
  const { V86, opts } = await options({ ...config, state });
  const machine = await construct(V86, opts, config.target ?? 'v86-i386');
  machine.constructMs = performance.now() - started;
  await machine.ready(config.timeoutMs ?? 60000);
  machine.restoreMs = performance.now() - started;
  return machine;
}
