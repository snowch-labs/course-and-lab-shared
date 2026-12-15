// The guest provides what the scenario compiler requires
// (platform/scenario/README.md, "Requirements on the guest image").
// Each assertion runs the real program or kernel feature in the guest.
import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { boot } from '../harness/machine.mjs';
import { LAYERS } from './lib.mjs';

let m;
before(async () => { m = await boot({ layers: LAYERS }); }, { timeout: 600000 });
after(async () => { await m?.destroy(); });

const sh = script => m.sh(script);
// Version banners go to stdout or stderr depending on the program.
const both = async script => { const r = await m.exec(script); return r.stdout + r.stderr; };
const notBusybox = async cmd => {
  const target = (await sh(`readlink -f "$(command -v ${cmd})"`)).trim();
  assert.doesNotMatch(target, /busybox/, `${cmd} -> ${target}`);
  return target;
};

test('full iproute2, not BusyBox applets', async () => {
  for (const cmd of ['ip', 'tc', 'bridge', 'ss']) await notBusybox(cmd);
  assert.match(await sh('ip -V'), /iproute2-6\.1\.0/);
});

test('util-linux 2.38 or later: unshare --kill-child, nsenter, setsid, mount, umount, su', async () => {
  for (const cmd of ['unshare', 'nsenter', 'setsid', 'mount', 'umount', 'su']) await notBusybox(cmd);
  const [, major, minor] = (await sh('unshare --version')).match(/util-linux (\d+)\.(\d+)/);
  assert.ok(Number(major) > 2 || Number(minor) >= 38, `util-linux ${major}.${minor}`);
  assert.match(await sh('unshare --help'), /--kill-child/);
});

test('su works through PAM', async () => {
  assert.equal((await sh("su -s /bin/sh -c 'id -un' nobody")).trim(), 'nobody');
  assert.match(await sh('cat /etc/pam.d/su'), /common-auth/);
});

test('tini, OpenSSH, nft, nsd, unbound, dig are the Debian programs', async () => {
  assert.match(await both('tini --version'), /tini version 0\.19/);
  assert.match(await both('ssh -V'), /OpenSSH_9\.2p1 Debian/);
  for (const cmd of ['sshd', 'ssh-keygen']) await notBusybox(cmd);
  assert.match(await sh('nft --version'), /nftables v1\.0\.6/);
  assert.match(await both('nsd -v'), /NSD version 4\./);
  assert.match(await both('unbound -V'), /Version 1\.17/);
  assert.match(await both('dig -v'), /DiG 9\.18/);
  assert.match(await sh('ls /usr/sbin/nsd /usr/sbin/unbound /usr/sbin/sshd /usr/sbin/nft /usr/bin/tini'), /tini/);
});

test('sleep accepts fractions', async () => {
  const t0 = performance.now();
  await sh('sleep 0.1; sleep 0.1; sleep 0.1');
  assert.ok(performance.now() - t0 >= 300);
});

test('kernel: net, UTS, IPC, PID and mount namespaces with tini as PID 1 and own /proc', async () => {
  const out = await sh(`unshare --net --uts --ipc --pid --mount --fork --kill-child --mount-proc sh -c 'hostname inner; hostname; echo $$; ls /proc | grep -c "^[0-9]"; ip -o link | wc -l'`);
  const [host, pid, procs, links] = out.trim().split('\n');
  assert.equal(host, 'inner');
  assert.equal(pid, '1');
  assert.ok(Number(procs) <= 3, `${procs} processes visible`);
  assert.equal(links, '1');                          // only lo
  assert.equal((await sh('hostname')).trim(), 'lab');
  const tini = await sh(`unshare --pid --mount --fork --kill-child --mount-proc tini -s -- sh -c 'cat /proc/1/comm'`);
  assert.equal(tini.trim(), 'tini');
});

test('kernel: veth, bridge, tmpfs, sysfs, nftables and netem', async () => {
  await sh(`set -e
    ip netns add rq1
    ip link add rqbr type bridge
    ip link add rqa type veth peer name rqb
    ip link set rqa master rqbr
    ip link set rqb netns rq1
    tc qdisc add dev rqa root netem delay 50ms
    tc qdisc show dev rqa | grep -q netem
    nft add table inet rqt
    nft add chain inet rqt c '{ type filter hook input priority 0; }'
    nft add rule inet rqt c tcp dport 22 counter drop
    mkdir -p /tmp/rqm && mount -t tmpfs none /tmp/rqm && umount /tmp/rqm
    ip netns exec rq1 sh -c 'mount -t sysfs none /mnt && ls /mnt/class/net | grep -q rqb; umount /mnt'
    nft delete table inet rqt
    ip link del rqa; ip link del rqbr; ip netns del rq1`);
  const mods = await sh('cut -d" " -f1 /proc/modules | sort | tr "\\n" " "');
  for (const mod of ['veth', 'bridge', 'sch_netem', 'nf_tables']) assert.match(mods, new RegExp(`\\b${mod}\\b`));
});
