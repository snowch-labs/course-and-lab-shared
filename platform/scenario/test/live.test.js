// Live tests: really create the hosts with up.sh, run checks and faults, tear down with down.sh.
// Needs root, `ip netns`, tini and (per scenario) the real daemons. Anything missing is reported as a
// skip with the reason; nothing is faked. Set LAB_LIVE=0 to disable.
// Assertions are made on the FIRST attempt: readiness is the job of up.sh and the fault scripts.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { buildExample, writeBuild, base, build, catalogue } from './helpers.js';

const sh = (args, opts = {}) => spawnSync('sh', args, { encoding: 'utf8', timeout: 120000, ...opts });
const has = (cmd) => sh(['-c', `command -v ${cmd} || [ -x /usr/sbin/${cmd} ]`]).status === 0;

function namespaceSupport() {
  if (process.env.LAB_LIVE === '0') return 'LAB_LIVE=0';
  if (process.platform !== 'linux') return 'not Linux';
  if (process.getuid?.() !== 0) return 'not running as root';
  for (const c of ['ip', 'nsenter', 'unshare', 'timeout', 'tini', 'setsid', 'ss', 'bridge']) if (!has(c)) return `${c} not installed`;
  const probe = `lab-probe-${process.pid}`;
  const r = sh(['-c', `ip netns add ${probe} && ip netns del ${probe}`]);
  if (r.status !== 0) return `cannot create network namespaces: ${r.stderr.trim()}`;
  return null;
}
const unsupported = namespaceSupport();

const NEEDS = {
  'routed-lan': ['ping'],
  'ssh-jump': ['sshd', 'ssh', 'ssh-keygen', 'nft', 'su'],
  'dns-delegation': ['nsd', 'unbound', 'dig'],
  'isolation': [],
  'user-clash': ['ssh-keygen'],
};

const run = (dir, script, opts) => sh([join(dir, script)], { cwd: dir, ...opts });

function liveSuite(name, files, body) {
  const missing = unsupported ?? NEEDS[name].find((c) => !has(c));
  const skip = unsupported ? unsupported : missing ? `${missing} not installed` : false;
  test(`live: ${name}`, { skip, timeout: 300000 }, async (t) => {
    const dir = writeBuild(files, `live-${name}-`);
    t.after(() => run(dir, 'down.sh'));
    const manifest = JSON.parse(files.get('manifest.json').content);
    const state = manifest.state_dir;
    const inHost = (h, cmd) => {
      const host = manifest.hosts.find((x) => x.name === h);
      return sh(['-c', `${host.enter.command} sh -c '${cmd.replace(/'/g, `'\\''`)}'`]);
    };
    const up = run(dir, 'up.sh');
    assert.equal(up.status, 0, `up.sh failed:\n${up.stdout}\n${up.stderr}`);
    const up2 = run(dir, 'up.sh'); // idempotent
    assert.equal(up2.status, 0, `second up.sh failed:\n${up2.stdout}\n${up2.stderr}`);
    const ctx = { t, dir, manifest, state, inHost, run: (s, o) => run(dir, s, o), passes: (c) => run(dir, `checks/${c}.sh`).status === 0 };
    await body(ctx);
    const pids = Object.fromEntries(manifest.hosts.map((h) => [h.name, sh(['-c', `ip netns pids ${h.namespace}`]).stdout.split(/\s+/).filter(Boolean)]));
    const down = run(dir, 'down.sh');
    assert.equal(down.status, 0);
    const ns = sh(['-c', 'ip netns list']).stdout;
    for (const h of manifest.hosts) {
      assert.ok(!new RegExp(`^${h.namespace}\\b`, 'm').test(ns), `namespace ${h.name} still exists after down.sh`);
      assert.ok(!existsSync(`/etc/netns/${h.name}`), `/etc/netns/${h.name} left behind`);
      for (const p of pids[h.name]) assert.ok(!existsSync(`/proc/${p}`) || /^Z/.test(readFileSync(`/proc/${p}/stat`, 'utf8').split(') ')[1]), `process ${p} of ${h.name} survived down.sh`);
    }
    assert.ok(!existsSync(state), 'state directory left behind');
    assert.equal(sh(['-c', `ip -br link | grep -E '^(br-|v-)'`]).status, 1, 'bridges or veths left behind');
    assert.equal(sh(['-c', `grep -c '/run/lab/' /proc/self/mountinfo`]).stdout.trim(), '0', 'namespace mounts left behind');
  });
}

liveSuite('routed-lan', buildExample('routed-lan'), ({ t, run, passes }) => {
  for (const c of ['gateway-reachable', 'reaches-pc-b', 'route-via-router', 'forwarding-on']) assert.ok(passes(c), `check ${c} on first attempt`);
  assert.equal(run('faults/missing-route.apply.sh').status, 0);
  assert.ok(!passes('reaches-pc-b'), 'pc-b still reachable without a default route');
  assert.equal(run('faults/missing-route.revert.sh').status, 0);
  assert.ok(passes('reaches-pc-b'), 'not reachable right after revert');
  // Regression for the flake: a failed check while the cable is out leaves FAILED/INCOMPLETE ARP entries
  // that answer "Destination Host Unreachable" for about a second after the link is back, unless revert clears them.
  for (const pause of ['0', '0.4', '0.8']) {
    assert.equal(run('faults/cable-pulled.apply.sh').status, 0);
    assert.ok(!passes('reaches-pc-b'), 'pc-b still reachable with the cable pulled');
    spawnSync('sleep', [pause]);
    assert.equal(run('faults/cable-pulled.revert.sh').status, 0);
    assert.ok(passes('reaches-pc-b'), `not reachable right after the cable is back (pause ${pause} s)`);
  }
  // the scale factor is validated, and accepted values are passed to the script's timeouts
  assert.equal(run('checks/reaches-pc-b.sh', { env: { ...process.env, LAB_TIMEOUT_SCALE: '0' } }).status, 2);
  assert.equal(run('checks/reaches-pc-b.sh', { env: { ...process.env, LAB_TIMEOUT_SCALE: '3' } }).status, 0);
  const netem = run('faults/slow-link.apply.sh');
  if (netem.status !== 0) t.diagnostic(`netem fault could not be applied here: ${netem.stderr.trim()}`);
  else {
    const out = run('checks/reaches-pc-b.sh').stdout;
    const avg = /= [\d.]+\/([\d.]+)\//.exec(out);
    assert.ok(avg && Number(avg[1]) > 150, `expected >150 ms rtt, got: ${out}`);
    assert.equal(run('faults/slow-link.revert.sh').status, 0);
  }
});

liveSuite('ssh-jump', buildExample('ssh-jump'), ({ run, passes, inHost }) => {
  for (const c of ['client-cannot-route-to-server', 'jump-login', 'server-via-jump']) assert.ok(passes(c), `check ${c} on first attempt`);
  for (const f of ['wrong-key', 'port-blocked', 'server-sshd-stopped']) {
    assert.equal(run(`faults/${f}.apply.sh`).status, 0, `apply ${f}`);
    assert.ok(!passes('server-via-jump'), `server reachable despite fault ${f}`);
    assert.equal(run(`faults/${f}.revert.sh`).status, 0, `revert ${f}`);
    assert.ok(passes('server-via-jump'), `server unreachable right after reverting ${f}`);
  }
  // `ss -ltnp` shows only the host's own listeners, with the right process names and per-host pids
  assert.equal(inHost('client', 'ss -ltnp | grep -c LISTEN').stdout.trim(), '0', 'client has no listeners');
  const ss = inHost('server', 'ss -ltnp').stdout;
  assert.equal((ss.match(/LISTEN/g) ?? []).length, 1, ss);
  assert.match(ss, /:22\s.*users:\(\("sshd",pid=\d+,fd=\d+\)\)/);
  const pid = /pid=(\d+)/.exec(ss)[1];
  assert.match(inHost('server', `cat /proc/${pid}/comm`).stdout, /sshd/);
  // killing sshd on the server leaves the jump host's sshd alone
  inHost('server', 'kill "$(cat /run/sshd.pid)"');
  assert.equal(inHost('jump', 'kill -0 "$(cat /run/sshd.pid)" && echo alive').stdout.trim(), 'alive');
  // only the ed25519 host key was generated for each SSH host
  assert.equal(inHost('server', 'ls /etc/ssh | grep -c ssh_host_').stdout.trim(), '2'); // key and .pub
  assert.match(inHost('server', 'ls /etc/ssh').stdout, /ssh_host_ed25519_key/);
  assert.doesNotMatch(inHost('server', 'ls /etc/ssh').stdout, /ssh_host_rsa_key/);
  // the user key material was generated in the guest, not stored in the scenario
  assert.match(inHost('client', 'cat /home/alice/.ssh/id_ed25519').stdout, /BEGIN OPENSSH PRIVATE KEY/);
});

liveSuite('dns-delegation', buildExample('dns-delegation'), ({ passes, inHost }) => {
  for (const c of ['root-refers-to-test', 'resolves', 'search-domain']) assert.ok(passes(c), `check ${c} on first attempt`);
  // nsd runs from the generated wrapper config (small rrl-size, no remote control) that includes the scenario's nsd.conf
  assert.match(inHost('root-ns', 'ps -e -o args').stdout, /nsd -c \/run\/nsd-lab\.conf/);
  assert.match(inHost('root-ns', 'cat /run/nsd-lab.conf').stdout, /rrl-size: 1000[\s\S]*control-enable: no[\s\S]*include: "\/etc\/nsd\/nsd\.conf"/);
});

// ---- per-host process isolation, on a small purpose-built scenario
function isolationFiles() {
  const d = base();
  d.name = 'isolation';
  return build(d);
}

liveSuite('isolation', isolationFiles(), ({ inHost, manifest }) => {
  const [a, b] = ['h1', 'h2'];
  // PID 1 in every host is the init
  for (const h of [a, b]) assert.equal(inHost(h, 'cat /proc/1/comm').stdout.trim(), 'tini', `PID 1 of ${h}`);
  // a process started in B is invisible in A
  inHost(b, 'sleep 4321 </dev/null >/dev/null 2>&1 &');
  assert.match(inHost(b, 'ps -e -o args').stdout, /sleep 4321/);
  assert.doesNotMatch(inHost(a, 'ps -e -o args').stdout, /sleep 4321/);
  assert.equal(inHost(a, 'pkill -f "[s]leep 4321"; echo $?').stdout.trim(), '1', 'pkill in A must find nothing');
  assert.match(inHost(b, 'ps -e -o args').stdout, /sleep 4321/, 'B unaffected by pkill in A');
  // the host sees only its own few processes
  const n = inHost(a, 'ps -e -o pid=').stdout.trim().split('\n').length;
  assert.ok(n <= 4, `host A shows ${n} processes`);
  // an orphaned grandchild (double fork) is adopted by init and reaped when it exits: no zombies
  inHost(a, '(sleep 1 </dev/null >/dev/null 2>&1 &)');
  spawnSync('sleep', ['2.5']);
  assert.equal(inHost(a, 'ps -e -o stat= | grep -c "^Z"').stdout.trim(), '0', 'zombie left behind');
  // own /proc: network view is the host's own, IPC and PID namespaces differ between hosts
  assert.match(inHost(a, 'cat /proc/net/dev').stdout, /10\.0\.0|eth0/);
  assert.equal(inHost(a, 'ls /sys/class/net').stdout.trim().split(/\s+/).sort().join(' '), 'eth0 lo');
  for (const ns of ['ipc', 'pid', 'uts', 'mnt', 'net']) {
    const x = inHost(a, `readlink /proc/self/ns/${ns}`).stdout.trim();
    const y = inHost(b, `readlink /proc/self/ns/${ns}`).stdout.trim();
    assert.ok(x && y && x !== y, `${ns} namespaces should differ (${x} vs ${y})`);
  }
  // private /tmp
  inHost(a, 'echo hi > /tmp/only-in-a');
  assert.equal(inHost(b, 'ls /tmp').stdout.trim(), '');
  // killing everything in A does not touch B
  inHost(a, 'kill -9 -1');
  assert.match(inHost(b, 'ps -e -o args').stdout, /sleep 4321/);
  assert.ok(manifest.hosts.length === 2);
});

// ---- guest accounts: collisions are errors unless replace_guest is set
function clashFiles(replace) {
  const d = base();
  d.name = 'user-clash';
  d.hosts.h1.users = [{ name: 'daemon', uid: 7777, ...(replace ? { replace_guest: true } : {}) }];
  return build(d);
}
{
  const guestHasDaemon = existsSync('/etc/passwd') && /^daemon:/m.test(readFileSync('/etc/passwd', 'utf8'));
  const skip = unsupported ?? (guestHasDaemon ? false : 'guest has no daemon account to collide with');
  test('live: scenario user colliding with a guest account is an error by default', { skip }, () => {
    const dir = writeBuild(clashFiles(false), 'live-clash-');
    try {
      const r = run(dir, 'up.sh');
      assert.notEqual(r.status, 0);
      assert.match(r.stderr, /host h1: user daemon \(uid 7777\) collides with guest account\(s\): daemon\(uid \d+\)/);
      assert.match(r.stderr, /replace_guest: true/);
    } finally {
      run(dir, 'down.sh');
    }
  });
  test('live: replace_guest: true replaces the guest account inside that host only, with a notice', { skip }, () => {
    const files = clashFiles(true);
    const dir = writeBuild(files, 'live-clash2-');
    try {
      const r = run(dir, 'up.sh');
      assert.equal(r.status, 0, r.stderr);
      assert.match(r.stderr, /note: host h1: user daemon \(uid 7777\) replaces guest account/);
      const enter = JSON.parse(files.get('manifest.json').content).hosts[0].enter.command;
      assert.match(sh(['-c', `${enter} grep '^daemon:' /etc/passwd`]).stdout, /^daemon:x:7777:7777:/);
      assert.doesNotMatch(readFileSync('/etc/passwd', 'utf8'), /^daemon:x:7777/m, 'guest passwd must be untouched');
    } finally {
      run(dir, 'down.sh');
    }
  });
}
