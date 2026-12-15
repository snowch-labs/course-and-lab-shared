// Run scenarios compiled by platform/scenario inside a booted guest.
//
//   const s = await Scenario.load(machine, 'routed-lan');   // compile, copy in
//   await s.up();
//   await s.check('reaches-pc-b');                          // {status, stdout, ...}
//   await s.run('router', 'tc qdisc show');                 // inside a host
//
// The compiler's output directory is packed with the build host's tar and
// sent over the agent channel (stdin of the command), then unpacked in the
// guest with tar. Entering a host uses the manifest's `enter.command`.

import { execFile } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { quote } from './machine.mjs';

const run = promisify(execFile);
const here = dirname(fileURLToPath(import.meta.url));
export const scenarioDir = resolve(process.env.PLATFORM_SCENARIO_DIR ?? resolve(here, '../../scenario'));

/** Compile scenario.yaml with the platform's compiler into a fresh directory. */
export async function compile(yamlPath) {
  const out = join(await mkdtemp(join(tmpdir(), 'lab-scenario-')), 'out');
  await run(process.execPath, [join(scenarioDir, 'bin/scenario.js'), 'build', yamlPath, '-o', out]);
  return out;
}

/** Copy a host directory into the guest (tar over the agent channel). */
export async function copyIn(machine, hostDir, guestDir) {
  const { stdout } = await run('tar', ['-C', hostDir, '-cf', '-', '.'], { encoding: 'buffer', maxBuffer: 64 << 20 });
  await machine.sh(`rm -rf ${quote(guestDir)} && mkdir -p ${quote(guestDir)} && tar -x -C ${quote(guestDir)}`, { stdin: stdout });
  return stdout.length;
}

export class Scenario {
  constructor(machine, name, guestDir, manifest) {
    Object.assign(this, { machine, name, guestDir, manifest });
    this.hosts = Object.fromEntries(manifest.hosts.map(h => [h.name, h]));
  }

  static async load(machine, name, { yaml } = {}) {
    const source = yaml ?? join(scenarioDir, 'examples', name, 'scenario.yaml');
    const out = await compile(source);
    try {
      const manifest = JSON.parse(await readFile(join(out, 'manifest.json'), 'utf8'));
      const guestDir = `/opt/lab/scenarios/${manifest.scenario.name}`;
      await copyIn(machine, out, guestDir);
      return new Scenario(machine, manifest.scenario.name, guestDir, manifest);
    } finally {
      await rm(dirname(out), { recursive: true, force: true });
    }
  }

  /** Run one of the compiled scripts (relative to the output directory). */
  script(path, { timeout = 300 } = {}) {
    return this.machine.exec(`cd ${quote(this.guestDir)} && sh ${quote(path)}`, { timeout });
  }

  up() { return this.script("up.sh", { timeout: 900 }); }
  down() { return this.script('down.sh'); }
  check(name) { return this.script(`checks/${name}.sh`, { timeout: 60 }); }
  apply(fault) { return this.script(`faults/${fault}.apply.sh`, { timeout: 60 }); }
  revert(fault) { return this.script(`faults/${fault}.revert.sh`, { timeout: 60 }); }

  /** Run a shell script inside a host (optionally as a user). */
  run(host, script, { user, timeout = 60, stdin, raw } = {}) {
    const enter = this.hosts[host]?.enter?.command;
    if (!enter) throw new Error(`no host ${host} in scenario ${this.name}`);
    const inner = user ? `su -s /bin/sh -c ${quote(script)} ${quote(user)}` : `sh -c ${quote(script)}`;
    return this.machine.exec(`${enter} ${inner}`, { timeout, stdin, raw });
  }

  async sh(host, script, opts) {
    const r = await this.run(host, script, opts);
    if (r.status !== 0) throw new Error(`[${host}] exit ${r.status}: ${script}\nstdout: ${r.stdout}\nstderr: ${r.stderr}`);
    return r.stdout;
  }

  async checkAll() {
    const results = {};
    for (const c of this.manifest.checks) results[c.name] = await this.check(c.name);
    return results;
  }
}
