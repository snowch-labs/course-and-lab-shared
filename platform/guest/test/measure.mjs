// Measurements for the guest spike. Not a test: prints and saves numbers.
//
//   node test/measure.mjs boot|commands|memory|snapshot|transfer|variant [args]
//
// Results go to <build dir>/measurements/<section>.json. All times are wall
// clock in Node on the build host (v86 JIT in V8), not a browser or a phone.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { brotliCompressSync, gzipSync, constants } from 'node:zlib';
import * as zlib from 'node:zlib';
import { resolve } from 'node:path';
import { cpus, loadavg } from 'node:os';
import { boot, buildDir, outDir, restore } from '../harness/machine.mjs';
import { LAYERS, loadFourHosts, SSH } from './lib.mjs';
import { Scenario } from '../harness/scenario.mjs';

const median = xs => [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)];
const round = x => Math.round(x);
const memInfo = async m => Object.fromEntries((await m.sh("awk '/^(MemTotal|MemAvailable|Shmem|Cached):/ {print $1 $2}' /proc/meminfo"))
  .trim().split('\n').map(l => { const [k, v] = l.split(':'); return [k, Number(v)]; }));

async function save(section, data) {
  const dir = resolve(buildDir, 'measurements');
  await mkdir(dir, { recursive: true });
  const file = resolve(dir, `${section}.json`);
  // Other work on the host slows the emulator: record how busy the host was.
  data.host = { cpus: cpus().length, model: cpus()[0]?.model, loadavg1At: loadavg()[0], processCpuMs: Math.round((process.cpuUsage().user + process.cpuUsage().system) / 1000), processWallMs: Math.round(performance.now()), node: process.version, at: new Date().toISOString() };
  await writeFile(file, JSON.stringify(data, null, 1) + '\n');
  console.log(JSON.stringify(data, null, 1));
  console.log(`saved ${file}`);
}

async function timed(fn) {
  const t0 = performance.now();
  const r = await fn();
  return [performance.now() - t0, r];
}

const sections = {
  /** Cold boots to a responding agent. */
  async boot(n = '3', memoryMB = '256', layers = 'base,dns') {
    const runs = [];
    for (let i = 0; i < Number(n); i++) {
      const m = await boot({ memoryMB: Number(memoryMB), layers: layers.split(',') });
      const kernel = (m.console.match(/\[\s*([\d.]+)\] .*\n(?![\s\S]*\[\s*[\d.]+\])/) ?? [])[1];
      runs.push({ bootMs: round(m.bootMs), diskBytesRead: m.diskBytesRead, lastKernelLogSeconds: Number(kernel), mem: await memInfo(m) });
      await m.destroy();
    }
    await save(`boot-${memoryMB}-${layers.replace(',', '+')}`, { memoryMB: Number(memoryMB), layers, out: outDir, runs, medianBootMs: median(runs.map(r => r.bootMs)) });
  },

  /** Typical command latencies on the four-host scenario. */
  async commands(memoryMB = '256') {
    const m = await boot({ memoryMB: Number(memoryMB), layers: LAYERS });
    const s = await loadFourHosts(m);
    const diskAfterBoot = m.diskBytesRead;
    const [upMs, up] = await timed(() => s.up());
    if (up.status !== 0) throw new Error(up.stderr);
    const out = { memoryMB: Number(memoryMB), bootMs: round(m.bootMs), upMs: round(upMs), diskBytesReadAfterBoot: diskAfterBoot, diskBytesReadAfterUp: m.diskBytesRead };
    const series = async (name, fn, n) => {
      const times = [];
      for (let i = 0; i < n; i++) {
        const r = await fn();
        if (r.status !== 0) throw new Error(`${name}: ${r.stdout}${r.stderr}`);
        times.push(r.ms);
      }
      out[name] = { firstMs: round(times[0]), medianMs: round(median(times.slice(1))), n };
    };
    await series('agent round trip (true, root namespace)', () => m.exec('true'), 10);
    await series('ip addr (client)', () => s.run('client', 'ip addr'), 10);
    await series('ping -c1 server-a (client)', () => s.run('client', 'ping -c 1 -W 2 10.0.2.10'), 10);
    await series('ssh alice@server-a true (client, as alice)', () => s.run('client', `${SSH} alice@server-a true`, { user: 'alice' }), 6);
    await series('dig +short www.example.test (client)', () => s.run('client', 'dig +short www.example.test'), 10);
    await series('drill www.example.test (client)', () => s.run('client', 'drill @10.0.2.20 www.example.test'), 10);
    await series('scenario check ssh-server-a', () => s.check('ssh-server-a'), 4);
    const g = await s.run('client', `exec 2>&1; time ip addr >/dev/null; time dig +short www.example.test >/dev/null; time su -s /bin/sh -c "${SSH} alice@server-a true" alice`);
    out.inGuestTime = g.stdout.trim().replace(/\n+/g, ' | ');
    out.diskBytesReadAfterCommands = m.diskBytesRead;
    out.mem = await memInfo(m);
    const [downMs] = await timed(() => s.down());
    out.downMs = round(downMs);
    await m.destroy();
    await save(`commands-${memoryMB}`, out);
  },

  /** Does the four-host scenario (or another) come up and pass its checks at this memory size? */
  async memory(memoryMB, scenario = 'four-hosts') {
    const out = { memoryMB: Number(memoryMB), scenario };
    let m;
    try {
      m = await boot({ memoryMB: Number(memoryMB), layers: LAYERS, timeoutMs: 600000 });
      out.bootMs = round(m.bootMs);
      const s = scenario === 'four-hosts' ? await loadFourHosts(m) : await Scenario.load(m, scenario);
      const up = await s.up();
      out.upStatus = up.status;
      out.upMs = round(up.ms);
      if (up.status !== 0) out.upError = (up.stdout + up.stderr).slice(-500);
      out.checks = {};
      for (const c of s.manifest.checks) {
        let r = await s.check(c.name);
        if (r.status !== 0) r = await s.check(c.name);   // one retry for a cold first run
        out.checks[c.name] = { status: r.status, ms: round(r.ms) };
      }
      out.pass = up.status === 0 && Object.values(out.checks).every(c => c.status === 0);
      out.mem = await memInfo(m);
    } catch (error) {
      out.pass = false;
      out.error = error.message.slice(0, 800);
    }
    await m?.destroy();
    await save(`memory-${scenario}-${memoryMB}`, out);
  },

  /** Save/restore of the four-host scenario. */
  async snapshot(memoryMB = '256', n = '3') {
    const m = await boot({ memoryMB: Number(memoryMB), layers: LAYERS });
    const s = await loadFourHosts(m);
    const up = await s.up();
    if (up.status !== 0) throw new Error(up.stderr);
    for (const c of s.manifest.checks) await s.check(c.name);   // warm caches before saving
    const [saveMs, state] = await timed(() => m.save());
    await m.destroy();
    const buf = Buffer.from(state);
    const out = { memoryMB: Number(memoryMB), saveMs: round(saveMs), stateBytes: buf.length };
    out.gzip6Bytes = gzipSync(buf, { level: 6 }).length;
    out.brotli5Bytes = brotliCompressSync(buf, { params: { [constants.BROTLI_PARAM_QUALITY]: 5 } }).length;
    if (zlib.zstdCompressSync) out.zstd3Bytes = zlib.zstdCompressSync(buf).length;
    await writeFile(resolve(buildDir, `four-hosts-${memoryMB}.state`), buf);
    out.restores = [];
    for (let i = 0; i < Number(n); i++) {
      const r = await restore(state, { memoryMB: Number(memoryMB), layers: LAYERS });
      const s2 = new Scenario(r, s.name, s.guestDir, s.manifest);
      const [firstCheckMs, c] = await timed(() => s2.check('ping-server-a'));
      const [sshMs, c2] = await timed(() => s2.check('ssh-server-a'));
      out.restores.push({ restoreToAgentMs: round(r.restoreMs), constructMs: round(r.constructMs), pingCheckMs: round(firstCheckMs),
        pingStatus: c.status, sshCheckMs: round(sshMs), sshStatus: c2.status, diskBytesRead: r.diskBytesRead });
      await r.destroy();
    }
    await save(`snapshot-${memoryMB}`, out);
  },

  /** Moving bytes in and out: agent channel (serial) versus virtio 9p. */
  async transfer(sizeKiB = '1024') {
    const size = Number(sizeKiB) * 1024;
    const m = await boot({ memoryMB: 256, layers: ['base'], filesystem: true });
    const out = { bytes: size };
    const [downMs, down] = await timed(() => m.exec(`head -c ${size} /dev/urandom`, { raw: true, timeout: 600 }));
    out.agentGuestToHostKiBps = round(down.stdout.length / 1024 / (downMs / 1000));
    const data = Buffer.from(crypto.getRandomValues(new Uint8Array(Math.min(size, 65536))));
    const payload = Buffer.concat(Array(Math.ceil(size / data.length)).fill(data)).subarray(0, size);
    const [upMs, upR] = await timed(() => m.exec('wc -c', { stdin: payload, timeout: 600 }));
    out.agentHostToGuestKiBps = round(size / 1024 / (upMs / 1000));
    out.agentUploadOk = Number(upR.stdout.trim()) === size;
    out.ninepMounted = (await m.exec('mountpoint -q /mnt/host')).status === 0;
    if (out.ninepMounted) {
      const [w9] = await timed(() => m.emulator.create_file('/in.bin', payload));
      const [r9, sum] = await timed(() => m.sh('md5sum /mnt/host/in.bin | cut -d" " -f1'));
      const { createHash } = await import('node:crypto');
      out.ninepHostToGuestOk = sum.trim() === createHash('md5').update(payload).digest('hex');
      out.ninepHostToGuestKiBps = round(size / 1024 / ((w9 + r9) / 1000));
      await m.sh(`head -c ${size} /dev/urandom > /mnt/host/out.bin; sync`);
      const [g9, back] = await timed(() => m.emulator.read_file('/out.bin'));
      out.ninepGuestToHostReadMs = round(g9);
      out.ninepGuestToHostBytes = back.length;
    }
    await m.destroy();
    await save(`transfer-${sizeKiB}`, out);
  },

  /** Cold costs for an image variant (set PLATFORM_GUEST_OUT to its out directory). */
  async variant(label) {
    const manifest = JSON.parse(await readFile(resolve(outDir, 'manifest.json'), 'utf8'));
    const m = await boot({ memoryMB: 256, layers: LAYERS });
    const out = { label, compression: manifest.compression, sizes: Object.fromEntries(manifest.layers.map(l => [l.file, l.bytes])), bootMs: round(m.bootMs) };
    const s = await loadFourHosts(m);
    const up = await s.up();
    out.upMs = round(up.ms);
    for (const [name, host, cmd] of [['dig', 'client', 'dig +short www.example.test'], ['ip addr', 'client', 'ip addr'],
      ['ssh', 'client', `su -s /bin/sh -c '${SSH} alice@server-a true' alice`]]) {
      const first = await s.run(host, cmd);
      const second = await s.run(host, cmd);
      out[`${name} first/second ms`] = [round(first.ms), round(second.ms)];
    }
    out.diskBytesRead = m.diskBytesRead;
    await m.destroy();
    await save(`variant-${label}`, out);
  },
};

// amd64 on v64: the lesson-page model (one machine per page, restored from a snapshot).
const AMD64 = { target: 'v64-amd64', layers: ['base', 'gpu-infra'], filesystem: true };
const rssMiB = () => round(process.memoryUsage().rss / 1048576);

async function startSlurm(m) {
  const fixture = name => readFile(new URL(`./fixtures/slurm/${name}`, import.meta.url));
  await m.writeFile('/etc/slurm/slurm.conf', await fixture('slurm.conf'));
  await m.writeFile('/etc/slurm/cgroup.conf', await fixture('cgroup.conf'));
  await m.writeFile('/tmp/slurm-start.sh', await fixture('start.sh'));
  await m.sh('sh /tmp/slurm-start.sh', { timeout: 300 });
  await m.sh('i=0; until sinfo -h -o %T | grep -qx idle; do i=$((i+1)); [ $i -lt 60 ] || exit 1; sleep 1; done', { timeout: 120 });
}

Object.assign(sections, {
  /** Cold boot, then the lesson snapshot (Slurm up, tools run once), saved to <build>/amd64-<mem>.state. */
  async amd64(memoryMB = '512') {
    const mem = Number(memoryMB);
    const out = { target: 'v64-amd64', memoryMB: mem, rssBeforeMiB: rssMiB() };
    const [bootMs, m] = await timed(() => boot({ ...AMD64, memoryMB: mem, timeoutMs: 900000 }));
    out.coldBootMs = round(bootMs);
    out.rssAfterBootMiB = rssMiB();
    out.guestMem = await memInfo(m);
    const [slurmMs] = await timed(() => startSlurm(m));
    out.slurmUpMs = round(slurmMs);
    for (const c of ['lscpu', 'numactl -H', 'lstopo-no-graphics', 'lspci -tv', 'sinfo']) {
      const first = await m.exec(c); const second = await m.exec(c);
      if (first.status !== 0) throw new Error(`${c}: ${first.stderr}`);
      out[`${c} first/second ms`] = [round(first.ms), round(second.ms)];
    }
    out.guestMemLessonReady = await memInfo(m);
    out.rssLessonReadyMiB = rssMiB();
    const [saveMs, state] = await timed(() => m.save());
    await m.destroy();
    const buf = Buffer.from(state);
    Object.assign(out, { saveMs: round(saveMs), stateBytes: buf.length,
      stateBrotli9Bytes: brotliCompressSync(buf, { params: { [constants.BROTLI_PARAM_QUALITY]: 9 } }).length,
      stateGzip9Bytes: gzipSync(buf, { level: 9 }).length });
    await writeFile(resolve(buildDir, `amd64-${mem}.state`), buf);
    await save(`amd64-${mem}`, out);
  },

  /** In a fresh process: restore <build>/amd64-<mem>.state, time to the first command, Node RSS. */
  async amd64restore(memoryMB = '512', label = '1') {
    const mem = Number(memoryMB);
    const out = { target: 'v64-amd64', memoryMB: mem, rssBeforeMiB: rssMiB() };
    const t0 = performance.now();
    const file = await readFile(resolve(buildDir, `amd64-${mem}.state`));
    out.readStateMs = round(performance.now() - t0);
    const m = await restore(file.buffer.slice(file.byteOffset, file.byteOffset + file.length), { ...AMD64, memoryMB: mem });
    const first = await m.exec('true');
    out.restoreToAgentMs = round(m.restoreMs);
    out.restoreToFirstCommandMs = round(performance.now() - t0);
    out.firstCommandMs = round(first.ms);
    out.rssAfterRestoreMiB = rssMiB();
    for (const c of ['lscpu', 'sinfo', 'srun -N1 hostname']) {
      const r = await m.exec(c, { timeout: 120 });
      if (r.status !== 0) throw new Error(`${c}: ${r.stderr}`);
      out[`${c} ms`] = round(r.ms);
    }
    out.rssAfterCommandsMiB = rssMiB();
    await m.destroy();
    await save(`amd64restore-${mem}-${label}`, out);
  },

  /** What a lesson page downloads for the amd64 target: guest files and the emulator files loaded. */
  async downloads() {
    const { TARGETS } = await import('../harness/machine.mjs');
    const t = TARGETS['v64-amd64'];
    const files = [...['linux.bin', 'boot.cpio', 'base.sqfs', 'gpu-infra.sqfs'].map(f => resolve(t.out, f)),
      ...['libv86.mjs', 'v86.wasm', 'v86-bochs-vga.js', 'v86-ne2k.js', 'v86-sb16.js'].map(f => resolve(t.emulator, f)),
      resolve(t.emulator, '../bios/seabios.bin'), resolve(t.emulator, '../bios/vgabios.bin')];
    const out = { files: {} };
    for (const f of files) {
      const b = await readFile(f);
      out.files[f] = { bytes: b.length, gzip9: gzipSync(b, { level: 9 }).length,
        brotli11: brotliCompressSync(b, { params: { [constants.BROTLI_PARAM_QUALITY]: 11, [constants.BROTLI_PARAM_LGWIN]: 24 } }).length };
    }
    await save('downloads-amd64', out);
  },
});

const [section, ...args] = process.argv.slice(2);
if (!sections[section]) {
  console.error(`usage: node test/measure.mjs ${Object.keys(sections).join('|')} [args]`);
  process.exit(2);
}
await sections[section](...args);
process.exit(0);
