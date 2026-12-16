# Read-ahead validation for a possible rc.3

Branch perf/v64-startup-investigation, starting at 8ce899a. Private
performance experiments on the immutable rc.2 archive. No release build,
checkpoint, public hosting or change to a consuming course is involved.

## Status

The [initial read-ahead](../working-set/README.md) could abort on a dropped
speculative fetch. The validation loader disables speculation for the VM
after a transport failure, removes only the failed promise and lets the
ordinary demand path fetch and verify that part once. A concurrent demand
shares that retry. Invalid lengths or hashes remain fatal. A different
manifest pin disables both plans. The GCC phase is a one-shot queue
triggered at the first requested build. No requests are issued on site entry.

14 synthetic cases over loopback HTTP passed with one or two demand
readers racing or following speculation. The tests include a dropped
body, HTTP 503, bad digest, truncated response, failed recovery, corrupt
recovery and success. These checks cover the generated disk reader.


## Kernel and CPU decision

[Four profiles](profile.jsonl) in run order, seconds after browser launch.
All four completed a fresh boot and two real GCC invocations.

| Setting | Linux version | /init | First disk read beyond headers | Shell | First C | Worst 50 ms timer delay |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default | 9.185 | 25.796 | 32.923 | 43.486 | 54.316 | 291 ms |
| nr_cpus=1 | 8.313 | 24.631 | 30.589 | 40.013 | 49.866 | 198 ms |
| Synchronous translation | 7.762 | 22.038 | 27.785 | 37.837 | 48.106 | 203 ms |
| Default | 7.184 | 21.377 | 27.391 | 37.385 | 48.151 | 113 ms |

Keep normal CPU settings. Both variants lie inside the control shell
range, and synchronous publication raised p95 timer delay to 42 ms
versus 30–32 ms. A faster closing control and concurrent preparation
during the first run prevent attributing the apparent gains to either
setting. The early interval includes firmware and kernel decompression.
Serial markers cannot separate them. The new loader built identically
twice. The export audit matched 275 base and 156 C source files, 334
notices/build files, eight runtime files including reassembled disks,
six archive-only components and the original index against the pinned
inventory. The exported index retained the NetBSD acknowledgement.
This is technical evidence only. The independent licence decision stays open.

## Reproduce the fresh-guest tests

Start with the [working set setup](../working-set/README.md) through
starting the private loopback server. Use the same verified archive and
test dependencies, a new temporary directory named by d, and the
specified NODE_PATH. Stay in the repository root. Keep the server up
only for the tests. Stop and discard the private workspace afterwards.
Do not use real credentials or publish any generated files.

Optional course access requires the read-only Git object database for
f2298336513007893a62746c25871af55816d7cd. If authorised, set up a
private bare repository at "$d/cf", fetch only that commit at depth one
and run python3 perf/v64/stage.py "$d/sites" "$d/cf" before generating
the loaders. This verifies the pinned adapter and workspace. No checkout
or push to a course repository is involved. Skip the course commands
without access. Do not commit private inputs or raw browser logs.

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export CHROMIUM=/usr/bin/chromium
lab=perf/v64
study=$lab/rc3
python3 "$lab/variants.py" "$d/sites"
bash "$study/profile.sh" "$d"
python3 "$study/prepare.py" "$d/sites"
node "$study/transport.mjs" "$d/sites"
python3 "$study/profiles.py" "$d/sites"
node "$study/transport.mjs" "$d/sites" profiles
bash "$study/validate.sh" "$d" matrix
bash "$study/validate.sh" "$d" course
bash "$study/fleet.sh" "$d"
python3 "$lab/mounts.py" "$d/sites"
python3 "$study/breakdown.py" "$d/sites"
NET=80,50 DIAGNOSTIC=1 node "$lab/run.cjs" breakdown 1 1 cold >"$d/breakdown.json"
python3 "$study/audit.py" "$archive" "$d/sites"
python3 "$study/check.py"
```

The check reads committed evidence. To regenerate on a disposable
checkout, run collect.py with "$d" and profile, matrix, course or breakdown,
then results.py. This writes into the branch. Inspect failed rows before
aggregation. Run the matrix only with a fresh private directory or resume
the same study with unchanged pins. Completed two-row files are skipped.

The four settings are demand only (minimal), boot, gcc and combined.
The page starts the GCC queue after installing a minimal program, just
before issuing the build command. For the pinned course the copied
adapter imports the profiled loader and opts into combined. It still
uses the original deadline, files and hashes. Course setup can demand
some of the planned parts before the compiler phase. Demand always wins.
The scheduler never issues reads before the learner requests a guest.
The first prototype hash is a required build input. Generation checks
the exact loader, manifest and expected read counts, then seals the
schedule into the module. The runtime pin covers all disk hashes, file
hashes, sizes and chunk order. A mismatched pin disables speculation.
Neither the profile nor an untrusted page can declare a disk verified.

The 37-part plan refers to the two-disk C guest. A base-only guest needs
a separately measured plan bound to its own manifest. A Python course
should leave GCC hints disabled and measure imports and first useful
work independently. Networking, Slurm and CUDA need their own traces.
Do not add hypothetical working sets to the release. Starting the GPU
worker after explicit launch, in parallel with Linux, remains a test
idea. Measure CPU contention, peak memory and bridge readiness together.

## Expanded validation

[Individual runs](runs.csv), [medians and ranges](summary.csv) and
[stage counters](matrix.jsonl). Five matched pairs for each cache state,
alternating order. Pairs 1 and 5 used simulated 80 ms / 50 Mbps, 3 used
50 ms / 25 Mbps, 2 and 4 used loopback. Browser launch included.
Cold means a new Chromium profile. Warm restarts Chromium with the
preceding disk cache and a new guest. Host filesystem caches persist.
All 20 completed. Timings in seconds, peak summed renderer RSS in MiB.

| Mode | Shell | First C including boot | First command | Peak |
| --- | --- | --- | --- | --- |
| Cold demand | 48.62 (42.29–67.09) | 76.62 (52.69–84.38) | 24.52 | 852 |
| Cold combined | 49.55 (46.49–51.41) | 62.07 (58.29–70.95) | 12.97 | 863 |
| Warm demand | 43.70 (39.77–50.17) | 54.91 (52.30–62.70) | 11.81 | 925 |
| Warm combined | 48.19 (45.42–50.97) | 60.48 (58.23–63.51) | 12.81 | 898 |

Median paired cold savings were −0.95 s to shell and +10.81 s to first
result. Independent source audit work overlapped these measurements,
especially a rebuild around pair 4. Excluding pair 4 gives −1.87 s
and +10.71 s respectively. The three shaped cold comparisons saved
10.60–13.43 s to first result. Demand won every warm comparison.
Mixed conditions and host contention preclude an idle-host speed claim.

Cold body bytes through shell / first result were 26,948,767 / 53,687,455
for demand and 26,953,569 / 53,692,257 for combined. Warm transferred zero
body bytes. All runs verified 44 then 146 payloads, including 37 then
139 disk parts. Median cumulative cold digest duration through first
result was 100 vs 102 ms. Durations may overlap. The combined loader
scheduled 9,367,552 bytes for boot, then 26,738,688 on build intent.
All scheduled bytes were used in this example. A learner stopping at
shell pays only the 4,802 extra loader bytes here. Other workloads may
waste the full speculative amount if interrupted.

Single 80/50 probes reached shell / first result in 62.39 / 89.95 s
(boot only) and 58.50 / 73.17 s (compiler only). Command times of
27.56 and 14.66 s support isolating the compiler queue. These single
runs had high timer delays and cannot establish a boot effect.
Keep demand as default. Repeat compiler-only on an idle host across
warm and constrained connections before proposing a release.
The following sections track further evidence.

## Pinned course and integrity checks

[One local cold comparison](course.jsonl) on the authorised read-only
course revision. Shell readiness requires workspace installation and
a console response. Seconds from launch except where noted.

| Stage | Demand | Combined |
| --- | ---: | ---: |
| Agent | 45.02 | 44.66 |
| Workspace installed | 72.16 | 68.92 |
| Shell | 72.37 | 69.18 |
| First successful C | 114.22 | 104.27 |
| Repeat command duration | 8.56 | 8.39 |
| Renderer RSS at shell / first, MiB | 757 / 934 | 724 / 915 |

Only the candidate continued through all 27 examples, six exercises
and 24 reference checks, finishing at 265.64 s. Its 1,241 MiB peak
includes that extra work. Both used 61 disk reads by shell and 167
through first output. The candidate issued 37 boot hints and 99
additional compiler reads. All were used. The course and extra test
instrumentation differ from the minimal case. A 24–27 second interval
from agent readiness to workspace completion merits separate profiling.
Expose a usable basic shell independently only if course actions wait
for the installation signal. Keep setup failures visible. Do not treat
a prompt with an incomplete workspace as course readiness.

Both pinned loaders passed 14 recovery and integrity scenarios apiece.
Three more tests with shared readers exercised transfer cancellation,
digest failure and copy isolation. The ordinary read path returns copies.
Share within one trusted page and one exact release only. Drop the pool
when changing releases, after fatal failure or when ending the session.
The experiments do not prove isolation between untrusted scripts.

## Same-page reuse

The first cycle attempt stopped after about 100 s with no progress
reported beyond emulator start. The stop closed the browser. Its exact
cause is unknown. Record the prompt and agent banner independently,
then allow 150 ms before a serial ping. That delay is inside the timings.
The next cycle passed Python arithmetic, invalid C diagnostics, a repaired
GCC build, Clang, pkg-config, teardown and a clean second environment.

A single trusted page can retain immutable data in a pool bound to the
absolute manifest URL and pin. Each VM still verifies the manifest.
Keep WebAssembly instances, memory, boot input copies, terminal streams,
host files and guest writable state private. The cycle reused one compiled
module. The second shell still took 41.92 s from request versus 44.88 s
for the first. RSS at the final observation was 1,444 MiB after both
guests stopped, near the 1,475 MiB peak. Investigate references and
delayed collection before reusing across many resets. No forced GC here.

Boot plus probes consumed 38 parts. Running isolated Python arithmetic
raised that to 57 without requesting a GCC phase. It used the C profile,
including Python files on the development disk. A future Python layer
needs its own trace and source mapping. It cannot assume a base-only
guest supplies Python.

Two simultaneous guests on one page used 38 distinct parts. Chromium
already coalesced disk transfers. Pooling cut logical disk reads from 76
to 38 and overall hash calls from 90 to 46. It reduced measured encoded
response bodies from 35,471,137 to 27,215,713 bytes including non-disk
inputs. One explicit module compilation served both instead of calling
instantiate with bytes per guest. The browser may optimise either path.
Time until both prompts answered moved from 87.93 to 86.28 s and peak
renderer RSS from 1,038 to 1,002 MiB. A single trial each with overlapping
review checks does not establish a speed or memory win. Both guest pairs
passed identity, sampled randomness, host file and guest file probes.
These observations are regression checks, not a security boundary.

Four simultaneous guests in a shared page answered in 172.69–174.16 s,
using 38 reads, 38 transfers, 48 hashes, one compiled module and
27,215,713 response bytes. Peak RSS was 1,655 MiB and 1,516 remained
at the final observation. No duplicate identifiers or random samples
were seen. The four independent file probes passed. Maximum difference
between sampled guest time and host time at collection was 2 seconds,
including command and collection delays. This is not a clock accuracy
guarantee. Four simultaneous trivial commands took 1.97–2.06 s each.
Sharing helps repeated work, but emulator CPU time and page contention
remain. Prefer explicit or staggered starts for multi-machine exercises.

[Numeric observations](fleet.jsonl) include the interrupted first attempt.
Use `python3 perf/v64/rc3/fleet_results.py "$d"` to emit observations.
An optional initial-stall.json records the stopped original attempt.
Do not induce a stall to recreate it. All boot experiments ran on shared
hardware, with local verification work during some trials.

## Where boot time went

[One additional cold trace](breakdown.jsonl), 80 ms / 50 Mbps, boot
read-ahead only, detailed logging, initramfs markers and CPU sampling.
This measures a new run. It cannot retroactively decompose the earlier
40.78 s result. Time includes browser launch. Values in seconds.

| Milestone | Elapsed | Since prior milestone |
| --- | ---: | ---: |
| Browser launched | 0.410 | 0.410 |
| Manifest verified | 0.922 | 0.512 |
| Runtime inputs ready and Wasm call begins | 5.429 | 4.507 |
| Wasm call returns | 5.437 | 0.008 |
| Emulator starts | 5.689 | 0.252 |
| Linux version line | 15.136 | 9.447 |
| Kernel starts /init | 32.535 | 17.399 |
| Module loading starts | 33.627 | 1.092 |
| Module loading ends | 38.166 | 4.539 |
| Disk mount loop begins | 38.893 | 0.727 |
| Disk mount loop ends | 39.820 | 0.927 |
| Switching root | 40.526 | 0.706 |
| Prompt | 48.917 | 8.391 |
| Agent banner | 48.994 | 0.077 |
| Interactive echo | 49.062 | 0.068 |

Prompt and agent run concurrently and can arrive in either order.
The first host request beyond disk headers at 5.428 s was speculative.
The first nonzero part needed by the guest arrived in the read path at
39.051 s. The overlay call took 59 ms. The mount interval includes
filesystem work and cannot isolate SquashFS decompression. The kernel
line follows firmware, early startup and decompression. Likewise the
Wasm API interval excludes deferred JIT work. These boundaries do not
measure pure CPU, decompression, network or intrinsic kernel time.

All 37 disk requests had started by the kernel line. Cumulative digest
time was 52.2 ms by then and did not increase through shell. By shell
the renderer had spent 123.61 CPU seconds across threads and the VM
counter recorded about 8.10 billion guest instructions, including 5.87
billion by /init. These counters include translation, logging and browser
work. The first C result was at 73.81 s, repeat 3.48 s and peak 835 MiB.
The largest interval is early emulated execution, before course setup.
Faster storage alone cannot deliver a 30 s shell here.

## Decision

Keep the published release unchanged. Do not enable combined read-ahead
by default for rc.3. Offer compiler hints only as an explicit experiment
after measuring real build intent. Recheck on otherwise idle hosts and
different browsers before changing defaults. Expose progress as manifest
verified, runtime loaded, kernel started, filesystems ready, agent ready,
shell responsive and workspace ready. Require an actual guest response.
Avoid synthetic percentages and do not use the speculative read as a
proxy for kernel progress.

The hint table and loader can be versioned with the host integration
without rebuilding the immutable guest. Preserve all applicable loader
notices and publish its matching changes only after review. A different
profile manifest or disk requires regenerated hints and independent
verification. The archive audit covers the old release and is separate
from source completeness. Refer to the dedicated source remediation
branch for blockers. No release, deployment or checkpoint is recommended.

See the [BusyBox-free rc.3 cold trials](HEAT.md) for a separate test on the successor guest.
