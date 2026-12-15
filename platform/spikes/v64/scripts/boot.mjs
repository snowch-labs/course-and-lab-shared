#!/usr/bin/env node
// Boot the spike guest (Ubuntu 6.8 kernel + initramfs with util-linux,
// numactl, hwloc, pciutils) headlessly on v64's release build in Node, run
// the topology tools, measure, snapshot, restore into a fresh instance and
// run the tools again.
//
//   node scripts/boot.mjs --cores 4 [--machine q35] [--root-ports 2]
//        [--mem 512] [--topology file.json] [--out results/x.json]
//        [--no-snapshot] [--repeat 1] [--parallel] [--extra 'opts json']
//
// --topology passes settings.topology (only understood by the patched build,
// see patches/). --extra merges arbitrary V86 options (JSON).
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import os from "node:os";
import { setTimeout as delay } from "node:timers/promises";

const HERE = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const args = process.argv.slice(2);
const opt = (name, fallback) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : fallback; };
const flag = name => args.includes(name);
const SRC = path.resolve(opt("--src", HERE + "/src"));
const cores = Number(opt("--cores", 1));
const machine = opt("--machine", "i440fx");
const root_ports = Number(opt("--root-ports", 0));
const mem_mib = Number(opt("--mem", 512));
const out = opt("--out", null);
const topology = opt("--topology", null);
const extra = JSON.parse(opt("--extra", "{}"));
const cmdline = opt("--cmdline", "console=ttyS0,115200 quiet" + (flag("--disk-root") ? " root=/dev/sda rw rootwait init=/init" : ""));

const COMMANDS = (opt("--commands", null) ? JSON.parse(fs.readFileSync(opt("--commands"), "utf8")) : [
    "uname -a",
    "lscpu",
    "nproc",
    "numactl -H",
    "lstopo",
    "lspci -tv",
    "lspci -nn",
    "dmesg | grep -i -E 'numa|srat|acpi|smp|apic'",
    "ls /sys/devices/system/node/",
]);

const { V86 } = await import(SRC + "/build/libv86.mjs");

function options(initial_state)
{
    return {
        graphics_adapter: "bochs_vga",
        wasm_path: SRC + (flag("--parallel") ? "/build/v86-parallel.wasm" : "/build/v86.wasm"),
        bios: { url: SRC + "/bios/seabios.bin" },
        vga_bios: { url: SRC + "/bios/vgabios.bin" },
        bzimage: { url: HERE + "/images/vmlinuz-6.8.0-155-generic" },
        ...(flag("--disk-root") ?
            { hda: { buffer: (b => b.buffer.slice(b.byteOffset, b.byteOffset + b.length))(fs.readFileSync(HERE + "/images/rootfs.ext4")) } } :
            { initrd: { url: HERE + "/images/initrd.img" } }),
        cmdline,
        memory_size: mem_mib << 20,
        cpu_type: "x86_64",
        cpu_cores: cores,
        acpi: true,
        experimental_smp_jit: true,
        ...(machine !== "i440fx" ? { machine_type: machine } : {}),
        ...(root_ports ? { pcie_root_ports: root_ports } : {}),
        ...(topology ? { topology: JSON.parse(fs.readFileSync(topology, "utf8")) } : {}),
        ...(flag("--parallel") ? { parallel: "auto", parallel_wasm_path: SRC + "/build/v86-parallel.wasm",
            vcpu_worker_url: SRC + "/build/vcpu-worker.js" } : {}),
        ...(initial_state ? { initial_state: { buffer: initial_state } } : {}),
        log_level: 0,
        autostart: true,
        ...extra,
    };
}

function attach(emulator)
{
    const io = { text: "" };
    const log = opt("--serial-log", null);
    emulator.add_listener("serial0-output-byte", byte => {
        io.text += String.fromCharCode(byte);
        if(log) fs.appendFileSync(log, String.fromCharCode(byte), "latin1");
    });
    io.wait = async (pattern, timeout_ms, from = 0) => {
        const deadline = performance.now() + timeout_ms;
        while(performance.now() < deadline)
        {
            const m = io.text.slice(from).match(pattern);
            if(m) return { index: from + m.index, match: m };
            if(/Kernel panic/.test(io.text)) throw new Error("guest kernel panic:\n" + io.text.slice(-3000));
            await delay(5);
        }
        throw new Error("timeout waiting for " + pattern + "; last output:\n" + io.text.slice(-2000));
    };
    let counter = 0;
    io.run = async (command, timeout_ms = 600000) => {
        const k = counter++;
        const start = io.text.length;
        const t0 = performance.now();
        // start and end markers are split in the typed text, so the echo of
        // the command line (which ash's line editing may wrap) never matches
        emulator.serial0_send(`echo "@@ST""ART${k}@@"; ${command} 2>&1; echo "@@DO""NE${k}@@ rc=$?"\n`);
        const begin = await io.wait(new RegExp(`\\n@@START${k}@@\\r?\\n`), timeout_ms, start);
        const done = await io.wait(new RegExp(`@@DONE${k}@@ rc=(\\d+)`), timeout_ms, begin.index);
        const ms = performance.now() - t0;
        await io.wait(/GUEST# (?:\x1b\[6n)?$/, 10000, done.index);
        // (busybox ash's line editing adds escape sequences: cursor queries, redraws)
        const body = io.text.slice(begin.index + begin.match[0].length, done.index).replace(/\r/g, "").replace(/\x1b\[[0-9;?]*[A-Za-z]/g, "");
        return { command, ms: Math.round(ms), rc: Number(done.match[1]), output: body.replace(/\n$/, "") };
    };
    return io;
}

const mem = () => {
    const m = process.memoryUsage();
    return { rss_mib: +(m.rss / 1048576).toFixed(1), array_buffers_mib: +(m.arrayBuffers / 1048576).toFixed(1),
        heap_used_mib: +(m.heapUsed / 1048576).toFixed(1), external_mib: +(m.external / 1048576).toFixed(1) };
};

const result = { date: new Date().toISOString(), node: process.version, host_cpus: os.cpus().length,
    loadavg_start: os.loadavg().map(x => +x.toFixed(2)), cores, machine, root_ports, mem_mib, cmdline,
    topology: topology ? JSON.parse(fs.readFileSync(topology, "utf8")) : null };

// ---- restore only (a fresh process, as a lesson page would start): --restore <state file>
if(opt("--restore"))
{
    const bytes = fs.readFileSync(opt("--restore"));
    result.restore_file_bytes = bytes.length;
    const m0 = mem();
    const t = performance.now();
    const emulator = new V86(options(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length)));
    const io = attach(emulator);
    await new Promise((resolve, reject) => { emulator.add_listener("emulator-started", resolve); emulator.add_listener("emulator-error", reject); });
    result.restore_to_started_ms = Math.round(performance.now() - t);
    const first = await io.run("echo restored-ok", 120000);
    result.restore_to_first_command_ms = Math.round(performance.now() - t);
    result.first_command = first;
    result.memory_before = m0;
    result.memory_after_restore = mem();
    result.commands = [];
    for(const c of COMMANDS)
    {
        const res = await io.run(c);
        result.commands.push(res);
        if(!flag("--quiet")) process.stdout.write(`\n$ ${c}   [${res.ms} ms, rc=${res.rc}]\n${res.output}\n`);
    }
    result.memory_after_commands = mem();
    result.loadavg_end = os.loadavg().map(x => +x.toFixed(2));
    await emulator.destroy();
    if(out) fs.writeFileSync(out, JSON.stringify(result, null, 2));
    console.log("\nRESULT " + JSON.stringify({ ...result, commands: result.commands.map(c => [c.command, c.ms, c.rc]) }, null, 1));
    process.exit(0);
}

// ---- cold boot
let t0 = performance.now();
let emulator = new V86(options());
let io = attach(emulator);
await new Promise((resolve, reject) => { emulator.add_listener("emulator-loaded", resolve); emulator.add_listener("emulator-error", reject); });
result.loaded_ms = Math.round(performance.now() - t0);
await io.wait(/GUEST_INIT_DONE uptime=([\d.]+)/, 1800000);
result.init_ms = Math.round(performance.now() - t0);
result.guest_uptime_at_init = Number(io.text.match(/GUEST_INIT_DONE uptime=([\d.]+)/)[1]);
await io.wait(/GUEST# (?:\x1b\[6n)?$/, 600000);
result.cold_boot_to_shell_ms = Math.round(performance.now() - t0);
const cpu = emulator.v86.cpu;
result.wasm_memory_mib = +(cpu.wasm_memory.buffer.byteLength / 1048576).toFixed(1);
result.diagnostics_execution = (await emulator.get_diagnostics())?.execution ?? null;
result.memory_after_boot = mem();
await io.run("stty cols 200 rows 60 2>/dev/null; true");
result.commands = [];
for(let r = 0; r < Number(opt("--repeat", 1)); r++)
{
    for(const c of COMMANDS)
    {
        const res = await io.run(c);
        if(r === 0) result.commands.push(res);
        else result.commands.find(x => x.command === c).repeat_ms = (result.commands.find(x => x.command === c).repeat_ms || []).concat(res.ms);
        if(!flag("--quiet")) process.stdout.write(`\n$ ${c}   [${res.ms} ms, rc=${res.rc}]\n${res.output}\n`);
    }
}
result.memory_after_commands = mem();

// ---- snapshot and restore into a fresh instance
if(!flag("--no-snapshot"))
{
    // let the shell settle at its prompt, then save
    t0 = performance.now();
    await emulator.stop();
    const state = await emulator.save_state();
    result.snapshot = { save_ms: Math.round(performance.now() - t0), raw_bytes: state.byteLength };
    const raw = new Uint8Array(state);
    let t1 = performance.now();
    const zst = zlib.zstdCompressSync(raw, { params: { [zlib.constants.ZSTD_c_compressionLevel]: 19 } });
    result.snapshot.zstd19_bytes = zst.length;
    result.snapshot.zstd19_compress_ms = Math.round(performance.now() - t1);
    result.snapshot.gzip9_bytes = zlib.gzipSync(raw, { level: 9 }).length;
    result.snapshot.brotli_bytes = zlib.brotliCompressSync(raw, { params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 9 } }).length;
    if(opt("--save-state")) fs.writeFileSync(opt("--save-state"), raw);  // (v64's format is zstd-compressed already)
    await emulator.destroy();

    // restore: the zstd image, as a lab page would ship it
    const restore_buffer = zst.buffer.slice(zst.byteOffset, zst.byteOffset + zst.length);
    t0 = performance.now();
    emulator = new V86(options(restore_buffer));
    io = attach(emulator);
    await new Promise((resolve, reject) => { emulator.add_listener("emulator-started", resolve); emulator.add_listener("emulator-error", reject); });
    result.snapshot.restore_to_started_ms = Math.round(performance.now() - t0);
    const first = await io.run("echo restored-ok", 120000);
    result.snapshot.restore_to_first_command_ms = Math.round(performance.now() - t0);
    result.snapshot.first_command = first;
    result.memory_after_restore = mem();
    result.restored_commands = [];
    for(const c of COMMANDS)
    {
        const res = await io.run(c);
        const before = result.commands.find(x => x.command === c);
        result.restored_commands.push({ command: c, ms: res.ms, rc: res.rc, same_output_as_cold_boot: res.output === before.output,
            output: res.output === before.output ? undefined : res.output });
    }
    // a functional check beyond reading state: processes, files, pinned CPUs
    const work = await io.run(String.raw`for i in $(seq 0 $(( $(nproc) - 1 ))); do taskset -c $i sh -c "x=0; while [ \$x -lt 2000 ]; do x=\$((x+1)); done; echo pinned-$i-ran-on-\$(cut -d' ' -f39 /proc/self/stat)" & done; wait; echo hello > /tmp/f && cat /tmp/f`);
    result.snapshot.restored_workload = work;
}
result.loadavg_end = os.loadavg().map(x => +x.toFixed(2));
await emulator.destroy();
if(out)
{
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, JSON.stringify(result, null, 2));
}
const brief = { ...result, commands: result.commands.map(c => ({ command: c.command, ms: c.ms, rc: c.rc, repeat_ms: c.repeat_ms })),
    restored_commands: result.restored_commands?.map(c => ({ command: c.command, ms: c.ms, same: c.same_output_as_cold_boot })) };
if(brief.snapshot?.restored_workload) brief.snapshot = { ...brief.snapshot, restored_workload: brief.snapshot.restored_workload.output };
console.log("\nRESULT " + JSON.stringify(brief, null, 1));
process.exit(0);
