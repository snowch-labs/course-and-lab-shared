// Snapshot boot: bring up the four-host scenario, save the v86 state, then
// start a fresh emulator from that state alone (no kernel, no initramfs; the
// same disk files) and check that hosts, links, daemons and faults still work.
import assert from 'node:assert/strict';
import { gzipSync } from 'node:zlib';
import { after, before, test } from 'node:test';
import { boot, restore } from '../harness/machine.mjs';
import { checkFourHosts, LAYERS, loadFourHosts, rtt } from './lib.mjs';
import { Scenario } from '../harness/scenario.mjs';

const MEMORY_MB = 256;
let state, restored, s;
const report = {};

before(async () => {
  const m = await boot({ layers: LAYERS, memoryMB: MEMORY_MB });
  const four = await loadFourHosts(m);
  const up = await four.up();
  assert.equal(up.status, 0, up.stdout + up.stderr);
  await checkFourHosts(assert, four);          // warm: the snapshot is taken after first use
  const t0 = performance.now();
  state = await m.save();
  report.saveMs = Math.round(performance.now() - t0);
  report.stateBytes = state.byteLength;
  report.stateGzipBytes = gzipSync(Buffer.from(state), { level: 6 }).length;
  report.savedAtGuestEpoch = Number((await m.sh('date +%s')).trim());
  await m.destroy();
  restored = await restore(state, { layers: LAYERS, memoryMB: MEMORY_MB });
  report.restoreToAgentMs = Math.round(restored.restoreMs);
  s = new Scenario(restored, four.name, four.guestDir, four.manifest);
}, { timeout: 1200000 });

after(async () => {
  console.log(JSON.stringify({ snapshot: report }, null, 1));
  await restored?.destroy();
});

test('after restore: hostnames, routing, ssh and DNS work', async () => {
  const t0 = performance.now();
  await checkFourHosts(assert, s);
  report.firstChecksAfterRestoreMs = Math.round(performance.now() - t0);
});

test('after restore: the scenario checks pass', async () => {
  for (const c of s.manifest.checks) {
    const r = await s.check(c.name);
    assert.equal(r.status, 0, `${c.name}: ${r.stdout}${r.stderr}`);
  }
});

test('after restore: a netem fault applies and reverts', async () => {
  assert.equal((await s.apply('slow-core')).status, 0);
  const slow = rtt(await s.sh('client', 'ping -c 3 -i 0.2 -q 10.0.2.10'));
  assert.equal((await s.revert('slow-core')).status, 0);
  assert.ok(slow.min >= 300, `rtt ${slow.min} ms`);
});

test('after restore: daemons started before the snapshot keep their state', async () => {
  const pids = await s.sh('server-a', 'cat /run/sshd.pid; ps -o pid,comm | grep -c sshd');
  assert.match(pids, /^\d+\n[1-9]/);
  const log = await s.sh('server-b', 'cat /var/log/nsd.log');
  assert.match(log, /nsd started/);
});

test('after restore: the guest clock is the snapshot time until the host sets it', async () => {
  const guest = Number((await restored.sh('date +%s')).trim());
  const host = Math.floor(Date.now() / 1000);
  report.clockLagSeconds = host - guest;
  assert.ok(guest - report.savedAtGuestEpoch < 120, 'guest clock resumes from the snapshot');
  await restored.sh(`date -s @${Math.floor(Date.now() / 1000)} >/dev/null`);
  const fixed = Number((await restored.sh('date +%s')).trim());
  assert.ok(Math.abs(fixed - Date.now() / 1000) < 5, 'clock set from the host');
});

test('two fresh restores of one state: compare /dev/urandom', async () => {
  // Both machines are read straight after restore, before running anything else,
  // so any difference comes from the emulator, not from different work done.
  // Recorded rather than asserted: identical output would mean that keys made
  // after restore repeat across learners (see the report).
  const read = mach => mach.sh('head -c 16 /dev/urandom | od -An -tx1 | tr -d " \\n"');
  const outputs = [];
  for (let i = 0; i < 2; i++) {
    const mach = await restore(state, { layers: LAYERS, memoryMB: MEMORY_MB });
    try { outputs.push(await read(mach)); } finally { await mach.destroy(); }
  }
  assert.match(outputs[0], /^[0-9a-f]{32}$/);
  report.urandomAfterFreshRestores = outputs;
  report.urandomIdenticalAcrossRestores = outputs[0] === outputs[1];
});
