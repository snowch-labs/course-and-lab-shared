# Cold startup on the hardened LZ4 guest

17 December 2026 · Private branch `perf/v64-lz4-emulator` from `6cd8b91`

[Reproduce](REPRODUCE.md) · [Raw timings](results.csv) ·
[Summary](summary.csv) · [JIT counters](counters.csv) · [Work log](PROGRESS.md)
· [Licence record](../../../docs/licensing/review-history.md#2026-12-17--private-v64-emulator-settings-on-hardened-lz4)

**Current private candidate for C labs** — [LZ4 Fast](fast/README.md)
combines the hardened guest with indexed opcode lookup and verified
boot and compiler bundles. The t10 measurements below describe the
earlier settings study. Distribution remains on hold.

The initial comparison selected t10. Test t16 first if a course
must keep the existing emulator binary. The latter was only 0.16 s
behind on median shell time. The adjustable core used substantially
less CPU and memory and got the first C result sooner on median.
No trial reached a 5 s cold prompt or 15 renderer CPU-seconds by
the prompt. Warm startup was outside this comparison.

## Five fresh confirmation blocks

Each block ran all three configurations in a rotating order on the same
host. These 15 runs exclude all selection runs. The original module
used its defaults. t16 changed only `x64_recompile_misses` to 1,024.
t10 set `x64_first_heat` to 16,000 and `x64_recompile_misses` to 4,096
on the previously reviewed experimental module. It requires a separate
verified build. The stock module lacks the first switch.

| Median | Stock | Loader only t16 | Adjustable t10 |
|---|---:|---:|---:|
| Bash prompt, s | 10.92 | 9.24 | 9.08 |
| Verified Bash command, s | 11.39 | 9.74 | 9.33 |
| Agent echo, s | 11.98 | 10.06 | 9.64 |
| First C result from navigation, s | 23.86 | 21.36 | 19.70 |
| Compile and run alone, s | 11.77 | 10.91 | 9.81 |
| Repeat compile and run, s | 3.22 | 2.99 | 2.87 |
| Renderer CPU by Bash, CPU-s | 36.16 | 28.45 | 22.50 |
| Renderer CPU by first C, CPU-s | 76.08 | 61.83 | 45.85 |
| Peak renderer RSS, MiB | 807 | 787 | 700 |
| Encoded bytes by first C | 45,505,950 | 45,506,024 | 45,506,433 |
| Disk requests through diagnostics | 139 | 139 | 139 |

The t10 median improvements relative to stock were 16.9% at Bash,
17.4% to first C and 37.8% in renderer CPU at Bash. Peak renderer RSS
fell 107 MiB. t16 saved 15.4% and 10.5% on the first two metrics.
Time to first C includes a successful Bash check, agent exchange and
source entry. Every full test printed Hello, C! twice and rejected
invalid C. Download differences through first C were under 500 bytes.

| Seconds saved within blocks | Median | Range | Faster blocks |
|---|---:|---:|---:|
| t16 prompt | 1.824 | 0.354 to 2.276 | 5/5 |
| t10 prompt | 1.782 | −0.288 to 2.939 | 4/5 |
| t16 first C | 1.796 | 1.050 to 4.637 | 5/5 |
| t10 first C | 3.261 | −0.024 to 5.807 | 4/5 |
| t10 repeat | 0.339 | −0.059 to 1.047 | 4/5 |

The two tables answer different questions. One compares separate group
medians. The other subtracts within each block first. For example, t10
was 0.288 s slower to the prompt and 0.024 s slower to first C in
block one. Host load varied. Five blocks cannot establish a universal
speedup or resolve the small prompt difference between t10 and t16.

## Where the time went

| Median interval, s | Stock | t16 | t10 |
|---|---:|---:|---:|
| Navigation to first serial byte | 2.016 | 2.035 | 1.986 |
| Serial to initial mount helper message | 5.154 | 4.344 | 4.397 |
| Helper to root handoff message | 0.790 | 0.591 | 0.460 |
| Handoff to prompt | 2.879 | 2.399 | 2.261 |

These are independently calculated interval medians. The largest
remaining interval spans early guest execution before the init message.
It includes kernel work under emulation. The markers cannot attribute
that interval to a single function. Firmware and emulator startup are
also intertwined. Changing disk delivery was unnecessary for these gains.

At Bash the median number of translations fell from 796 to 302 with t10,
recompiles from 345 to 57 and invalidations from 124 to 66. The median
translated instruction count fell from 386,761 to 152,385. Emulated
page-table walks rose from 110,655 to 209,389. t16 alone reduced
recompiles to 171 with 124 invalidations and 130,890 walks. No recorded
sample showed a translation failure or eviction. Waiting longer saves
translation work but adds interpreter work. Measure time spent walking
page tables and handling address translations before changing that code.

## What the twenty settings tested

A guest code page can run through an interpreter or be translated
into WebAssembly. Translation takes CPU and memory. If Linux rewrites
the page or uses it briefly, that work may never pay off. If the
emulator waits too long, the interpreter runs more instructions. A
second decision arises when the guest enters translated code at a new
offset. Waiting for more such entries can avoid repeatedly translating
the same page.

The first threshold is x64_first_heat, expressed in interpreted
instructions on the applicable page path. The second is the initial
x64_recompile_misses threshold. Existing backoff and separate legacy
rules still apply. The loader supplies per-instance parameters before
boot. No cache of guest memory or translated code crosses guests.

One first observation per setting below. CPU is aggregate renderer
CPU time to the first prompt. Counts are cumulative JIT translations
and their recompiled subset at that prompt. Each option name below
has an x64_ prefix in the implementation. Stock uses the original
2,000 instruction threshold. Control uses the adjustable build at 2,000.

| Trial | First heat | Other settings | Bash s | CPU s | Compiled | Recompiled |
|---|---:|---|---:|---:|---:|---:|
| control | 2000 | default | 10.70 | 36.07 | 803 | 351 |
| stock | stock | default | 10.26 | 34.21 | 802 | 351 |
| t01 | 1000 | default | 11.22 | 37.91 | 999 | 448 |
| t02 | 4000 | default | 9.97 | 32.47 | 649 | 273 |
| t03 | 8000 | default | 10.74 | 32.94 | 526 | 211 |
| t04 | 16000 | default | 9.23 | 26.47 | 406 | 161 |
| t05 | 24000 | default | 9.52 | 25.65 | 359 | 144 |
| t06 | 32000 | default | 12.06 | 29.53 | 314 | 131 |
| t07 | 64000 | default | 10.36 | 20.34 | 218 | 92 |
| t08 | 16000 | recompile_misses=256 | 9.21 | 24.32 | 365 | 121 |
| t09 | 16000 | recompile_misses=1024 | 8.71 | 22.98 | 332 | 86 |
| t10 | 16000 | recompile_misses=4096 | 8.56 | 20.96 | 302 | 58 |
| t11 | 16000 | jac_entries=4096 | 9.31 | 26.40 | 405 | 161 |
| t12 | 16000 | legacy_heat=100000 | 10.06 | 28.56 | 408 | 162 |
| t13 | 16000 | page_clusters=0 | 9.57 | 26.99 | 406 | 162 |
| t14 | 16000 | hot_inline=0 | 8.47 | 24.25 | 407 | 162 |
| t15 | 16000 | chaining=1 | 9.04 | 25.98 | 404 | 161 |
| t16 | stock | recompile_misses=1024 | 8.82 | 27.53 | 631 | 175 |
| t17 | stock | recompile_misses=4096 | 10.33 | 29.96 | 572 | 117 |
| t18 | 8000 | recompile_misses=4096 | 8.31 | 22.94 | 388 | 73 |
| t19 | 24000 | recompile_misses=4096 | 8.88 | 19.90 | 262 | 48 |
| t20 | 16000 | recompile_misses=4096, hot_inline=0 | 8.40 | 20.42 | 303 | 57 |

- **t01–07** varied the first translation threshold. Raising it lowered
  translation count, yet t06 took longer than stock. At 64,000, the
  emulator made more page-table walks and Bash was no quicker.
- **t08–15** changed one additional setting relative to t04. Waiting for
  more missed entries cut retranslation. Doubling the access cache
  reduced conflicts in this sample without a clear prompt improvement.
  Changes to legacy heat, clustering and chaining gave no compelling
  advantage. Disabling hot inlining was quick once. The default had
  zero hot recompilations at the prompt, so the time difference cannot
  be attributed to avoiding actual hot recompiles.
- **t16–20** tested two loader-only settings, two other first thresholds
  and a combination of t10 and t14. All five also ran the C workload.
  The full selection run of t18 gave the earliest first program, 18.60 s.
  Compared with t18, t10 used 1.67 fewer renderer CPU seconds to Bash,
  about 24 MiB less peak renderer RSS and 0.41 s less on repeat. The t20
  first result differed from t10 by 5 ms. Keeping hot inlining available
  avoids extrapolating that short test to longer jobs. We chose t10 and
  the faster loader-only screen t16 for the fresh matched runs. The
  one-off differences do not establish a unique optimum.

## Controls and limits

One virtual x86-64 core, 768 MiB guest RAM, four shared host CPUs,
Linux Chromium 160.0.8195.19, a new browser and guest each run, no
overlapping timing trials. The host page cache may stay hot. All use
the same [hardened LZ4 kernel](../harden-linux/pins.json), Debian
disk, boot archive, Bash, course agent, C layer and on-demand reads.
The private server verifies the original site before rebinding the
trial hashes in memory. Chromium verifies the selected manifest and
each fetched asset. The original core and both offline adjustable
builds matched the [existing pins](../kernel-startup/experiment.py).
The adjustable module adds 359 bytes. All generated images, binaries
and private input files remain outside Git.

t01–15 were startup screens through Bash and the agent. The selection
batch also ran stock and t10 through C alongside t16–20. All recorded
trials and controls, including the extra stock screen described in the
[work log](PROGRESS.md), appear in the CSV. Empty fields indicate an
unmeasured stage. Screen memory covers a shorter interval than full
runs. See [the measurement definitions](REPRODUCE.md) for resource
timing, CPU, RSS and counter qualifications.

These results describe fresh browsers on loopback. They do not predict
a tablet, constrained bandwidth, a warm browser, simultaneous guests,
other engines or a long-running compiler workload. No upstream
emulator defaults, course code or released binaries changed.

## One real course comparison

The separate, read-only C Foundry lesson test used the authorised inputs
at f2298336513007893a62746c25871af55816d7cd. This covers the pinned
guest setup and the actual first-program Make command, excluding the
course UI. A single stock run followed by one t10 run is a compatibility
check with indicative times. It cannot estimate typical classroom gains.

| Metric | Stock | t10 |
|---|---:|---:|
| Bash prompt, s | 10.396 | 8.107 |
| Workspace ready, s from navigation | 33.694 | 30.886 |
| Setup alone, s from installation start | 22.948 | 22.537 |
| First lesson command alone, s | 29.568 | 26.722 |
| First lesson result, s from navigation | 63.262 | 57.608 |
| Repeat command alone, s | 6.610 | 5.954 |
| Peak renderer RSS, MiB | 1,002 | 910 |
| Encoded bytes through first lesson | 58,184,599 | 58,185,082 |

Both runs executed `make example EXAMPLE=first-program-1 RUN_ONLY=1`
twice with the expected greeting and success status. t10 saved 5.654 s
overall. Setup alone improved by just 0.411 s. The next course experiment
should time archive extraction, file installation and helper startup
separately. Do not label the environment course-ready at the Bash prompt.

Before choosing a shared setting, repeat both variants on Android
hardware, under network constraints and through longer compilations.
Keep the stock control and monitor energy or CPU, repeat latency and
memory. Validate other courses independently. The measured C results
do not establish an improvement for Python, CUDA or networking labs.

## Verification

Both t10 and t16 passed base and C development acceptance including
corrupt disk rejection, Bash editing, timeout and interrupt recovery,
serial service restart and base isolation. Base made 50 base requests
and zero C requests. C made 61 base and 281 C requests. Synthetic 9p
course import, Python, archive handling, libraries, pkg-config, Make,
C execution and diagnostics passed. The guest still lacks perf.
Chromium logged a 404 per profile. The follow-up server trace identified
a missing favicon. No runtime digest failure occurred.

The private preview, tracked source checks, release gates and stock
rc.3 archive verifier passed locally. The historical rc.2 archive set
was unavailable. See the licence record for the temporary filesystem
failures, split rerun and scope. No distribution or deployment.
