# Spike: speedyHKjournalist/v64 as the backend for multi-socket / NUMA / GPU-server labs

Date: 2026-12-13. Tested commit: `speedyHKjournalist/v64` `0937c5bde65f49e890de740040a76f2d5d80faea` (2026-12-06, "Merge pull request #91 from speedyHKjournalist/ui"). Host: 4-core Linux container that other agents were also using (load average 3 to 14 during the runs, given with each figure). Work directory: `/home/user/platform-build/v64/` (sources, patches, scripts, results). Every tool-output block below is copied by a script (`scripts/render-report.py`) from the captured result files named next to it.

## Verdict

**As shipped, v64 runs our kind of guest but cannot show a GPU server.** It builds from source and boots an unmodified Ubuntu 24.04 x86-64 kernel (6.8) to a shell with 1, 2, 4 and 8 vCPUs, in Node and in headless Chromium, with and without COOP/COEP. Snapshots save and restore, and the restored guest works. But the real tools report what the emulator models, which is 1 socket, 1 NUMA node and a flat PCI bus (i440FX) or empty ICH9 root ports (Q35). It has no PCIe switches, and custom devices can only use vendor 0x1AF4.

**With four patches (519 added and 22 removed lines, 14 files, all opt-in options), the real tools show the server shape.** `lscpu` and `lstopo` show 2 sockets. `numactl -H` shows 2 nodes with SLIT distances, and `/sys/devices/system/node` has node0 and node1. `lspci -tv` shows a root port, then a PLX switch with two downstream ports, then two NVIDIA `10de:20b0` 3D controllers, plus a third one on a second root port. The one thing that does not work is the **NUMA placement of PCI devices**: every device has `numa_node` -1, and `lstopo` hangs the GPUs off a machine-level HostBridge instead of under NUMA node 0 and node 1. On x86, Linux takes a device's node only from its host bridge, and v64 has one host bridge. Fixing that means a second PCIe host bridge (pxb-like) in the emulator, its ACPI description and its firmware handling. That is a separate, larger piece of work that I did not attempt.

**Recommendation:** usable as a backend if we **pin a commit and carry a small patch queue** (these patches plus later ones). A long-lived divergent fork is not recommended, and neither is depending on upstream accepting the patches. Phones and real GitHub Pages were **not tested**. The numbers that matter there (about 66 MB per snapshot, about 15 MB kernel, about 1.6 to 1.9 GB browser RSS for a 512 MiB guest) make phone use doubtful until it is measured (section 9).

## 1. Results table

| Item | As shipped | With patch | Evidence |
|---|---|---|---|
| Build from source (`make all build/v86-fallback.wasm`) | Works: exit 0, 7 min 58 s | Patched tree: exit 0, 7 min 38 s (after one fix to my own JSDoc) | `build-all.log`, `build-patched-all2.log` |
| Project test suite | `make -k ci-tests`: <<CI_SUMMARY>> | Relevant targets on the patched tree: <<PATCHED_TESTS_SUMMARY>> | `ci-tests-shipped.log`, `tests-patched.log` |
| 64-bit Linux to shell in Node | Works (Ubuntu 6.8 kernel, ext4 root on IDE); initrd boot **fails** (see 0001) | Works with initrd too (patch 0001) | `results/shipped-i440fx-*c.txt`, `results/p0-1c.txt` |
| Same in Chromium, no COOP/COEP | Works, cooperative mode (`crossOriginIsolated` false, no SAB) | Works (patched GPU-server config, cooperative) | `results/browser-plain-4c.json`, `results/browser-coi-patched-gpu-8c.json` |
| Same in Chromium, with COOP/COEP | Works, **parallel** mode (vCPU workers, SAB) when vCPUs ≤ `hardwareConcurrency`; otherwise cooperative | Same | `results/browser-coi-4c.json` |
| `nproc` / `lscpu` CPU count, 1–8 vCPUs | Correct | Correct | all runs |
| `lscpu` sockets | Always 1 ("Core(s) per socket: N") | **2** with `cpu_sockets: 2` (CPUID leaves 1/4/0xB/0x1F) | `results/p4b-sockets-8c.txt` |
| `numactl -H`, `/sys/devices/system/node` | 1 node | **2 nodes**, chosen CPUs and RAM, SLIT distances 10/21 | `results/p4a-numa-4c.txt`, `results/p4b-sockets-8c.txt` |
| `lstopo` packages / NUMA | 1 package, 1 NUMANode | 2 packages, each with its NUMANode and L2 | `results/p4b-sockets-8c.txt` |
| `lspci -tv` PCIe tree | i440FX: flat bus 0. Q35: root ports with empty slots; devices behind them only virtio (vendor 0x1AF4) | Root port → PLX switch (upstream + 2 downstream) → 2× `10de:20b0` [0302], and 1× `10de:20b0` on a second root port | `results/p4c-final-8c.txt` |
| `lstopo` places GPUs under the right NUMA node | n/a | **No.** All PCI `numa_node` = -1. `lstopo` shows them under a machine-level HostBridge | `results/p4c-final-8c.txt` |
| Snapshot save / restore, guest functional after restore | Works (in-process and fresh process); pinned workload ran on every vCPU after restore | Works, including the switch tree (`lspci -tv` identical after restore) | `results/shipped-*`, `results/p4c-final-8c.json` |

## 2. Guest image: what ran and how it was installed

- **Kernel:** Ubuntu 24.04 `linux-image-6.8.0-155-generic` (bzImage, 15,124,872 bytes), unmodified. Its config has `CONFIG_NUMA=y`, `CONFIG_ACPI_NUMA=y`, `CONFIG_PCIEPORTBUS=y`, `CONFIG_ATA_PIIX=y`, but `CONFIG_SATA_AHCI=m`.
- **Userland:** the tools are the distribution's own binaries, run unmodified: util-linux 2.39.3 (`lscpu`, `taskset`), numactl 2.0.18, hwloc-nox 2.10.0 (`lstopo`), pciutils 3.10.0 with pci.ids 2024.03.31, and busybox-static for the shell. They were fetched with `apt-get download` on the build host, from Ubuntu 24.04 packages with their library closure, and unpacked into a root tree by `scripts/build-guest.sh`. The guest has no package manager. The script packs the tree twice: as a gzip cpio initramfs (`images/initrd.img`, 10.2 MB) and as an ext4 image (`images/rootfs.ext4`, 64 MiB, `mkfs.ext4 -d`). `/init` mounts proc, sys and devtmpfs, then starts `sh` on ttyS0.
- **Why not Alpine:** the Alpine CDN (`dl-cdn.alpinelinux.org`) was refused by this environment's network proxy (HTTP 403), so v64's documented Alpine path could not be reproduced here.
- **Why an ext4 disk for the as-shipped runs:** as shipped, v64's bzImage loader puts the initrd at a fixed 64 MiB. This kernel decompresses itself in place up to `pref_address + init_size` = 0x1000000 + 0x4095000 (about 80.6 MiB), which overwrites the initrd. The kernel then reports:

```
<<GREP results/serial-debug.log|10|Trying to unpack|Initramfs unpacking failed|Freeing initrd>>
```

  and no tool exists in the guest (exit status 127). Upstream v86's `kernel.js` has the same fixed address. For the as-shipped runs I therefore booted with `root=/dev/sda` from the ext4 image on the i440FX IDE disk. Q35 could not be used as shipped with this kernel, because its disk controller is AHCI and AHCI is a module here. Patch 0001 fixes the initrd placement, and all patched runs use the initrd.

## 3. As shipped: captured output

Node 24.17.0 (the CI version), `--disk-root`, i440FX, 512 MiB, `cpu_type: "x86_64"`, `acpi: true`, `experimental_smp_jit: true`, cooperative mode. Driver: `scripts/boot.mjs`, matrix `scripts/matrix-shipped.sh`.

### 3.1 8 vCPUs (`results/shipped-i440fx-8c.json`), complete output

```
<<OUT results/shipped-i440fx-8c.json|lscpu>>
```

```
<<OUT results/shipped-i440fx-8c.json|nproc>>

<<OUT results/shipped-i440fx-8c.json|numactl -H>>

<<OUT results/shipped-i440fx-8c.json|lstopo>>

<<OUT results/shipped-i440fx-8c.json|lspci -tv>>

<<OUT results/shipped-i440fx-8c.json|lspci -nn>>

<<OUT results/shipped-i440fx-8c.json|ls /sys>>
```

```
<<OUT results/shipped-i440fx-8c.json|dmesg>>
```

### 3.2 1, 2 and 4 vCPUs (topology lines only)

The complete output of every command is in `results/shipped-i440fx-{1,2,4}c.txt`. The `lscpu` and `dmesg` blocks below are lines filtered by my script from the captured output; the guest did not run a grep for them.

```
<<OUT results/shipped-i440fx-1c.json|lscpu|^CPU\(s\)|Socket|Core\(s\)|NUMA node>>
<<OUT results/shipped-i440fx-1c.json|numactl -H>>
<<OUT results/shipped-i440fx-1c.json|lstopo>>
<<OUT results/shipped-i440fx-1c.json|dmesg|NUMA|Brought up|packages>>
```

```
<<OUT results/shipped-i440fx-2c.json|lscpu|^CPU\(s\)|Socket|Core\(s\)|NUMA node>>
<<OUT results/shipped-i440fx-2c.json|numactl -H>>
<<OUT results/shipped-i440fx-2c.json|lstopo>>
<<OUT results/shipped-i440fx-2c.json|dmesg|NUMA|Brought up|packages>>
```

```
<<OUT results/shipped-i440fx-4c.json|lscpu|^CPU\(s\)|Socket|Core\(s\)|NUMA node>>
<<OUT results/shipped-i440fx-4c.json|numactl -H>>
<<OUT results/shipped-i440fx-4c.json|lstopo>>
<<OUT results/shipped-i440fx-4c.json|dmesg|NUMA|Brought up|packages>>
```

`lspci -tv` and `lspci -nn` are identical for 1, 2, 4 and 8 vCPUs (the 8-vCPU output is in 3.1). `/sys/devices/system/node/` always has `node0` only.

### 3.3 Q35 with two root ports (options as shipped; booted on the patched tree only because of the initrd bug)

`results/p0-q35-2ports-4c.txt`. `machine_type: "q35"`, `pcie_root_ports: 2`, no topology options, so only patch 0001 is active:

```
<<OUT results/p0-q35-2ports-4c.json|lspci -tv>>
```

## 4. Browser: with and without COOP/COEP

Chromium is Playwright's pre-installed build (HeadlessChrome 158.0.8127.88), driven by `scripts/browser.cjs` with `chromium.launch()`. The page is `web/boot.html` (4 vCPUs, ext4 disk, `parallel: "auto"`). The static server is `scripts/serve.mjs`: port 8081 plain, port 8082 with `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Embedder-Policy: require-corp` and `Cross-Origin-Resource-Policy: same-origin`.

| | Plain static server (8081) | With COOP/COEP (8082) |
|---|---|---|
| `crossOriginIsolated` | false | true |
| `SharedArrayBuffer` | not defined | defined |
| `get_diagnostics().execution` | `cooperative`, fallback "not cross-origin isolated" | `parallel` (one Worker per AP) |
| Wasm fetched | `v86.wasm` | `v86-parallel.wasm` and `vcpu-worker.js` |
| What the guest sees | 4 CPUs; same `lscpu`/`numactl`/`lstopo`/`lspci` | identical |
| Loaded (ms) | <<B_PLAIN_LOADED>> | <<B_COI_LOADED>> |
| Cold boot to shell (ms) | <<B_PLAIN_BOOT>> (load avg 13) | <<B_COI_BOOT>> (load avg 9) |
| Snapshot bytes / save ms | <<B_PLAIN_SNAP>> | <<B_COI_SNAP>> |
| Restore: started / first command (ms) | <<B_PLAIN_RESTORE>> | <<B_COI_RESTORE>> |
| Browser RSS, all processes, peak (MiB) | <<B_PLAIN_RSS>> | <<B_COI_RSS>> |
| Console errors | none | none |

The guest sees the same machine in both modes; only the host execution changes. **Parallel mode was slower here, which says nothing about an idle machine.** Four vCPU threads plus the main thread competed with other agents for 4 host cores. Node in parallel mode showed the same effect: <<NODE_PAR_BOOT>> ms to shell, at load 13, `results/shipped-node-parallel-4c.json`. v64's own rule is that parallel mode is used only when `navigator.hardwareConcurrency` ≥ vCPUs. The 8-vCPU page with COOP/COEP therefore ran cooperatively, with fallback "only 4 host threads" (`results/browser-coi-patched-gpu-8c.json`). GitHub Pages cannot send COOP/COEP headers, so **on GitHub Pages v64 runs cooperatively** unless a service-worker shim (coi-serviceworker) is added, which I did not test. Cooperative mode needs nothing from the server, and it worked.

A first plain-server run while my patched build was compiling took 54,206 ms to shell (`results/browser-plain-4c-try.json`). The spread between runs is load, not the emulator.

## 5. Measurements

Method: wall-clock `performance.now()` in the driver. "Cold boot to shell" runs from `new V86()` to the shell prompt on the serial port, including fetching or reading files. Memory is `process.memoryUsage()` in Node and the summed RSS of Chromium's processes in the browser. **All figures are from a shared 4-core x86 server under load (load average given); they are not phone figures.**

### 5.1 Download size (`results/download-sizes.txt`)

Columns: file, raw bytes, `gzip -9`, `brotli -q 11`, `zstd -19`.

```
<<LINES results/download-sizes.txt|v86.wasm|rootfs.ext4>>
```

What one boot fetched, from Chromium's request log (each file once per V86 instance):

- Cooperative: `libv86.mjs` 1.17 MB, `v86.wasm` 3.44 MB, BIOS 0.17 MB, and the device plugins `v86-bochs-vga.js`, `v86-ne2k.js` and `v86-sb16.js` (0.09 MB together). That is about 4.9 MB raw for the emulator, or about 1.0 MB with brotli.
- Parallel: the same, with `v86-parallel.wasm` (3.35 MB) instead of `v86.wasm`.
- Guest: kernel 15.1 MB, which does not compress further. Then either the initrd (10.2 MB, already gzip) or the ext4 image. The ext4 image is 64 MiB raw and 7.4 MB with brotli; Chromium fetched all of it, with no range requests.
- Lesson snapshot: about 63 to 70 MB (5.4). It is already zstd-compressed inside, so gzip, brotli and zstd-19 save only about 3%.

### 5.2 Cold boot, memory, command latency (Node, as shipped, cooperative, ext4 root)

| vCPUs | Load avg at start | Emulator loaded (ms) | Cold boot to shell (ms) | Guest uptime at `/init` (s, guest clock) | Wasm memory (MiB) | RSS after boot / after tools (MiB) |
|---|---|---|---|---|---|---|
<<BOOT_ROWS>>

Command latency in ms: first run, then two repeats (`--repeat 3`), as shipped, Node.

| vCPUs | `lscpu` | `nproc` | `numactl -H` | `lstopo` | `lspci -tv` | `lspci -nn` |
|---|---|---|---|---|---|---|
<<CMD_ROWS>>

Patched runs, Node, initrd root, at load average 7 to 10: 4a (4 vCPUs) took <<P4A_BOOT>> ms to shell, 4b (8 vCPUs) <<P4B_BOOT>> ms, and 4c (8 vCPUs, Q35, switch tree) <<P4C_BOOT>> ms. These are not comparable with the table above. The load was 2 to 3 times higher, and the initrd costs about 5 to 8 s to unpack in the guest. A NUMA or sockets cost is not separable from that noise.

### 5.3 Browser

See section 4: about 54 to 112 s to shell under load in cooperative mode. `lscpu` took 5.6 to 21 s there and `lstopo` 3 to 12.5 s. Peak RSS was 1.6 to 1.9 GB for the browser with two V86 instances in sequence (boot, then restore).

### 5.4 Snapshots

The snapshot is taken right after boot at the shell prompt (a lesson start), with `stop()` then `save_state()`.

| vCPUs | Raw `save_state` bytes | + zstd -19 | + gzip -9 | Save (ms) | Restore in same process: started / first command (ms) |
|---|---|---|---|---|---|
<<SNAP_ROWS>>

**Restore in a fresh process**, which is how a lesson page would start. Run with `--save-state` and then 3× `--restore`, 4 vCPUs, file 69,299,479 bytes, load average 9 to 10:

| Run | Restore to `emulator-started` (ms) | To first command output (ms) | RSS after restore (MiB) |
|---|---|---|---|
<<RESTORE_ROWS>>

The restored guest is functional. Every tool gives the same output as before the snapshot, except the "free" figures of `numactl -H`. A workload pinned to each vCPU (`taskset -c $i`, reading its CPU from `/proc/self/stat`) ran on that vCPU for every i, and a file could be written and read back. The in-process restore figures (5 to 9 s) include the previous instance's teardown and memory, so use the fresh-process figures. RSS after restore (about 1.0 GB) is larger than after a cold boot (about 0.6 GB).

## 6. Topology patches

The patches are in `/home/user/platform-build/v64/patches/`: four `git format-patch` files, each with a description in its commit message. They are stacked on `0937c5b`, apply in order (`git apply` checked on a clean checkout), and are also commits on branch `spike-topology` of the local worktree `patched/`. Every option is opt-in: without the new options the emulator behaves as shipped.

| Patch | Files (added/removed lines) | Kind |
|---|---|---|
| 0001 initrd placement | `src/kernel.js` (16/3) | Bug fix. General: needed by any kernel whose `pref_address + init_size` > 64 MiB |
| 0002 NUMA: `numa` option → SRAT + SLIT | `src/platform.js` (73/0), `src/acpi_tables.js` (39/0), `tests/devices/acpi_tables.js` (35/0), `v86.d.ts` (10/0), `src/browser/starter.js` (1/0), `src/browser/cpu_worker.js` (1/1) | General, configurable, validated |
| 0003 sockets: `cpu_sockets` option → CPUID topology | `src/rust/cpu/topology.rs` (37/11), `src/platform.js` (16/5), `src/rust/cpu/apic.rs` (15/0), `src/cpu.js` (12/0), `tests/devices/acpi_tables.js` (15/0), `v86.d.ts` (9/0), `gen/state_layout.js` (1/1), `src/rust/cpu/instructions_0f.rs` (1/0), starter/cpu_worker (2/1) | General, configurable; restricted to power-of-two cores per socket |
| 0004 PCIe: `pcie_tree` option → switches + config-only endpoints | `src/pcie_switch.js` (new, 192), `v86.d.ts` (33/0), `src/cpu.js` (10/0), `Makefile` (1/1), starter/cpu_worker (2/1) | General, configurable; endpoints are deliberately config-space-only |

### 6.1 (a) NUMA: SRAT + SLIT. **Works.**

`numa: { nodes: [{ cpus, memory_size }], distances }`. Every vCPU belongs to exactly one node. The nodes' RAM (whole MiB) adds up to `memory_size` and is given out from address 0. Distances default to 10/20. Validation rejects overlapping or missing CPUs, a wrong RAM sum, node 0 without RAM, a bad distance matrix, RAM above 4 GiB, and no ACPI. The SRAT has one local-APIC affinity entry per vCPU and one memory affinity entry per node. The SLIT carries the matrix. ACPICA's `iasl -d` disassembles both tables without complaint, apart from checksums, which only the loader fills in. The project's ACPI test, with `iasl`/`acpiexec` installed, passes 18/18 including the new tests.

4 vCPUs, 2 nodes, one socket (only 0001+0002 options), `results/p4a-numa-4c.txt`:

```
<<OUT results/p4a-numa-4c.json|numactl -H>>

<<OUT results/p4a-numa-4c.json|lscpu|^CPU\(s\)|Socket|Core\(s\)|NUMA|L2>>

<<OUT results/p4a-numa-4c.json|lstopo>>

<<OUT results/p4a-numa-4c.json|ls /sys>>
```

```
<<OUT results/p4a-numa-4c.json|dmesg|SRAT|SLIT|NUMA|Brought up|packages>>
```

(`lscpu` and `dmesg` lines filtered from the captured output.) A one-socket NUMA split also triggers a kernel warning during SMP bring-up:

```
<<GREP results/p4a-numa-4c.serial|1|topology_sane>>
```

The cause is that CPUID still describes one package whose L2 is shared by all 4 cores, so the cache crosses a node boundary. Real servers do not look like that. 4b removes the warning, and the 8-vCPU sockets run has no WARNING line. **Remaining:** RAM above 4 GiB is not described (wasm32 v64 caps `memory_size` at 2 GiB anyway). There are no memory-less node or hot-plug flags beyond "enabled", and no HMAT.

### 6.2 (b) Sockets. **Works.**

`cpu_sockets: N` splits `cpu_cores` into N packages. With more than one socket, each socket must have a power-of-two number of cores. That keeps the APIC IDs at 0 to cores-1, which the MADT, SMP startup and the parallel workers assume everywhere, while package = APIC ID >> log2(cores per socket). CPUID leaf 1 (logical count), leaf 4 (cores sharing each cache, cores per package) and leaves 0xB/0x1F (core-level shift and count) now report per package. A Rust unit test covers 2×4. The per-package count is a new Rust static, registered in `gen/state_layout.js`, so snapshots carry it. The MADT is unchanged. With `numa` given one node per socket, everything is consistent. Output from 8 vCPUs, 2 sockets, 2 nodes (`results/p4b-sockets-8c.txt`):

```
<<OUT results/p4b-sockets-8c.json|lscpu|^CPU\(s\)|Thread|Socket|Core\(s\)|NUMA|L1d|L2>>

<<OUT results/p4b-sockets-8c.json|numactl -H>>

<<OUT results/p4b-sockets-8c.json|lstopo>>
```

```
<<OUT results/p4b-sockets-8c.json|dmesg|SRAT: PXM|Brought up|packages>>
```

```
<<OUT results/p4c-final-8c.json|cat /sys/devices/system/cpu>>
```

**Remaining:**
- Non-power-of-two cores per socket (e.g. 2×3) would need APIC IDs with gaps. v64 hard-codes APIC ID = core index (`apic.rs`, `platform.apic_ids`, the parallel-mode workers), so that is not a small change.
- No SMT: `threads_per_core` stays 1.
- No SMBIOS type 4 (v64 has none), so `dmidecode` shows no sockets.
- The model name stays "06/07", and the hypervisor vendor shows as "VMware" (v64's backdoor). Both are visible in `lscpu`.
- The L2 is still reported as 6 MiB per package. There is no L3.

### 6.3 (c) PCIe tree. **The tree works; NUMA placement of devices does not.**

`pcie_tree` (Q35, uses `pcie_root_ports`): per root port, either a switch (an upstream port and one downstream port per endpoint; default IDs PLX PEX 8747 `10b5:8747`) or a single endpoint. An endpoint has a type-0 header with the given vendor, device, class, revision and subsystem IDs and a PCIe v2 capability with link speed and width, and nothing else. It has no BARs, no interrupt and no function: it exists for `lspci`/`lstopo`, not for a driver. The switch ports reuse v64's generic type-1 bridge routing in `src/pci.js`, which already implements bus numbering, bridge windows and the "device 0 only behind a downstream port" rule. That is why the tree needed no change to `pci.js`. SeaBIOS numbers the buses. The tree survives save/restore. Configuration used (`configs/gpu-server-8c.json`): 2 sockets × 4 cores, 2 nodes, Q35, 2 root ports; root port 0 → switch → 2 × `10de:20b0` class `0x030200` rev `a1` subsystem `10de:134f`; root port 1 → 1 × the same.

```
<<OUT results/p4c-final-8c.json|lspci -tv>>

<<OUT results/p4c-final-8c.json|lspci -nn>>

<<OUT results/p4c-final-8c.json|lstopo>>
```

```
<<OUT results/p4c-final-8c.json|for d in>>
```

```
<<OUT results/p4c-final-8c.json|lstopo-no-graphics>>
```

```
<<OUT results/p4c-final-8c.json|lspci -s 03:00.0 -vv>>
```

What goes wrong, and why:

1. **`numa_node` is -1 for every device**, so `lstopo` puts the HostBridge at machine level, not inside NUMANode L#0 or L#1. On x86, Linux takes a PCI device's node from its host bridge's `_PXM` (`pcibus_to_node()` reads the root bus's sysdata). It does not read `_PXM` on root ports. I tried `_PXM` on the root ports' ACPI devices: it builds, the guest boots, and `numa_node` is still -1 (`results/p4c-gpu-8c.txt`; the code is kept in `patches/experiments/root-port-pxm-state.diff` and is not in the patches). `_PXM` on the single host bridge would put *all* devices on one node, which is wrong for the GPU on root port 1.
2. **What it would take:** a second PCIe host bridge, like QEMU's `pxb-pcie`. That means a second root bus with its own bus range in `src/pci.js`'s configuration routing (today only bus 0 is a root). It also means a second `PNP0A08` device in the DSDT with `_BBN`, `_PXM`, `_PRT` and a `_CRS` carved out of the PCI windows, the firmware having to enumerate it (SeaBIOS only does this when told about extra roots through fw_cfg `etc/extra-pci-roots`), and window assignment for it. **Estimate, not measured: several hundred lines across `pci.js`, `acpi_tables.js`, fw_cfg and platform code, plus tests, and a risk area in SeaBIOS interplay.** I stopped here, because that is where it stops being a clean change.
3. Labelled hack, **tested and rejected**: root can write `/sys/bus/pci/devices/*/numa_node`. The kernel accepts it, logs "[Firmware Bug]: Overriding NUMA node", and taints itself (`tainted` 0 → 2048). `lstopo` still does not move the devices: the HostBridge placement comes from the bus's locality, not from the device file. Captured:

```
<<OUT results/p4c-final-8c.json|cat /proc/sys/kernel/tainted>>

<<OUTLAST results/p4c-final-8c.json|lstopo>>
```

(The kernel's own log lines appear twice: once on the console as they happen, once from `dmesg | tail -3`.)

4. Smaller visible artefacts:
   - The ICH9 root ports advertise a 2.5 GT/s x1 link, so the kernel logs "limited by 2.5 GT/s PCIe x1 link at 0000:00:1c.0" for each GPU.
   - The kernel's NVIDIA quirk logs "Enabling HDA controller". It writes a config register that the endpoint ignores.
   - Real GPUs would also show BARs (16 MiB + 32 GiB + 32 MiB on an A100), an MSI-X capability and IRQs. Adding fake BARs is possible but would consume guest MMIO space (the 32 GiB BAR cannot fit below 4 GiB at all), so I did not add them.

## 7. Project tests

- **As shipped, `make -k ci-tests`** (the CI's image-free suite, Node 24.17.0): <<CI_DETAIL>>
- **Patched tree:** `make -k rust-test platform-contract-tests acpi-device-tests q35-device-tests multicore-topology-tests`: <<PATCHED_DETAIL>>
- What is *not* covered by tests: `pcie_tree` has no automated test, only the guest runs above. The browser worker path (`cpu_worker.js` option forwarding) was exercised only by the patched-config page in cooperative mode, not with `cpu_worker: true`.

## 8. Fork or not

**Licence and provenance.**
- BSD-2-Clause, "Copyright (c) 2012, The v86 contributors" (`LICENSE`), plus `LICENSE.MIT` for QEMU-derived floppy code. The README says it began as v86.
- `package.json` still names the package `v86`.
- History is continuous with copy/v86: the merge base with upstream `master` is `d96be774e549` (2026-09-02).
- Nothing in the licence prevents a patched copy. We would keep the copyright notice.

**Size and churn (git history, fetched 2026-12-13).**
- Upstream has 5,070 commits (HEAD 2026-10-30). v64 has 2,621 commits upstream does not have, and upstream has 36 that v64 does not.
- Monthly v64-only commits: September 530, October 793, November 1,204, December 37 (last commit 2026-12-06).
- The last 30 days before the tested commit: 721 non-merge commits, +233,226/−49,915 lines.
- Since the merge base: 4,316 files changed, +2,299,398/−45,853 lines.
- Tracked JS outside tests: about 279k lines, against 39k in upstream. Rust: 115k lines against 35k. Test files: 3,451 against 406.
- v64 also contains ARM32/ARM64 machines, an iOS-device machine, a Direct3D/OpenGL→WebGPU bridge and a VM-manager app. That is far more than a lab backend needs.

**Who contributes.**
- Of the v64-only commits, 2,563 are by one person under two names with the same e-mail: speedyHKjournalist (2,070) and Bisous (493). 33 are by Fabian (upstream's author, from merges), and the rest are tiny.
- 665 commit messages carry `Co-Authored-By: Claude Opus 5.5`.
- The 91 pull-request refs visible over git: every merged PR head is the owner's own branch, or a GitHub Actions bot (2).
- **I could not see** issues, stars, forks, or whether outside PRs were ever opened or rejected. The GitHub API and web pages are blocked from this session; only git transport works. So "accepts PRs from others" is **not established**; the visible history shows none.

**Structure and tests in the areas we touch.** Good:
- `src/platform.js` is the single source of the machine description, read by ACPI, CPUID, fw_cfg and CMOS.
- `src/acpi_tables.js` is a small AML encoder with its own test harness that runs SeaBIOS's loader and, optionally, ACPICA.
- `src/pci.js` already has generic bridge routing, with a 573-line root-port test.
- `topology.rs` has unit tests.

This is why 4a and 4b were each about 100 lines. Those files were also quiet. Commits in the last 30 days / in total:

| File | Last 30 days | Total |
|---|---|---|
| `platform.js` | 0 | 16 |
| `acpi_tables.js` | 0 | 6 |
| `topology.rs` | 0 | 1 |
| `apic.rs` | 0 | 15 |
| `pcie_root_port.js` | 0 | 2 |
| `kernel.js` | 0 | 8 |
| `pci.js` | 2 | 66 |
| `cpu.js` | 5 | 522 |
| `gen/state_layout.js` | 13 | 82 |
| `starter.js` | 34 | 483 |

The rebase cost of these four patches should be low; most conflicts would be one-line option forwarding in `starter.js` and `cpu_worker.js`.

**Upstreamability.** All four patches are opt-in options with validation, typings and (except 0004) tests, in the project's own style. 0001 is a plain bug fix, and it applies to upstream v86 too, which has the same fixed initrd address. I did not contact the project, as instructed. Given the single-owner history, plan for carrying the patches ourselves.

**API compatibility with upstream v86** (`v86.d.ts` compared, plus what I ran):
- Same: `new V86(options)`, `serial0_send`, the `serial0-output-byte` event, `add_listener`, `save_state()`/`restore_state()` and `initial_state` (I used these), `create_file`/`read_file` and the `filesystem` (9p) option (present in the typings, **not exercised**), and `net_device`/`network_relay_url` (present, **not exercised**).
- Breaking: `graphics_adapter` is **required**, and the emulator throws without it. `vga_memory_size` is an error (renamed `vram_size`). Device plugins (`v86-bochs-vga.js`, `v86-ne2k.js`, `v86-sb16.js`) are fetched next to `libv86.mjs`, so they must be deployed with it.
- New: `save_state_stream`, `get_diagnostics`.
- v64's snapshot format (v11 record stream, zstd inside) is its own; snapshots are not portable between v86 and v64.

**Risks.**
- **Bus factor 1, plus AI-generated volume.** About 700 commits a month by one owner, a quarter of them marked co-authored with Claude. Direction can change quickly (e.g. option renames like `graphics_adapter`). Mitigation: pin a commit, run our own guest smoke test on every bump.
- **64-bit JIT correctness.** All tools here ran correctly, and the project's Rust and x64 tests pass. But these are short runs of a few programs; long lab sessions (compilers, Python, MPI) are untested.
- **Safari/iOS.** Not tested here. v64's docs say parallel mode was tested only in Node and headless Chrome. Cooperative mode needs only Wasm and no SharedArrayBuffer. **v64 is wasm32**, so it does not need Memory64, which iOS Safari stable lacked in the last data seen (`spike-emulators.md`). Threads are needed only for parallel mode, which GitHub Pages cannot enable without a service-worker shim.
- **Memory.** About 1.6 to 1.9 GB RSS in Chromium and 0.6 to 1.0 GB in Node for a 512 MiB guest. That is the main phone risk. A smaller `memory_size` should help; not measured.

**Brief comparison with QEMU in Wasm (ktock/qemu-wasm)**, using only what I could check (its git tree, read 2026-12-13, plus `spike-emulators.md`):
- Its `master` is at `0ef7b4e` (2025-09-04).
- The documented build is `--target-list=x86_64-softmmu --without-default-features --enable-system` with `-pthread -sPROXY_TO_PTHREAD=1 -sTOTAL_MEMORY=2300MB`. So it needs SharedArrayBuffer, and with it COOP/COEP, even for one vCPU. Its example server config sets exactly those two headers (`examples/x86_64/src/xterm-pty.conf`).
- Its x86_64 example runs `-m 512M -accel tcg,tb-size=500` and shows `-smp 4,sockets=4` with `thread=multi` as a commented-out option.
- QEMU itself has SRAT/SLIT generation, `-numa`, sockets and PCIe switch models (the X3130). Whether this Wasm build includes `q35` and those device models, and how fast or big it is, is **not established**; I did not build or run it.
- It has no v86-style JS API.

In short, QEMU models the topology natively, NUMA-placed host bridges included (`pxb-pcie`), but needs cross-origin isolation and a ~2.3 GB heap. v64 runs without COOP/COEP and in less memory, but its topology has to be written as emulator code, as done here.

**Recommendation.**
- **Vendor v64 at a pinned commit and carry a patch queue.** Start with 0001–0004. Re-pin only deliberately, after our smoke test (the `scripts/boot.mjs` command set) passes.
- Do not maintain a diverging fork of a 2-million-line, fast-moving tree.
- Device NUMA placement (a second host bridge) is the next decision. Fund it only if labs really need `lstopo` to show GPUs under sockets. Otherwise teach that part from the switch tree plus the text of `nvidia-smi topo -m`.

## 9. Not verified, and what to run

1. **Phones:**
   - Android Chrome and iOS Safari: boot time, memory (tab kills), and whether a 66 MB snapshot plus a 15 MB kernel is acceptable on mobile data. To check, publish `/home/user/platform-build/v64/{src/build,src/bios,images,web,configs,patched/build}` on a static host and open `web/boot.html?cores=2&root=initrd&src=patched&config=numa-4c.json`. The patched build is needed for the initrd root. Without `config`, use `cores=1` or `2`.
   - Read `window.result` (or the page text) for `cold_boot_to_shell_ms`, `restore_to_first_command_ms` and `execution`.
   - Try `cores=1,2,4` and `memory_size` 256 MiB.
2. **Real GitHub Pages:**
   - Not tested: whether it serves `.wasm` with the right MIME type and compresses large files, whether `rootfs.ext4` / snapshots at 64 to 70 MB stay under GitHub's 100 MB file limit (they do, but they need Git LFS or release assets in practice), and whether it allows HTTP range requests.
   - Expected `execution.mode` there: `cooperative`, "not cross-origin isolated". Run the same page there and compare with section 4.
3. **Parallel-mode performance on an idle multi-core machine.** My figures are under heavy contention. Re-run `scripts/boot.mjs --parallel` and the COOP/COEP page on an idle 8-core desktop.
4. **Firefox and desktop Safari:** not tested.
5. **The as-shipped Alpine path** (the project's documented guest): the CDN was blocked here.
6. **Q35 as shipped with a guest:** needs a kernel with built-in AHCI or an initrd, which hits the 0001 bug.
7. **Device NUMA placement** via a second host bridge: not attempted; the effort is an estimate.
8. **9p filesystem, networking, long-running workloads** (compilers, MPI) on the 64-bit JIT: not exercised.
9. **Whether upstream accepts outside contributions:** issues and PR pages are not visible from here.

## 10. Reproduction

On a Linux x86-64 host with network access to GitHub, npm/crates and Ubuntu's apt mirrors:

```
# toolchain: Node 24.17.0 (CI version), Rust stable + wasm32 target, clang, Java (Closure), nasm
rustup target add wasm32-unknown-unknown
apt-get install -y clang nasm default-jre-headless cpio zstd brotli acpica-tools
cd /home/user/platform-build/v64
git clone https://github.com/speedyHKjournalist/v64 src && git -C src checkout 0937c5bde65f49e890de740040a76f2d5d80faea
export PATH=$PWD/toolchain/node-v24.17.0-linux-x64/bin:$PATH
(cd src && npm ci && make all build/v86-fallback.wasm HOST_CC=clang CC_HOST=clang)
(cd src && make -k ci-tests HOST_CC=clang CC_HOST=clang)            # project suite
scripts/run-ci-recipe.sh > ci-recipe-shipped.log  # the recipe's own test list, which make skips when a prerequisite fails

# guest: Ubuntu 24.04 kernel + tools from .debs (apt-get download), see the script
scripts/build-guest.sh        # -> images/vmlinuz-6.8.0-155-generic, images/initrd.img, images/rootfs.ext4

# as shipped, Node, 1/2/4/8 vCPUs (ext4 root, i440FX)
scripts/matrix-shipped.sh     # -> results/shipped-i440fx-{1,2,4,8}c.{json,txt,serial}
node scripts/boot.mjs --cores 4 --disk-root --save-state results/state-shipped-4c.bin --out results/shipped-save-4c.json
node scripts/boot.mjs --cores 4 --disk-root --restore results/state-shipped-4c.bin --out results/shipped-restore-4c-1.json

# browser (Playwright's Chromium), plain and COOP/COEP servers
node scripts/serve.mjs 8081 &  node scripts/serve.mjs 8082 --coi &
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers node scripts/browser.cjs "http://127.0.0.1:8081/web/boot.html?cores=4&root=disk" results/browser-plain-4c.json
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers node scripts/browser.cjs "http://127.0.0.1:8082/web/boot.html?cores=4&root=disk" results/browser-coi-4c.json

# patches
git -C src worktree add ../patched 0937c5bde && git -C patched am ../patches/000*.patch
(cd patched && npm ci && make all HOST_CC=clang CC_HOST=clang)
(cd patched && make -k rust-test platform-contract-tests acpi-device-tests q35-device-tests multicore-topology-tests)
node scripts/boot.mjs --src patched --cores 4 --extra "$(cat configs/numa-4c.json)" --out results/p4a-numa-4c.json
node scripts/boot.mjs --src patched --cores 8 --extra "$(cat configs/numa-sockets-8c.json)" --out results/p4b-sockets-8c.json
node scripts/boot.mjs --src patched --cores 8 --extra "$(cat configs/gpu-server-8c.json)" --commands configs/cmds-4c-hack.json --out results/p4c-final-8c.json
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers node scripts/browser.cjs "http://127.0.0.1:8082/web/boot.html?cores=8&root=initrd&src=patched&config=gpu-server-8c.json" results/browser-coi-patched-gpu-8c.json
```

In this session, `node_modules`, Closure Compiler and the build directory of the patched worktree were copied from `src/` instead of re-running `npm ci`, and the servers ran on Node 22. The commit `git am` produces matches the tested tree: the patch files were exported from it.
