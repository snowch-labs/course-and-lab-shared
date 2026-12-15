// amd64 guest on the patched v64 emulator, as the GPU Infrastructure lab's
// machine: 2 sockets x 4 cores, 2 NUMA nodes, a PCIe switch with GPUs.
// The real tools run in the guest and their output is parsed; then 9p, a
// single-node Slurm, and a snapshot restored into a fresh emulator.
//
// Skipped when the amd64 image or the v64 copy is missing (build with
// `python3 build.py --lock packages.amd64.lock.json --out .../out-amd64` and
// `python3 v64-import.py`).
import assert from 'node:assert/strict';
import { createHash, randomBytes } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { after, before, describe, test } from 'node:test';
import { boot, restore, TARGETS } from '../harness/machine.mjs';

const TARGET = 'v64-amd64';
const MEMORY_MB = Number(process.env.GUEST_MEMORY_MB ?? 512);
const CONFIG = { target: TARGET, layers: ['base', 'gpu-infra'], memoryMB: MEMORY_MB, filesystem: true };
const SLURM = new URL('./fixtures/slurm/', import.meta.url);
const missing = [resolve(TARGETS[TARGET].out, 'gpu-infra.sqfs'), resolve(TARGETS[TARGET].emulator, 'libv86.mjs')].filter(p => !existsSync(p));

const sha = data => createHash('sha256').update(data).digest('hex');

/** Minimal parser for lstopo's XML: nested <object type=...> elements with attributes and info children. */
function parseTopology(xml) {
  const root = { type: 'root', children: [] };
  const stack = [root];
  for (const [, close, name, attrs, selfClose] of xml.matchAll(/<(\/?)(object|info)\b([^>]*?)(\/?)>/g)) {
    if (close) { if (name === 'object') stack.pop(); continue; }
    const a = Object.fromEntries([...attrs.matchAll(/(\w+)="([^"]*)"/g)].map(m => [m[1], m[2]]));
    if (name === 'info') { (stack.at(-1).info ??= {})[a.name] = a.value; continue; }
    const node = { ...a, children: [] };
    stack.at(-1).children.push(node);
    if (!selfClose) stack.push(node);
  }
  return root.children[0];
}
const walk = (node, fn, path = []) => { fn(node, path); for (const c of node.children) walk(c, fn, [...path, node]); };

describe('amd64 guest on v64 (GPU server)', { skip: missing.length ? `missing ${missing.join(', ')}` : false }, () => {
  let m;
  const facts = {};
  before(async () => {
    m = await boot({ ...CONFIG, timeoutMs: 900000 });
    facts.bootMs = Math.round(m.bootMs);
  }, { timeout: 1200000 });
  after(async () => {
    console.log(JSON.stringify({ amd64: facts }, null, 1));
    await m?.destroy();
  });

  test('agent: stdout, stderr and status apart; readFile/writeFile round trip', async () => {
    const r = await m.exec('echo out; echo err >&2; exit 3');
    assert.deepEqual([r.stdout, r.stderr, r.status], ['out\n', 'err\n', 3]);
    const data = randomBytes(100 * 1024);
    await m.writeFile('/tmp/blob', data);
    assert.equal((await m.sh('sha256sum /tmp/blob')).split(' ')[0], sha(data));
    assert.equal(sha(await m.readFile('/tmp/blob')), sha(data));
    assert.equal((await m.sh('uname -m')).trim(), 'x86_64');
    assert.equal((await m.sh('cat /run/lab/layers')).trim(), '/layers/01-gpu-infra:/layers/00-base');
  });

  test('lscpu: 2 sockets x 4 cores, 8 CPUs, 2 NUMA nodes', async () => {
    // util-linux 2.38's lscpu -J nests fields (children); flatten them.
    const flat = list => list.flatMap(f => [[f.field.replace(/:$/, ''), f.data], ...flat(f.children ?? [])]);
    const fields = Object.fromEntries(flat(JSON.parse(await m.sh('lscpu -J')).lscpu));
    assert.equal(fields['Architecture'], 'x86_64');
    assert.equal(fields['CPU(s)'], '8');
    assert.equal(fields['Socket(s)'], '2');
    assert.equal(fields['Core(s) per socket'], '4');
    assert.equal(fields['Thread(s) per core'], '1');
    assert.equal(fields['NUMA node(s)'], '2');
    assert.equal(fields['NUMA node0 CPU(s)'], '0-3');
    assert.equal(fields['NUMA node1 CPU(s)'], '4-7');
    const sockets = (await m.sh('lscpu -p=CPU,CORE,SOCKET,NODE | grep -v "^#"')).trim().split('\n').map(l => l.split(',').map(Number));
    assert.deepEqual(sockets.map(([cpu, , socket, node]) => [cpu, socket, node]),
      [0, 1, 2, 3, 4, 5, 6, 7].map(cpu => [cpu, cpu < 4 ? 0 : 1, cpu < 4 ? 0 : 1]));
  });

  test('numactl -H: 2 nodes, their CPUs, memory and SLIT distances', async () => {
    const out = await m.sh('numactl -H');
    assert.match(out, /^available: 2 nodes \(0-1\)$/m);
    assert.match(out, /^node 0 cpus: 0 1 2 3$/m);
    assert.match(out, /^node 1 cpus: 4 5 6 7$/m);
    const sizes = [...out.matchAll(/^node (\d) size: (\d+) MB$/gm)].map(x => Number(x[2]));
    assert.equal(sizes.length, 2);
    for (const s of sizes) assert.ok(s > MEMORY_MB / 4 && s <= MEMORY_MB / 2, `node size ${s} MB`);
    const matrix = out.split('node distances:')[1].trim().split('\n').slice(1).map(l => l.trim().split(/\s+/).slice(1).map(Number));
    assert.deepEqual(matrix, [[10, 21], [21, 10]]);
    facts.numaNodeMB = sizes;
  });

  test('lstopo: 2 packages, each with a NUMA node and 4 cores; 3 GPUs (10de, class 0302), 2 behind a switch', async () => {
    const top = parseTopology(await m.sh('lstopo-no-graphics --of xml'));
    const count = {};
    walk(top, n => { count[n.type] = (count[n.type] ?? 0) + 1; });
    assert.equal(count.Package, 2);
    assert.equal(count.NUMANode, 2);
    assert.equal(count.Core, 8);
    assert.equal(count.PU, 8);
    walk(top, (n, path) => {
      if (n.type === 'Package') {
        let cores = 0, numa = 0;
        walk(n, c => { if (c.type === 'Core') cores++; if (c.type === 'NUMANode') numa++; });
        assert.deepEqual([cores, numa], [4, 1]);
      }
    });
    const gpus = [];
    walk(top, (n, path) => {
      if (n.type === 'PCIDev' && n.pci_type?.startsWith('0302 [10de:20b0]')) {
        gpus.push({ busid: n.pci_busid, bridgesAbove: path.filter(p => p.type === 'Bridge' && p.bridge_type !== '0-1').length });
      }
    });
    assert.equal(gpus.length, 3, JSON.stringify(gpus));
    // root port -> switch upstream -> switch downstream -> GPU, and root port -> GPU
    assert.deepEqual(gpus.map(g => g.bridgesAbove).sort(), [1, 3, 3]);
    facts.lstopoGpus = gpus;
  });

  test('lspci -nn and -tv: PLX switch with two downstream ports, three A100s', async () => {
    const nn = (await m.sh('lspci -nn')).trim().split('\n');
    const gpus = nn.filter(l => /3D controller \[0302\]: NVIDIA .* \[10de:20b0\]/.test(l));
    assert.equal(gpus.length, 3);
    assert.equal(nn.filter(l => /PCI bridge \[0604\]: PLX Technology.*\[10b5:8747\]/.test(l)).length, 3);  // upstream + 2 downstream
    assert.equal(nn.filter(l => /PCI bridge \[0604\]: Intel.*PCI Express Port/.test(l)).length, 2);
    const tree = await m.sh('lspci -tv');
    const rootPorts = tree.split('\n').filter(l => /[+\\]-1c\.\d/.test(l));
    assert.equal(rootPorts.length, 2, tree);
    // Port 1c.0 carries the switch (two GPUs on the next line); 1c.1 one GPU directly.
    assert.match(tree, /1c\.0-\[01-04\]----00\.0-\[02-04\]--\+-00\.0-\[03\]----00\.0  NVIDIA Corporation GA100/);
    assert.match(tree, /\\-01\.0-\[04\]----00\.0  NVIDIA Corporation GA100/);
    assert.match(tree, /1c\.1-\[05\]----00\.0  NVIDIA Corporation GA100/);
    // Kernel's view of the same tree.
    assert.equal((await m.sh('readlink -f /sys/bus/pci/devices/0000:04:00.0')).trim(),
      '/sys/devices/pci0000:00/0000:00:1c.0/0000:01:00.0/0000:02:01.0/0000:04:00.0');
    // Known limit of this emulator build (one host bridge): recorded, not asserted.
    facts.gpuNumaNode = (await m.sh('cat /sys/bus/pci/devices/0000:0[345]:00.0/numa_node')).trim().split('\n');
  });

  test('virtio 9p: host -> guest and guest -> host', async () => {
    assert.equal((await m.exec('mountpoint -q /mnt/host')).status, 0);
    const data = randomBytes(256 * 1024);
    await m.emulator.create_file('/in.bin', data);
    assert.equal((await m.sh('sha256sum /mnt/host/in.bin')).split(' ')[0], sha(data));
    await m.sh('head -c 65536 /dev/urandom > /mnt/host/out.bin; sha256sum /mnt/host/out.bin > /tmp/out.sum; sync');
    const back = await m.emulator.read_file('/out.bin');
    assert.equal(sha(back), (await m.sh('cut -d" " -f1 /tmp/out.sum')).trim());
  });

  test('Slurm: munged, slurmctld, slurmd up; a batch job completes', async () => {
    await m.writeFile('/etc/slurm/slurm.conf', readFileSync(new URL('slurm.conf', SLURM)));
    await m.writeFile('/etc/slurm/cgroup.conf', readFileSync(new URL('cgroup.conf', SLURM)));
    await m.writeFile('/tmp/slurm-start.sh', readFileSync(new URL('start.sh', SLURM)));
    const t0 = performance.now();
    await m.sh('sh /tmp/slurm-start.sh', { timeout: 300 });
    for (const daemon of ['munged', 'slurmctld', 'slurmd']) await m.sh(`pidof ${daemon}`);
    await m.sh('i=0; until sinfo -h -o %T | grep -qx idle; do i=$((i+1)); [ $i -lt 60 ] || exit 1; sleep 1; done', { timeout: 120 });
    facts.slurmUpMs = Math.round(performance.now() - t0);
    assert.equal((await m.sh('munge -n | unmunge | grep STATUS')).trim().replace(/\s+/g, ' '), 'STATUS: Success (0)');
    assert.equal((await m.sh('sinfo -h -o "%P %a %D %T %N %c %z"')).trim(), 'debug* up 1 idle lab 8 2:4:1');
    const id = (await m.sh('cd /tmp && sbatch --parsable -o /tmp/job-%j.out --wrap "hostname; nproc; echo done"')).trim();
    const t1 = performance.now();
    await m.sh(`i=0; until scontrol show job ${id} | grep -q JobState=COMPLETED; do i=$((i+1)); [ $i -lt 120 ] || { scontrol show job ${id}; exit 1; }; sleep 1; done`, { timeout: 200 });
    facts.slurmJobMs = Math.round(performance.now() - t1);
    assert.equal(await m.sh(`cat /tmp/job-${id}.out`), 'lab\n8\ndone\n');
    assert.match(await m.sh(`scontrol show job ${id}`), /ExitCode=0:0/);
  });

  test('snapshot: save, restore into a fresh emulator; tools, Slurm and a new job still work', async () => {
    const t0 = performance.now();
    const state = await m.save();
    facts.saveMs = Math.round(performance.now() - t0);
    facts.stateBytes = state.byteLength;
    await m.destroy();
    m = await restore(state, CONFIG);
    facts.restoreToAgentMs = Math.round(m.restoreMs);
    assert.equal((await m.sh('lscpu -J | grep -c "Socket(s)"')).trim(), '1');
    assert.match(await m.sh('numactl -H'), /available: 2 nodes/);
    assert.equal((await m.sh('lspci -n | grep -c "0302: 10de:20b0"')).trim(), '3');
    assert.equal((await m.sh('sinfo -h -o %T')).trim(), 'idle');
    const id = (await m.sh('cd /tmp && sbatch --parsable -o /tmp/job-%j.out --wrap "echo after-restore"')).trim();
    await m.sh(`i=0; until scontrol show job ${id} | grep -q JobState=COMPLETED; do i=$((i+1)); [ $i -lt 120 ] || { scontrol show job ${id}; exit 1; }; sleep 1; done`, { timeout: 200 });
    assert.equal(await m.sh(`cat /tmp/job-${id}.out`), 'after-restore\n');
  });
});
