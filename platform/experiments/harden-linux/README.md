# Hardened Linux and the first C Foundry lesson

17 December 2026 · Private branch `perf/jslinux-black-box` from
`1a30924` · [Trials](results.csv) · [Statistics](summary.csv) ·
[Reproduction](REPRODUCE.md) · [Licence evidence](../../../docs/licensing/review-history.md#2026-12-17--hardened-kernel-and-c-foundry-workloads)

**Keep hardened LZ4 as the leading local candidate. Profile workspace
setup and the first lesson command next.** A working course prompt takes
about 31 seconds, although the first Bash prompt appears in under ten.
The actual first C lesson finishes in a median 59.06 seconds. The
[earlier minimal C result](../small-linux/README.md) of 23.39 seconds
does not predict this workload.

## Cold browser comparison

All 12 runs passed. Times below are medians from navigation in seconds,
with observed ranges for the two hardened configurations. The two
controls used the previous purpose-built LZ4 configuration and the same
course files. They give a limited estimate of the hardening cost.

| Metric | Previous LZ4 (2) | Hardened LZ4 (5) | Hardened gzip (5) |
|---|---:|---:|---:|
| First serial output | 1.54 | 1.91 (1.78–2.01) | 2.29 (2.08–2.33) |
| Root handoff | 5.68 | 6.75 (6.67–7.17) | 7.60 (7.05–7.74) |
| Bash prompt | 8.35 | 9.49 (9.32–9.95) | 10.38 (10.23–10.67) |
| Guest agent ready | 8.72 | 9.80 (9.69–10.37) | 10.66 (10.54–11.05) |
| Workspace setup alone | 22.30 | 20.77 (20.10–22.25) | 21.15 (20.43–22.24) |
| Course prompt | 31.10 | 31.15 (29.87–31.95) | 31.83 (31.15–33.36) |
| First lesson command alone | 27.32 | 28.27 (27.34–31.61) | 29.48 (27.76–30.06) |
| First successful result | 58.41 | 59.06 (57.34–63.56) | 61.34 (59.60–62.75) |
| Repeat command alone | 6.12 | 5.88 (5.51–6.86) | 6.17 (6.02–6.99) |
| Kernel, decimal MB | 3.70 | 4.37 | 3.50 |
| Download at course prompt, MB | 25.26 | 25.94 | 25.07 |
| Download at first result, MB | 57.51 | 58.18 | 57.32 |
| Peak renderer RSS, short runs only, MiB | 992 | 1,002 | 993 |

The hardened LZ4 median moved 1.14 s later at Bash, only 0.05 s later
at the course prompt and 0.65 s later at the first result relative to
the two controls. Several hardening changes were applied together.
This sample cannot establish each option's cost or rule out a regression.

### Compression trade-off

Both hardened images decoded to identical 15,823,784-byte kernel and
relocation data. The resolved configs differ only by codec. Alternating
which ran first gave five pairs. Positive values favour LZ4.

| Seconds saved by LZ4 | Pair 1 | Pair 2 | Pair 3 | Pair 4 | Pair 5 | Median paired saving |
|---|---:|---:|---:|---:|---:|---:|
| Bash | 0.29 | 0.46 | 1.34 | 0.94 | 0.90 | 0.90 |
| Course prompt | 0.88 | −0.09 | 1.41 | 1.96 | 1.15 | 1.15 |
| First result | 3.03 | 1.55 | −0.81 | 0.72 | 3.29 | 1.55 |

Paired differences and differences between group medians answer slightly
different questions. The 868,352 extra bytes of LZ4 would take 1.39 s
to transfer at 5 Mbit/s or 0.35 s at 20 Mbit/s in isolation. Test real
networks before choosing a default. Five pairs cannot establish a
reliable first-command advantage, especially with a reversal and
variable Python and compiler work.

### What the learner experiences

Both kernels meet the exploratory 15 s target for the underlying
prompt. Neither consistently delivers a course prompt within 30 s.
Four of five LZ4 runs and one of five gzip runs delivered the first
successful program in under a minute. None met the desirable 30 s
first-program goal.

The workspace archive contains 1,527 files and 7,772,587 uncompressed
bytes. Setup includes duplicating the 1,279-file native tree. Browser
file insertion took milliseconds once the files had been fetched.
The large interval follows insertion. Time extraction, copying, Python
worker readiness and the first Make command individually in the next
course experiment. Preserve the starter tree, reset behaviour, course
integrity and both licensing and source obligations. Avoid exposing the
underlying Bash prompt as a signal that course commands are ready.

### Extended validation

Both hardened kernels passed the actual Chapter 38 library exercise,
including its ABI and value checks, followed by all 27 distinct Part 1
examples. The guest reported the expected mitigation and trust options,
enabled userspace address randomisation and a successful nonblocking
32-byte random read. Those checks were made after the lesson commands.
Early entropy availability and entropy quality remain separate questions.
The fresh rebuild overlapped part of the final extended checks **after**
the timed repeat. Treat the extra commands as functional passes only.
This did not test every course exercise, reference solution, or lab.
## What was tested

On 17 December 2026 we timed a fresh Chromium 160.0.8195.19 instance
per run on Linux with four shared CPU equivalents. One emulated x86-64
CPU, 768 MiB RAM and the original rc.3 v64 Wasm were identical across
trials. The [input register](course.json) binds C Foundry revision
`f2298336513007893a62746c25871af55816d7cd` to the original course
archive and startup script, plus an independently assembled support
archive. The latter matched the output of the course packaging
procedure including the existing warm-up helper. No C Foundry changes.

A local HTTP server serves the verified static files and private course
exchange inputs for one trial only. Browser checks start at navigation
and include SHA-256 verification of all three course inputs before
boot. The guest receives the original bundle, support and startup files
through 9p after the console prompt and agent are available. The course
startup script launches the example worker, extracts the archive, saves
the native starter tree and launches other workers. A course prompt
and the course readiness marker are both required. Then each VM runs
`make example EXAMPLE=first-program-1 RUN_ONLY=1` twice. Both must
produce the expected greeting and exit successfully.

This exercises the actual course workload through the shared v64 browser
harness. It excludes the course page, terminal rendering and the old
rc.2 machine adapter. Browser process launch, private staging and build
verification are outside the interval. No interception, warm browser
cache, checkpoint or in-guest prewarming beyond the original course
startup. Host page cache and host load can vary. Results do not measure
a public CDN or a learner's network.

### Security changes

The comparison uses the prior built-in driver kernel with a deliberately
narrow base/C feature set. It enables CPU mitigations, page-table
isolation support, retpolines, fortified string and memory operations,
hardened user copies, randomized kernel stack offsets, allocation-time
zeroing and SLUB with randomized and hardened freelists. The build
checks the actual resolved configuration. Runtime arguments change
from disabled mitigations and trusted CPU randomness to automatic
mitigations and no implicit trust in CPU or bootloader randomness.
Previous stack protection, KASLR support, strict kernel RWX and seccomp
filtering remain required. The prior LZ4 settings survive only as the
two historical controls. All use the same boot archive and layer files.

Configuration support does not prove a particular mitigation is active
in an emulated CPU or establish isolation between untrusted workloads.
Randomness availability is distinct from entropy quality. This is a
compatibility and timing study. It does not qualify the guest for
security-sensitive work, networking labs, eBPF or firewall courses.

### How to interpret the counters

[Raw measurements](results.csv) are milliseconds from navigation except
for the three duration columns ending in _ms. `prompt` is the first
Bash prompt. `install` waits for both the agent and console. `uploaded`
marks file insertion, before extraction. `workspace` is the course
prompt. `first` and `repeat` include returning to that prompt. The
first command includes Make, Python, compilation, linking and execution.
Changes in that duration cannot be attributed solely to compiler speed.
Resource counts are encoded response bodies and exclude HTTP headers.
Peak renderer RSS samples can double-count shared pages and miss spikes.
The two extended trials run longer so their peaks are reported only in
the raw table. Medians of stages need not add up to the overall median.

## Verification and next decision

A second full build from newly extracted verified sources matched the
first gzip and LZ4 images and both resolved configurations byte for
byte. The kernel, configuration and decoded payload SHA-256 values
are recorded in [pins.json](pins.json).

Both codec variants separately passed the base and C development
browser acceptance suite. Both rejected a disk digest mismatch and
passed editing, recovery and console and agent restart checks. Each
base run requested 50 base and zero C chunks. Each C run requested
61 base and 281 C chunks and exercised course transfer, Python,
pkg-config 1.8.1, Make, static and shared clients, pthreads and compiler
diagnostics.

The staged local run had 123 Python tests and 11 Node tests pass. One
historical rc.2 archive readback was skipped for missing inputs. The
private preview and starter exercise passed. The measurements and CSV
summary regenerated from private logs. No hosted CI, merge, publication
or independent distribution approval. The release hold remains.

Before a production proposal, isolate the course setup and first-command
costs with finer measurements, check performance on representative
connections and hardware, complete a security review and reconcile the
changed kernel and boot inventory against source and notice obligations.
Keep the C Foundry input files private. See the licensing record.
