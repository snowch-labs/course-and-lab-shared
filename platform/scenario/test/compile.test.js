import test from 'node:test';
import assert from 'node:assert/strict';
import { base, build, buildExample, EXAMPLES } from './helpers.js';
import { ifName, NameRegistry } from '../src/names.js';
import { shq } from '../src/compile.js';

const text = (files, p) => files.get(p).content;

test('output is deterministic', () => {
  for (const ex of EXAMPLES) {
    const a = buildExample(ex);
    const b = buildExample(ex);
    assert.deepEqual([...a.keys()], [...b.keys()]);
    for (const [k, v] of a) assert.equal(v.content.toString(), b.get(k).content.toString(), k);
  }
});

test('file list: up, down, faults, checks, assets, manifest', () => {
  const files = buildExample('routed-lan');
  assert.deepEqual([...files.keys()], [
    'checks/forwarding-on.sh', 'checks/gateway-reachable.sh', 'checks/reaches-pc-b.sh', 'checks/route-via-router.sh',
    'down.sh', 'faults/cable-pulled.apply.sh', 'faults/cable-pulled.revert.sh', 'faults/missing-route.apply.sh',
    'faults/missing-route.revert.sh', 'faults/slow-link.apply.sh', 'faults/slow-link.revert.sh', 'manifest.json', 'up.sh',
  ]);
  for (const [k, v] of files) assert.equal(v.mode, /\.sh$/.test(k) ? 0o755 : 0o644, k);
});

test('manifest describes hosts, addresses and how to enter each host', () => {
  const m = JSON.parse(text(buildExample('routed-lan'), 'manifest.json'));
  assert.equal(m.scenario.name, 'routed-lan');
  assert.equal(m.state_dir, '/run/lab/routed-lan');
  const router = m.hosts.find((h) => h.name === 'router');
  assert.equal(router.forwarding, true);
  assert.deepEqual(router.interfaces.map((i) => [i.name, i.network, i.address, i.prefix]), [
    ['eth0', 'lan-a', '10.0.1.1', 24],
    ['eth1', 'lan-b', '10.0.2.1', 24],
  ]);
  assert.deepEqual(router.enter.argv, ['nsenter', '--net=/run/netns/router', '--uts=/run/lab/routed-lan/router.uts', '--ipc=/run/lab/routed-lan/router.ipc', '--pid=/run/lab/routed-lan/router.pid', '--mount=/run/lab/routed-lan/router.mnt', '--']);
  assert.equal(router.enter.command, router.enter.argv.join(' '));
  assert.deepEqual(m.faults.map((f) => f.name), ['missing-route', 'slow-link', 'cable-pulled']);
  assert.equal(m.faults[0].apply, 'faults/missing-route.apply.sh');
  assert.equal(m.checks[0].host, 'pc-a');
});

test('ssh-jump manifest lists users and services; assets carry file bytes and modes in up.sh', () => {
  const files = buildExample('ssh-jump');
  const m = JSON.parse(text(files, 'manifest.json'));
  const server = m.hosts.find((h) => h.name === 'server');
  assert.deepEqual(server.users, [{ name: 'alice', uid: 2000, home: '/home/alice', shell: '/bin/sh' }]);
  assert.deepEqual(server.services.map((s) => s.name), ['sshd']);
  const up = text(files, 'up.sh');
  assert.match(up, /^putkey "\$STATE\/keys\/alice" ".*\/home\/alice\/\.ssh\/id_ed25519" 0600 2000 2000$/m);
  assert.match(up, /mkd ".*\/home\/alice\/\.ssh" 0700 2000 2000/);
  assert.ok(![...files.keys()].some((k) => k.includes('id_ed25519')), 'no key material in the build output');
});

test('up.sh is idempotent by design: it tears down first, and down.sh removes what up.sh makes', () => {
  const files = buildExample('ssh-jump');
  const up = text(files, 'up.sh');
  const down = text(files, 'down.sh');
  assert.match(up, /if \[ -e "\$STATE" \]; then\n\s+sh "\$LAB_DIR\/down\.sh"/);
  for (const h of ['client', 'jump', 'server']) {
    assert.match(up, new RegExp(`ip netns add ${h}\\n`));
    assert.match(down, new RegExp(`ip netns del ${h} `));
    assert.match(down, new RegExp(`umount "\\$STATE/${h}\\.mnt"`));
  }
  for (const br of ['br-lan', 'br-dmz']) {
    assert.match(up, new RegExp(`ip link add ${br} type bridge`));
    assert.match(down, new RegExp(`ip link del ${br} `));
  }
  assert.match(down, /rm -rf "\$STATE"/);
  assert.doesNotMatch(down, /^set -e/m);
});

test('built-in faults compile to the expected commands', () => {
  const f = buildExample('routed-lan');
  assert.match(text(f, 'faults/missing-route.apply.sh'), /in_pc_a ip route del default/);
  assert.match(text(f, 'faults/missing-route.revert.sh'), /in_pc_a ip route replace default via 10\.0\.1\.1/);
  assert.match(text(f, 'faults/slow-link.apply.sh'), /in_router tc qdisc replace dev eth1 root netem delay 200ms/);
  assert.match(text(f, 'faults/slow-link.revert.sh'), /in_router tc qdisc del dev eth1 root/);
  assert.match(text(f, 'faults/cable-pulled.apply.sh'), /^ip link set v-router-1 down$/m);
  assert.match(text(f, 'faults/cable-pulled.revert.sh'), /^ip link set v-router-1 up$/m);
  const s = buildExample('ssh-jump');
  assert.match(text(s, 'faults/server-sshd-stopped.apply.sh'), /in_server sh -c 'kill "\$\(cat \/run\/sshd\.pid\)"'/);
  assert.match(text(s, 'faults/server-sshd-stopped.revert.sh'), /in_server sh -c 'rm -f \/etc\/ssh\/ssh_host_\*\nhk=; for t in ed25519; do/);
  assert.match(text(s, 'faults/port-blocked.apply.sh'), /in_server sh -c 'nft add table inet lab/);
});

test('netem with delay, jitter and loss', () => {
  const d = base();
  d.faults = { f: { kind: 'netem', host: 'h1', network: 'a', delay: '100ms', jitter: '10ms', loss: '5%' } };
  assert.match(text(build(d), 'faults/f.apply.sh'), /netem delay 100ms 10ms loss 5%/);
});

test('{if:NET} expands to the interface name; custom steps can run as a user', () => {
  const d = base();
  d.networks.b = { subnet: '10.0.1.0/24' };
  d.hosts.h1.networks.b = '10.0.1.1';
  d.hosts.h1.users = [{ name: 'al' }];
  d.faults = { f: { apply: [{ host: 'h1', run: 'ip link set {if:b} down', user: 'al' }], revert: [{ host: 'h1', run: 'ip link set {if:b} up' }] } };
  const f = build(d);
  assert.match(text(f, 'faults/f.apply.sh'), /in_h1 su -s \/bin\/sh -c 'ip link set eth1 down' al/);
  assert.match(text(f, 'faults/f.revert.sh'), /in_h1 sh -c 'ip link set eth1 up'/);
});

test('check scripts: exact, contains, regex and status', () => {
  const d = base();
  d.checks = {
    exact: { host: 'h1', run: 'echo hi', expect: { stdout: 'hi\n' } },
    cont: { host: 'h1', run: 'echo "it'+"'"+'s here"', expect: { contains: "it's" } },
    rx: { host: 'h1', run: 'echo 5', expect: { regex: '^[0-9]+$', status: 0 }, timeout: 3 },
    st: { host: 'h1', run: 'false', expect: { status: 1 } },
  };
  const f = build(d);
  assert.match(text(f, 'checks/exact.sh'), /if \[ "\$out" != 'hi' \]/);
  assert.match(text(f, 'checks/cont.sh'), /\*'it'\\''s'\*\)/);
  assert.match(text(f, 'checks/cont.sh'), /sh -c 'echo "it'\\''s here"'/);
  assert.match(text(f, 'checks/rx.sh'), /timeout \$\(\(3 \* LAB_TIMEOUT_SCALE\)\) sh -c 'echo 5'/);
  assert.match(text(f, 'checks/rx.sh'), /grep -Eq '\^\[0-9\]\+\$'/);
  assert.match(text(f, 'checks/st.sh'), /-ne 1 \]/);
  assert.match(text(f, 'checks/exact.sh'), /timeout \$\(\(10 \* LAB_TIMEOUT_SCALE\)\) /);
});

test('shq quotes safely', () => {
  assert.equal(shq("a'b"), "'a'\\''b'");
  assert.equal(shq('$(rm -rf /)'), "'$(rm -rf /)'");
});

test('hosts, resolver and search appear in per-host /etc/netns files', () => {
  const up = text(buildExample('dns-delegation'), 'up.sh');
  assert.match(up, /cat > \/etc\/netns\/client\/resolv\.conf <<'LAB_EOF'\n# generated by the scenario compiler\nsearch example\.test\nnameserver 10\.0\.1\.53\nLAB_EOF/);
  assert.match(up, /cat > \/etc\/netns\/resolver\/hosts <<'LAB_EOF'\n127\.0\.0\.1 localhost\n::1 localhost ip6-localhost\n10\.0\.1\.53 resolver\nLAB_EOF/);
});

test('hostname field sets the UTS hostname independently of the host key', () => {
  const d = base();
  d.hosts.h1.hostname = 'web-01';
  const up = text(build(d), 'up.sh');
  assert.match(up, /^hostname web-01$/m);
  assert.match(up, /ip netns add h1$/m);
});

test('static routes and default gateway', () => {
  const d = base();
  d.networks.b = { subnet: '10.0.1.0/24' };
  d.hosts.r = { networks: { a: '10.0.0.254', b: '10.0.1.254' }, forwarding: true };
  d.hosts.h1.gateway = '10.0.0.254';
  d.hosts.h2.routes = [{ to: '10.0.1.0/24', via: '10.0.0.254' }];
  const up = text(build(d), 'up.sh');
  assert.match(up, /ip -n h1 route add default via 10\.0\.0\.254/);
  assert.match(up, /ip -n h2 route add 10\.0\.1\.0\/24 via 10\.0\.0\.254/);
  assert.match(up, /ip netns exec r sysctl -qw net\.ipv4\.ip_forward=1/);
});

test('interface names never exceed 15 characters, even for very long host and network names', () => {
  const d = base();
  const longHost = 'a-very-long-host-name-for-test';
  const longNet = 'an-extremely-long-network-name';
  assert.ok(longHost.length <= 32 && longNet.length <= 32);
  d.networks = { [longNet]: { subnet: '10.0.0.0/24' } };
  d.hosts = {
    [longHost]: { networks: { [longNet]: '10.0.0.1' } },
    [longHost + '2']: { networks: { [longNet]: '10.0.0.2' } },
  };
  const files = build(d);
  const m = JSON.parse(text(files, 'manifest.json'));
  const names = [m.networks[0].bridge, ...m.hosts.flatMap((h) => h.interfaces.flatMap((i) => [i.veth, i.name]))];
  for (const n of names) assert.ok(n.length <= 15 && n.length > 0, `${n} (${n.length})`);
  assert.equal(new Set(names.filter((n) => n.startsWith('v-'))).size, 2, 'veth names are unique');
  // the namespace keeps the full readable host name
  assert.equal(m.hosts[0].namespace, longHost);
  const up = text(files, 'up.sh');
  assert.match(up, new RegExp(`ip netns add ${longHost}\\n`));
  // every `ip link add NAME` in the script is within the limit
  for (const mm of up.matchAll(/^ip link add (\S+)/gm)) assert.ok(mm[1].length <= 15, mm[1]);
});

test('ifName shortening is stable and distinguishes long names with a shared prefix', () => {
  assert.equal(ifName('br-', 'lan'), 'br-lan');
  assert.equal(ifName('v-', 'abcdefghij'), 'v-abcdefghij');
  const a = ifName('v-', 'router-with-a-long-name-0');
  const b = ifName('v-', 'router-with-a-long-name-1');
  assert.equal(a.length, 15);
  assert.notEqual(a, b);
  assert.equal(a, ifName('v-', 'router-with-a-long-name-0'));
});

test('name collisions are detected, not silently merged', () => {
  const r = new NameRegistry();
  r.claim('v-x', 'host a');
  r.claim('v-x', 'host a');
  assert.throws(() => r.claim('v-x', 'host b'), /collision/);
});

test('users: uids are assigned from 1000 and passwd entries are generated', () => {
  const d = base();
  d.hosts.h1.users = [{ name: 'al' }, { name: 'bo', uid: 1001 }, { name: 'cy' }];
  const up = text(build(d), 'up.sh');
  assert.match(up, /'al:x:1000:1000:al:\/home\/al:\/bin\/sh'/);
  assert.match(up, /'bo:x:1001:1001:bo:\/home\/bo:\/bin\/sh'/);
  assert.match(up, /'cy:x:1002:1002:cy:\/home\/cy:\/bin\/sh'/);
});

test('files outside any private directory are bound individually; content is written as an asset', () => {
  const d = base();
  d.hosts.h1.files = { '/etc/motd': { content: 'hello\n', mode: '0600' } };
  const f = build(d);
  assert.equal(f.get('assets/h1/etc/motd').content.toString(), 'hello\n');
  const up = text(f, 'up.sh');
  assert.match(up, /ensure_file \/etc\/motd/);
  assert.match(up, /mount -o bind \/run\/lab\/t\/h1\/fs\/etc\/motd \/etc\/motd/);
});

test('keys: generated at up.sh time with ssh-keygen; nothing secret in the build or in the repository', () => {
  const files = buildExample('ssh-jump');
  const up = text(files, 'up.sh');
  assert.match(up, /^ssh-keygen -q -t ed25519 -N '' -C 'alice@client' -f "\$STATE\/keys\/alice"$/m);
  assert.match(up, /^ssh-keygen -q -t ed25519 -N '' -C 'an unrelated key' -f "\$STATE\/keys\/mallory"$/m);
  // authorized_keys: created empty once, then one line appended per entry, in order
  const server = up.slice(up.indexOf('# ---- host server'));
  assert.match(server, /putkey \/dev\/null ".*\/home\/alice\/\.ssh\/authorized_keys" 0600 2000 2000\naddkey "\$STATE\/keys\/alice\.pub" ".*authorized_keys" 0600 2000 2000/);
  assert.match(server, /addkey "\$STATE\/keys\/mallory\.pub" ".*\/opt\/lab\/authorized_keys\.wrong" 0600 0 0/);
  for (const [path, { content }] of files) assert.doesNotMatch(content.toString(), /PRIVATE KEY/, path);
  assert.deepEqual(JSON.parse(text(files, 'manifest.json')).keys, [{ name: 'alice', type: 'ed25519' }, { name: 'mallory', type: 'ed25519' }]);
});

test('keys: rsa with bits', () => {
  const d = base();
  d.keys = { k: { type: 'rsa', bits: 4096 } };
  d.hosts.h1.keys = [{ key: 'k', private: '/root/k', public: '/root/k.pub' }];
  const up = text(build(d), 'up.sh');
  assert.match(up, /ssh-keygen -q -t rsa -b 4096 -N '' -C 'k@lab' -f "\$STATE\/keys\/k"/);
});

test('hosts get PID, IPC, UTS, mount and network namespaces, with tini as init', () => {
  const files = buildExample('routed-lan');
  const up = text(files, 'up.sh');
  assert.match(up, /setsid nsenter --net=\/run\/netns\/pc-a -- unshare --uts="\$STATE\/pc-a\.uts" --ipc="\$STATE\/pc-a\.ipc" --pid="\$STATE\/pc-a\.pid" --mount="\$STATE\/pc-a\.mnt" --fork --kill-child sh -c/);
  assert.match(up, /^mount -t proc proc \/proc$/m);
  assert.match(up, /^exec tini -- tail -f \/dev\/null$/m);
  assert.match(up, /^mount -t tmpfs -o size=8m,mode=1777 tmpfs \/tmp$/m);
  assert.match(up, /wait_for 'host pc-a init and \/proc' 10 host_ready in_pc_a/);
  const m = JSON.parse(text(files, 'manifest.json'));
  assert.match(m.hosts[0].enter.command, /^nsenter --net=\/run\/netns\/pc-a --uts=\S+ --ipc=\S+ --pid=\S+ --mount=\S+ --$/);
  const down = text(files, 'down.sh');
  assert.match(down, /kill_host pc-a pc-a/);
  assert.match(down, /umount "\$STATE\/pc-a\.pid"/);
});

test('readiness: up.sh and the fault scripts wait on specific conditions with a bounded timeout', () => {
  const r = buildExample('routed-lan');
  const up = text(r, 'up.sh');
  assert.match(up, /wait_for 'link eth1 of router' 10 link_ready router eth1 v-router-1/);
  assert.match(up, /^wait_for\(\) \{/m);
  assert.match(text(r, 'faults/cable-pulled.apply.sh'), /wait_for 'eth1 of router to lose carrier' 10 link_nocarrier router eth1/);
  assert.match(text(r, 'faults/cable-pulled.revert.sh'), /wait_for 'link eth1 of router' 10 link_ready router eth1 v-router-1/);
  const s = buildExample('ssh-jump');
  assert.match(text(s, 'faults/server-sshd-stopped.apply.sh'), /wait_gone 'service sshd on server to stop' 10 in_server sh -c/);
  assert.match(text(s, 'faults/server-sshd-stopped.revert.sh'), /wait_for 'service sshd on server' 10 in_server sh -c/);
  assert.match(text(s, 'up.sh'), /wait_for 'service sshd on jump' 10 in_jump sh -c 'kill -0 .* ss -ltn "sport = :22" \| grep -q LISTEN'/);
  assert.match(text(s, 'up.sh'), /timed out waiting for \$wf_desc/);
});

test('guest account collisions: checked in up.sh, an error unless replace_guest is set', () => {
  const d = base();
  d.hosts.h1.users = [{ name: 'daemon', uid: 7777 }, { name: 'x', uid: 7778, replace_guest: true }];
  const up = text(build(d), 'up.sh');
  assert.match(up, /^check_user_clash h1 daemon 7777 0$/m);
  assert.match(up, /^check_user_clash h1 x 7778 1$/m);
  assert.match(up, /collides with guest account\(s\)/);
  // the check runs before the host's passwd copy is made
  assert.ok(up.indexOf('check_user_clash h1 daemon') < up.indexOf('strip_users /etc/passwd'));
});

test('up.sh refuses to start over another scenario with the same names, before changing anything', () => {
  const up = text(buildExample('ssh-jump'), 'up.sh');
  assert.match(up, /if \[ -e \/run\/netns\/client \]; then echo "up\.sh: network namespace 'client' already exists/);
  assert.match(up, /if \[ -e \/sys\/class\/net\/br-lan \]/);
  assert.ok(up.indexOf("namespace 'client' already exists") < up.indexOf('mkdir -p "$STATE"'));
});

test('sshd generates only the requested host key types (default ed25519), never ssh-keygen -A', () => {
  const up = text(buildExample('ssh-jump'), 'up.sh');
  assert.doesNotMatch(up, /ssh-keygen -A/);
  assert.match(up, /in_server sh -c 'rm -f \/etc\/ssh\/ssh_host_\*\nhk=; for t in ed25519; do\n/);
  assert.match(up, /\$hk'\nwait_for 'service sshd on server'/);
  const d = base();
  d.hosts.h1.services = [{ name: 'sshd', vars: { host_key_types: ['ed25519', 'ecdsa'] } }];
  const f = build(d);
  assert.match(text(f, 'up.sh'), /for t in ed25519 ecdsa; do/);
  assert.deepEqual(JSON.parse(text(f, 'manifest.json')).hosts[0].services[0].vars, { host_key_types: ['ed25519', 'ecdsa'] });
});

test('LAB_TIMEOUT_SCALE: every script validates and exports it; every timeout is multiplied by it', () => {
  for (const ex of EXAMPLES) {
    const files = buildExample(ex);
    for (const [k, v] of files) {
      if (!k.endsWith('.sh')) continue;
      assert.match(v.content, /^LAB_TIMEOUT_SCALE=\$\{LAB_TIMEOUT_SCALE:-1\}$/m, k);
      assert.match(v.content, /^export LAB_TIMEOUT_SCALE$/m, k);
      assert.doesNotMatch(v.content, /\btimeout \d/, `${k}: bare timeout`);
    }
    const up = files.get('up.sh').content;
    assert.match(up, /wf_max=\$\(\( \$2 \* 10 \* LAB_TIMEOUT_SCALE \)\)/);
  }
  assert.match(text(buildExample('ssh-jump'), 'down.sh'), /\$\(\(50 \* LAB_TIMEOUT_SCALE\)\)/);
  assert.match(text(buildExample('ssh-jump'), 'checks/jump-login.sh'), /ConnectTimeout=\$\(\(5 \* LAB_TIMEOUT_SCALE\)\)/);
});

test('nsd starts with a small rrl-size and no remote control in front of the scenario config', () => {
  const up = text(buildExample('dns-delegation'), 'up.sh');
  assert.match(up, /rrl-size: 1000\\nremote-control:\\n    control-enable: no\\ninclude: "\/etc\/nsd\/nsd\.conf"/);
  assert.match(up, /nsd -c \/run\/nsd-lab\.conf/);
  const d = base();
  d.hosts.h1.services = [{ name: 'nsd', vars: { rrl_size: 50, control_enable: 'yes' } }];
  const f = build(d);
  assert.match(text(f, 'up.sh'), /rrl-size: 50\\nremote-control:\\n    control-enable: yes/);
});

test('cable-pulled revert clears failed neighbour entries on every host of the network', () => {
  const r = text(buildExample('routed-lan'), 'faults/cable-pulled.revert.sh');
  for (const [ns, ifc] of [['router', 'eth1'], ['pc-b', 'eth0']]) {
    assert.match(r, new RegExp(`ip -n ${ns} neigh flush dev ${ifc} nud failed\\nip -n ${ns} neigh flush dev ${ifc} nud incomplete`));
  }
  assert.doesNotMatch(r, /pc-a/);
  assert.ok(r.indexOf('link_ready router eth1') < r.indexOf('neigh flush'));
});
