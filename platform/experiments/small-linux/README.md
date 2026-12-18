# Small Linux kernels for v64

17 December 2026 · Private investigation on `perf/jslinux-black-box`
from `51e5b40`. [All browser trials](results.csv) ·
[Host compression](compression.csv) · [Reproduce](REPRODUCE.md) ·
[Licence record](../../../docs/licensing/review-history.md#2026-12-17--purpose-built-linux-and-kernel-compression)

**Carry the purpose-built kernel forward for base and C evaluation.**
The median time to a working Bash command fell from 31.01 s to 10.35 s.
The first correct C program finished at 23.39 s instead of 42.78 s.
Most of the time saving was present even with XZ. LZ4 bought additional
startup speed at the cost of a larger download. Keep this private until
hardening, functionality and distribution have been reviewed.

## Cold C development results

Twenty browser trials completed with no failures or timeouts. The table
uses the two stock-kernel controls and the ten confirmation runs.
Values are medians and observed ranges, in seconds unless labelled.
Samples are small and the controls were earlier in the session.

| Metric | Control (2) | Small XZ (5) | Small LZ4 (5) |
|---|---:|---:|---:|
| Boot API returned | 0.31 (0.25–0.38) | 0.25 (0.19–0.30) | 0.27 (0.23–0.58) |
| First serial byte | 9.84 (9.12–10.56) | 3.97 (3.71–4.34) | 1.86 (1.55–2.05) |
| PID 1 loading profile | 21.85 (20.63–23.08) | 8.07 (7.59–9.22) | 6.21 (5.29–6.80) |
| Root handoff | 26.30 (24.96–27.64) | 8.87 (8.39–10.16) | 6.91 (6.16–7.57) |
| Prompt | 30.54 (28.95–32.12) | 11.74 (11.02–13.01) | 9.86 (8.92–10.69) |
| Verified Bash command | 31.01 (29.44–32.57) | 12.22 (11.53–13.50) | 10.35 (9.43–11.39) |
| Agent ping completed | 31.42 (29.92–32.93) | 12.53 (11.91–13.87) | 10.80 (10.04–11.91) |
| First program including startup | 42.78 (41.22–44.34) | 24.87 (23.82–27.91) | 23.39 (22.73–24.72) |
| First compile and run alone | 11.14 (11.08–11.20) | 11.72 (11.08–15.74) | 12.50 (12.29–13.36) |
| Repeat compile and run | 3.84 (3.70–3.98) | 3.27 (2.97–3.82) | 3.28 (3.08–4.03) |
| Peak renderer RSS, MiB | 943 (935–951) | 789 (777–810) | 782 (772–814) |
| Encoded MB at prompt | 23.48 (23.22–23.75) | 13.17 (12.91–13.43) | 14.68 (14.42–14.68) |
| Encoded MB at first result | 53.630 (fixed) | 43.580 (fixed) | 44.829 (fixed) |

The control-to-LZ4 difference was 66.6% for a verified command, 45.3%
for the first result and 17.1% for sampled renderer memory. **The first
compile itself took 1.35 s longer** by group median. The learner still
got the first result 19.39 s sooner. There is no evidence here that
changing the kernel codec accelerates GCC.

In pairs 11–12, 13–14, 15–16, 17–18 and 19–20 we alternated the order.
LZ4 answered the command faster in all five pairs by 2.37, 3.15, 0.67,
0.16 and 2.80 s. The median paired lead at the first serial byte was
2.24 s. LZ4 finished the first program sooner in four pairs, with a
median paired lead of 1.67 s and one loss of 0.82 s. Paired differences
and differences of group medians need not agree.

LZ4 added 1,249,280 bytes over XZ by the first result. At 5 Mbit/s
that takes about 2.0 s to transfer in isolation, at 20 Mbit/s about
0.5 s. These are illustrative costs with no overlap. Test real networks
before choosing a default. XZ is a credible option for constrained links.

## Which change helped?

The control used the signed Debian kernel, the earlier direct loader
for modules, the LZ4 base disk and the lean command line. This is a
controlled comparison against an already tuned guest. The production
rc.3 startup path and a real course workspace were not timed here.

| Component | Control bytes | Small XZ bytes | Small LZ4 bytes |
|---|---:|---:|---:|
| Linux boot image | 8,267,712 | 2,446,336 | 3,695,616 |
| Early archive | 2,545,684 | 38,980 | 38,980 |
| Base SquashFS | 35,450,880 | 29,011,968 | 29,011,968 |

The reduced Linux 6.1.195 build targets one emulated x86-64 CPU. It
uses the Debian source and patches, size optimisation, serial console,
AHCI storage, SquashFS, overlay, virtio, 9p and other required features
built in. The private helper copies skip module loading. The early
archive drops the module directory and the repacked base drops the
old module tree. File contents, links and modes were compared after
repacking. Bash, GCC, the C disk and the stock v64 module remain in
place. No checkpoint, new prefetch, compiler warmup, emulator patch
or required backend is involved.

The stock-to-small comparison includes **all** those kernel and boot
changes. Only comparisons between the small images isolate compression
format and its decoder. All seven have the same inner 14,478,068 bytes
including relocations. [Pinned digests](kernels.json) include the final
boot image, resolved configuration and decompressed input for each.

### Screening

One run each. Times in seconds from navigation. The first serial byte
includes boot setup and is only a proxy for early kernel work. The first
program includes the shell test, agent ping and creation of the C file.

| Run | Kernel | Bytes | First serial | Prompt | Bash command | First program |
|---|---|---:|---:|---:|---:|---:|
| 01 | gzip, traced base | 3,105,792 | 0.83 | 8.68 | 9.22 | — |
| 02 | Control | 8,267,712 | 9.12 | 28.95 | 29.44 | 41.22 |
| 03 | gzip | 3,105,792 | 1.77 | 9.40 | 9.87 | 21.31 |
| 04 | XZ | 2,446,336 | 3.96 | 11.53 | 11.99 | 24.27 |
| 05 | LZ4 | 3,695,616 | 1.35 | 8.73 | 9.24 | 21.96 |
| 06 | Zstandard | 2,819,072 | 2.15 | 11.65 | 12.15 | 24.83 |
| 07 | LZO, rejected | 3,470,336 | 1.91 | 9.58 | 10.03 | 22.76 |
| 08 | bzip2 | 3,036,160 | 5.45 | 13.36 | 13.84 | 25.76 |
| 09 | LZMA | 2,565,120 | 6.11 | 12.95 | 13.30 | 25.03 |
| 10 | Control | 8,267,712 | 10.56 | 32.12 | 32.57 | 44.34 |

The separate base trace showed the Linux version at 2.10 s, AHCI
initialisation at 4.68 s, /init execution at 5.70 s and handoff at
6.25 s. Extra logging changes timings. Only the C runs used the default
log level. Gzip had the fastest single first program and merits a repeated
comparison. The two finalists were selected for fastest command and
smallest download, so these screening observations do not count in the
confirmation sample.

## Host compression speed

A second experiment ran **20 compressor settings** three times each on
the same verified inner input. [All 60 timings](compression.csv) include
process startup, pipe I/O and compression on the host. Every setting
produced repeatable bytes and decoded to the original input. All six
retained Kbuild streams were reproduced. Bytes below exclude the boot
wrapper and optional Linux size trailer. Host speed cannot predict time
spent in the emulated decoder.

| Setting | Stream bytes | Median host ms | Browser tested |
|---|---:|---:|---|
| LZ4 level 1 | 4,370,702 | 39.7 | No |
| LZ4 level 6 | 3,659,416 | 171.9 | No |
| LZ4 level 9 | 3,651,262 | 298.3 | Yes |
| LZ4 level 12 | 3,643,187 | 970.8 | No |
| gzip level 6 | 3,062,381 | 508.0 | No |
| gzip level 9 | 3,055,068 | 858.5 | Yes |
| Zstandard level 3 | 3,259,090 | 83.8 | No |
| Zstandard level 22 | 2,694,206 | 5,416.6 | Yes |
| bzip2 level 9 | 2,995,096 | 1,248.8 | Yes |
| XZ with x86 filter | 2,398,988 | 5,040.4 | Yes |
| LZMA level 9 | 2,524,290 | 5,376.7 | Yes |

LZ4 level 6 added 8,154 bytes over level 9 and reduced median host time
by 42%. The absolute saving of 126 ms is small relative to building
Linux. Retain the tested Kbuild setting for now. Exclude LZO because its
stdin timestamp breaks byte reproducibility. Never relax an integrity
pin to recover that timing.


## What the browser measured

Fresh Chromium 160.0.8195.19 and guest per run. Loopback HTTP, Playwright
1.66.0, four shared host CPU equivalents, 768 MiB guest RAM and one
virtual x86-64 CPU. The host may cache files. Timing begins at navigation
and includes browser-side verification, firmware, boot and on-demand
storage. The browser process launch, private preparation and prior source
checks are outside that interval. Controls and variants used identical
lean kernel arguments with ACPI and i8042 probes disabled. The unchanged
site inventory was checked during disk assembly, then checked again by
the runner for subsequent trials. No concurrent kernel builds during
timing. No public site, external VM or learner data was used.

In the CSV, timestamps are milliseconds from navigation except for
repeat_duration. The shell column is the first prompt. Interactive
requires a successful Bash command and another prompt. Agent readiness
and the completed ping are separate milestones. Each C trial writes
a fresh source, verifies two builds and executions of Hello, C! and
checks rejection of invalid C. This is a minimal command workload.
It excludes real course installation. Traffic sums encoded resource
bodies, excluding headers. Peak RSS samples renderers about every
300 ms and can double-count shared memory or miss a brief peak.

## Follow-up work

1. Repeat the small build with reviewed security settings. Tinyconfig
   resolved CPU_MITIGATIONS and FORTIFY_SOURCE off. The existing guest
   command line also uses mitigations=off and random.trust_cpu=on.
   Retain stack protection, KASLR support, seccomp filtering and strict
   kernel RWX, and validate security, entropy, clocks and isolation
   independently before broad use. A requested Kconfig option is no
   guarantee it survives dependency resolution.
2. Compare hardened LZ4, gzip and XZ in randomized blocks with more
   contemporaneous controls, slower links, warm caches and actual course
   startup. Measure how much comes from removing module loading versus
   changing the kernel itself. Separate emulator tuning can follow.
3. Keep a role-specific feature matrix. This kernel omits loadable
   modules, SMP, BPF_SYSCALL and Netfilter. It is unsuitable for the
   planned eBPF and firewall labs. Networking, CUDA, Slurm and multi-guest
   behaviour have not been qualified. Preserve a general-purpose path
   until those profiles have independent coverage.
4. Reconcile package inventories with the removed files. Complete the
   corresponding-source, notices, licence and independent review work
   for any proposed distribution. Existing release hashes cannot cover
   these different bytes. Keep deployment and publication on hold.

## Compatibility and checks

Both LZ4 profiles passed the separate Chromium acceptance suite,
including a deliberate disk hash mismatch, Bash editing and completion,
history, Ctrl+C, guest timeout recovery, console and agent respawn.
Base requested 50 base chunks and zero C chunks. C requested 61 base
and 281 C chunks. Course import over 9p, archives, Python, Make,
pkg-config 1.8.1, static and shared clients, pthread compilation and
a failing compiler diagnostic passed. The C guest lacks perf. These
were untimed functional tests using a synthetic workspace.

Two builds produced identical helpers, member lists and notices.
The revised initramfs and base image matched byte for byte when
assembled again from the same verified direct disk.

A second clean Debian source extraction and full kernel build reproduced
the six retained boot images and configs byte-for-byte. Repeating the
LZO test with a fixed epoch and identical input yielded different stream
digests. Only byte positions 29, 36 and 38 changed in these samples,
consistent with the timestamp and header checksum. Both streams decoded
to the same verified kernel. LZO failed the reproducibility check.

The local verification run recorded 118 Python tests passed, one
historical rc.2 archive readback skipped for missing inputs, and 11
Node tests passed. Source screening, distribution and rc.3 preflights,
the private preview, starter browser exercise and original rc.3 delivery
verification passed. No hosted CI, distribution approval, merge or
publication. See the licence record for scope.
