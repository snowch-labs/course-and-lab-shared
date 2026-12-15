# Where Browser Linux startup time goes

[Cold restore and multi-machine follow-up](cold/RESULTS.md)

Branch `perf/v64-startup-investigation` · [Reproduce the measurements](README.md)

**A clean in-session reset looks promising. A faster first visit is still
unproven.** Boot and course preparation dominate here. Warm HTTP caching
eliminated measured network payloads and still left a long wait. Keep
rc.2 unchanged. Prioritise guest boot profiling, course worker scheduling
and a local reset prototype.

[Per-run metrics](evidence/runs.csv) · [Resource traces](evidence/runs.jsonl) ·
[Interrupted attempt](evidence/interrupted.txt)

## Evidence from the course workload

We tested the published [v0.1.0-rc.2](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.2)
at `ae73989ff76392a39b0841186f9fb68d30123b42`. The 1,412,157,440 byte archive
matched SHA-256 `d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a`.
We used the supported exporter, all three static trees and the release loader
and manifest pins. This was a loopback test. No live deployment or release change.

The supplied Phase 2 pairs are the historical comparison. Alpine v86 reached
a prompt in 37.4 and 61.8 seconds. The embedded Debian pilot took 99.6 and
140.8 seconds. Its first commands saved 64.8 and 91.5 seconds, leaving total
first-result advantages of only 2.6 and 12.6 seconds. The second pair's
reported renderer RSS at readiness was 1,374 vs 748 MiB. The guest OS, RAM,
emulator, terminal and workload conditions all differed. These data show the
symptom. They cannot attribute a difference to the instruction set alone.
We did not rerun Alpine or the full Part 1 suite.

### Measurement boundary

Debian 13, Chromium 156.0.8078.79, headless, four shared CPU quota, Linux
procfs. One measured browser at a time for the five pairs, no concurrent
builds or other test suites. Renderer CPU accounted for roughly 95–98% of
measured cgroup CPU in those runs. Host scheduling outside the quota was
uncontrolled. A fresh Chromium process started each time. Each pair began
with an empty temporary profile. Warm reused only that profile, including
the ordinary immutable HTTP cache. Every new VM started from reset and
verified the files again. Host filesystem caches could remain warm throughout.

The pinned private course commit was `f2298336513007893a62746c25871af55816d7cd`.
We staged its real course archive, support tar, machine adapter, shell
initialisation and Python workers. We drove the guest's actual ttyS0 in a
minimal document. The surrounding page, embedded terminal rendering,
resize traffic and UI automation are outside this comparison. The course
adapter verifies its three inputs before boot. Its install uses the same 9p
file transfer and shell startup as the pilot.

The clock starts **before launching Chromium**. The prompt must follow
LAB_READY. A separate echo with a split token must return the expected
line before we call the shell interactive. We then run
`make example EXAMPLE=first-program-1 RUN_ONLY=1` twice through the
shell, including base64 output capture, checking a zero exit code and the
final greeting `Hello, C!`. Repeat is a second invocation with warmed
guest caches. All timing tables use wall seconds. Medians and ranges
are computed independently, so median stages need not sum to median totals.

### All five paired runs

| Pair | Cold shell | Warm shell | Cold first result | Warm first result | Cold repeat duration | Warm repeat duration |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 240.42 | 225.74 | 381.11 | 351.61 | 51.09 | 33.69 |
| 2 | 226.57 | 222.26 | 351.93 | 340.18 | 41.18 | 32.85 |
| 3 | 207.88 | 134.67 | 300.41 | 239.18 | 22.87 | 24.19 |
| 4 | 152.43 | 88.06 | 215.23 | 153.06 | 20.49 | 13.88 |
| 5 | 71.50 | 68.40 | 104.64 | 109.77 | 7.67 | 10.36 |

**The host got much faster over time.** The first and last cold runs
loaded the same number of bytes and compiled similar numbers of translated
blocks. Even launch time varied. Pair 5 was restarted after an environment
interruption. Warm always followed cold. Across pairs the median within-pair
shell saving was 14.69 seconds, much smaller than the 73.21 second difference
between independent medians. In pair 5 the warm first program was 5.13 seconds
slower. The data do not support assigning the observed gap to caching.

**Exceptions retained.** In the initial unextended cold trial the guest
agent answered at 157.03 seconds. Workspace preparation began, then the
adapter's 240-second timer expired at 247.28 seconds from launch. Its warm
counterpart reached shell / first / repeat completion at 218.97 / 349.77 /
380.19 seconds. It reused a partially populated cache. Both pilot runs are
separate from the five pairs. For the pairs, a host diagnostic recorded
the original watchdog deadline and allowed up to 480 seconds for startup.
None crossed the adapter deadline, which starts after VM construction.
The interrupted fifth cold attempt reached first console output at 16.227
seconds, then lost its process. Its partial log is separate. No failed run
is assigned an artificial completion time.

### Timeline

Each cell gives median (minimum–maximum). Rows marked cumulative start
at browser launch. Other rows are durations between events.

| Milestone or interval | Cold, n=5 | Warm, n=5 |
| --- | ---: | ---: |
| Browser launch and diagnostics connection | 1.544 (0.594–2.399) | 1.986 (0.372–2.844) |
| Loader and adapter imported, cumulative | 2.079 (0.767–3.189) | 2.433 (0.483–4.542) |
| Course verification through manifest digest | 0.168 (0.070–0.366) | 0.084 (0.037–0.144) |
| Verified boot assets and module import to Wasm start | 1.259 (0.478–2.116) | 0.351 (0.238–1.660) |
| Main WebAssembly compile and instantiate call | 0.023 (0.011–0.059) | 0.045 (0.015–0.106) |
| Return from Wasm to emulator started | 0.309 (0.128–0.434) | 0.323 (0.085–0.719) |
| Emulation to first disk chunk beyond headers | 87.347 (32.623–103.743) | 62.085 (30.004–101.183) |
| That request to guest agent | 27.115 (11.728–39.500) | 18.181 (10.664–37.927) |
| **Agent ready, cumulative** | **117.703 (45.939–148.534)** | **83.829 (41.526–140.456)** |
| Install through native worker launch | 3.802 (1.155–4.319) | 1.983 (1.104–3.850) |
| Worker launch through workspace ready | 85.443 (24.098–90.027) | 48.724 (25.543–83.974) |
| Full agent-to-prompt interval | 89.886 (25.361–94.041) | 50.426 (26.708–87.888) |
| Shell echo round trip | 0.293 (0.201–0.377) | 0.226 (0.165–0.419) |
| **Interactive, cumulative** | **207.882 (71.501–240.423)** | **134.674 (68.400–225.738)** |
| First Make invocation | 92.527 (33.138–140.689) | 104.503 (41.366–125.873) |
| **First useful result, cumulative** | **300.409 (104.639–381.112)** | **239.177 (109.766–351.611)** |
| Repeated Make invocation | 22.872 (7.666–51.094) | 24.186 (10.363–33.694) |

### Memory and I/O

Sum of Linux VmRSS across Chromium renderer processes, MiB. Shared pages
can count twice. Peaks include once-per-second samples and milestone samples,
so short peaks may be missed. The CDP sample is asynchronous with the mark.

| Point | Cold median (range) | Warm median (range) |
| --- | ---: | ---: |
| Agent | 644 (613–655) | 670 (609–724) |
| Interactive | 718 (704–763) | 774 (741–840) |
| First result | 926 (917–944) | 969 (954–978) |
| Repeat | 954 (938–956) | 974 (965–996) |
| Sampled peak | 962 (958–978) | 1,012 (985–1,022) |

All ten runs requested the same 37 disk parts through the agent and the
same 167 through first output. The shell boundary varied by one part as
workers overlapped. Cold payloads were 28,882,040 bytes through agent,
35,173,496–35,435,640 through shell and 62,960,760 through first result,
including the course files. No new parts were needed for repeat. Warm
fetched zero network body bytes for the measured resources in every pair.
The initial HTML is excluded. HTTP headers are excluded. Payload sizes
come from Resource Timing, not guest block counts.

Median summed disk fetch intervals through the shell were 1.95 seconds
cold and 1.04 warm. Corresponding sums for all SHA-256 calls were 0.160
and 0.128 seconds. These durations overlap other work. Even treating all
of them as serial would not explain minutes of waiting. Remote latency,
bandwidth and cache eviction could change this conclusion.

## What dominates the wait

1. **Booting the emulated guest** consumed a cold median of 116.57 s
   from browser connection to agent. Most of that preceded the first
   non-header disk request. Optimising the disk path cannot recover
   those 87.35 s. The renderer used 351 CPU seconds by the agent, 577 by
   the shell and 776 by first output (cold medians). These are summed
   thread times, including background translation and browser overhead.
   They can exceed wall time even with a single virtual CPU. The browser
   observed 2,164 dynamic Wasm instantiations by the agent and 2,907 by
   the shell. The inexpensive initial Wasm call misses this later work.
2. **Course preparation** occupied another 89.89 s to the prompt.
   Nearly all came after launching the first Python worker. This overlaps
   archive extraction, copying, imports and other setup on a single guest
   core. Assigning that whole interval to the worker would be misleading.
3. **Executing the first command** added 92.53 s after the cold prompt.
   That includes Make, process startup, compiler and linker work, execution,
   worker contention and result capture. Repeat fell to 22.87 s. Make can
   reuse outputs. Only the minimal test invokes GCC unconditionally twice.
4. **Browser preparation, verification, I/O and communication** were
   comparatively small here. The cold shell echo took 0.29 s. The separate
   extraction test fetched, verified and delivered the course archive to
   the host share in 0.043 s. Guest reads and unpacking happen afterwards.

### Inside boot

The following probes are single observations in the faster host period.
They were separate boots. Do not add their durations to the five-pair
medians. Extra serial output and polling can perturb execution.

In the verbose kernel run the emulator started at 1.17 s. First output was
at 1.40, Linux version at 8.62, PCI at 14.76, clock switch at 17.58, unused
kernel image freed at 24.13 and /init at 24.94. The 7.46 s to the version
line includes firmware, decompression and early kernel execution. There
was no reliable separate decompressor marker. The first SCSI disk appeared
at 30.47, SquashFS registered at 30.71, data beyond disk headers started at
32.04, the agent responded at 43.86 and the shell at 44.03. Registration
is not a mount. This guest uses the shared init script and a Debian
filesystem. There is no evidence here of a conventional desktop service
boot to trim.

A separate marked initramfs reached the init script at 25.54 s. Module
insertion took 4.39 s, disk settling 0.82 s, probing and mounting both
SquashFS layers 0.90 s and the overlay mount 0.063 s. Switch-root at
33.30 s to agent at 41.85 s took 8.56 s. This last window includes
userspace and demand reads. Later compressed reads also happen during
course setup and compilation. We cannot isolate decompressor CPU from
emulation and translation with these markers. The first probe's parser
missed serial markers and is retained as mounts 1. Only mounts 2 supplied
these intervals.

### Controlled changes to the shared workload

All rows below start with an empty browser profile and fresh VM. The shell
times include an echo. The minimal workspace is written immediately after
that echo, before the timed first GCC result. The two controls bracketed
the exploratory series. Each other configuration ran once.

| Configuration | Interactive | First result from launch | Repeat duration | Peak MiB |
| --- | ---: | ---: | ---: | ---: |
| Base disk only | 49.38 | — | — | 668 |
| C disk, minimal control 1 | 45.83 | 56.78 | 3.63 | 791 |
| Four verified prefetch readers per disk | 41.22 | 52.67 | 3.58 | 777 |
| Synchronous translation publication | 41.71 | 53.56 | 3.31 | 769 |
| C disk, minimal control 2 | 45.75 | 58.60 | 3.61 | 826 |

The base used 35 parts through shell versus 37 with C. It was slower
in this sample, so there is no case for removing the development disk.
A plain C shell was available before the minimal file was created. Contrast
this with 71.50 s to the fully prepared course shell in cold pair 5.
The course command also does more work than the direct GCC probe.

Prefetch and synchronous publication each appear to save about four
seconds against the two controls. Other unoptimised boots in the same
period reached the prompt in 41.84–44.03 s. That spread and the small
measured disk cost make the apparent wins uncertain. Synchronous mode
had no intercepted asynchronous translation calls. It still translated
guest code. Repeat with randomised order, multiple machines, throttled
networks and a responsiveness trace before changing either default.

| Milestone | Measured 256 KiB chunks | Modelled 512 KiB | Modelled 1 MiB |
| --- | ---: | ---: | ---: |
| Agent | 37 / 8.93 MiB | 24 / 11.43 MiB | 15 / 14.43 MiB |
| Shell | 61 / 14.93 MiB | 37 / 17.93 MiB | 23 / 22.43 MiB |
| First | 167 / 41.43 MiB | 101 / 49.93 MiB | 61 / 60.43 MiB |

This replays the first cold request IDs grouped into aligned blocks,
including the final short part. Larger chunks save round trips at the
cost of more bytes and cache space. They were not timed. Keep 256 KiB
and the browser's immutable HTTP cache. If network traces justify it,
limit speculative reads to the 37 shared parts, cancel on failure, key by
pinned manifest and verify every read. Avoid an extra persistent store
until real deployments show cache misses. No static server changes are
needed for the experiment.

### Course preparation

The isolated 1,827,919-byte course gzip contained 1,527 entries with
7,772,587 regular file bytes. Guest extraction took 6.35 s and duplicating
the native tree took 1.73 s. Expanding in the browser and putting a plain
tar on the share took 0.059 s, followed by 3.54 s to extract. Guest gzip
extraction repeated into another empty directory took 3.86 s. The apparent
first-pass saving mostly disappeared with warm code and filesystem caches.
Host expansion would also retain more plaintext in memory. Test lazy
creation of the duplicate starter tree first.

Two additional cold probes used the original adapter timeout and polled
the worker's 9p marker every 200 ms. The marker appeared 45.66 and 38.48 s
after launch of that worker, at 89.68 and 88.90 s from browser launch.
Those are **21.10 and 15.92 s after the shell answered**. They include time
contending with the first Make task. They measure readiness, not exclusive
CPU. The second and third Python services start near the end of setup.
We did not independently time their imports. This explains why prompt
readiness is a poor proxy for a working example button. Simply moving
more worker startup behind the prompt may slow the first useful action.

## What a checkpoint actually saved

These are local feasibility tests. Every timer includes creating a donor
VM, booting it and confirming its shell. The separate resume intervals
show what could be saved **if a compatible state already existed**.
The two initial successful restore probes ran while the negative control
was waiting in another browser. No other boot ran alongside the five pairs.

- Sending input at emulator-ready failed. The negative control spent
  480 s waiting for an echo and ended at 526.50 s. Use emulator-started
  after state application and confirm a fresh reply before installation.
- The corrected minimal probe reached its donor shell at 45.02 s, captured
  38,582,287 bytes and compressed them to 37,283,214 bytes. Preparation
  cost 3.18 s. Rechecking the digest, decompressing, starting another VM
  in that page and confirming its shell took 3.76 s. The first result
  took 22.44 s from restore start and **70.64 s from launch**, slower than
  both ordinary minimal controls. Peak RSS reached 1,673 MiB. A remote
  checkpoint would add a state download. The restore loader omits the
  kernel and initramfs downloads (12,722,548 bytes together). Even after
  that saving, this gzip would add about 23.4 MiB before changes in disk
  demand. Neither the network nor a fresh browser restore was measured.
- Reusing the VM in place kept a 38,610,178-byte uncompressed state. After
  two successful builds, reset to a confirmed clean shell took 3.22 s.
  Both test files were absent. Recreating and running the program took
  19.28 s including reset. Peak RSS reached 1,487 MiB.

### Memory experiment

The matching emulator's CPU.unpack_memory clears the entire 768 MiB
guest before copying populated pages. Writing even zeroes can make sparse
RAM resident. The experimental loader intercepts only that full-size
zero request. It tests each 64 KiB region with the existing Wasm predicate,
clears every nonzero region, then checks the full RAM range again before
returning. All other zero requests pass through. The emulator JS, Wasm
and disk verification paths remain intact. This is a loader experiment
specific to this build. A supported implementation belongs in the emulator
with tests for arbitrary dirty page patterns and memory sizes.

### Full course after a clean guest restore

We installed the verified private files over 9p after the restored shell
responded and ran the original startup script and both Make invocations.
This bypasses the one-time agent banner that the standard adapter expects.
A production reset would need an explicit, replay-safe handshake.

| Cold test | Course shell from launch | First from launch | Repeat duration | Peak MiB | Restore to shell¹ | Restore to first |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original adapter before | 68.59 | 107.24 | 9.97 | 953 | — | — |
| Ordinary restore | 89.90 | 131.55 | 10.14 | 1,820 | 37.71 | 79.36 |
| Original adapter after | 72.98 | 103.19 | 7.06 | 971 | — | — |
| Selective clearing | 70.27 | 104.34 | 8.14 | 1,322 | 28.26 | 62.33 |

¹ Prepared course shell. The bare restored shell answered in 4.01 s with
ordinary clearing and 1.73 s with selective clearing. The latter wrote
only 128 KiB of zeros in the new VM, then confirmed all 768 MiB were zero
before restoring pages. Peak fell by 498 MiB but remained about 360 MiB
above the control average. The selective donor also booted faster
(39.10 vs 49.06 s), so the complete difference cannot be credited to the
change. The 62.33 s figure excludes the donor and any remote state transfer.
Even with that advantage the first course result missed 60 s.

**The strongest result was a same-VM reset.** Selective clearing wrote
131.19 MiB in the dirty VM. Reset to clean echo fell from 3.22 to 1.20 s
and peak RSS from 1,487 to 862 MiB. Both test files were gone and the
rebuilt program passed. Reset through first output still took 19.69 s
compared with 19.28 s before. This is a promising way to reset a lesson
within one trusted session, with no evidence yet of a faster first build.
It is a single comparison and covers neither 9p cleanup nor worker state
in an already used course.

## Recommendations and decision

**Keep rc.2.** No measured production-ready change meets both objectives.
In the five ordinary pairs even the fastest cold and warm course shells
(71.50 and 68.40 s) missed 30 and 15 s. The fastest first course result
was 104.64 s against 60. The minimal C controls did meet the 60 s result
target on the faster host. No ordinary control approached a 15 s cold
shell, 5 s warm shell or 30 s first result. A verified HTTP cache alone
does not preserve a running kernel.

As provisional investigation budgets on a machine that reproduces the
46 s minimal controls, aim first for 50 s to a shared shell, 75 s to the
course shell and 120 s to its first result, cold or HTTP-warm. These are
rounded from the two minimal controls and pair 5. A faster device can
beat them. The five-pair medians show why they cannot be general promises.
Use interleaved comparisons against a local control and track slow runs
and memory alongside medians.

1. **Shared runtime.** Expose opt-in, timestamped progress for manifest
   verified, boot files ready, emulator started, guest agent ready, workspace
   installation and confirmed shell response. Allow courses to add their
   own milestones. Show the current activity and elapsed time, a clear
   retry on failure and a working cancel control. Avoid percentages inferred
   from downloaded bytes. Distinguish slow progress from a stalled machine.
   Keep explicit learner start and time it from the click.
2. **C Foundry.** Keep the real Make exercise as the acceptance test.
   Benchmark resize and upload workers started on demand, and schedule the
   native worker separately from the first terminal task. Require an explicit
   ready signal before its first request. Compare the first worker task too.
   Test extracting only the current part with pinned manifests and preserving
   shared dependencies before adopting a split. Never announce a ready
   course shell in a missing directory. Preserve useful failure messages and
   expose the last stage when a watchdog fires.
3. **Other labs.** Keep a minimal serial path available independently of
   optional course services. Measure the first meaningful learner action
   and repeat it. Reuse a running VM within an active lesson subject to
   the existing idle policy. A returned live terminal, a restored checkpoint
   and a new HTTP-warm boot have different costs and privacy properties.
4. **Next experiment.** Profile kernel decompression, device enumeration,
   module insertion and translation on a quiet dedicated host. Test a
   smaller boot configuration only with equivalent drivers, 9p and tools,
   pinned source, reproducible builds and full distribution review. Compare
   on multiple browsers and memory-limited devices. Use randomised blocks
   and at least five pairs per candidate. Validate real network performance
   separately before choosing prefetch.

### Conditions for any future checkpoint

The private experiment hashes a locally generated buffer and checks it again
before use. That detects corruption within the session. A downloadable
checkpoint would need an independently trusted manifest and digest checked
before decompression, size limits, a pinned capture recipe and a reproducible
sanitised state. Bind it to the emulator build and state ABI, CPU options,
RAM, firmware, kernel, initramfs, disk manifest, device layout and loader.
Reject any mismatch and fall back to normal verified boot. Test cross-browser
and cross-version restore and keep every disk read verified and lazy.

Capture only at a quiescent, pre-course boundary. Reset clocks, randomness,
identifiers, keys, 9p shares, network and pending events. Check for residual
data across learners and tabs. A missing file alone cannot prove isolation.
Never retain user RAM for other learners. State sizes varied even between
nearby captures. Byte reproducibility has not been established. A published
state could contain executable code and other protected material. Inventory
that content and review redistribution rights, complete build inputs,
notices and corresponding sources before considering publication.

The existing [rc.2 notice](../../platform/distribution/rc2/NOTICE.md)
requires sibling source trees for its current exporter. The benchmark
keeps them together. A different delivery scheme would need its own review.
Neither the measurements nor a future local reset feature requires creating
or replacing any public repository.
