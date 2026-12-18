# Where a cold v64 guest spends time

17 December 2026 · Private branch `perf/v64-lz4-emulator` from `102c4d4`

[Reproduction](REPRODUCE.md) · [Timings](timings.csv) · [Boot](initcalls.csv)
· [CPU](cpu.csv) · [Compiler](stages.csv) · [Split commands](split.csv)
· [Loader](loader.csv) · [Kernel pages](pages.csv) · [Progress](PROGRESS.md)

**Start with the emulator's opcode lookup.** It is hot during both boot
and compilation, and can be tested without changing the guest. The
other promising target is the cost of faulting the compiler into guest
memory. The guest still has to decompress filesystem data when every
disk block is already present in the browser.

## Controls and scope

Three fresh, uninstrumented controls used the previous benchmark's
existing counters and checks but none of the new diagnostics. Each
uses one x86-64 CPU, 256 MiB guest RAM, t10 settings, Debian C profile,
hardened Linux 6.1.195 LZ4, Chromium 160.0.8195.19 on Linux and four
shared host CPU equivalents. No course setup. Each browser starts
with a fresh context. Machine and HTTP state are discarded between
trials. Host caches and CPU contention may persist. All disks and
runtime bytes are verified before the second clock starts. The harness
rejects any later network request for a runtime resource or disk miss.
This configuration intentionally spends extra memory to remove
network latency. It is a diagnostic guest only.

| Control interval | Median seconds | Min–max |
|---|---:|---:|
| Navigation to Bash prompt | 10.412 | 9.318–10.936 |
| Verified residency to prompt | 7.475 | 7.066–7.883 |
| Residency to first init message | 5.200 | 4.841–5.527 |
| Init loading to handoff | 0.416 | 0.416–0.417 |
| Handoff to prompt | 1.858 | 1.809–1.940 |
| Navigation to checked first result | 21.837 | 19.542–22.296 |
| Source ready to first result | 10.271 | 9.219–10.384 |
| Recompile and run | 3.247 | 3.106–3.562 |

Every control checked Bash, the agent, GCC with `-Wall -O2`, printed
output, exit status, repeat compilation and an invalid program.
Clock origins and raw milestones are in timings.csv. The compiler
probes measure separate workloads. Do not add them to control times.

## Kernel

The stock diagnostic switches expose paired serial messages. Three
serial traces captured 291 initcalls each. Browser wall time between
the start and end lines includes scheduling and console work. Guest
microseconds can disagree. The earlier message span also includes
firmware, kernel decompression, setup and other pre-initcall work.
The first init message appeared after about 110 million guest counter
increments in controls and about 123 million with verbose tracing.
Timing the trace itself as normal startup would overstate the work.

| Kernel function | Median wall ms | Range ms |
|---|---:|---:|
| pty_init | 563 | 453–667 |
| chr_dev_init | 300 | 300–387 |
| param_sysfs_init | 237 | 195–335 |
| ahci_pci_driver_init | 107 | 85–116 |
| inet6_init | 86 | 72–97 |
| kswapd_init | 72 | 63–72 |
| slab_sysfs_init | 48 | 46–50 |

The first item accounts for about 19.4 million guest counts. Keep
the terminals. [Earlier paired trials](../early/README.md) found that
reducing them could delay first output. Character device and sysfs
initialisation are worth profiling further. Disabling drivers or
networking based on these numbers could break other labs.

## CPU emulation

Three serial Chromium profiles sampled the main renderer thread at a
requested 1 ms interval, aligned to navigation via CDP performance
metrics. Fractions below are medians of individual leaf sample shares
including idle. Generated code, other WebAssembly and JavaScript account
for the remaining samples. No host CPU attribution to background
compilers or other threads is possible from this profile.

| v64 function | VM to init | Source to first | Repeat |
|---|---:|---:|---:|
| x64 decode candidates | 14.35% | 12.47% | 12.79% |
| run_long_instruction | 12.27% | 12.40% | 10.11% |
| pages execute_inner | 8.30% | 9.27% | 8.96% |

In the pinned core's src/rust, x64/decode.rs around line 191 searches
the sorted encoding table twice per lookup. Test a precomputed index
into the identical ordered candidate slices with a checked fallback.
Validate every opcode against the current decoder, including invalid
and prefixed encodings. Compare end-to-end wall time, module size,
faults, cache behaviour and memory with alternating fresh controls.
These shares are neither predicted savings nor independent CPU costs.

cpu/cpu.rs around line 3875 handles interpreter fallback, interrupts,
debugging and fault delivery. x64/pages.rs execute_inner wraps translated
page calls and state transitions. Count fallback reasons and instructions
per activation next. Preserve the checks and architectural semantics.

The three profiled runs reached the prompt a median 7.456 s after
residency, with a median 10.044 s first command and 3.368 s repeat.
Pilot cpu1 and kernel2 overlapped briefly and remain in the CSVs with
pilot=1. They are excluded from the tables. A short source archive
check ran during cpu3. Treat small differences as noise.

## First compilation

The project-owned GCC wrapper used wait4 around each child on a new
guest. Start and finish markers were timed in Chromium and matched
to guest instruction counters. In three such trials the median total
was 9.813 s (9.216–10.364) then 3.412 s (3.308–3.622). The process
wrapper, different shell commands and instrumentation perturb the
workload. A faster median than controls is no evidence for a speedup.

| Stage | First ms | Repeat ms | First major faults | Repeat major faults |
|---|---:|---:|---:|---:|
| cc1 including preprocessing | 6,578 | 2,150 | 172 | 0 |
| as | 314 | 122 | 20 | 0 |
| collect2 including linker | 2,135 | 727 | 15 | 0 |
| Program execution | 51 | 31 | 0 | 0 |

The driver, shell and time outside marker pairs account for the remaining
interval. A separate split command run took 3.718 s preprocessing,
3.605 s compiling preprocessed input, 0.444 s assembling, 2.381 s
linking and 0.082 s executing. That launches GCC four times and writes
intermediate files. It does not isolate the preprocessor's intrinsic
cost. Whichever step runs first must bring the compiler into memory.

A separate trace of the wrapper's own children counted 717 syscall
entries from cc1, 163 from as, 154 from collect2 and 50 from hello
in each pass. cc1 issued 94 openat, 41 read and 51 mmap calls.
The trace omits the driver and grandchildren such as ld. Child
accounting includes waited descendants. First and repeat commands
took 9.894 s and 4.152 s with tracing. Counts alone cannot identify
the cost of a syscall or the overhead of tracing it.

One LD_DEBUG=statistics run recorded six process starts per pass.
Reported startup fell from 78.08 to 20.42 million guest ticks, including
46.71 to 11.07 million loading objects and 24.58 to 4.33 million
relocating. Both passes reported 2,102 relocations. Guest ticks are
unsuitable for conversion to host wall time here.

## Why the first run costs more

A major fault can require guest filesystem work even when the block is
already resident in the browser. The C disk uses LZ4 SquashFS. In a
separate [symbol mapping run](pages.csv), the top two translated high
kernel pages during the first build overlapped only LZ4 symbols.
Three such entries in the top eight contributed 347 of 7,798 samples
(4.45%). None appeared in the repeat's top eight. This is page-level
evidence, not exact function timing or the total cost of decompression.
The diagnostic maps page spans to neighbouring guest text symbols
after timing. Inlining, shared pages and untranslated execution limit
attribution. Kernel image compression and later filesystem decompression
are separate operations.

**Reject a blocking full read of cc1.** Two additional fresh wrapper
trials read the executable to /dev/null before issuing GCC. Major
faults in cc1 fell from 172 to 20 and its guest counter delta dropped
from about 214 to 107 million. Neither comparison includes the pre-read
in those two counters. All work is included in the rightmost column.

| Trial | Pre-read s | Build and run s | Combined s |
|---|---:|---:|---:|
| Pre-read 1 | 1.699 | 8.397 | 10.096 |
| Pre-read 2 | 1.792 | 8.249 | 10.041 |
| Ordinary wrapped median | 0 | 9.813 | 9.813 |

There is no demonstrated end-to-end saving in this small series.
After testing opcode lookup, compare a selectively uncompressed
compiler working set against the same files on compressed storage.
Include bytes, verified network cost, memory and full first result.
Preserve fresh guest state and on-demand delivery. No emulator change,
kernel default change, release or public deployment is proposed here.
