# Can v64 start faster on a first visit?

**Yes in a controlled experiment, with a serious release caveat.** A fresh
browser fetched a locally prepared, verified checkpoint and executed a
shell command in 2.34 seconds instead of 44.93. The minimal C program
finished in 21.81 instead of 57.55 seconds. That is 42.59 s (94.8%) off
the median shell wait and 35.75 s (62.1%) off time to a working program.
The first build itself slowed down. Transfer grew, the main thread stalled,
clocks were stale and the two captures differed. **Keep rc.2 immutable and
do not ship checkpoints on this evidence.**

[Reproduce](README.md) · [Trials](evidence/trials.csv) · [Quartiles and ranges](evidence/summary.csv) · [Within-block savings](evidence/differences.csv)

## Matched results

All 20 primary runs completed. Times below are seconds from browser
launch or command durations. Values are medians with minimum–maximum.
Each row uses five independent browser profiles. The warm run shares
only the preceding cold profile. The HTTP-warm case still creates a
new guest. Restore uses a previously captured machine, never a running VM.

| C development path | Responsive shell | First C result | First command | Repeat | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary cold | 44.93 (43.52–48.63) | 57.55 (55.40–61.84) | 12.45 (11.88–13.21) | 3.86 (3.67–4.60) | 794 (788–823) |
| Ordinary HTTP-warm | 45.91 (42.19–49.03) | 58.55 (54.55–61.84) | 12.37 (12.01–12.81) | 3.90 (3.67–4.08) | 845 (825–861) |
| Restore cold | 2.34 (2.14–2.52) | 21.81 (20.79–22.26) | 19.63 (18.46–19.82) | 4.19 (3.99–4.72) | 671 (661–691) |
| Restore HTTP-warm | 2.22 (1.80–2.54) | 20.41 (19.38–22.40) | 18.19 (17.58–19.85) | 4.34 (4.24–4.50) | 737 (723–740) |

The first result improved in every matched cold block. No ordinary shell met
the 30 s cold or 15 s warm targets. On loopback every restored shell beat
5 s and every restored minimal program beat 30 s. Only one warm shell beat
2 s. Warm network body bytes fell to zero in both conditions. The ordinary
warm median actually rose slightly. There is no basis for promising faster
guest execution from HTTP caching alone.

## What these times measure

This extends [the earlier boot investigation](../INVESTIGATION.md) on
`perf/v64-startup-investigation`, starting at `a41e252612159c3764460abb70fe662d7b11923e`.
Its parent `6a21ff9` added authoring guidance, templates, CI and Pages
changes since the published [v0.1.0-rc.2](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.2).
There were no changes to release binaries. The investigation used the
original tar, release loader and manifest rather than PR #11. See
[environment and hashes](evidence/environment.json) and [run instructions](README.md).

- Debian 13 under KVM, AMD EPYC 9V74, five visible virtual cores, quota of
  four, 16 GiB cgroup memory. Physical host scheduling and actual core
  allocation outside the VM were unobservable. No other intentional builds
  or browser benchmarks ran during the paired observations. The harness
  records cgroup CPU and throttling deltas. Chromium 156.0.8078.79 was
  headless with standard Playwright flags, service workers blocked, no
  special runtime flags. No CPU worker pool or cross-origin isolation.
- One virtual x86-64 core, Q35, 768 MiB, Debian base and development
  SquashFS layers, serial console plus command agent, 9p, networking off.
  Same emulator, firmware and tools for both paths. The donor already
  contains initial kernel and initramfs state. The restore adapter fetches
  the pinned manifest, emulator and firmware, skips reloading those two
  boot images and reads disk chunks on demand. Workloads write to RAM.
- Each block ran both paths, alternating order by block, restore first in
  odd blocks. Each path started with a new profile and browser and then
  relaunched a new browser using only that profile. OS file caches remained
  available. No guest, UI, document, compiled program, or explicit JS cache
  survived. Warm always followed cold. Five independent blocks give
  useful direction, not broad device or network coverage.
- Start the clock before Chromium launch. Fetch through a real static HTTP
  server with ordinary one-day immutable caching. No interception or proxy.
  Require a new serial echo split across shell tokens to prevent input echo
  counting as a reply. Create a real C source file, run GCC and the program,
  check successful exit and Hello, C! twice. The interval after shell includes
  file creation and result transfer. This is a shared shell, not the
  workspace-ready C Foundry terminal. The separate course probe measures
  installation before presenting the course result.
- Renderer RSS sums /proc samples at marks and every second (250 ms for
  multiple machines). Shared mappings can be counted more than once.
  Peaks are lower bounds on sampled process sums and cannot distinguish
  resident guest, JIT, disk cache or JS heap bytes. CPU seconds sum renderer
  threads. Network bytes use encoded bodies of completed same-origin
  resources with nonzero transfer size. HTML and headers are excluded.
  Timer slippage above the requested 50 ms interval is a responsiveness
  proxy. It does not directly measure keystrokes or UI frames.

## Producer cost, reproducibility and trust

Two offline, newly booted donors stopped after the agent banner and shell
prompt, before any learner input, course transfer or worker installation.
The host saved them directly to private scratch with a separate local digest.
The browser downloaded the **entire** raw state in each cold restore.
The producer cost is separate because it would be incurred once per build,
not once per learner. Without a pre-existing state this approach cannot
speed up a first visit. For example, creating donor 1 and then running the
first measured restore costs 47.16 + 2.32 = 49.48 s to a responsive shell,
before accounting for any upload. The matching direct boot took 44.93 s.

| Donor | Boot wait | Save | Producer total | State bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 44.36 s | 1.12 s | 47.16 s | 38,628,785 |
| 2 | 43.65 s | 1.02 s | 45.83 s | 38,594,298 |

The two SHA-256 digests differ. Runtime clocks, device queues, kernel
randomness, page allocation and scheduling are plausible sources. We did
not identify byte-level causes. The experiment verifies integrity of a
specific producer output. It does **not** reproduce identical bytes.
We trusted local metadata outside the served tree, bound to the exact
manifest, machine configuration and browser build. Compatibility across
other browsers, CPU architectures, emulator changes or restored versions
is unproved. The local pin also binds both release disks through the
manifest. A remote publisher would need a reviewed capture recipe and
independently authenticated state, length, loader digest, snapshot ABI,
build, device and recipe pins. A release would require two independent
matching builds under current policy. Never reuse snapshots across manifest
changes. Reject unknown or invalid state and offer explicit clean boot.

The earlier local capture compressed poorly. This study trades a larger
transfer for avoiding inflate and an additional buffer. The private loader
uses the earlier selective clear, zeros every dirty 64 KiB range and
checks the entire guest RAM before unpacking. Every fetched disk chunk is
still checked against the original manifest. The machine and guest release
binaries are unchanged.

### Where the time went

The following waterfall uses median cumulative seconds. Markers from
different trials need not add up exactly. The second disk path is lazy.

```text
Fresh browser and normal boot
 0.00    0.40      1.13                         33.55           44.73 44.93       57.55
 launch  browser   emulator ── kernel + init ── disk data ───── agent echo ── GCC result

Fresh browser and existing state
 0.00    0.51      1.02        1.07       2.02        2.34     3.34             21.81
 launch  browser   state read  verified   VM started  echo     disk data ───── GCC result
```

1. **Kernel, boot devices and early init dominate ordinary startup.**
   The first non-header disk request came 33.55 s after launch. Agent
   readiness followed at 44.73 s. The [separate serial probes](../INVESTIGATION.md#inside-boot)
   reached /init around 25 s, spent 4.39 s on modules, 0.90 s probing
   SquashFS layers and 0.063 s mounting the overlay. Their switch-root
   to agent window was 8.56 s. Demand decompression, emulation, timer
   interrupts and userspace overlap. No direct counter isolated them.
2. **The first build still has to warm translated code and read files.**
   Including source creation, first result verification and transfer,
   this interval grew from 12.45 to 19.63 s. Rebuilding took 3.86 vs
   4.19 s. A guest memory image cannot carry the browser's native code
   cache to a new browser. This is consistent with extra work after
   restore. It does not uniquely identify the cause of that difference.
3. **Local transport and initial Wasm instantiation are small.** The
   initial Wasm call took 13 vs 11 ms. Cumulative SHA-256 time to first
   result was 99 vs 142 ms. The loader still checked the state, manifest,
   all fetched boot inputs and each part. Renderer CPU seconds through
   echo were 123.30 vs 3.52 and through first result 158.66 vs 66.06.
   Throttling stayed below 0.16 s in these cold trials. The host can
   schedule background browser compilation across cores.
4. **Course costs are separate.** The course adds installation, Python
   startup, additional I/O, Make and its own workers. The earlier
   [course investigation](../INVESTIGATION.md#course-preparation) saw
   workers become ready 16–21 seconds after the course prompt. Its five
   pairs ran across a much larger change in host throughput. Comparing
   their full-course medians directly to these minimal results would
   overstate the effect.

### Costs and limits of the shortcuts

| Cold median | Fresh boot | Verified restore |
| --- | ---: | ---: |
| Renderer RSS at echo | 609 MiB | 394 MiB |
| At first C result | 783 MiB | 645 MiB |
| Peak | 794 MiB | 671 MiB |
| Body bytes through echo | 26,948,767 | 43,487,944 |
| Body bytes through first output | 53,687,455 | 71,205,576 |
| Disk parts through first output | 139 | 107 |
| Asynchronous generated Wasm instantiations through first output | 3,015 | 1,422 |
| 95th percentile timer slippage | 38 ms | 52 ms |
| Worst timer slippage | 139 ms | 782 ms |

The median peak fell 123 MiB. The static host sent 17,518,121 more bytes
through first result. Restoring skips 32 disk requests to that point but
requires a large, single, non-range download. The browser can stall for
a noticeable fraction of a second. A course should keep its stop control
outside that execution context and measure actual input and paint latency.
Moving the VM behind a worker is a follow-up experiment. It may need new
packaging or headers. No shared memory or cross-origin isolation is
required here.

## Isolation, lifecycle and recovery

One Chromium page launches separate emulator instances. Each gets its
own Wasm instance, RAM and writable 9p share. The optional cache coalesces
verified promises by URL, expected digest and size. Consumers get distinct
buffers. A single compiled **main** Wasm module serves multiple instances.
The dynamic translation caches remain private. This saves verification and
download work, but it does not parallelise main-thread VM execution.

Readiness in this suite is stricter than the single echo. Each guest
answers an independent agent ping and runs a framed shell command. Each
then writes a different marker at the same guest path and the same 9p
path, checks x86-64, and reads its own values after every guest has
written. After each teardown a survivor must answer a ping. The probe
compares kernel boot IDs and first 32 random bytes by digest inside the
browser. It stores only equality flags. Different samples cannot establish
entropy quality or guarantee future unique identities. These guests have
no external network, device identity or distributed-service test.

The first concurrent pair failed an echo check. A second attempt with
separate downloads timed out after 120 seconds. The harness expected an
end marker on its own line even when a returned file lacked a trailing
newline. We added an explicit separator, then fixed preservation of the
command status across the separator. The initial echo failure is unresolved.
Two interim checks with the separator lacked reliable shell exit status,
so only the final two reruns are used for comparison. All attempts are
retained. Reruns took place while the stalled negative case waited, so CPU
contention and comparisons at subsecond precision are uncertain.

## Handoff after the 20-run comparison

The paired measurements, their summaries, negative probes and harness are
saved here. The two-guest clock lag exceeded 1,000 s, close to the age of
the state. This is a correctness failure for time-dependent workloads.
The first corrected concurrent pair completed both echoes in 5.59 s with
shared inputs and 5.14 s separately. Four echoes completed by 9.78 s in
a pilot. Validate file isolation before interpreting that result.

Remaining work includes recording full multi-guest and lifecycle results,
clock correction, toolchain and private course regressions and shaped
network probes. See extra.sh for the exact queue. Use the reproduction
instructions if scratch state is unavailable. Do not distribute states,
open a PR, merge or publish. The modular profiles PR is separate and on
hold for licensing review.
