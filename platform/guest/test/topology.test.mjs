// Proof test: one v86 guest hosts four namespace "hosts" with real networking.
// The topology comes from a scenario compiled by platform/scenario; every
// assertion runs real tools inside the guest. Nothing is simulated.
import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { boot } from '../harness/machine.mjs';
import { assertChecksPass, checkFourHosts, LAYERS, loadFourHosts, rtt, SSH } from './lib.mjs';

let m, s;
before(async () => {
  m = await boot({ layers: LAYERS });
  s = await loadFourHosts(m);
  const up = await s.up();
  assert.equal(up.status, 0, up.stdout + up.stderr);
  console.log(`boot ${Math.round(m.bootMs)} ms, up.sh ${Math.round(up.ms)} ms`);
}, { timeout: 600000 });
after(async () => { await m?.destroy(); });

test('agent returns stdout, stderr and exit status separately', async () => {
  const r = await m.exec('printf "a\\nb"; printf "oops" >&2; exit 7');
  assert.deepEqual([r.stdout, r.stderr, r.status, r.timedOut], ['a\nb', 'oops', 7, false]);
  const quoting = await m.exec(`printf '%s' "it's \\"quoted\\" $((6*7)) é"`);
  assert.equal(quoting.stdout, 'it\'s "quoted" 42 é');
  const stdin = await m.exec('wc -c', { stdin: 'x'.repeat(5000) });
  assert.equal(stdin.stdout.trim(), '5000');
  const big = await m.exec('head -c 200000 /dev/zero | tr "\\0" a');
  assert.equal(big.stdout.length, 200000);
  const slow = await m.exec('sleep 30; echo never', { timeout: 2 });
  assert.equal(slow.timedOut, true);
  assert.equal(slow.stdout, '');
});

test('each host has its own hostname, processes and network stack', async () => {
  for (const host of ['client', 'router', 'server-a', 'server-b']) {
    assert.equal((await s.sh(host, 'hostname')).trim(), host);
    assert.equal((await s.sh(host, 'cat /proc/1/comm')).trim(), 'tini');
  }
  assert.equal((await m.sh('hostname')).trim(), 'lab');
  const ps = await s.sh('server-a', 'ps -o pid,comm');
  assert.match(ps, /sshd/);
  assert.doesNotMatch(ps, /nsd|lab-agent/);
  const links = await s.sh('client', 'ip -o link show | cut -d: -f2 | tr -d " "');
  assert.deepEqual(links.trim().split('\n').map(l => l.split('@')[0]), ['lo', 'eth0']);
  const router = await s.sh('router', 'ip -br addr');
  assert.match(router, /eth0@\S+\s+UP\s+10\.0\.1\.1\/24/);
  assert.match(router, /eth1@\S+\s+UP\s+10\.0\.2\.1\/24/);
});

test('ping crosses the router between subnets', async () => {
  const r = await s.run('client', 'ping -c 3 -W 2 10.0.2.10');
  assert.equal(r.status, 0, r.stdout);
  assert.match(r.stdout, /3 packets transmitted, 3 received/);
  assert.match(r.stdout, /ttl=63/, 'TTL decremented once by the router');
});

test('removing a route breaks the path; restoring it repairs it', async () => {
  assert.equal((await s.apply('server-a-no-route')).status, 0);
  const broken = await s.run('client', 'ping -c 2 -W 1 10.0.2.10');
  assert.notEqual(broken.status, 0);
  assert.match(broken.stdout, /100% packet loss/);
  assert.notEqual((await s.check('ping-server-a')).status, 0);
  assert.equal((await s.run('client', 'ping -c 1 -W 2 10.0.2.20')).status, 0, 'server-b unaffected');
  assert.equal((await s.revert('server-a-no-route')).status, 0);
  assert.equal((await s.check('ping-server-a')).status, 0);
});

test('tc netem delay shows in ping round-trip time', async () => {
  const ping = 'ping -c 5 -i 0.2 -q 10.0.2.10';
  const before = rtt(await s.sh('client', ping));
  assert.equal((await s.apply('slow-core')).status, 0);
  assert.match(await s.sh('router', 'tc qdisc show dev eth1'), /netem .*delay 300ms/);
  const delayed = rtt(await s.sh('client', ping));
  assert.equal((await s.revert('slow-core')).status, 0);
  const restored = rtt(await s.sh('client', ping));
  assert.ok(delayed.min >= 300, `delayed min ${delayed.min} ms`);
  assert.ok(delayed.avg >= before.avg + 250, `avg ${before.avg} -> ${delayed.avg} ms`);
  assert.ok(restored.avg < before.avg + 100, `restored avg ${restored.avg} ms`);
  console.log(`netem: rtt avg ${before.avg} ms -> ${delayed.avg} ms (300 ms netem) -> ${restored.avg} ms`);
});

test('ssh with key authentication; password authentication refused', async () => {
  const r = await s.run('client', `${SSH} alice@server-a 'hostname; id -un'`, { user: 'alice' });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.stdout, 'server-a\nalice\n');
  const noKey = await s.run('client', `${SSH} -o IdentitiesOnly=yes -i /nonexistent alice@server-a true`);
  assert.equal(noKey.status, 255);
  assert.match(noKey.stderr, /Permission denied \(publickey\)/);
});

// Runs after the first ssh above: a compiled check allows 10 s, and the very first
// ssh after boot (cold page cache, see the report) can take longer.
test('the scenario checks pass', async () => {
  await assertChecksPass(assert, s);
});

test('an nftables rule on the router blocks one port only', async () => {
  assert.equal((await s.apply('ssh-blocked')).status, 0);
  const blocked = await s.check('ssh-server-a');
  assert.notEqual(blocked.status, 0);
  assert.equal((await s.check('ping-server-a')).status, 0, 'ICMP still passes');
  const chain = await s.sh('router', 'nft list chain inet lab forward');
  assert.ok(Number(chain.match(/counter packets (\d+)/)[1]) >= 1, chain);
  assert.equal((await s.revert('ssh-blocked')).status, 0);
  assert.equal((await s.check('ssh-server-a')).status, 0);
});

test('tcpdump captures traffic inside a host', async () => {
  await s.sh('router', `
    tcpdump -i eth1 -n -U -c 4 -w /tmp/icmp.pcap icmp >/tmp/tcpdump.log 2>&1 &
    echo $! > /tmp/tcpdump.pid
    for i in $(seq 1 100); do grep -q listening /tmp/tcpdump.log && break; sleep 0.1; done`);
  await s.sh('client', 'ping -c 2 -W 2 10.0.2.10');
  await s.sh('router', 'pid=$(cat /tmp/tcpdump.pid); for i in $(seq 1 100); do kill -0 $pid 2>/dev/null || exit 0; sleep 0.1; done; exit 1');
  const decoded = await s.sh('router', 'tcpdump -n -r /tmp/icmp.pcap 2>/dev/null');
  assert.match(decoded, /IP 10\.0\.1\.10 > 10\.0\.2\.10: ICMP echo request/);
  assert.match(decoded, /IP 10\.0\.2\.10 > 10\.0\.1\.10: ICMP echo reply/);
  const raw = await s.run('router', 'cat /tmp/icmp.pcap', { raw: true });
  assert.equal(raw.stdout.readUInt32LE(0), 0xa1b2c3d4, 'pcap file read out of the guest byte for byte');
});

test('DNS: dig queries the authoritative server on server-b', async () => {
  const r = await s.run('client', 'dig @10.0.2.20 www.example.test A');
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /status: NOERROR/);
  assert.match(r.stdout, /www\.example\.test\.\s+300\s+IN\s+A\s+10\.0\.2\.80/);
  const missing = await s.run('client', 'dig @10.0.2.20 nope.example.test A');
  assert.match(missing.stdout, /status: NXDOMAIN/);
  const drill = await s.run('client', 'drill @10.0.2.20 www.example.test A');
  assert.match(drill.stdout, /10\.0\.2\.80/);
});

test('all real-tool checks together', async () => {
  await checkFourHosts(assert, s);
});

test('down.sh removes every host, link and bridge', async () => {
  const down = await s.down();
  assert.equal(down.status, 0, down.stderr);
  assert.equal((await m.sh('ip netns list')).trim(), '');
  assert.equal((await m.sh('ip -o link show type bridge')).trim(), '');
  assert.equal((await m.sh('ip -o link show type veth')).trim(), '');
});
