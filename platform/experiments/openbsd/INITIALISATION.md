# Clang and linker initialisation in OpenBSD on v64

Private experiment on `perf/openbsd-v64-feasibility` from 2834573.
[Distribution remains on hold](REVIEW.md#tool-initialisation).

**Keep the native cc driver. Avoid launching it twice for one learner
action.** A normal build already produced the required error diagnostic.
Running a mandatory syntax check before a valid build cost 1.041–3.576 s
extra in this small sample. Offer Check separately when the learner
wants diagnostics alone. Keep version checks out of the startup path.

## First use

The unprimed Hello build and run in trial 6 took **39.062 s** from
source ready, **55.178 s** from page measurement start. Shell ready
was 16.010 s. Browser launch took another 0.164 s. This is one control,
consistent with the earlier [five-pair study](COMPILATION.md).
No cold-start improvement is established here.

The build executed 1.161 billion emulated instructions and made 47,523
CD reads totalling 92.82 MiB. The union of pending guest CD reads was
3.821 s. That leaves 35.241 s outside those waits, including guest
execution, page faults, JIT, browser scheduling and any competing work.
Even eliminating those waits alone would miss the 20 s build target.
This is neither an isolated CPU measurement nor a bound on the value
of avoiding entire code paths. Read-ahead can also consume CPU.

### Launch order and loader costs

Measured command seconds. A repeat immediately follows each first query.

| Trial | Operation | First | Repeat | First pending CD s | First / repeat million instructions |
|---|---|---:|---:|---:|---:|
| 1 | cc --version | 13.522 | 1.719 | 2.351 | 401 / 73 |
| 1 | ld --version | 6.544 | 0.959 | 0.606 | 308 / 51 |
| 2 | ld --version | 13.942 | 1.417 | 4.306 | 333 / 51 |
| 2 | cc --version | 10.485 | 1.698 | 2.155 | 378 / 73 |
| 3 | cc --version after both loader traces | 12.832 | 1.731 | 1.859 | 391 / 73 |
| 3 | ld --version after both loader traces | 7.013 | 1.061 | 0.919 | 308 / 51 |

All six repeats made **zero CD reads**. The first tool shared part of
its cost with the second through guest caching, common code and overlapping
read-ahead. The tools depend on libc++, libc++abi, libpthread, libm and
libc. In trial 3, LD_TRACE_LOADED_OBJECTS=1 listed dependencies for cc
and ld in 1.727 and 0.488 s. Trace mode exits early and cannot measure
all normal relocation, initialisation or execution costs. Time to the
first Hello result including probes and boot was 57.246, 65.563 and
60.655 s in trials 1–3. Avoid treating the shorter subsequent command
as a cold result.

### Why a version check matters

Both launch orders read the exact same **set** of sectors from each
executable. Comparing with trial 6 gives the following counts.

| Executable | Unique 2 KiB sectors for version | Contiguous runs | Unique sectors for build | Shared with version | Initialiser target pages read |
|---|---:|---:|---:|---:|---:|
| cc | 17,825 (34.81 MiB) | 206 | 28,967 | 61.5% | 455 / 455 |
| ld | 14,940 (29.18 MiB) | 156 | 16,212 | 92.2% | 452 / 452 |

All version sectors also occurred in the build. Percentages refer to
each executable's build reads, excluding shared libraries. Runs count
adjacent disk sectors after sorting, irrespective of access order.
These are guest reads, including filesystem read-ahead. Browser transfer
is measured separately. They do not establish how many bytes or seconds
could be removed by changing constructors.

The host inspected the private ISO with isoinfo -R -l and readelf -SW
-lW -dW on its two tool extents. cc/clang and ld/ld.lld each share one
extent. [The analyser](startup_io.py) checks the pinned manifest and
both entire tool hashes, reads 462 and 457 ELF64 .init_array entries
respectively, translates executable addresses using the PT_LOAD offsets
and compares 4 KiB file pages with guest sector requests. Function entry
coverage is evidence of scattered reads. It cannot establish which
instructions executed or distinguish constructors from adjacent code.

## Compiler and linker experiments

**4. Progressive phase probes.** Each row is a new command after the
previous one. The cache and JIT get progressively warmer. Do not sum
or subtract rows to estimate the phases of one compilation.

| Operation | Seconds | Pending CD s | Million instructions |
|---|---:|---:|---:|
| cc -### to print the plan | 16.687 | 2.179 | 421 |
| Preprocess | 5.618 | 0.253 | 164 |
| Syntax only | 8.978 | 0.340 | 204 |
| Emit assembly | 6.676 | 0.283 | 199 |
| Emit object | 3.866 | 0.009 | 122 |
| First driver link | 11.539 | 0.850 | 480 |
| Execute | 0.117 | 0.002 | 5 |

The cold driver plan alone read 37,296,128 bytes of cc. The first
link still read 33,202,176 bytes of ld after the compiler probes.

**5–8. Warm comparisons.** Each row is a separate guest. Times in
seconds include executing the output. The order within each row was
A1, B1, B2, A2 to expose effects of warming.

| Trial | A | B | A1 | B1 | B2 | A2 |
|---|---|---|---:|---:|---:|---:|
| 5 | cc driving the link | Direct LLD diagnostic | 3.211 | 1.819 | 2.207 | 3.011 |
| 6 | -fintegrated-cc1 | -fno-integrated-cc1 | 7.790 | 6.973 | 6.437 | 5.423 |
| 7 | Syntax check then build | Build alone | 9.878 | 6.302 | 6.004 | 7.045 |
| 8 | Two separate cc -c calls then link | One cc -c with both files then link | 10.948 | 10.983 | 10.216 | 7.598 |

5. The object took 27.297 s, the printed recipe 2.029 s and the first
   driver link and run 12.026 s. Warm links used 150 million instructions
   through cc versus 74 million directly. The diagnostic uses the exact
   loader, CRT objects and runtime libraries shown by cc for this single
   case. It never evaluates terminal output. Keep the driver in real
   builds so toolchain updates, options and library choices carry through.
6. Both frontend options used 246–249 million instructions. Timing
   differences reversed with order. Flag acceptance alone does not prove
   that OpenBSD changed process topology. Keep the default.
7. Before the paired builds a cold normal build failed correctly in
   19.825 s. A warm syntax-only command failed correctly in 1.950 s.
   Each reported the undeclared identifier and returned status 1.
   Different cache states preclude a direct speed comparison. After
   repair by switching to the valid example, the build took 20.749 s.
   The redundant check in the paired valid path added 102–110 million
   instructions.
8. A cold two-source build took 44.344 s. Batching object generation
   raised guest work from 383–386 to 413–415 million instructions in the
   warm runs. Fewer shell commands alone do not predict fewer launches
   or faster feedback.

## Incremental edits

**9. Change one function.** The initial two-object build took 44.823 s.
Each new value had to print correctly. From the first edit to the last
the order was full, separate, combined, combined, separate, full.

| Build strategy | Output values | Seconds | Million instructions |
|---|---|---|---|
| cc main.c value.c -o linked | 42, 147 | 10.164, 7.204 | 337, 336 |
| cc -c value.c && cc main.o value.o -o linked | 63, 126 | 5.342, 4.081 | 261, 260 |
| cc main.o value.c -o linked | 84, 105 | 5.380, 4.186 | 237, 236 |

Both ways of reusing main.o beat both full rebuilds. Combining the edit
and link reduced guest instructions relative to separate commands but
lost both comparisons on wall time in this guest. Only the first full
rebuild had any CD requests in the six edits. Do not reuse main.o
when main.c, an included header, options or the toolchain changes.

**10. Paired validation.** One new guest, five alternating pairs.
A uses separate compile and link commands. B combines the edited source
and unchanged main.o. All ten changes were real. Neither the source
write nor the first two-object build is in the edit timings. Runs
include executing the fresh output. The validation measures reuse
within a session. It does not sample ten independent cold boots.

| Pair | Order | A seconds | B seconds | A minus B seconds |
|---|---|---:|---:|---:|
| 1 | AB | 6.498 | 5.609 | 0.889 |
| 2 | BA | 5.071 | 5.259 | -0.188 |
| 3 | AB | 3.961 | 4.509 | -0.548 |
| 4 | BA | 3.940 | 3.827 | 0.113 |
| 5 | AB | 3.789 | 3.427 | 0.362 |

The initial build took 42.620 s. A had a 3.961 s median (3.789–6.498)
and B 4.509 s (3.427–5.609). The median **within-pair** saving was
0.113 s for B, which won three pairs. The middle difference and the
difference of the two medians can point in opposite directions. Both
arms became much faster over the session as the JIT compiled more code.
A took 258–261 million guest instructions and B 236–239 million.
Keep ordinary object targets. A repeatable wall-time win from combining
commands remains unproven.

The guest printed 21 initially, then 22 through 31. A deliberately
broken edit returned status 1 and the expected undeclared-identifier
diagnostic in 2.272 s. The correction printed 88 in 3.449 s.
All ten trials finished with both extra Hello checks passing.
Across those trials median shell time was 15.651 s (13.446–16.450).
By the end of the extra Hello checks, fetches totalled 77.516–77.803
MiB including 552–555 CD parts. Sampled peak renderer RSS was
1,482–1,705 MiB (median 1,578). Longer sessions include more JIT code
and measurement data. No memory saving is claimed.

## Remaining work in priority order

1. Profile cold execution inside the emulator. Separate guest kernel
   faults, loader fixups, initialisers, ordinary compiler work and
   JIT compilation using sampled guest instruction addresses and
   host timings. Compare against an uninstrumented control and check
   the read pattern with a real multi-file lesson. More HTTP tuning
   alone looks unlikely to close the first-build gap.
2. Test dependency-aware rebuilds on representative edits, including
   header, flags and library changes. Compare paired fresh sessions
   with equal warm-up. Avoid version checks and automatic duplicate
   builds. Keep compile and link visible when those steps are the lesson.
3. Only consider a different toolchain layout after measuring how much
   startup work it could actually avoid. Revisit provenance, reproducible
   builds, diagnostics, default protections, licensing and memory before
   changing any tool or guest image. No production change is recommended.

## Conditions and reproduction

Each of the ten trials starts a fresh Chromium 160.0.8195.19 process
on the same four-CPU Linux host, with one emulated x86-64 core, q35,
768 MiB RAM, OpenBSD 8.0 amd64, system Clang 22.1.6 and LLD. The
[fixed commands](initialisation.cjs) run in the guest on /tmp backed
by memory. Each step spans serial command submission through status,
output and prompt. The previous guest's cache, disk edits and JIT
state do not carry over. The host filesystem may be warm. This is
a serial study on a variable-load machine. No confidence intervals
are implied. Instruction deltas use the emulator counter modulo 2^32.

Use the [private inputs and setup](README.md#private-reproduction)
and create both CD layouts as in the [compile trials](COMPILATION.md#private-reproduction).
The runner verifies the signed inputs, private kit, evidence and both
CDs before launching a browser. Keep all inputs and outputs in private
scratch storage outside Git.

```sh
p=platform/experiments/openbsd
export OPENBSD_INPUTS="$d" DIRECT_SITE="$d/direct/site" SMALL_SITE="$d/small/site"
export OFFLINE SCRATCH CHROMIUM NODE_PATH
OPENBSD_KERNEL="$d/bsd" node --test "$p"/*.test.*
python3 -B -m unittest discover -s "$p"
HTTP_GZIP=1 SECTORS=1 python3 -B "$p/reject.py" "$d" "$DIRECT_SITE" direct
HTTP_GZIP=1 SECTORS=1 python3 -B "$p/reject.py" "$d" "$SMALL_SITE" small
sh "$p/initialisation-trials.sh"
```

The script trains a fresh build list unless BUILD_TRACE points at a
previous private build.json from the same disk. For the study all ten
used the prior 542-part list with SHA-256
`df86f84ac28bd8357e8e074457e8fb6cada87a83a32af86e73e4e56fed35d84e`.
Fetch order can vary on retraining. All runs use verified 256 KiB
parts, HTTP gzip, 40 ms added per CD response on loopback, a 4 MiB
per-guest sector cache and default JIT settings. Read-ahead starts
after hello.c is written just before the first probe, including any
setup commands. It overlaps first use. No guest tool is pre-launched.
The standard first and again steps at the end are extra Hello controls
after the probes. Do not report these as unprimed startup.

Set ONLY=link-driver to repeat the fifth experiment alone. The script
retains output on failure and stops. Inspect .log and .out before
retrying in a new directory. To repeat analysis of a completed run,
use the printed results directory as RESULTS.

```sh
python3 -B "$p/startup_io.py" "$DIRECT_SITE" "$RESULTS"/[0-9][0-9].out
```

Each .out binds the corresponding .reads by SHA-256. Analysis checks
disk identity, step labels, read offsets, byte counts and common
settings. Rows show command wall ms, pending CD ms, instructions and
requested bytes grouped by file. Encoded fetch sizes exclude headers.
Renderer RSS is summed once a second and may miss spikes or double
count shared pages. Offset tracing adds overhead, including memory
used to return measurements to the host.

## Checks and limitations

The ten plans ran separately while the harness was developed. A repeat
of trial 5 through the final shell wrapper required the entire printed
linker command to match before invoking the fixed diagnostic. The full
line matched. A1, B1, B2 and A2 took 3.571, 2.031, 2.316 and 3.562 s
and all produced Hello, C! The complete ten-plan sequence was not run
a second time through the wrapper. The [licence history](../../../docs/licensing/review-history.md)
records the gate results and missing evidence. No public distribution
or hosting is part of the test.
