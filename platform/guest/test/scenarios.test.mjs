// The platform/scenario examples, compiled by the real compiler and run in
// one guest one after another: up.sh, every check, every fault (apply, see
// its effect, revert, checks pass again), down.sh.
import assert from 'node:assert/strict';
import { after, before, describe, test } from 'node:test';
import { boot } from '../harness/machine.mjs';
import { Scenario } from '../harness/scenario.mjs';
import { LAYERS, rtt } from './lib.mjs';

let m;
const timings = {};
before(async () => {
  m = await boot({ layers: LAYERS });
  timings.bootMs = Math.round(m.bootMs);
}, { timeout: 600000 });
after(async () => {
  console.log(JSON.stringify({ timings }, null, 1));
  await m?.destroy();
});

/**
 * Run every check. A compiled check gives its command 10 s; the first use
 * of a program after boot reads it from the lazily loaded, compressed disk,
 * so a check that fails is retried once and the cold failure is reported.
 */
async function checksPass(s, label) {
  const result = {};
  for (const c of s.manifest.checks) {
    let r = await s.check(c.name);
    let note = '';
    if (r.status !== 0) {
      note = ` (first run failed after ${Math.round(r.ms)} ms: ${r.stderr.trim().split('\n').at(-1)}; retried)`;
      r = await s.check(c.name);
    }
    assert.equal(r.status, 0, `${label}: check ${c.name}: ${r.stdout}${r.stderr}`);
    result[c.name] = `${Math.round(r.ms)} ms${note}`;
  }
  return result;
}

async function failing(s) {
  const names = [];
  for (const c of s.manifest.checks) if ((await s.check(c.name)).status !== 0) names.push(c.name);
  return names;
}

function scenarioTests(name, faults) {
  describe(name, () => {
    let s;
    const t = timings[name] = {};
    test('up.sh builds the world', async () => {
      s = await Scenario.load(m, name);
      const up = await s.up();
      assert.equal(up.status, 0, up.stdout + up.stderr);
      t.upMs = Math.round(up.ms);
      t.hosts = s.manifest.hosts.length;
    });
    test('every check passes', async () => {
      t.checks = await checksPass(s, 'after up');
      const mem = await m.sh("awk '/MemTotal|MemAvailable|Shmem:/ {print $1 $2}' /proc/meminfo");
      t.memory = mem.trim().split('\n').join(' ');
    });
    test('hosts are separate namespaces with tini as PID 1', async () => {
      for (const host of s.manifest.hosts) {
        assert.equal((await s.sh(host.name, 'hostname')).trim(), host.hostname);
        assert.equal((await s.sh(host.name, 'cat /proc/1/comm')).trim(), 'tini');
      }
    });
    for (const [fault, expect] of Object.entries(faults)) {
      test(`fault ${fault}: apply, observe, revert`, async () => {
        const apply = await s.apply(fault);
        assert.equal(apply.status, 0, apply.stdout + apply.stderr);
        await expect(s);
        const revert = await s.revert(fault);
        assert.equal(revert.status, 0, revert.stdout + revert.stderr);
        t[`fault ${fault}`] = await checksPass(s, `after reverting ${fault}`);
      });
    }
    test('down.sh removes everything', async () => {
      const down = await s.down();
      assert.equal(down.status, 0, down.stdout + down.stderr);
      t.downMs = Math.round(down.ms);
      assert.equal((await m.sh('ip netns list')).trim(), '');
      assert.equal((await m.sh('ip -o link show type bridge; ip -o link show type veth')).trim(), '');
    });
  });
}

const breaks = (...names) => async s => assert.deepEqual(await failing(s), names);

scenarioTests('routed-lan', {
  'missing-route': breaks('reaches-pc-b', 'route-via-router'),
  'slow-link': async s => {
    assert.match(await s.sh('router', 'tc qdisc show dev eth1'), /netem .*delay 200ms/);
    const r = rtt(await s.sh('pc-a', 'ping -c 3 -i 0.2 -q 10.0.2.10'));
    assert.ok(r.min >= 200, `rtt min ${r.min} ms with 200 ms netem`);
    timings['routed-lan'].netemRttMin = r.min;
  },
  'cable-pulled': breaks('reaches-pc-b'),
});

scenarioTests('ssh-jump', {
  'wrong-key': breaks('server-via-jump'),
  'port-blocked': async s => {
    assert.deepEqual(await failing(s), ['server-via-jump']);
    assert.match(await s.sh('server', 'nft list ruleset'), /tcp dport 22 drop/);
    assert.equal((await s.run('jump', 'ping -c 1 -W 2 server')).status, 0, 'ICMP still reaches the server');
  },
  'server-sshd-stopped': breaks('server-via-jump'),
});

scenarioTests('dns-delegation', {
  'lame-delegation': async s => {
    const r = await s.run('resolver', 'dig @10.0.0.20 +time=2 +tries=1 www.example.test');
    assert.notEqual(r.status, 0, 'test-ns no longer answers');
    assert.match(r.stdout, /timed out|no servers could be reached/);
  },
  'slow-link': async s => {
    const out = await s.sh('resolver', 'dig @10.0.0.1 +norecurse www.example.test');
    const ms = Number(out.match(/Query time: (\d+) msec/)[1]);
    assert.ok(ms >= 400, `query time ${ms} ms with 400 ms netem`);
    timings['dns-delegation'].netemQueryMs = ms;
  },
  'wrong-record': async s => {
    assert.equal((await s.sh('resolver', 'dig @10.0.0.20 +short www.example.test')).trim(), '10.0.0.99');
  },
});
