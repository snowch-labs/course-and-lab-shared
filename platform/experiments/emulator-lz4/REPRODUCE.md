# Repeat the private v64 JIT comparison

Run on Linux in a clean worktree. Keep builds, logs and authorised course
inputs outside Git. The only HTTP service is an ephemeral loopback server.
No service worker, remote runtime, snapshot, response interception or
browser flag relaxing integrity is required.

1. Prepare the [hardened guest](../harden-linux/REPRODUCE.md) through the
   two-build comparison. Keep SITE, HARDENED, TRIAL_DISKS, CHROMIUM,
   NODE_PATH and the checked source and notices from those instructions.
   COURSE is needed only for the separate lesson test.
2. Follow [the emulator setup](../kernel-startup/REPRODUCE.md) for V64,
   a completed rc.3 build with the verified C objects and Rust inputs.
   The original, patched and rebuilt variants must meet existing pins.
   Use the original locked, offline Rust 1.97.0 environment.
3. Set OUT to an unused absolute private directory outside this repository.
   From the repository root run the following. Use one browser at a time
   on an otherwise idle machine. Do not edit a running script. Each batch
   creates a new directory and stops on errors. Keep incomplete results
   separately with a failure explanation. Never override a failed pin.

```sh
set -eu
umask 077
e=platform/experiments/emulator-lz4
k=platform/experiments/kernel-startup
mkdir "$OUT"
export TMPDIR="$OUT" CORE="$OUT/core"
unset CPATH LIBRARY_PATH HOSTCFLAGS
bash "$k/build.sh" "$V64" "$CORE"
cmp "$CORE/stock/LICENSE" "$SITE/licences/emulator/LICENSE"
cmp "$CORE/stock/LICENSE.MIT" "$SITE/licences/emulator/LICENSE.MIT"
for dir in "$e" "$k" platform/experiments/harden-linux
do
    python3 -B -m unittest discover -s "$dir"
done
bash -n "$e/batch.sh"
node --check "$e/trial.cjs"
node --check "$e/probe.js"
node --test "$e/probe.test.cjs"
bash "$e/batch.sh" "$OUT/heat" screen stock control t04 t01 t06 t03 t07 t02 t05 stock
bash "$e/batch.sh" "$OUT/jit" screen t08 t09 t10 t04 t11 t12 t13 t14 t15 stock stock
bash "$e/batch.sh" "$OUT/mix" c-dev stock t17 t10 t18 t19 t16 t20
```

All runs start the C development profile. Screen mode stops after a
verified Bash command and agent ping. The full mode also builds and
executes a minimal program twice and checks diagnostics for invalid C.
The core's explicit switch settings are checked in each measured run.
See [the settings](experiment.py) and [the counter schema](measurements.py).

## Interpreting the CSV files

All elapsed values are integer milliseconds before aggregation. Time zero
is the browser navigation start. The launcher, host build and local server
preparation are outside the interval. Every trial starts a new Chromium
process and guest. Host file caches and machine load can carry over.
Chromium code caching within a single trial is allowed. A disk block must
still pass the same digest check even when Linux reuses a page.

- loader marks the completed module import. vm marks the return from
  bootProfile, which can precede completion of asynchronous emulator
  initialization. serial marks the first serial byte. init and handoff
  are the first matching init messages. These markers do not isolate
  firmware time from kernel or emulator activity.
- shell is the first prompt. interactive follows a successful Bash command.
  ping marks a guest-agent echo. first includes navigation, installation
  of a minimal C file over serial, compilation and successful execution.
  compile and repeat are command durations. They include command transport.
- shellCpuMs and firstCpuMs approximate aggregate renderer CPU since just
  before navigation using browser process snapshots at the console events.
  The snapshots can lag and include browser work on multiple threads.
  peakKiB sums renderer RSS sampled every 300 ms through the end of each
  run. Shared memory can be counted twice. Compare only like workloads.
- shellBytes and firstBytes are completed same-origin resource body sizes
  at sampling time. They exclude transport headers and navigation. blocks
  counts disk resource requests through the end of the run. Screen runs
  have blank compiler fields.
- Counters are cumulative v64 page-tier values. compiled includes
  recompiled. instructions counts translated guest instructions, not
  executed instructions. walks counts emulated page-table walks. Neither
  a cache miss nor a walk is a measurement of guest page faults.

## Confirmation

The order below repeats stock, t10 and t16 five times. The primary
stock versus t10 pair alternates which member runs first. Compare
within each three-run block. Keep the seven full selection results
separate. The report rejects missing trials, a mixed browser version,
invalid counter data, JIT failures and order drift.

```sh
bash "$e/batch.sh" "$OUT/pairs" c-dev stock t10 t16 t10 t16 stock t16 stock t10 t10 stock t16 stock t16 t10
python3 -B "$e/measurements.py" "$OUT" "$OUT"
```

The three CSV files contain only measurements and fixed trial labels.
The summary reports medians and extrema. Each stock-minus-trial entry
is computed by subtracting within the block before aggregating. A
positive time difference means the test setting was faster.

For the course check use only the separately authorised, pinned inputs
in [the prior lesson study](../harden-linux/course.json). The harness
rechecks the original files, constructs the exchange in memory, and
serves it privately under a random path. No course input is needed for
the other tests. Run acceptance on both profiles using the study's
existing synthetic fixtures.

```sh
bash "$e/batch.sh" "$OUT/lesson" lesson stock t10
python3 -B "$e/experiment.py" t10 accept
python3 -B "$e/experiment.py" t16 accept
```

Run the required [repository checks](../../../AGENTS.md) from the root.
For the stock delivery check, keep PREVIEW set to the original private
preview for the correspondence tests. Use the unchanged six-file
package directory from the separate rc.3 build.

```sh
python3 -B platform/binary-release/candidate.py "$PACKAGED"
(cd platform/distribution/rc3 && python3 -B -m unittest && python3 -B gate.py --preflight)
python3 -B -m unittest discover -s platform/source-release
python3 -B -m unittest discover -s platform/binary-release
```

The private site tamper test needs at least 250 MiB free to make its own
copy. The publisher simulation needs an executable temporary filesystem
for its stub programs. Prefer one executable private TMPDIR with enough
space for both. In this study only the correspondence test used a second
temporary directory. Inside platform/distribution the equivalent split is

```sh
TMPDIR="$LARGE_TMP" python3 -m unittest discover -s ci -p test_correspondence.py
python3 -m unittest discover -s ci -p test_gate.py
python3 -m unittest discover -s ci -p test_publish.py
```

Check the module list before using the split in future. Include any new
CI tests. A noexec directory for publisher mocks risks invoking the real
client. The stub simulation should remain isolated from live credentials.
