# C Foundry startup on the hardened v64 guest

17 December 2026 · Local work from ab0a618 on `perf/v64-lz4-emulator` ·
[Individual results](timings.csv) · [Summary](summary.csv) ·
[Stage measurements](trace.csv) · [Reproduce](REPRODUCE.md) ·
[Progress and remaining work](PROGRESS.md) ·
[Licence evidence](../../../../docs/licensing/review-history.md)

## What the learner waits for

The unmodified reference harness reached a Bash prompt in 8.076 s.
The pinned C Foundry workspace became usable at 29.827 s. The first
`make example EXAMPLE=first-program-1 RUN_ONLY=1` finished at 61.929 s.
The second invocation took 8.792 s. The guest printed the expected
greeting both times. These are new measurements of the private hardened
kernel with t10, taken through the real workspace exchange. They do
not measure the surrounding course UI or a production release.

A separate diagnostic added process markers inside one disposable
guest. Each wrapper adds overhead. The worker launches overlap other
work, so these are foreground intervals, not individual CPU charges.

| Diagnostic interval | Seconds | What happened |
|---|---:|---|
| Upload complete to support extraction | 2.006 | Includes diagnostic setup |
| Support tar | 0.650 | Extract helpers |
| Course tar | 18.536 | Read gzip, expand and create 1,527 files while the first Python worker starts |
| Starter copy | 4.290 | Duplicate 1,279 native files for independent edits and reset |
| Workspace to Python | 1.837 | Start Make, parse the rule and invoke the Python launcher |
| Python to GCC | 17.232 | Interpreter, imports and lesson logic, concurrent resize and upload workers |
| GCC invocation | 10.667 | Compiler driver and its children |
| GCC exit to checked result | 0.832 | Run and check the program, return to the prompt |
| Second command | 7.092 | Same full command in that guest |

The upload itself took 2 ms. The guest was still doing substantial work
after upload. The highest measured activity during the first command
was between Python entry and GCC, about 1.05 billion v64 counter increments
compared with 315 million during GCC. This includes all guest processes.
No conclusion about the cost of any single Python import follows from
these markers.

## Two experiments

**Expand gzip in the browser.** The browser checked the original archive
and used DecompressionStream plus a second size and SHA-256 check.
Expansion and verification took just 74 ms. The guest still read the
8,980,480-byte tar over 9p, created the full tree and copied the starter.
The original gzip is 1,827,919 bytes. Both stayed available for this
experiment. Setup took 29.022 s, workspace readiness 38.254 s and first
result 58.648 s. This is one feasibility sample. No evidence here
justifies adopting the extra transfer across 9p or a PATH wrapper.

**Cache standard-library imports.** The C disk contained Python source
and no compiled .pyc files. Two independent disposable guest builds
imported the modules needed by the tools without any course files. Both
produced the same 1,454,080-byte canonical archive with 48 bytecode files.
The host checked the pin and the browser checked it again before use.
Each timed fresh guest unpacked the archive to a private writable directory
and set PYTHONPYCACHEPREFIX. No VM state was restored. No Python hash
seed was fixed for lesson runs. All three workers and the starter copy
remained enabled. No course files were changed.

## Matched results

Fresh Chromium 160.0.8195.19 processes on a Linux host with four shared
CPU equivalents, local loopback HTTP, one emulated CPU, 768 MiB RAM and
the default legacy terminal count. Original verified on-demand disks.
Three paired samples in run order. The reference, diagnostic and gzip
samples above are separate. All times in seconds from navigation except
the command and setup durations. Positive savings mean an earlier result.

| Pair | Control workspace | Cached workspace | Control first result | Cached first result | Saving |
|---|---:|---:|---:|---:|---:|
| 1, cached first | 33.597 | 33.182 | 60.674 | 51.325 | 9.349 |
| 2, control first | 31.917 | 34.070 | 58.948 | 51.294 | 7.654 |
| 3, control first | 30.895 | 35.951 | 59.585 | 54.168 | 5.417 |

**The cache shortened time to the first working C example in all three
pairs.** The median paired saving was 7.654 s. Comparing separate
group medians gives 59.585 vs 51.325 s. No cached sample reached the
30-second stretch goal. Three pairs on a shared host are preliminary.
Even the program command is a mix of Python work, compilation, execution,
disk waits and competing workers.

There is a cost to learners who open a workspace without running an
example. Median workspace readiness rose from 31.917 to 34.070 s.
Median first command duration fell from 27.077 to 18.143 s.
The repeat command took 7.084, 6.669 and 6.514 s in the controls and
6.647, 7.388 and 10.088 s with the cache. The third slow repeat preceded
the extra validation commands. Do not claim a repeated-compilation gain.

The full cache is fetched before VM creation. Each cached run therefore
started with 1,454,080 extra bytes. No extra guest service, snapshot or
course bootstrap change was needed. The measured RSS comparison excludes
the third pair because one guest stayed up longer for extra checks.

Median peak summed renderer RSS across the two comparable pairs was
902.3 MiB for controls and 874.3 MiB for cached guests. The cache cost
3,289,088 extra bytes by workspace readiness, including seven extra
disk requests during setup. First command disk requests fell from
123 to 105. By first output, total resource body bytes had dropped
from 58,185,511 to 56,756,007 in each comparison. The first command
counter fell from a median 1.46 billion to 603 million. Repeat
commands needed no further disk block requests in either configuration.

## Correctness and limits

After timing, a separate clean cache extraction in the third cached
guest passed a verbose Python read with bytecode writes disabled.
Python reported loading argparse, subprocess and pathlib from that
copy. The native worker process was alive. Chapter 38's library example
passed its ABI and value checks and all 27 distinct Part 1 examples
passed. The guest retained the expected mitigation and trust settings,
address randomisation and a working nonblocking 32-byte random read.
This checks availability at test time, without establishing entropy
quality or early boot readiness.

Four diagnostic attempts and two cache generation attempts initially
failed. They remain in private scratch and are described in the work
log. No timed pair was dropped. All three exported CSVs matched on
repeat generation.

## Decision

Keep the cache as an opt-in experiment for Python-heavy workspace setup.
Leave the default guest alone. This optimisation serves courses that
launch several Python processes on the way to a useful command. A
shell-only learner pays for a cache they may never use. The 48-module
set is specific to these imports and this interpreter. CUDA Python and
other labs need independent working sets and measurements.

1. Compare a source-matched, demand-loaded cache in a separate C profile
   against the current up-front tar. Verify every immutable block. Keep
   the original Python source available and support a clean source-only
   fallback when no cache is configured. Reject a failed integrity check.
   Never share writable caches across guests or users.
2. Repeat full paired runs on the target tablet, with realistic latency,
   warm and cold connections, reset, imports after edits and memory
   pressure. Include actual course UI worker requests. Check repeat
   commands before considering adoption. Three pairs cannot predict an
   Android result or establish a stable speedup on all hardware.
3. Profile file creation, starter copying and worker imports separately.
   Preserve independent reset and edit behaviour. A worker process being
   alive does not establish when it can serve a real request.
4. Keep executable bytecode out of Git. The existing distribution
   inventory excludes this additional archive. A future candidate needs
   source and licence review, security analysis, reproducible builds,
   fresh inventory and independent review. No release change is proposed.
