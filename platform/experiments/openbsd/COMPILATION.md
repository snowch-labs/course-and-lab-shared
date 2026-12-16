# OpenBSD C compilation in v64

Private performance investigation based on b7b74e9. Distribution remains on hold.
All programs were built and run inside a new OpenBSD 8.0 guest with its
native Clang 22.1.6, default linker and unchanged signed kernel. The
[licence review](REVIEW.md#compile-time-trials) still has outstanding items.

**The cache shortened the first build in all five delayed pairs.**
Median time from source ready to output fell from 42.007 to 37.998 s
(9.5%). The median saving within a pair was 4.198 s. Total time from
startup fell from 57.342 to 53.036 s, with unchanged transfer and no
observed increase in sampled renderer memory. The warm median rose from
7.645 to 7.885 s. These results do not meet the exploratory targets of a
20 s first build, a 3 s repeat or 35 s through the first program.
Median shell time was just over 15 s. Keep the new cache experimental.

Nineteen fresh browser runs completed, nine exploratory runs and ten
validation runs. The intentional compiler diagnostic was expected. No
failed or timed-out runs were dropped. The paired test isolates the
effect of the extra cache under read-ahead. It does not establish the
independent benefit of read-ahead over demand loading.

## 10 · Alternating matched pairs

A uses the original verified disk reader. B adds the 4 MiB per-guest
cache of recently read verified parts. Both use 256 KiB chunks, identical
whole-build read-ahead on the compile command, the default JIT settings
and an extra 40 ms per CD response. Pairs run sequentially in AB, BA,
AB, BA, AB order. Each row starts a new browser.

| Run | Shell s | Build s | Total s | Repeat s | Pending s | Peak RSS MiB |
|---|---:|---:|---:|---:|---:|---:|
| A1 | 15.216 | 43.071 | 58.409 | 7.645 | 18.959 | 1519 |
| B1 | 15.359 | 37.114 | 52.597 | 7.885 | 3.385 | 1496 |
| B2 | 15.097 | 37.809 | 53.036 | 7.857 | 3.884 | 1516 |
| A2 | 14.266 | 42.007 | 56.361 | 7.578 | 18.418 | 1583 |
| A3 | 15.415 | 41.819 | 57.342 | 7.291 | 18.354 | 1512 |
| B3 | 13.540 | 39.747 | 53.432 | 7.631 | 3.662 | 1489 |
| B4 | 15.160 | 38.522 | 53.817 | 8.480 | 3.928 | 1482 |
| A4 | 14.506 | 40.659 | 55.284 | 8.543 | 17.855 | 1512 |
| A5 | 15.317 | 43.500 | 58.901 | 8.047 | 18.967 | 1521 |
| B5 | 14.182 | 37.998 | 52.284 | 8.413 | 3.823 | 1498 |

All rows fetched 19.32 MiB in total by the shell, 77.52 MiB by the
first result and no new chunks for the repeat. The table below shows
medians with observed ranges. A positive paired difference favours B.

| Metric | A | B | Median of A minus B | B lower |
|---|---:|---:|---:|---:|
| Shell s | 15.22 (14.27–15.41) | 15.10 (13.54–15.36) | -0.14 | 2/5 |
| Build s | 42.01 (40.66–43.50) | 38.00 (37.11–39.75) | 4.20 | 5/5 |
| Total s | 57.34 (55.28–58.90) | 53.04 (52.28–53.82) | 3.91 | 5/5 |
| Repeat s | 7.65 (7.29–8.54) | 7.88 (7.63–8.48) | -0.28 | 1/5 |
| Pending s | 18.42 (17.86–18.97) | 3.82 (3.38–3.93) | 14.69 | 5/5 |
| Peak RSS MiB | 1519.32 (1511.51–1582.62) | 1495.59 (1481.92–1516.26) | 23.75 | 5/5 |

## Decision and remaining work

Keep whole-build read-ahead tied to an explicit C build. The bounded cache
is worth testing further in combination with read-ahead on higher-latency
links. Keep it opt-in. The no-delay demand-only split test did not improve,
and the repeat-build result does not support promising a faster edit loop.
The 4 MiB bound applies to the additional guest-local layer only. The
underlying verified reader also retains requested chunks for that VM.

The next experiment should profile guest startup of Clang and LLD,
including mapping executables, page faults and time inside each process.
Shrinking request latency alone will have limited effect if almost all
of the build runs with no guest disk read outstanding. For projects
with more than one translation unit, test dependency-aware incremental
builds and header invalidation. For quick feedback compare an explicit
syntax check with normal compilation, including time to first diagnostic.

Before adopting any default, repeat on other devices and networks,
measure responsiveness during actual editing, and verify more C lessons.
The fixed root shell, time and seed warnings, incomplete SDK, licensing
review and distribution hold described in the [README](README.md)
remain open. No change is proposed to C Foundry or the released runtime.

## Exploration

Times in seconds. Build includes any preparation between writing source
and the first successful result. Total includes shell startup. Repeat is
a second compile, link and execution under a new name. Pending is the
time with at least one guest read in flight during Build. RSS is sampled
over the entire trial, including any subsequent lesson commands. Both
transfer and RSS are in MiB. Delay is extra milliseconds per CD response.

| Trial | Configuration | Delay | Shell | Build | Total | Repeat | Pending | Fetched by first result | Peak RSS |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Split object, link, execute | 0 | 13.84 | 47.66 | 61.64 | 8.21 | 26.42 | 77.52 | — |
| 2 | Version and syntax probes | 0 | 15.14 | 52.93 | 68.18 | 6.78 | 26.92 | 77.52 | 1448 |
| 3 | Split + sector cache | 0 | 14.98 | 50.22 | 65.33 | 8.62 | 13.85 | 77.52 | 1436 |
| 4 | Object prefetch + cache | 40 | 13.58 | 50.72 | 64.41 | 8.36 | 14.60 | 77.52 | 1451 |
| 5 | Full prefetch + cache | 40 | 16.01 | 37.26 | 53.41 | 8.16 | 3.60 | 77.52 | 1506 |
| 6 | As 5, higher JIT threshold | 40 | 15.54 | 40.02 | 55.72 | 7.55 | 3.87 | 77.52 | 1489 |
| 7 | 64 KiB demand + cache | 0 | 14.19 | 42.53 | 56.81 | 7.86 | 18.01 | 68.49 | 1482 |
| 8 | Preparation + full prefetch | 40 | 16.17 | 48.22 | 64.50 | 6.96 | 19.50 | 77.52 | 1609 |
| 9 | Full prefetch, then edits | 40 | 14.62 | 43.86 | 58.57 | 7.86 | 19.40 | 77.52 | 1565 |

### 1 · First object and link

In a cold direct guest, cc -c took 33.018 s and the separate cc link
took 14.383 s. Running the program took another 0.255 s. On repeat
the same three stages took 4.076, 3.997 and 0.132 seconds.
The object build made 30,430 guest reads across 356 new chunks.
Linking made 17,027 reads across 186 new chunks. At least one guest read was outstanding
for 18.702 s and 7.618 s respectively. This includes any overlap with
CPU work and scheduling. It is not an estimate of network time.

### 2 · Clang initialization

Running cc --version before the first compile took 17.171 s and read
241 new chunks (25.67 MiB encoded). A syntax-only check then took
13.852 s and another 96 chunks. Even this
small command pays for driver startup, libraries and guest disk work. Avoid using
a version check as a readiness probe.

### 3 · Sector cache

The opt-in sector cache holds up to 4 MiB per guest. Misses use the same
manifest, size and hash verified disk. A hit returns an immediate copy,
so a subsequent guest sector read need not go through an asynchronous
callback. The default remains unchanged.

In a split build on loopback this reduced the measured read intervals
from 26.42 to 13.85 s, but total build time increased from 47.66 to
50.22 s. All three runs fetched the same set of 552 parts. A hit
avoids a wait inside the disk adapter, but the emulated CPU still has
to execute the guest file and device operations. The two measurements
need not improve together.

### 4–5 · Read-ahead boundary

With the cache on and 40 ms added per CD response, object-only read-ahead
took 50.720 s from build to output. Including the 186 link parts reduced
this to 37.258 s. Both runs fetched 58.19 MiB for the build and nothing
speculative before the compile command. The measured intervals with
pending guest reads were 14.602 and 3.600 s respectively. Total time
through Hello was 64.409 and 53.414 s. The linker list is useful for a
full program. Avoid paying for it on a syntax-only request.

### 6–7 · Emulation and disk size

Raising x64_recompile_misses from 64 to 4096 with the same combined
read-ahead took 40.012 s to build versus 37.258 s with the default.
v64 reported 1,133 versus 1,131 page functions by the first result.
Keep the default. On loopback the 64 KiB ISO parts fetched 68.49 MiB
through Hello versus 77.52 MiB with 256 KiB. This cost 1,798 requests
versus 552. The smaller chunks used a combined build, so this is a
bandwidth comparison only. Continue with 256 KiB for latency tests.

### 8 · Preparation and verification

An explicit trivial C build from separate source took 36.454 s to finish.
Afterwards the learner build took 11.764 s and a repeat took 6.958 s.
Counting all work gives 48.22 s after setup and 64.50 s from a cold start.
This is a serial simulation of possible preparation during editing. Actual
concurrent typing, contention and resulting responsiveness remain untested.
Never count the 11.764 s alone as cold performance. Private readback checks
passed both signed input lists, the rc.3 kit, all 116 selected evidence
files per site, the kernel, emulator and both layouts (876 and 3,503
chunks, same CD hash). A low-priority archive check overlapped some
preparation.

### 9 · Edits and mistakes

The two-file exercise built and ran in 10.545 s and printed 21. After
editing value.c, rebuilding just that object, linking and running took
5.222 s, compared with 8.223 s for a full two-file rebuild. Both printed
42. The warm syntax check on a deliberate undeclared identifier gave a
file, line, column and error with status 1 in 1.707 s. Fixing the file
and rebuilding incrementally gave 63 in 4.162 s. This validates reuse
of one known independent object. Header invalidation, make, pkg-config
and the complete C course remain outside the fixture.

## Measurement method and limitations

A fresh Chrome for Testing 160.0.8195.19 process launches one emulated
x86-64 CPU with 768 MiB RAM on a four-CPU shared host per run. The browser
uses loopback HTTP, no-store responses, no request interception and no
persistent guest or chunk cache. The host files were already present.
The direct loader, kernel, boot path, virtual CD and exercise are described
in the [startup study](OPTIMISATION.md). Shell and first program times start
before the first browser-side load. Browser launch and blank navigation are
separate. The build interval starts after writing hello.c and ends after
compilation, linking, successful execution and return to the prompt.
A repeat rebuilds to a new name inside that same guest. Both runs require
the expected output and exit code. Repeat is a warm compiler measurement
within a guest, not a second boot. Instructions count emulated instructions
between command boundaries, modulo 2^32. A guest read is one request to the
CD adapter and can be much smaller than an HTTP part.

All runs use HTTP gzip for CD parts. The local server compresses on demand
and the browser verifies decompressed bytes. Transfers are encoded fetch
response bodies excluding headers. An added delay applies only to disk
responses after compression. Actual bandwidth limits, traffic loss, TLS and
public hosting are outside this experiment. Peak memory is summed Chromium
renderer RSS sampled once per second via DevTools process IDs and Linux
/proc. It can double-count shared pages and miss short spikes. Monitoring
was added after trial 1. Serial trials used one host with variable load.
Treat single-run differences as exploratory. No CPU, disk or guest state
is restored from a checkpoint.

## Private reproduction

Use the [same private inputs and setup](README.md#private-reproduction)
as the direct boot experiment. Build direct and small first, keeping the
evidence directories beside each site. Use absolute paths. Keep OFFLINE,
SCRATCH, CHROMIUM and NODE_PATH set. From the repository root, with d
pointing to the private inputs and p to this directory, run

```sh
export OPENBSD_INPUTS="$d" DIRECT_SITE="$d/direct/site" SMALL_SITE="$d/small/site"
export OFFLINE SCRATCH CHROMIUM NODE_PATH
OPENBSD_KERNEL="$d/bsd" node --test "$p"/*.test.*
python3 -B -m unittest discover -s "$p"
HTTP_GZIP=1 SECTORS=1 python3 -B "$p/reject.py" "$d" "$DIRECT_SITE" direct
sh "$p/compile-trials.sh"
```

The script checks inputs before starting and prints the private results
directory. Each .out file holds a machine-readable record. Keep serial
logs and generated browser sites private. Inspect any failure before
retrying. Never combine incomplete runs. To repeat only the analysis use
`python3 -B "$p/summarise.py" RESULTS_DIRECTORY`.

Trial 1 is the training run for the read lists. The builder preserves
fetch order and cuts at measured stage boundaries. It excludes boot,
repeat and version checks. Part order can vary between runs. Regenerate
for the exact disk and toolchain. The original trial recorded the disk
pin in the trace. The harness now also records it in the measurement
and binds that record to the trace digest. The comparison checks that
all ten runs use the same list. Each guest still verifies all requested
bytes independently. A missing or invalid list supplied explicitly
aborts this private experiment. Omit PREFETCH for demand loading.

## Checks and scope

The 12 local OpenBSD tests passed with the pinned kernel present.
The private browser rejected modified input, kernel, loader, manifest
and disk bytes and invalid traces for both disk sizes with HTTP gzip and
sector caching enabled. The [licensing record](../../../docs/licensing/review-history.md)
covers full CD readback, local preflight and the unavailable historical
ASSETS archive check. These checks do not authorize distribution.

Trials ran as individual commands while the runner was being developed.
The shell script collects those settings for reproduction. The final
trace generator reproduced all three original lists from the retained
trace and its checked disk identifier. The script was syntax-checked.
The complete sequence was not run a second time through the wrapper.
