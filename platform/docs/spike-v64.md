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
| Project test suite | `make -k ci-tests`: every target relevant to us passes. `test-glbridge` (the Direct3D/OpenGL→WebGPU bridge) has 42 of 597 tests failing for environment reasons. One persistence test fails because I ran as root | Relevant targets on the patched tree: all passed (exit 0): Rust 134/134 (133 shipped + 1 new), ACPI tables 18/18 with ACPICA (3 new), state-layout/feature/contract checks, SMP topology 1–8 cores, ACPI device 22/22, Q35 device suites incl. 26/26 PCIe root port | `ci-tests-shipped.log`, `tests-patched.log` |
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
[    5.215984] Trying to unpack rootfs image as initramfs...
[    8.036006] Initramfs unpacking failed: uncompression error
[    8.071930] Freeing initrd memory: 10004K
```

  and no tool exists in the guest (exit status 127). Upstream v86's `kernel.js` has the same fixed address. For the as-shipped runs I therefore booted with `root=/dev/sda` from the ext4 image on the i440FX IDE disk. Q35 could not be used as shipped with this kernel, because its disk controller is AHCI and AHCI is a module here. Patch 0001 fixes the initrd placement, and all patched runs use the initrd.

## 3. As shipped: captured output

Node 24.17.0 (the CI version), `--disk-root`, i440FX, 512 MiB, `cpu_type: "x86_64"`, `acpi: true`, `experimental_smp_jit: true`, cooperative mode. Driver: `scripts/boot.mjs`, matrix `scripts/matrix-shipped.sh`.

### 3.1 8 vCPUs (`results/shipped-i440fx-8c.json`), complete output

```
$ lscpu
Architecture:                x86_64
  CPU op-mode(s):            32-bit, 64-bit
  Address sizes:             36 bits physical, 48 bits virtual
  Byte Order:                Little Endian
CPU(s):                      8
  On-line CPU(s) list:       0-7
Vendor ID:                   GenuineIntel
  Model name:                06/07
    CPU family:              6
    Model:                   7
    Thread(s) per core:      1
    Core(s) per socket:      8
    Socket(s):               1
    Stepping:                3
    BogoMIPS:                2000.00
    Flags:                   fpu de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov clflush mmx fxsr sse sse2 ht syscall nx rdtscp lm constant_tsc rep_good nopl xtopology tsc_reliable cpuid tsc_kno
                             wn_freq pni ssse3 fma cx16 sse4_1 sse4_2 movbe popcnt xsave avx f16c rdrand hypervisor lahf_lm abm bmi1 avx2 bmi2 erms xsaveopt xsavec xgetbv1 xsaves arch_capabilities
Virtualization features:
  Hypervisor vendor:         VMware
  Virtualization type:       full
Caches (sum of all):
  L1d:                       256 KiB (8 instances)
  L1i:                       256 KiB (8 instances)
  L2:                        6 MiB (1 instance)
NUMA:
  NUMA node(s):              1
  NUMA node0 CPU(s):         0-7
Vulnerabilities:
  Gather data sampling:      Not affected
  Indirect target selection: Not affected
  Itlb multihit:             Not affected
  L1tf:                      Not affected
  Mds:                       Not affected
  Meltdown:                  Not affected
  Mmio stale data:           Not affected
  Reg file data sampling:    Not affected
  Retbleed:                  Not affected
  Spec rstack overflow:      Not affected
  Spec store bypass:         Not affected
  Spectre v1:                Mitigation; usercopy/swapgs barriers and __user pointer sanitization
  Spectre v2:                Mitigation; Retpolines; STIBP disabled; RSB filling; PBRSB-eIBRS Not affected; BHI Retpoline
  Srbds:                     Not affected
  Tsa:                       Not affected
  Tsx async abort:           Not affected
  Vmscape:                   Not affected
```

```
$ nproc
8

$ numactl -H
available: 1 nodes (0)
node 0 cpus: 0 1 2 3 4 5 6 7
node 0 size: 439 MB
node 0 free: 391 MB
node distances:
node   0
  0:  10

$ lstopo
Machine (440MB total)
  Package L#0
    NUMANode L#0 (P#0 440MB)
    L2 L#0 (6144KB)
      L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
      L1d L#1 (32KB) + L1i L#1 (32KB) + Core L#1 + PU L#1 (P#1)
      L1d L#2 (32KB) + L1i L#2 (32KB) + Core L#2 + PU L#2 (P#2)
      L1d L#3 (32KB) + L1i L#3 (32KB) + Core L#3 + PU L#3 (P#3)
      L1d L#4 (32KB) + L1i L#4 (32KB) + Core L#4 + PU L#4 (P#4)
      L1d L#5 (32KB) + L1i L#5 (32KB) + Core L#5 + PU L#5 (P#5)
      L1d L#6 (32KB) + L1i L#6 (32KB) + Core L#6 + PU L#6 (P#6)
      L1d L#7 (32KB) + L1i L#7 (32KB) + Core L#7 + PU L#7 (P#7)
  HostBridge
    PCI 00:05.0 (Ethernet)
    PCI 00:12.0 (VGA)
    PCI 00:1e.0 (IDE)
      Block "sr0"
      Block "sda"

$ lspci -tv
-[0000:00]-+-00.0  Intel Corporation 440FX - 82441FX PMC [Natoma]
           +-01.0  Intel Corporation 82371SB PIIX3 ISA [Natoma/Triton II]
           +-05.0  Realtek Semiconductor Co., Ltd. RTL-8029(AS)
           +-07.0  Intel Corporation 82371AB/EB/MB PIIX4 ACPI
           +-12.0  Device 1234:1111
           \-1e.0  Intel Corporation 82371SB PIIX3 IDE [Natoma/Triton II]

$ lspci -nn
00:00.0 Host bridge [0600]: Intel Corporation 440FX - 82441FX PMC [Natoma] [8086:1237] (rev 02)
00:01.0 ISA bridge [0601]: Intel Corporation 82371SB PIIX3 ISA [Natoma/Triton II] [8086:7000]
00:05.0 Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL-8029(AS) [10ec:8029]
00:07.0 Bridge [0680]: Intel Corporation 82371AB/EB/MB PIIX4 ACPI [8086:7113] (rev 08)
00:12.0 VGA compatible controller [0300]: Device [1234:1111]
00:1e.0 IDE interface [0101]: Intel Corporation 82371SB PIIX3 IDE [Natoma/Triton II] [8086:7010]

$ ls /sys/devices/system/node/
has_cpu                has_memory             node0                  possible               uevent
has_generic_initiator  has_normal_memory      online                 power
```

```
$ dmesg | grep -i -E 'numa|srat|acpi|smp|apic'
[    0.000000] Linux version 6.8.0-155-generic (buildd@lcy02-amd64-014) (x86_64-linux-gnu-gcc-13 (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #155-Ubuntu SMP PREEMPT_DYNAMIC Wed Dec  2 12:32:28 UTC 2026 (Ubuntu 6.8.0-155.155-generic 6.8.12)
[    0.000000] APIC: Static calls initialized
[    0.153218] found SMP MP-table at [mem 0x000f8bf0-0x000f8bff]
[    0.195474] ACPI: Early table checksum verification disabled
[    0.196792] ACPI: RSDP 0x00000000000F8BC0 000024 (v02 V86   )
[    0.198495] ACPI: XSDT 0x000000001FFFFFAC 000034 (v01 V86    V86XSDT  00000001 V86  00000001)
[    0.199330] ACPI: FACP 0x000000001FFFFDF0 0000F4 (v03 V86    V86FACP  00000001 V86  00000001)
[    0.200983] ACPI: DSDT 0x000000001FFFF0C0 000D30 (v01 V86    V86DSDT  00000001 V86  00000001)
[    0.203331] ACPI: FACS 0x000000001FFFF080 000040
[    0.204175] ACPI: FACS 0x000000001FFFF080 000040
[    0.207997] ACPI: APIC 0x000000001FFFFEE4 00009C (v01 V86    V86APIC  00000001 V86  00000001)
[    0.208748] ACPI: Reserving FACP table memory at [mem 0x1ffffdf0-0x1ffffee3]
[    0.210048] ACPI: Reserving DSDT table memory at [mem 0x1ffff0c0-0x1ffffdef]
[    0.210572] ACPI: Reserving FACS table memory at [mem 0x1ffff080-0x1ffff0bf]
[    0.210697] ACPI: Reserving FACS table memory at [mem 0x1ffff080-0x1ffff0bf]
[    0.212007] ACPI: Reserving APIC table memory at [mem 0x1ffffee4-0x1fffff7f]
[    0.243705] No NUMA configuration found
[    0.317306] ACPI: PM-Timer IO Port: 0x608
[    0.322477] ACPI: LAPIC_NMI (acpi_id[0xff] dfl dfl lint[0x1])
[    0.323871] IOAPIC[0]: apic_id 0, version 17, address 0xfec00000, GSI 0-23
[    0.325848] ACPI: INT_SRC_OVR (bus 0 bus_irq 9 global_irq 9 high level)
[    0.326796] ACPI: INT_SRC_OVR (bus 0 bus_irq 10 global_irq 10 high level)
[    0.326987] ACPI: INT_SRC_OVR (bus 0 bus_irq 11 global_irq 11 high level)
[    0.334388] ACPI: Using ACPI (MADT) for SMP configuration information
[    0.334570] smpboot: Allowing 8 CPUs, 0 hotplug CPUs
[    1.420229] ACPI: Core revision 20230628
[    1.442619] APIC: Switch to symmetric I/O mode setup
[    1.482055] ..TIMER: vector=0x30 apic1=0 pin1=0 apic2=-1 pin2=-1
[    2.281089] Freeing SMP alternatives memory: 48K
[    2.329089] smpboot: CPU0: Intel 06/07 (family: 0x6, model: 0x7, stepping: 0x3)
[    2.386089] smp: Bringing up secondary CPUs ...
[    2.399089] smpboot: x86: Booting SMP configuration:
[    2.503919] smp: Brought up 1 node, 8 CPUs
[    2.504089] smpboot: Max logical packages: 1
[    2.504089] smpboot: Total of 8 processors activated (16000.00 BogoMIPS)
[    2.695156] acpiphp: ACPI Hot Plug PCI Controller Driver version: 0.5
[    2.773480] ACPI: Added _OSI(Module Device)
[    2.773675] ACPI: Added _OSI(Processor Device)
[    2.774179] ACPI: Added _OSI(Processor Aggregator Device)
[    2.886579] ACPI: 1 ACPI AML tables successfully acquired and loaded
[    2.926089] ACPI: _OSC evaluation for CPUs failed, trying _PDC
[    2.946089] ACPI: Interpreter enabled
[    2.949089] ACPI: PM: (supports S0 S3 S4 S5)
[    2.949089] ACPI: Using IOAPIC for interrupt routing
[    2.957534] PCI: Using host bridge windows from ACPI; if necessary, use "pci=nocrs" and report a bug
[    3.150089] ACPI: PCI Root Bridge [PCI0] (domain 0000 [bus 00-ff])
[    3.150187] acpi PNP0A03:00: _OSC: OS supports [ASPM ClockPM Segments MSI EDR HPX-Type3]
[    3.150798] acpi PNP0A03:00: _OSC: not requesting OS control; OS requires [ExtendedConfig ASPM ClockPM MSI]
[    3.152431] acpi PNP0A03:00: fail to add MMCONFIG information, can't access extended configuration space under this bridge
[    3.181538] pci 0000:00:07.0: quirk: [io  0x0600-0x063f] claimed by PIIX4 ACPI
[    3.223164] ACPI: PCI: Interrupt link LNKA configured for IRQ 10
[    3.232353] ACPI: PCI: Interrupt link LNKB configured for IRQ 10
[    3.241461] ACPI: PCI: Interrupt link LNKC configured for IRQ 11
[    3.252089] ACPI: PCI: Interrupt link LNKD configured for IRQ 11
[    3.299089] ACPI: bus type USB registered
[    3.361089] PCI: Using ACPI for IRQ routing
[    4.617865] pnp: PnP ACPI init
[    4.695332] pnp: PnP ACPI: found 7 devices
[    5.062865] clocksource: acpi_pm: mask: 0xffffff max_cycles: 0xffffff, max_idle_ns: 2085701024 ns
[    5.920405] ACPI: button: Power Button [PWRF]
[    6.808043] ACPI: \_SB_.LNKB: Enabled at IRQ 10
[    6.865910] ACPI: bus type drm_connector registered
```

### 3.2 1, 2 and 4 vCPUs (topology lines only)

The complete output of every command is in `results/shipped-i440fx-{1,2,4}c.txt`. The `lscpu` and `dmesg` blocks below are lines filtered by my script from the captured output; the guest did not run a grep for them.

```
$ lscpu
CPU(s):                      1
    Core(s) per socket:      1
    Socket(s):               1
  NUMA node(s):              1
  NUMA node0 CPU(s):         0
$ numactl -H
available: 1 nodes (0)
node 0 cpus: 0
node 0 size: 442 MB
node 0 free: 416 MB
node distances:
node   0
  0:  10
$ lstopo
Machine (442MB total)
  Package L#0
    NUMANode L#0 (P#0 442MB)
    L2 L#0 (6144KB) + L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
  HostBridge
    PCI 00:05.0 (Ethernet)
    PCI 00:12.0 (VGA)
    PCI 00:1e.0 (IDE)
      Block "sr0"
      Block "sda"
$ dmesg | grep -i -E 'numa|srat|acpi|smp|apic'
[    0.146530] No NUMA configuration found
[    1.945943] smp: Brought up 1 node, 1 CPU
[    1.945943] smpboot: Max logical packages: 1
```

```
$ lscpu
CPU(s):                      2
    Core(s) per socket:      2
    Socket(s):               1
  NUMA node(s):              1
  NUMA node0 CPU(s):         0,1
$ numactl -H
available: 1 nodes (0)
node 0 cpus: 0 1
node 0 size: 442 MB
node 0 free: 409 MB
node distances:
node   0
  0:  10
$ lstopo
Machine (442MB total)
  Package L#0
    NUMANode L#0 (P#0 442MB)
    L2 L#0 (6144KB)
      L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
      L1d L#1 (32KB) + L1i L#1 (32KB) + Core L#1 + PU L#1 (P#1)
  HostBridge
    PCI 00:05.0 (Ethernet)
    PCI 00:12.0 (VGA)
    PCI 00:1e.0 (IDE)
      Block "sr0"
      Block "sda"
$ dmesg | grep -i -E 'numa|srat|acpi|smp|apic'
[    0.144729] No NUMA configuration found
[    2.204041] smp: Brought up 1 node, 2 CPUs
[    2.204311] smpboot: Max logical packages: 1
```

```
$ lscpu
CPU(s):                      4
    Core(s) per socket:      4
    Socket(s):               1
  NUMA node(s):              1
  NUMA node0 CPU(s):         0-3
$ numactl -H
available: 1 nodes (0)
node 0 cpus: 0 1 2 3
node 0 size: 441 MB
node 0 free: 399 MB
node distances:
node   0
  0:  10
$ lstopo
Machine (441MB total)
  Package L#0
    NUMANode L#0 (P#0 441MB)
    L2 L#0 (6144KB)
      L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
      L1d L#1 (32KB) + L1i L#1 (32KB) + Core L#1 + PU L#1 (P#1)
      L1d L#2 (32KB) + L1i L#2 (32KB) + Core L#2 + PU L#2 (P#2)
      L1d L#3 (32KB) + L1i L#3 (32KB) + Core L#3 + PU L#3 (P#3)
  HostBridge
    PCI 00:05.0 (Ethernet)
    PCI 00:12.0 (VGA)
    PCI 00:1e.0 (IDE)
      Block "sr0"
      Block "sda"
$ dmesg | grep -i -E 'numa|srat|acpi|smp|apic'
[    0.129135] No NUMA configuration found
[    2.013067] smp: Brought up 1 node, 4 CPUs
[    2.013928] smpboot: Max logical packages: 1
```

`lspci -tv` and `lspci -nn` are identical for 1, 2, 4 and 8 vCPUs (the 8-vCPU output is in 3.1). `/sys/devices/system/node/` always has `node0` only.

### 3.3 Q35 with two root ports (options as shipped; booted on the patched tree only because of the initrd bug)

`results/p0-q35-2ports-4c.txt`. `machine_type: "q35"`, `pcie_root_ports: 2`, no topology options, so only patch 0001 is active:

```
$ lspci -tv
-[0000:00]-+-00.0  Intel Corporation 82G33/G31/P35/P31 Express DRAM Controller
           +-01.0  Device 1234:1111
           +-02.0  Realtek Semiconductor Co., Ltd. RTL-8029(AS)
           +-1c.0-[01]--
           +-1c.1-[02]--
           +-1f.0  Intel Corporation 82801IB (ICH9) LPC Interface Controller
           \-1f.2  Intel Corporation 82801IR/IO/IH (ICH9R/DO/DH) 6 port SATA Controller [AHCI mode]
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
| Loaded (ms) | 752 | 1,996 |
| Cold boot to shell (ms) | 86,291 (load avg 13) | 172,389 (load avg 9) |
| Snapshot bytes / save ms | 68,615,855 / 1,136 | 68,556,584 / 2,440 |
| Restore: started / first command (ms) | 1,833 / 5,709 | 3,402 / 18,700 |
| Browser RSS, all processes, peak (MiB) | 1,748 (largest process 1,362) | 1,912 (largest process 1,525) |
| Console errors | none | none |

The guest sees the same machine in both modes; only the host execution changes. **Parallel mode was slower here, which says nothing about an idle machine.** Four vCPU threads plus the main thread competed with other agents for 4 host cores. Node in parallel mode showed the same effect: 183,466 ms to shell, at load 13, `results/shipped-node-parallel-4c.json`. v64's own rule is that parallel mode is used only when `navigator.hardwareConcurrency` ≥ vCPUs. The 8-vCPU page with COOP/COEP therefore ran cooperatively, with fallback "only 4 host threads" (`results/browser-coi-patched-gpu-8c.json`). GitHub Pages cannot send COOP/COEP headers, so **on GitHub Pages v64 runs cooperatively** unless a service-worker shim (coi-serviceworker) is added, which I did not test. Cooperative mode needs nothing from the server, and it worked.

A first plain-server run while my patched build was compiling took 54,206 ms to shell (`results/browser-plain-4c-try.json`). The spread between runs is load, not the emulator.

## 5. Measurements

Method: wall-clock `performance.now()` in the driver. "Cold boot to shell" runs from `new V86()` to the shell prompt on the serial port, including fetching or reading files. Memory is `process.memoryUsage()` in Node and the summed RSS of Chromium's processes in the browser. **All figures are from a shared 4-core x86 server under load (load average given); they are not phone figures.**

### 5.1 Download size (`results/download-sizes.txt`)

Columns: file, raw bytes, `gzip -9`, `brotli -q 11`, `zstd -19`.

```
src/build/v86.wasm                               3444257     811173     595375     644171
src/build/v86-parallel.wasm                      3348670     759451     548777     596144
src/build/v86-fallback.wasm                      3461016     813128     594458     643776
src/build/libv86.mjs                             1166755     363187     298890     314617
src/build/libv86.js                              1167043     362357     298195     313805
src/build/vcpu-worker.js                         1178673     366617     300860     316870
src/build/cpu-worker.js                          1177277     366293     300950     316659
src/bios/seabios.bin                              131072      65876      60587      62607
src/bios/vgabios.bin                               36352      15948      14455      15164
images/vmlinuz-6.8.0-155-generic                15124872   14890173   14893062   14871589
images/initrd.img                               10241204   10189343   10173430   10181479
images/rootfs.ext4                              67108864   10298791    7355509    7852940
```

What one boot fetched, from Chromium's request log (each file once per V86 instance):

- Cooperative: `libv86.mjs` 1.17 MB, `v86.wasm` 3.44 MB, BIOS 0.17 MB, and the device plugins `v86-bochs-vga.js`, `v86-ne2k.js` and `v86-sb16.js` (0.09 MB together). That is about 4.9 MB raw for the emulator, or about 1.0 MB with brotli.
- Parallel: the same, with `v86-parallel.wasm` (3.35 MB) instead of `v86.wasm`.
- Guest: kernel 15.1 MB, which does not compress further. Then either the initrd (10.2 MB, already gzip) or the ext4 image. The ext4 image is 64 MiB raw and 7.4 MB with brotli; Chromium fetched all of it, with no range requests.
- Lesson snapshot: about 63 to 70 MB (5.4). It is already zstd-compressed inside, so gzip, brotli and zstd-19 save only about 3%.

### 5.2 Cold boot, memory, command latency (Node, as shipped, cooperative, ext4 root)

| vCPUs | Load avg at start | Emulator loaded (ms) | Cold boot to shell (ms) | Guest uptime at `/init` (s, guest clock) | Wasm memory (MiB) | RSS after boot / after tools (MiB) |
|---|---|---|---|---|---|---|
| 1 | 2.91 4.45 5.95 | 222 | 13,434 | 7.4 | 555.1 | 592.9 / 665.6 |
| 2 | 2.98 4.21 5.78 | 184 | 14,263 | 9.5 | 555.1 | 619.5 / 678.5 |
| 4 | 3.38 4.11 5.65 | 203 | 16,811 | 10.62 | 555.1 | 624.1 / 712.2 |
| 8 | 3.11 3.86 5.44 | 167 | 17,997 | 12.66 | 555.1 | 627.9 / 723.5 |

Command latency in ms: first run, then two repeats (`--repeat 3`), as shipped, Node.

| vCPUs | `lscpu` | `nproc` | `numactl -H` | `lstopo` | `lspci -tv` | `lspci -nn` |
|---|---|---|---|---|---|---|
| 1 | 705 / 192 / 183 | 66 / 60 / 43 | 238 / 100 / 75 | 536 / 369 / 266 | 576 / 322 / 423 | 292 / 327 / 429 |
| 2 | 1436 / 229 / 175 | 125 / 75 / 54 | 284 / 90 / 111 | 775 / 269 / 233 | 1108 / 289 / 294 | 499 / 317 / 254 |
| 4 | 1075 / 417 / 451 | 129 / 108 / 86 | 406 / 192 / 174 | 873 / 593 / 483 | 604 / 563 / 360 | 545 / 405 / 347 |
| 8 | 1481 / 599 / 256 | 129 / 79 / 100 | 253 / 141 / 137 | 890 / 536 / 487 | 771 / 404 / 417 | 415 / 407 / 531 |

Patched runs, Node, initrd root, at load average 7 to 10: 4a (4 vCPUs) took 42,255 ms to shell, 4b (8 vCPUs) 36,328 ms, and 4c (8 vCPUs, Q35, switch tree) 56,191 ms. These are not comparable with the table above. The load was 2 to 3 times higher, and the initrd costs about 5 to 8 s to unpack in the guest. A NUMA or sockets cost is not separable from that noise.

### 5.3 Browser

See section 4: about 54 to 112 s to shell under load in cooperative mode. `lscpu` took 5.6 to 21 s there and `lstopo` 3 to 12.5 s. Peak RSS was 1.6 to 1.9 GB for the browser with two V86 instances in sequence (boot, then restore).

### 5.4 Snapshots

The snapshot is taken right after boot at the shell prompt (a lesson start), with `stop()` then `save_state()`.

| vCPUs | Raw `save_state` bytes | + zstd -19 | + gzip -9 | Save (ms) | Restore in same process: started / first command (ms) |
|---|---|---|---|---|---|
| 1 | 68,024,199 | 65,930,501 | 66,347,162 | 901 | 5,253 / 5,574 |
| 2 | 68,856,123 | 66,668,458 | 67,141,307 | 651 | 5,570 / 6,015 |
| 4 | 69,999,701 | 67,788,199 | 68,257,912 | 834 | 6,582 / 7,216 |
| 8 | 70,633,302 | 68,318,820 | 68,768,419 | 851 | 7,624 / 8,901 |

**Restore in a fresh process**, which is how a lesson page would start. Run with `--save-state` and then 3× `--restore`, 4 vCPUs, file 69,299,479 bytes, load average 9 to 10:

| Run | Restore to `emulator-started` (ms) | To first command output (ms) | RSS after restore (MiB) |
|---|---|---|---|
| 1 | 1,374 | 3,515 | 1002.2 |
| 2 | 1,316 | 2,922 | 997 |
| 3 | 1,275 | 3,961 | 1003.8 |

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
$ numactl -H
available: 2 nodes (0-1)
node 0 cpus: 0 1
node 0 size: 206 MB
node 0 free: 161 MB
node 1 cpus: 2 3
node 1 size: 235 MB
node 1 free: 221 MB
node distances:
node   0   1
  0:  10  21
  1:  21  10

$ lscpu
CPU(s):                      4
    Core(s) per socket:      4
    Socket(s):               1
  L2:                        6 MiB (1 instance)
NUMA:
  NUMA node(s):              2
  NUMA node0 CPU(s):         0,1
  NUMA node1 CPU(s):         2,3

$ lstopo
Machine (442MB total)
  Package L#0 + L2 L#0 (6144KB)
    Group0(Cluster) L#0
      NUMANode L#0 (P#0 207MB)
      L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
      L1d L#1 (32KB) + L1i L#1 (32KB) + Core L#1 + PU L#1 (P#1)
    Group0(Cluster) L#1
      NUMANode L#1 (P#1 235MB)
      L1d L#2 (32KB) + L1i L#2 (32KB) + Core L#2 + PU L#2 (P#2)
      L1d L#3 (32KB) + L1i L#3 (32KB) + Core L#3 + PU L#3 (P#3)
  HostBridge
    PCI 00:05.0 (Ethernet)
    PCI 00:12.0 (VGA)
    PCI 00:1e.0 (IDE)
      Block "sr0"

$ ls /sys/devices/system/node/
has_cpu                has_memory             node0                  online                 power
has_generic_initiator  has_normal_memory      node1                  possible               uevent
```

```
$ dmesg | grep -i -E 'numa|srat|acpi|smp|apic'
[    0.345024] ACPI: SRAT 0x000000001FFFFE6C 0000C0 (v03 V86    V86SRAT  00000001 V86  00000001)
[    0.353030] ACPI: SLIT 0x000000001FFFFF2C 000030 (v01 V86    V86SLIT  00000001 V86  00000001)
[    0.359989] ACPI: Reserving SRAT table memory at [mem 0x1ffffe6c-0x1fffff2b]
[    0.360298] ACPI: Reserving SLIT table memory at [mem 0x1fffff2c-0x1fffff5b]
[    0.401149] SRAT: PXM 0 -> APIC 0x00 -> Node 0
[    0.401348] SRAT: PXM 0 -> APIC 0x01 -> Node 0
[    0.401456] SRAT: PXM 1 -> APIC 0x02 -> Node 1
[    0.401519] SRAT: PXM 1 -> APIC 0x03 -> Node 1
[    0.402000] ACPI: SRAT: Node 0 PXM 0 [mem 0x00000000-0x0fffffff]
[    0.402113] ACPI: SRAT: Node 1 PXM 1 [mem 0x10000000-0x1fffffff]
[    0.414337] NUMA: Initialized distance table, cnt=2
[    2.623602] mempolicy: Enabling automatic NUMA balancing. Configure with numa_balancing= or the kernel.numa_balancing sysctl
[    3.872684] smp: Brought up 2 nodes, 4 CPUs
[    3.872879] smpboot: Max logical packages: 1
[    4.947499] pci_bus 0000:00: Unknown NUMA node; performance will be reduced
```

(`lscpu` and `dmesg` lines filtered from the captured output.) A one-socket NUMA split also triggers a kernel warning during SMP bring-up:

```
[    0.234778] WARNING: CPU: 2 PID: 0 at arch/x86/kernel/smpboot.c:473 topology_sane.isra.0+0xf4/0x1a0
```

The cause is that CPUID still describes one package whose L2 is shared by all 4 cores, so the cache crosses a node boundary. Real servers do not look like that. 4b removes the warning, and the 8-vCPU sockets run has no WARNING line. **Remaining:** RAM above 4 GiB is not described (wasm32 v64 caps `memory_size` at 2 GiB anyway). There are no memory-less node or hot-plug flags beyond "enabled", and no HMAT.

### 6.2 (b) Sockets. **Works.**

`cpu_sockets: N` splits `cpu_cores` into N packages. With more than one socket, each socket must have a power-of-two number of cores. That keeps the APIC IDs at 0 to cores-1, which the MADT, SMP startup and the parallel workers assume everywhere, while package = APIC ID >> log2(cores per socket). CPUID leaf 1 (logical count), leaf 4 (cores sharing each cache, cores per package) and leaves 0xB/0x1F (core-level shift and count) now report per package. A Rust unit test covers 2×4. The per-package count is a new Rust static, registered in `gen/state_layout.js`, so snapshots carry it. The MADT is unchanged. With `numa` given one node per socket, everything is consistent. Output from 8 vCPUs, 2 sockets, 2 nodes (`results/p4b-sockets-8c.txt`):

```
$ lscpu
CPU(s):                      8
    Thread(s) per core:      1
    Core(s) per socket:      4
    Socket(s):               2
  L1d:                       256 KiB (8 instances)
  L2:                        12 MiB (2 instances)
NUMA:
  NUMA node(s):              2
  NUMA node0 CPU(s):         0-3
  NUMA node1 CPU(s):         4-7

$ numactl -H
available: 2 nodes (0-1)
node 0 cpus: 0 1 2 3
node 0 size: 206 MB
node 0 free: 178 MB
node 1 cpus: 4 5 6 7
node 1 size: 234 MB
node 1 free: 191 MB
node distances:
node   0   1
  0:  10  21
  1:  21  10

$ lstopo
Machine (441MB total)
  Package L#0
    NUMANode L#0 (P#0 206MB)
    L2 L#0 (6144KB)
      L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
      L1d L#1 (32KB) + L1i L#1 (32KB) + Core L#1 + PU L#1 (P#1)
      L1d L#2 (32KB) + L1i L#2 (32KB) + Core L#2 + PU L#2 (P#2)
      L1d L#3 (32KB) + L1i L#3 (32KB) + Core L#3 + PU L#3 (P#3)
  Package L#1
    NUMANode L#1 (P#1 234MB)
    L2 L#1 (6144KB)
      L1d L#4 (32KB) + L1i L#4 (32KB) + Core L#4 + PU L#4 (P#4)
      L1d L#5 (32KB) + L1i L#5 (32KB) + Core L#5 + PU L#5 (P#5)
      L1d L#6 (32KB) + L1i L#6 (32KB) + Core L#6 + PU L#6 (P#6)
      L1d L#7 (32KB) + L1i L#7 (32KB) + Core L#7 + PU L#7 (P#7)
  HostBridge
    PCI 00:05.0 (Ethernet)
    PCI 00:12.0 (VGA)
    PCI 00:1e.0 (IDE)
      Block "sr0"
```

```
$ dmesg | grep -i -E 'numa|srat|acpi|smp|apic'
[    0.431519] SRAT: PXM 0 -> APIC 0x00 -> Node 0
[    0.431931] SRAT: PXM 0 -> APIC 0x01 -> Node 0
[    0.432024] SRAT: PXM 0 -> APIC 0x02 -> Node 0
[    0.432238] SRAT: PXM 0 -> APIC 0x03 -> Node 0
[    0.432339] SRAT: PXM 1 -> APIC 0x04 -> Node 1
[    0.432451] SRAT: PXM 1 -> APIC 0x05 -> Node 1
[    0.432525] SRAT: PXM 1 -> APIC 0x06 -> Node 1
[    0.432649] SRAT: PXM 1 -> APIC 0x07 -> Node 1
[    4.352430] smp: Brought up 2 nodes, 8 CPUs
[    4.352431] smpboot: Max logical packages: 2
```

```
$ cat /sys/devices/system/cpu/cpu*/topology/physical_package_id | tr '\n' ' '; echo; grep -E 'apicid|physical id' /proc/cpuinfo | paste - - | head -8
0 0 0 0 1 1 1 1
physical id	: 0	apicid		: 0
initial apicid	: 0	physical id	: 0
apicid		: 1	initial apicid	: 1
physical id	: 0	apicid		: 2
initial apicid	: 2	physical id	: 0
apicid		: 3	initial apicid	: 3
physical id	: 1	apicid		: 4
initial apicid	: 4	physical id	: 1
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
$ lspci -tv
-[0000:00]-+-00.0  Intel Corporation 82G33/G31/P35/P31 Express DRAM Controller
           +-01.0  Device 1234:1111
           +-02.0  Realtek Semiconductor Co., Ltd. RTL-8029(AS)
           +-1c.0-[01-04]----00.0-[02-04]--+-00.0-[03]----00.0  NVIDIA Corporation GA100 [A100 SXM4 40GB]
           |                               \-01.0-[04]----00.0  NVIDIA Corporation GA100 [A100 SXM4 40GB]
           +-1c.1-[05]----00.0  NVIDIA Corporation GA100 [A100 SXM4 40GB]
           +-1f.0  Intel Corporation 82801IB (ICH9) LPC Interface Controller
           \-1f.2  Intel Corporation 82801IR/IO/IH (ICH9R/DO/DH) 6 port SATA Controller [AHCI mode]

$ lspci -nn
00:00.0 Host bridge [0600]: Intel Corporation 82G33/G31/P35/P31 Express DRAM Controller [8086:29c0]
00:01.0 VGA compatible controller [0300]: Device [1234:1111]
00:02.0 Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL-8029(AS) [10ec:8029]
00:1c.0 PCI bridge [0604]: Intel Corporation 82801I (ICH9 Family) PCI Express Port 1 [8086:2940] (rev 02)
00:1c.1 PCI bridge [0604]: Intel Corporation 82801I (ICH9 Family) PCI Express Port 2 [8086:2942] (rev 02)
00:1f.0 ISA bridge [0601]: Intel Corporation 82801IB (ICH9) LPC Interface Controller [8086:2918] (rev 02)
00:1f.2 SATA controller [0106]: Intel Corporation 82801IR/IO/IH (ICH9R/DO/DH) 6 port SATA Controller [AHCI mode] [8086:2922] (rev 02)
01:00.0 PCI bridge [0604]: PLX Technology, Inc. PEX 8747 48-Lane, 5-Port PCI Express Gen 3 (8.0 GT/s) Switch [10b5:8747] (rev ca)
02:00.0 PCI bridge [0604]: PLX Technology, Inc. PEX 8747 48-Lane, 5-Port PCI Express Gen 3 (8.0 GT/s) Switch [10b5:8747] (rev ca)
02:01.0 PCI bridge [0604]: PLX Technology, Inc. PEX 8747 48-Lane, 5-Port PCI Express Gen 3 (8.0 GT/s) Switch [10b5:8747] (rev ca)
03:00.0 3D controller [0302]: NVIDIA Corporation GA100 [A100 SXM4 40GB] [10de:20b0] (rev a1)
04:00.0 3D controller [0302]: NVIDIA Corporation GA100 [A100 SXM4 40GB] [10de:20b0] (rev a1)
05:00.0 3D controller [0302]: NVIDIA Corporation GA100 [A100 SXM4 40GB] [10de:20b0] (rev a1)

$ lstopo
Machine (441MB total)
  Package L#0
    NUMANode L#0 (P#0 249MB)
    L2 L#0 (6144KB)
      L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
      L1d L#1 (32KB) + L1i L#1 (32KB) + Core L#1 + PU L#1 (P#1)
      L1d L#2 (32KB) + L1i L#2 (32KB) + Core L#2 + PU L#2 (P#2)
      L1d L#3 (32KB) + L1i L#3 (32KB) + Core L#3 + PU L#3 (P#3)
  Package L#1
    NUMANode L#1 (P#1 191MB)
    L2 L#1 (6144KB)
      L1d L#4 (32KB) + L1i L#4 (32KB) + Core L#4 + PU L#4 (P#4)
      L1d L#5 (32KB) + L1i L#5 (32KB) + Core L#5 + PU L#5 (P#5)
      L1d L#6 (32KB) + L1i L#6 (32KB) + Core L#6 + PU L#6 (P#6)
      L1d L#7 (32KB) + L1i L#7 (32KB) + Core L#7 + PU L#7 (P#7)
  HostBridge
    PCI 00:01.0 (VGA)
    PCI 00:02.0 (Ethernet)
    PCIBridge
      PCIBridge
        PCIBridge
          PCI 03:00.0 (3D)
        PCIBridge
          PCI 04:00.0 (3D)
    PCIBridge
      PCI 05:00.0 (3D)
    PCI 00:1f.2 (SATA)
```

```
$ for d in /sys/bus/pci/devices/*; do echo "$(basename $d) node=$(cat $d/numa_node) class=$(cat $d/class) $(cat $d/vendor):$(cat $d/device)"; done
0000:00:00.0 node=-1 class=0x060000 0x8086:0x29c0
0000:00:01.0 node=-1 class=0x030000 0x1234:0x1111
0000:00:02.0 node=-1 class=0x020000 0x10ec:0x8029
0000:00:1c.0 node=-1 class=0x060400 0x8086:0x2940
0000:00:1c.1 node=-1 class=0x060400 0x8086:0x2942
0000:00:1f.0 node=-1 class=0x060100 0x8086:0x2918
0000:00:1f.2 node=-1 class=0x010601 0x8086:0x2922
0000:01:00.0 node=-1 class=0x060400 0x10b5:0x8747
0000:02:00.0 node=-1 class=0x060400 0x10b5:0x8747
0000:02:01.0 node=-1 class=0x060400 0x10b5:0x8747
0000:03:00.0 node=-1 class=0x030200 0x10de:0x20b0
0000:04:00.0 node=-1 class=0x030200 0x10de:0x20b0
0000:05:00.0 node=-1 class=0x030200 0x10de:0x20b0
```

```
$ lstopo-no-graphics --of console -v --whole-io 2>/dev/null | grep -i -E 'PCI|Bridge|NUMA|Package' | head -40
  Package L#0 (P#0 total=255460KB CPUVendor=GenuineIntel CPUFamilyNumber=6 CPUModelNumber=7 CPUModel=06/07 CPUStepping=3)
    NUMANode L#0 (P#0 local=255460KB total=255460KB)
  Package L#1 (P#1 total=195628KB CPUVendor=GenuineIntel CPUFamilyNumber=6 CPUModelNumber=7 CPUModel=06/07 CPUStepping=3)
    NUMANode L#1 (P#1 local=195628KB total=195628KB)
  HostBridge L#0 (buses=0000:[00-05])
    PCI L#0 (busid=0000:00:00.0 id=8086:29c0 class=0600(HostBridge))
    PCI L#1 (busid=0000:00:01.0 id=1234:1111 class=0300(VGA))
    PCI L#2 (busid=0000:00:02.0 id=10ec:8029 class=0200(Ethernet))
    PCIBridge L#1 (busid=0000:00:1c.0 id=8086:2940 class=0604(PCIBridge) link=0.25GB/s buses=0000:[01-04])
      PCIBridge L#2 (busid=0000:01:00.0 id=10b5:8747 class=0604(PCIBridge) link=15.75GB/s buses=0000:[02-04] PCISlot=1)
        PCIBridge L#3 (busid=0000:02:00.0 id=10b5:8747 class=0604(PCIBridge) link=15.75GB/s buses=0000:[03-03])
          PCI L#3 (busid=0000:03:00.0 id=10de:20b0 class=0302(3D) link=31.51GB/s)
        PCIBridge L#4 (busid=0000:02:01.0 id=10b5:8747 class=0604(PCIBridge) link=15.75GB/s buses=0000:[04-04])
          PCI L#4 (busid=0000:04:00.0 id=10de:20b0 class=0302(3D) link=31.51GB/s)
    PCIBridge L#5 (busid=0000:00:1c.1 id=8086:2942 class=0604(PCIBridge) link=0.25GB/s buses=0000:[05-05])
      PCI L#5 (busid=0000:05:00.0 id=10de:20b0 class=0302(3D) link=31.51GB/s PCISlot=2)
    PCI L#6 (busid=0000:00:1f.0 id=8086:2918 class=0601(ISABridge))
    PCI L#7 (busid=0000:00:1f.2 id=8086:2922 class=0106(SATA))
 depth 1:          2 Package (type #1)
Special depth -3:  2 NUMANode (type #13)
Special depth -4:  6 Bridge (type #14)
Special depth -5:  8 PCIDev (type #15)
Relative latency matrix (name NUMALatency kind 5) between 2 NUMANodes (depth -3) by logical indexes:
```

```
$ lspci -s 03:00.0 -vv
03:00.0 3D controller: NVIDIA Corporation GA100 [A100 SXM4 40GB] (rev a1)
	Subsystem: NVIDIA Corporation Device 134f
	Control: I/O+ Mem+ BusMaster- SpecCycle- MemWINV- VGASnoop- ParErr- Stepping- SERR+ FastB2B- DisINTx-
	Status: Cap+ 66MHz- UDF- FastB2B- ParErr- DEVSEL=fast >TAbort- <TAbort- <MAbort- >SERR- <PERR- INTx-
	Capabilities: [40] Express (v2) Endpoint, MSI 00
		DevCap:	MaxPayload 128 bytes, PhantFunc 0, Latency L0s <64ns, L1 <1us
			ExtTag- AttnBtn- AttnInd- PwrInd- RBE+ FLReset- SlotPowerLimit 0W
		DevCtl:	CorrErr- NonFatalErr- FatalErr- UnsupReq-
			RlxdOrd- ExtTag- PhantFunc- AuxPwr- NoSnoop-
			MaxPayload 128 bytes, MaxReadReq 128 bytes
		DevSta:	CorrErr- NonFatalErr- FatalErr- UnsupReq- AuxPwr- TransPend-
		LnkCap:	Port #0, Speed 16GT/s, Width x16, ASPM not supported
			ClockPM- Surprise- LLActRep- BwNot- ASPMOptComp-
		LnkCtl:	ASPM Disabled; RCB 64 bytes, Disabled- CommClk-
			ExtSynch- ClockPM- AutWidDis- BWInt- AutBWInt-
		LnkSta:	Speed 16GT/s, Width x16
			TrErr- Train- SlotClk- DLActive- BWMgmt- ABWMgmt-
		DevCap2: Completion Timeout: Not Supported, TimeoutDis- NROPrPrP- LTR-
			 10BitTagComp- 10BitTagReq- OBFF Not Supported, ExtFmt- EETLPPrefix-
			 EmergencyPowerReduction Not Supported, EmergencyPowerReductionInit-
			 FRS- TPHComp- ExtTPHComp-
		DevCtl2: Completion Timeout: 50us to 50ms, TimeoutDis- LTR- 10BitTagReq- OBFF Disabled,
			 AtomicOpsCtl: ReqEn-
		LnkCap2: Supported Link Speeds: 2.5-16GT/s, Crosslink- Retimer- 2Retimers- DRS-
		LnkCtl2: Target Link Speed: 2.5GT/s, EnterCompliance- SpeedDis-
			 Transmit Margin: Normal Operating Range, EnterModifiedCompliance- ComplianceSOS-
			 Compliance Preset/De-emphasis: -6dB de-emphasis, 0dB preshoot
		LnkSta2: Current De-emphasis Level: -6dB, EqualizationComplete- EqualizationPhase1-
			 EqualizationPhase2- EqualizationPhase3- LinkEqualizationRequest-
			 Retimer- 2Retimers- CrosslinkRes: unsupported
lspci: Unable to load libkmod resources: error -2

```

What goes wrong, and why:

1. **`numa_node` is -1 for every device**, so `lstopo` puts the HostBridge at machine level, not inside NUMANode L#0 or L#1. On x86, Linux takes a PCI device's node from its host bridge's `_PXM` (`pcibus_to_node()` reads the root bus's sysdata). It does not read `_PXM` on root ports. I tried `_PXM` on the root ports' ACPI devices: it builds, the guest boots, and `numa_node` is still -1 (`results/p4c-gpu-8c.txt`; the code is kept in `patches/experiments/root-port-pxm-state.diff` and is not in the patches). `_PXM` on the single host bridge would put *all* devices on one node, which is wrong for the GPU on root port 1.
2. **What it would take:** a second PCIe host bridge, like QEMU's `pxb-pcie`. That means a second root bus with its own bus range in `src/pci.js`'s configuration routing (today only bus 0 is a root). It also means a second `PNP0A08` device in the DSDT with `_BBN`, `_PXM`, `_PRT` and a `_CRS` carved out of the PCI windows, the firmware having to enumerate it (SeaBIOS only does this when told about extra roots through fw_cfg `etc/extra-pci-roots`), and window assignment for it. **Estimate, not measured: several hundred lines across `pci.js`, `acpi_tables.js`, fw_cfg and platform code, plus tests, and a risk area in SeaBIOS interplay.** I stopped here, because that is where it stops being a clean change.
3. Labelled hack, **tested and rejected**: root can write `/sys/bus/pci/devices/*/numa_node`. The kernel accepts it, logs "[Firmware Bug]: Overriding NUMA node", and taints itself (`tainted` 0 → 2048). `lstopo` still does not move the devices: the HostBridge placement comes from the bus's locality, not from the device file. Captured:

```
$ cat /proc/sys/kernel/tainted; echo 0 > /sys/bus/pci/devices/0000:03:00.0/numa_node; echo 0 > /sys/bus/pci/devices/0000:04:00.0/numa_node; echo 1 > /sys/bus/pci/devices/0000:05:00.0/numa_node; cat /sys/bus/pci/devices/0000:0[345]:00.0/numa_node; cat /proc/sys/kernel/tainted; dmesg | tail -3
0
[   54.671750] pci 0000:03:00.0: [Firmware Bug]: Overriding NUMA node to 0.  Contact your vendor for updates.
[   54.675743] pci 0000:04:00.0: [Firmware Bug]: Overriding NUMA node to 0.  Contact your vendor for updates.
[   54.685280] pci 0000:05:00.0: [Firmware Bug]: Overriding NUMA node to 1.  Contact your vendor for updates.
0
0
1
2048
[   54.671750] pci 0000:03:00.0: [Firmware Bug]: Overriding NUMA node to 0.  Contact your vendor for updates.
[   54.675743] pci 0000:04:00.0: [Firmware Bug]: Overriding NUMA node to 0.  Contact your vendor for updates.
[   54.685280] pci 0000:05:00.0: [Firmware Bug]: Overriding NUMA node to 1.  Contact your vendor for updates.

$ lstopo
Machine (441MB total)
  Package L#0
    NUMANode L#0 (P#0 249MB)
    L2 L#0 (6144KB)
      L1d L#0 (32KB) + L1i L#0 (32KB) + Core L#0 + PU L#0 (P#0)
      L1d L#1 (32KB) + L1i L#1 (32KB) + Core L#1 + PU L#1 (P#1)
      L1d L#2 (32KB) + L1i L#2 (32KB) + Core L#2 + PU L#2 (P#2)
      L1d L#3 (32KB) + L1i L#3 (32KB) + Core L#3 + PU L#3 (P#3)
  Package L#1
    NUMANode L#1 (P#1 191MB)
    L2 L#1 (6144KB)
      L1d L#4 (32KB) + L1i L#4 (32KB) + Core L#4 + PU L#4 (P#4)
      L1d L#5 (32KB) + L1i L#5 (32KB) + Core L#5 + PU L#5 (P#5)
      L1d L#6 (32KB) + L1i L#6 (32KB) + Core L#6 + PU L#6 (P#6)
      L1d L#7 (32KB) + L1i L#7 (32KB) + Core L#7 + PU L#7 (P#7)
  HostBridge
    PCI 00:01.0 (VGA)
    PCI 00:02.0 (Ethernet)
    PCIBridge
      PCIBridge
        PCIBridge
          PCI 03:00.0 (3D)
        PCIBridge
          PCI 04:00.0 (3D)
    PCIBridge
      PCI 05:00.0 (3D)
    PCI 00:1f.2 (SATA)
```

(The kernel's own log lines appear twice: once on the console as they happen, once from `dmesg | tail -3`.)

4. Smaller visible artefacts:
   - The ICH9 root ports advertise a 2.5 GT/s x1 link, so the kernel logs "limited by 2.5 GT/s PCIe x1 link at 0000:00:1c.0" for each GPU.
   - The kernel's NVIDIA quirk logs "Enabling HDA controller". It writes a config register that the endpoint ignores.
   - Real GPUs would also show BARs (16 MiB + 32 GiB + 32 MiB on an A100), an MSI-X capability and IRQs. Adding fake BARs is possible but would consume guest MMIO space (the 32 GiB BAR cannot fit below 4 GiB at all), so I did not add them.

## 7. Project tests

- **As shipped, `make -k ci-tests`** (the CI's image-free suite, Node 24.17.0): 39 min 27 s, at load average 9 to 14. Every prerequisite target passed except `test-glbridge`. Those targets include `rust-test` (133 passed), `platform-contract-tests`, `ios-tests`, `gles-tests`, `acpi-device-tests`, `q35-device-tests` (26/26 PCIe root port), the JIT, x87 and softfloat suites, and `app-check`. In `test-glbridge`, 555 passed and 42 failed. Of the 42, 21 need the `naga` WGSL validator, which is not installed. 18 need files from the sibling repository `speedyHKjournalist/retro-gaming-site`, which CI checks out and I did not. I did not investigate the other 3; all of them are in the graphics bridge. Because a prerequisite failed, `make -k` skipped the recipe's own list of 26 Node tests, so I ran them one by one (`scripts/run-ci-recipe.sh`, `ci-recipe-shipped.log`). 25 passed, including the UEFI shell boot, TPM, default cards, USB, e1000 and the disk services. `tests/persistence/node_file.mjs` failed: it expects a read-only file to be refused for writing, and root can write it. Logs: `ci-tests-shipped.log`, `ci-recipe-shipped.log`.
- **Patched tree:** `make -k rust-test platform-contract-tests acpi-device-tests q35-device-tests multicore-topology-tests`: exit 0 in 8 min 56 s. `cargo test` 134 passed, 0 failed (the shipped tree has 133; the new one is `two_packages_of_four_cores`). `gen/state_layout.js --check` (341 Rust statics classified, one more than shipped: `CORES_PER_PACKAGE`), `gen/cpu_features.js --check`, `tools/cpu_contract.mjs --check` (0 differences), `tests/x64/*`, `tests/smp/topology.mjs` (1–8 cores: "CPUID profile, package/core shifts, cache domains, MADT/fw_cfg/CMOS agree"), `tests/devices/acpi_tables.js` 18/18 with `iasl`/`acpiexec` installed (3 new tests: SRAT/SLIT contents, invalid NUMA layouts, `cpu_sockets`), ACPI device 22/22, AHCI 33/33, PCIe root port 26/26, HPET 11/11, SMBus 8/8, TCO 6/6, SMM 26/26 (`tests-patched.log`).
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
