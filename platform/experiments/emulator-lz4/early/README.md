# Does doing less work in the Linux kernel get us to Bash sooner?

17 December 2026 · Private work from 91ed34d on `perf/v64-lz4-emulator` ·
[Reproduce](REPRODUCE.md) · [Individual results](timings.csv) ·
[Ranges](summary.csv) · [Diagnostic intervals](intervals.csv) ·
[Work log](PROGRESS.md)

**Keep the default terminal settings.** Reducing the number of legacy
pseudo-terminal pairs removed about 19 million increments of the v64
guest instruction counter. The complete workload still took longer.
The setting has no production effect here. A separate prompt-only series
favoured four pairs. See the replication below before interpreting timings.

## Five pairs with compilation

Fresh Chromium 160.0.8195.19 processes on Linux, four shared CPU
equivalents, one emulated CPU, 768 MiB, loopback HTTP. Each new machine
used the same hardened 6.1.195 LZ4 kernel, t10 emulator, Bash, C tools,
agent, verification and on-demand disks. Each pair alternated which guest
ran first. Only the second configuration adds `pty.legacy_count=4`.
The host page cache can persist. All ten runs completed, including a
second compile and the expected error on invalid C. Time starts at
navigation. Values are seconds, median (minimum–maximum).

| Milestone | Default 256 | Four legacy pairs |
|---|---:|---:|
| First init message | 6.077 (5.848–6.557) | 6.057 (5.758–7.592) |
| Prompt | 8.847 (8.390–9.816) | 9.725 (8.722–10.980) |
| Successful Bash command | 9.136 (8.658–10.091) | 10.142 (9.066–11.323) |
| Agent echo | 9.369 (8.911–10.303) | 10.405 (9.654–11.533) |
| First Hello, C! including startup and version query | 21.002 (18.902–21.621) | 23.225 (21.843–23.849) |
| Repeat command only | 3.004 (2.783–3.667) | 3.689 (3.158–4.336) |

Within pairs the four-pair prompt changed by +2.133, +1.142, +0.468,
+0.834 and −1.094 s. The median paired change was +0.834 s. The first
working program was later in all five pairs, by 1.284–3.682 s. A
difference of group medians answers a different question from a median
of paired differences.

The median serial-to-init interval fell from 4.077 to 3.898 s, while
init-to-prompt rose from 2.770 to 3.238 s. During the latter interval
the emulator emitted a median 2.90 vs 2.98 MB of translated WebAssembly.
Across the whole boot it emitted 7.78 vs 7.47 MB, and the guest counter
fell from 147.27 to 128.01 million. More translation after init is
consistent with a change in which code was already hot. The measurements
cannot tell how much of the difference came from JIT timing, host load
or browser scheduling. Even time to first serial output varied before
the kernel reached the changed code. Avoid generalising a slowdown from
these few samples.

Renderer CPU to prompt rose from 21.60 to 23.74 CPU seconds. Median
peak summed renderer RSS was 701.4 vs 689.5 MiB. Both fetched a median
24 disk blocks by the prompt and 139 through the end. Median completed
body bytes were 15,360,302 vs 15,360,321 at the prompt and 45,506,862
vs 45,506,881 at first output. The loader grew by the 19-byte argument.
There is little evidence for a bandwidth or memory benefit here.

## Where the counter went

The [previous trace](../followup/README.md) left a large gap between
the Linux banner and init. A separate early serial run with
`initcall_debug` identified legacy pseudo-terminal registration as the
largest measured function interval by guest counter. Each line below
comes from one diagnostic boot. Logging and buffering affect timing.
These intervals cannot be subtracted from normal wall-clock measurements.

| Legacy pairs | Counter change in pty_init | Elapsed ms | Compiled pages | Page walks |
|---:|---:|---:|---:|---:|
| 256 | 19,420,757 | 683 | 20 | 21,247 |
| 64 | 4,923,324 | 296 | 11 | 8,272 |
| 16 | 1,301,627 | 90 | 2 | 3,193 |
| 4 | 374,994 | 44 | 1 | 855 |
| 0 | 64,042 | 4 | 1 | 187 |

Four preserved some legacy capacity while eliminating 98% of this
interval's counter increments. Zero disables legacy allocation. Either
change could break older software that opens numbered BSD-style devices.
Modern Unix98 terminals use a separate path. The Bash console and guest
agent use serial devices, so their success alone cannot test Unix98.

The separate [terminal probe](terminal.py) passed on the default,
four-pair and zero-pair guests. Each checked the legacy driver range
in /proc/tty/drivers, opened eight distinct /dev/pts slaves at once
and exchanged eight independent tags in each direction in raw mode.
This covers the modern interface. No application requiring an actual
legacy device was tested.

## How much could matching the smaller guest's RAM help?

A separate series varied only guest RAM with four legacy pairs. Each
configuration ran three times. Same host, compiler, browser and workload,
different measurement period. Compare within these pairs. The first
comparison above used the supported 768 MiB throughout.

| Measurement | 768 MiB | 256 MiB |
|---|---:|---:|
| Prompt, s | 11.191 (9.775–11.300) | 9.423 (8.933–11.021) |
| Successful Bash command, s | 11.686 (10.064–11.782) | 9.784 (9.457–11.379) |
| First Hello, C!, s | 25.755 (23.470–28.290) | 23.430 (21.977–25.122) |
| Repeat command, s | 3.620 (2.934–4.100) | 3.386 (3.270–4.203) |
| Peak renderer RSS, MiB | 699.3 | 683.7 |
| Median guest counter at prompt, millions | 129.27 | 116.38 |

The smaller machine reached the prompt sooner by 1.768, 0.279 and
0.842 s. First program savings were 3.778, 4.860 and −1.652 s.
Both transferred the same measured body bytes and disk block counts.
The pre-init counter fell by 11.73 million across medians. Reducing the
guest's addressable RAM by 512 MiB saved about 16 MiB of measured peak
renderer RSS. A small Hello, C! says little about headroom for a large
translation unit, a parallel build or memory-intensive lessons. Keep
768 MiB available. Evaluate a smaller option against real workloads and
out-of-memory recovery before relying on it.

## Real course check

One read-only run with four legacy pairs at 768 MiB exercised the pinned
[C Foundry exchange](../../harden-linux/REPRODUCE.md). The test used
course files via 9p and the original setup and first-program command.
It did not run the surrounding course UI. The shell appeared after
9.429 s and the agent at 9.620 s. Upload finished at 9.662 s. The
workspace was ready at 37.540 s. The first `make example
EXAMPLE=first-program-1 RUN_ONLY=1` finished at 70.643 s. Both it and
the repeat printed the expected greeting. The repeat took 8.664 s.

The 27.878 s from completed upload to workspace readiness and the
33.103 s first command dominated this run. No paired course control was
collected here. Avoid using this single sample to estimate a terminal
setting's effect. Time course setup stages and cold tool invocation
separately before changing the emulator further. Report readiness for
Bash, for the course and for the first result as distinct milestones.

The existing Chromium acceptance suite passed on both profiles at
768 MiB with four legacy pairs. It checked corrupt-block rejection,
console editing, interruption, service restart and agent timeout
recovery. Base stayed isolated (50 base, zero C requests). The C profile
made 61 base and 281 C requests during its longer test including 9p,
Python, pkg-config, static and shared clients, pthreads, Make, execution
and compiler diagnostics. The local index produced a 404 console message
on each initial page load. A separate index-only request log confirmed
that Chromium requests an absent /favicon.ico.

## Replication with prompt and agent only

Six more pairs started with the four-pair condition first, then alternated
order. All twelve ran the same commands through the agent echo and
stopped there. The four-pair prompt was earlier in every comparison.
Median time was 8.032 s (7.497–8.803) against 9.009 s (8.287–10.276)
for the default. Median paired saving was 0.832 s. The successful Bash
command moved from 9.244 to 8.324 s across medians. The median paired
saving from first serial byte to init was 0.693 s. From init to prompt
the paired median change was just +0.006 s.

This direction conflicts with the five full pairs. The first command
to query GCC came **after** the prompt and agent echo in each full
trial. It cannot explain a difference earlier in the same run. A shift
in host performance between runs is plausible. Even the median paired
time to the first serial byte improved here by 0.221 s, before the
legacy terminal driver ran. Both series agree on less emulated work.
Neither establishes a dependable end-to-end improvement on a tablet.

## Decision and remaining work

Keep the four-pair switch as a private experiment. Do not reduce the
default terminal count or RAM for all labs. Keep the fresh guest and the
existing integrity checks. None of these fresh boots reached a three-second
prompt. The earlier recorded JSLinux reloads had unknown cache state.
This series did not run JSLinux or reproduce the Android hardware.

1. Repeat randomly ordered full pairs on a controlled physical device
   while recording host load and thermal state. Separate compilation
   from prompt timing and compare with the same RAM and cache conditions.
2. Prioritise workspace setup, first make and verified disk scheduling for
   C learners. Keep speculative compiler reads optional for shell labs.
3. For further kernel work, instrument the 13.53 million counter increments
   between the xstate and pid_max messages. Those markers cover multiple
   operations. Avoid attributing the gap to a single function. Leave
   memory initialisation and kernel hardening in place.

See the [review record](../../../../docs/licensing/review-history.md).
The probes use local assets. No release, public site or course change.
