# Why the hardened guest still takes seconds to reach Bash

17 December 2026 · Private investigation from e1f07c9 on
`perf/v64-lz4-emulator` · [Reproduction](REPRODUCE.md) ·
[Timings](timings.csv) · [Counters](tiers.csv) · [Log](PROGRESS.md) ·
[Licence review](../../../../docs/licensing/review-history.md#2026-12-17--private-translation-module-and-disk-loading-probes)

**Keep the existing t10 emulator for further testing. Prioritise verified,
parallel disk reads.** The most visible benefit on a slow connection
was getting to the first working program. A three-second cold prompt
remains open. No change here is enabled in production.

## Reference and limits

Two reloads in the supplied Android recording showed the JSLinux prompt
roughly 2.6–2.8 seconds after the previous terminal disappeared. The
version query returned in roughly 1.4 seconds. Those intervals exclude
the pull gesture. The version query never compiled a program. Chrome's
site storage indicator cannot establish HTTP cache state. In particular,
this observation cannot establish a three-second cold boot. No JSLinux
implementation was accessed or redistributed.

The earlier tablet v64 Alpine run reported about 289 ms median disk
response-header time, 125 compiler-phase requests and 48.94 seconds
waiting for them. That motivates the delay test. These new measurements
use the **hardened Debian LZ4 guest on Linux Chromium**. Separate measurements would be needed on the tablet
or Alpine. One emulated x86-64 CPU, 768 MiB guest RAM, four shared host
CPUs, Chromium 160.0.8195.19. Fresh process and VM except where noted.
Trials use real loopback HTTP. No request interception. No snapshots.
A 290 ms server delay on each disk chunk reproduces one aspect of the
earlier trace. There is no bandwidth cap, packet loss, TLS or delay
applied to startup files. Concurrent reads have more bandwidth than
a constrained tablet might. Do not extrapolate these seconds to Android.

## Delayed disk reads

Full runs used t10 and a 290 ms delay before each disk response. Times
are from navigation, except the version query column which starts at
the agent echo. The program measurement includes the version query,
entering a minimal C file, compilation, execution and verified output.
The first two strategies ran in reversed pairs. The last two full
opt-in trials ran later, with one shell-only check between them.

| Strategy | Prompt s | Bodies by prompt MB | cc --version s | First C s | Peak renderer MiB |
|---|---:|---:|---:|---:|---:|
| Demand | 13.52 / 12.73 | 15.10 / 15.10 | 1.86 / 1.86 | 59.64 / 59.73 | 800 / 743 |
| All at launch | 9.37 / 10.74 | 35.29 / 39.48 | 0.56 / 0.79 | 22.10 / 21.70 | 692 / 698 |
| Compiler on request | 9.71 / 9.40 | 16.15 / 16.15 | 0.78 / 0.79 | 23.63 / 23.83 | 705 / 713 |

The two-run midpoints for the first result were 59.68, 21.90 and
23.73 seconds. Starting the compiler queue on request saved about
36 seconds (60%) versus demand in this simulation. It cost about
1.83 seconds versus starting everything up front. No statistical
confidence or bandwidth guarantee follows from two trials per group.
The all-at-launch and opt-in runs also differed by a small change to
the scheduler between runs to support pausing. Both used four workers.
The original all-at-launch run predated the pause feature. The second
ran the final code with the pause disabled.

### How a course would use this

1. Select the exact pinned image and its verified manifest. The reviewed
   [working set](plan.json) came from one local full t10 run. It
   includes 27 blocks used through Bash and the agent, then 112 more
   blocks through the first C program. Both disks contribute. A different
   kernel, disk, manifest or course workload needs its own review and
   measurements. Do not assume these indices transfer to other guests.
2. Start the four-worker queue only when the learner starts the VM.
   The shell-only opt-in run reached Bash in 9.90 s, fetched exactly
   27 blocks and consumed them all through the agent check. Its separate
   startup-only control took 9.43 s versus 14.20 s on demand.
3. When a learner explicitly requests compilation, activate the second
   queue. In this harness the trigger is immediately before the version
   query. An integrated lab could use its Run action. A shell with no
   such integration can continue using ordinary demand reads. Leave
   compiler lookahead disabled for shell-only use. In a session which
   never compiles this avoids up to 112 extra requests, about 29 MB.
4. Demand joins pending reads. Missing or transient speculative responses
   stop lookahead and allow ordinary verified demand. A wrong digest
   or length remains fatal. Destruction aborts outstanding speculation.
   Both code paths retain the original digest and size checks. Never
   mark a VM ready on the strength of prefetch completion.

All six full delayed runs fetched 139 unique blocks each, with no
reported duplicate or unused completed fetches by the end. This
workload closely matches the training trace. Other programs may
leave unused reads. Compare constrained connections, byte caps,
different course files, unexpected compiler commands and interrupted
boots on physical devices before any rollout. Do not cache privileged
or mutable guest state.

## Emulator and translation costs

Same LZ4 image and disk for all trials. t10 uses the previous private
16,000-instruction first-translation threshold and 4,096 unserved
entries before recompilation. The two matched screens of t10 and large
ran in opposite orders. Each of the other changes is a single screen.
All times below end at the first prompt. Generated MB is the cumulative
size of WebAssembly emitted by the guest translator. CPU seconds sum
renderer threads.

| Setting | Prompt s | CPU s | JIT translations | Generated MB | Page-table walks |
|---|---:|---:|---:|---:|---:|
| Original emulator | 10.13 | 32.32 | 810 | 19.89 | 122,138 |
| t10 | 8.52 / 8.29 | 21.01 / 20.62 | 301 / 303 | 7.72 / 7.78 | 208,679 / 238,569 |
| t10 with 1,024 translation slots | 7.85 / 8.60 | 19.60 / 21.16 | 303 / 299 | 7.73 / 7.61 | 117,405 / 88,620 |
| t10 without outlining | 10.53 | 32.50 | 301 | 12.02 | 223,314 |
| t10 with earlier hot recompilation | 9.25 | 24.71 | 339 | 9.31 | 197,911 |
| t10 without bucket dispatch | 9.41 | 31.80 | 301 | 8.34 | 229,759 |

- With outlining, generated functions can share infrequent paths.
  Disabling it produced more code for the same number of translations
  in this screen. Earlier hot recompilation used a count of 65,536.
  None of the three code-generation changes warrants adoption on this
  evidence.
- Increasing the translation cache from 256 to 1,024 slots reduced
  walks by 44% and 63%. Prompt time improved by 667 ms then regressed
  by 315 ms. The module grew by 491,534 bytes. The two full probes
  reached the first program in 18.19 s for t10 and 20.36 s for large.
  Keep the original size. Walk counts alone cannot establish time spent
  walking. No permission checks or invalidation rules were relaxed.
- These counters aggregate work across the guest. The measured translated
  byte count, page walks and renderer CPU are separate observations.
  They do not give a causal split between interpretation, compilation,
  page translation or the browser's own optimisation tiers.

## Caching and fresh state

Within each of five new Chromium processes, destroy guest one, then
start guest two in the same document. Both use the same loader module.
Verify a file created by guest one is absent in guest two. The times for
the second instance start at the new request. No page reload is included.
The first guest includes navigation. The cache policy applies only to
this disposable private origin with fixed content.

| Second guest | Prompt s | Resource transfer bytes | Module compile ms |
|---|---:|---:|---:|
| Default HTTP handling | 9.77 | 14,401,787 | 12.3 |
| Private caching | 8.70 / 8.36 | 70,116 each | 11.8 / 8.8 |
| Private caching and module reuse | 8.88 / 8.86 | 70,116 each | 0 / 0 |

All five marker checks passed. The fresh visits transferred about
16.16 MB. Chromium reported 33 cache hits on the four explicitly cached
second starts. Each request still verifies the returned bytes. Reuse
retains only the compiled static module in this exact loader. Each
guest instantiates it again and pays for its own generated guest code.
The module compile timer measures the browser API interval. It cannot
capture subsequent background optimisation. Preserve caching for transfer
savings. This sample offers no reason to add module reuse for speed.

## Where to profile next

On the ten local CPU probes, the guest instruction counter reached
roughly 121–122 million by the initial mount message and 147–148 million
at Bash. A separate verbose serial trace breaks down that early work.
One run per setting. Values are millions on the guest instruction
counter, with elapsed seconds from navigation in parentheses.

| Marker | Stock | t10 |
|---|---:|---:|
| Linux banner | 30.46 (0.94) | 30.46 (1.46) |
| Kernel memory report | 58.13 (1.85) | 58.58 (2.01) |
| Serial device message | 112.18 (6.46) | 112.58 (5.62) |
| Start /init | 122.74 (8.47) | 123.36 (6.67) |
| Initial mount message | 122.93 (8.56) | 123.55 (6.72) |
| Root handoff | 124.94 (10.46) | 125.51 (7.45) |
| Prompt | 148.15 (15.46) | 148.79 (9.82) |

The interval between the Linux banner and starting /init accounted for
roughly 92–93 million guest counter increments. About 54 million fell
between the memory and serial device messages on both guests. Those
messages delimit an interval. They cannot assign the work to the
serial driver or memory subsystem. The diagnostic enables an early
console and more output, with visible timing overhead. Keep these times
out of speed comparisons. Next instrument kernel initialisation within
that interval and measure interpreter versus generated-code time there.
Preserve mitigations, page permissions, entropy and integrity checks.

## Checks and remaining work

All 24 measured process records (29 guests) passed the requested
commands. Two extra trace guests passed Bash and the agent. Both
translation cache sizes passed nine isolated upstream paging tests.
The opt-in loader passed the separate existing base and C acceptance
suite. This includes rejecting corrupt disk bytes, recovery, serial
service restarts, base isolation, Python, archive handling, libraries,
pkg-config, compilation and diagnostics. Base requested 50 base and
zero C chunks. C requested 61 base and 281 C chunks. The browser also
logged a 404 in each acceptance profile as in the parent harness.
No new distribution, deployment or physical-device result.
