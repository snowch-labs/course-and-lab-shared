import { fileURLToPath } from 'node:url';
import { Scenario } from '../harness/scenario.mjs';

export const LAYERS = ['base', 'dns'];
export const FOUR_HOSTS = fileURLToPath(new URL('./fixtures/four-hosts/scenario.yaml', import.meta.url));

/** Parse `rtt min/avg/max/mdev = a/b/c/d ms` from ping output. */
export function rtt(output) {
  const m = output.match(/= ([\d.]+)\/([\d.]+)\/([\d.]+)\/([\d.]+) ms/);
  if (!m) throw new Error(`no rtt line in ping output:\n${output}`);
  return { min: +m[1], avg: +m[2], max: +m[3] };
}

export const SSH = 'ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null';

export async function loadFourHosts(machine) {
  return Scenario.load(machine, 'four-hosts', { yaml: FOUR_HOSTS });
}

/** Every check of the scenario must pass; returns timings. */
export async function assertChecksPass(assert, scenario) {
  const ms = {};
  for (const c of scenario.manifest.checks) {
    const r = await scenario.check(c.name);
    assert.equal(r.status, 0, `check ${c.name}: ${r.stdout}${r.stderr}`);
    ms[c.name] = Math.round(r.ms);
  }
  return ms;
}

/** Real-tool checks on the four-host scenario, used after boot and after restore. */
export async function checkFourHosts(assert, s) {
  for (const host of ['client', 'router', 'server-a', 'server-b']) {
    assert.equal((await s.sh(host, 'hostname')).trim(), host);
  }
  const ping = await s.run('client', 'ping -c 2 -W 2 10.0.2.10');
  assert.equal(ping.status, 0, ping.stdout + ping.stderr);
  assert.match(ping.stdout, /ttl=63/);
  const ssh = await s.run('client', `${SSH} alice@server-a hostname`, { user: 'alice' });
  assert.equal(ssh.status, 0, ssh.stderr);
  assert.equal(ssh.stdout.trim(), 'server-a');
  const dig = await s.run('client', 'dig +short www.example.test');
  assert.equal(dig.stdout.trim(), '10.0.2.80', dig.stderr);
}
