# Faster opcode lookup in v64

17 December 2026 · Private investigation on `perf/v64-lz4-emulator` from `717c8dd`

[Trials](RESULTS.md) · [Measurements](results.csv) · [CPU samples](samples.csv)
· [Reproduction](REPRODUCE.md) · [Progress and remaining work](PROGRESS.md)

**Keep the full index for broader testing.** With verified on-demand
reads, it reached Bash sooner in five of five matched comparisons
and completed the first program sooner in four of five. It needs no
guest change. These are local experiments on a shared machine.

| Five fresh sessions each | Original median (range) | Full index median (range) | Median change |
|---|---:|---:|---:|
| Prompt | 8.213 s (7.625–10.205) | 7.517 s (6.642–9.379) | −8.5% |
| Checked Bash command | 8.608 s | 7.816 s | −9.2% |
| First program | 20.758 s (19.022–24.206) | 18.010 s (16.798–22.519) | −13.2% |
| First compile and run alone | 11.033 s | 9.543 s | −13.5% |
| Repeat compile and run alone | 3.752 s | 3.278 s | −12.6% |
| Renderer CPU through first program | 48.43 s | 43.54 s | −10.1% |
| Peak renderer RSS | 712 MiB | 711 MiB | −0.2% |

The table compares medians. Matching observations within each of the
first three blocks and the two subsequent pairs gives median savings
of 0.983 s at the prompt and 1.687 s through first output. The last
pair reached the prompt 0.983 s sooner but finished 1.058 s later,
with a slower compiler command. Keep that reversal in the estimate.
The overlapping ranges and small sample do not establish a universal
speedup. See [all ranges](RESULTS.md) and [individual runs](results.csv).

## Initial three-way comparison

The first three blocks selected the full index for the extra pairs.
Its first-result times were below all three original observations.
The compact index also helped and its range overlaps the full index.
The choice between them is provisional. Compare compact only within
these three blocks, since it was never measured during the later slowdown.

| Median from navigation unless stated | Original | Full index | Compact |
|---|---:|---:|---:|
| First init message | 5.499 s | 4.799 s | 5.004 s |
| Bash prompt | 8.090 s | 6.886 s | 7.210 s |
| Verified Bash command | 8.472 s | 7.087 s | 7.433 s |
| First successful program | 19.874 s | 16.992 s | 18.112 s |
| First compile and run alone | 10.570 s | 9.488 s | 9.603 s |
| Repeat compile and run alone | 3.261 s | 3.262 s | 3.222 s |
| Renderer CPU through first program | 46.29 s | 41.24 s | 44.69 s |
| Peak renderer RSS | 717 MiB | 716 MiB | 721 MiB |

In this first batch the full index saved **1.204 s to the prompt
(14.9%)** and **2.882 s
to first output (14.5%)** by difference of medians. Repeated work
was effectively unchanged here, so the repeat result is less certain.
Each configuration needed a median 24 disk
requests by the prompt and 140 across the full test. The extra bytes
through the first program match the module growth exactly. The ordinary
path consumed about 43.66 MiB of resource bodies by first output,
compared with 242.16 MiB for the full-index RAM experiment. Keep the
on-demand loader.

The explicit Wasm compile and instantiate promises resolved in a
median 6.8 and 1.3 ms for the full index. That timing excludes later
browser compilation work. It cannot explain the seconds to boot.
The improvement still falls well short of the reported two-second
tablet experience. This study did not compare browsers or other
emulators, and the timings cannot predict an Android result.

## What changed

The [earlier profile](../diagnostic/README.md) found that two binary
searches per opcode consumed a substantial fraction of renderer samples.
The new generator groups instruction keys by every bit above the low
byte. Each group has 257 offsets into the original sorted table. Two
adjacent offsets give the exact start and end of the candidate list.
Equal offsets preserve empty lists. The decoder still chooses among
those candidates, checks feature flags and handles invalid instructions.

Round 1 indexes all 22 groups and adds 11,817 bytes to the 3,445,251-byte
Wasm module. Round 2 indexes seven groups and adds 3,845 bytes. Both
fall back to the original search for other keys. Generation rejects
source drift, unsorted keys and offset overflow. No generated catalogue
or compiled artefact is included here.

Rounds 3–15 each change one setting on top of round 1. Rounds 16–17
enlarge the translation cache, alone and with a larger access cache.
The larger module adds 503,351 bytes over control. Rounds 18–20 change
the compiler filesystem on top of round 1. Controls are repeated
measurements and do not count as additional optimisations.

## Measurement boundaries

All timed trials ran serially in a new Chromium 160.0.8195.19 process
and a fresh Debian C development guest with Bash, one emulated x86-64
CPU, 256 MiB guest RAM and hardened LZ4 Linux 6.1.195. Control uses
the earlier t10 emulator with first heat 16,000 and 4,096 recompile
misses. The browser verifies runtime and disk digests on loopback.
The host has four shared CPU equivalents. CPU contention and host
file caches can carry over. No course installation, checkpoints,
client cache hits, added network delay or remote service.

- For the CPU screen, Chromium first reads and verifies 244,629,504
  disk bytes. The screen excludes this step to isolate execution.
  The CSV also gives total times from navigation. Any subsequent disk
  miss or runtime network request fails the RAM trial.
- For the main comparison, timing starts at navigation. The browser
  launches beforehand. Disk reads are on demand. Each of three blocks
  cycles the order so each build runs once in every position. The
  separate profiled runs use RAM and are excluded from the medians.
- The prompt is followed by a checked Bash command, agent round trip,
  writing a short program, listing it, GCC with -Wall -O2, execution
  and verified output. A second compilation and execution and an
  intentionally invalid program check both success and diagnostics.
  Renderer CPU sums threads. Sampled RSS may count shared pages twice.
  Neither is a measure of guest RAM alone.

## What the screen ruled out

Reducing the miss threshold to 1,024 cut interpreter steps through
first output from about 4.18 million to 1.86 million, while increasing
compiled translations from 746 to 806. End-to-end time did not clearly
improve. Disabling bucket dispatch or outlining raised CPU time to
69.74 s or 73.49 s, respectively. Retain both.

Increasing translation slots from 256 to 1,024 reduced page walks from
about 632,000 to 235,000. Round 16 had a particularly quick compiler
command, but took 7.195 s to the prompt after residency. The larger
module and lack of repeated evidence argue against adopting it now.
The screen is exploratory. A single fast observation among many
settings is weak evidence.

## Where the CPU time went

Chromium sampled the main renderer thread at a requested 1 ms interval
on one separate RAM trial per decoder. Through the prompt, lookup
fell from 923 of 6,336 leaf samples (14.6%) to 74 of 5,185 (1.4%).
During the first compile command the same comparison was 1,006 of
8,285 (12.1%) to 82 of 7,111 (1.2%). The remaining interpreter
step and translated page dispatch functions together accounted for
31.4% through the prompt and 24.3% during the first program command.

Sampling includes idle time. Inlining can move cost to callers and
background compiler threads are outside this view. These samples
help explain the wall-time result but cannot predict the saving from
another change. Lower lookup cost alone did little for repeat latency.

## Correctness boundaries

Each build compares candidate pointer and length against the checked
search over all 65,536 low keys, every represented bank slot, adjacent
gaps and extended probes. In isolated native tests, each decoder passed
16 in-tree tests and a 57,344-case differential test against the original.
The private inputs lack the separate legacy decoder test module. The
harness omits its declaration and substitutes minimal CPU state only in
the disposable native test crate. It cannot prove full x86 equivalence.
Both sizes of translation cache passed the nine native paging tests.

The full index also passed the separate base and C browser checks.
Base issued 50 base requests and zero C requests. C development issued
61 base and 281 C requests across the broader suite. Tests covered
editing and history, Ctrl+C, agent and console respawn, base isolation,
9p workspace transfer, Python, archives, pkg-config, static and shared
libraries, pthreads, Hello C output and diagnostics. Only the expected
favicon requests returned 404. These are shared fixtures. No consuming
course was modified or measured.

Every new Wasm module reproduced byte for byte in two offline builds.
The source and original licence files, C objects, reviewed kernel package
and development package records were checked. The study adds no shipped
assets or dependencies. See [licence evidence](../../../../docs/licensing/review-history.md).

## Compiler storage tests

All storage trials keep the full index, the original base image and
the same LZ4 high-compression settings where data is compressed.
The original C image contains 215,617,536 bytes. Round 18 halves its
SquashFS block size from 128 to 64 KiB. Round 19 stores the GCC C
frontend cc1 uncompressed. Round 20 also stores the assembler, BFD
linker, collect2 and libbfd uncompressed.

Two independent builds per layout produced the [same pins](disks.json)
and the exact expanded input stream, including metadata. An initial
preflight caught a changed root directory mode. A subsequent attempt
produced identical images because the packing tool did not apply actions
to synthetic entries. Both were rejected before timing. The harness
now materialises the selected tools in private scratch and checks
the packer's exact list of successful actions. Output order and
fragment placement may change with repacking. Evaluate each layout
as a whole. Total image growth is different from traffic during a
single exercise.

**Keep the original C disk.** All three compile command times
(10.380–10.865 s) fell inside the range of unchanged controls
(10.272–11.068 s). The 64 KiB image added 7.01 MiB of storage for
a single first-result time of 18.603 s, about 0.29 s ahead of the
faster control. The two selective layouts added 12.36 and 13.58 MiB
of actual traffic through first output, without a convincing speedup.
Each timing used a third rebuild checked against its two prior builds.

## What to do next

1. Test the full index and compact alternative on physical Android
   hardware, a separate desktop host and real course workloads. Check
   cold and returning users. Retain the ordinary verified demand path.
2. Profile why instructions fall back to the interpreter and why
   translated pages exit. Record counts per boot and GCC phase before
   changing dispatch. Test one change against the full index at a time.
3. Recover the matching upstream legacy tests, extend whole-machine
   differential coverage and review the generated table with upstream
   maintainers before proposing integration. No contact has been made.
   Any distribution needs new reproducibility, security, source and
   independent licence review and owner approval.

All 42 recorded trials passed, including three instrumented observations.
The two profile acceptance checks are separate. No release, course,
hosting, tag or production path changed.
