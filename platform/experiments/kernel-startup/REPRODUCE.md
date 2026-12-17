# Repeat the kernel and v64 tuning study

Use a Linux x86-64 host with Chromium 160.0.8195.19, Playwright 1.66.0,
Python 3.12 and Node 24.22.3. Run one browser at a time, in the
foreground, with no competing builds or intentional CPU load. The
original host had four shared CPU equivalents. Start at the repository
root. All scratch paths must be private, absolute and outside Git.
Keep source, object files, images, logs and licences together privately.

## Inputs and compilation

1. Follow the [Debian setup](../debian-startup/REPRODUCE.md) through
   disk assembly. Only the direct disk is needed. Set SITE, TRIAL_DISKS,
   CHROMIUM and NODE_PATH. The direct disk and original inventory must
   match the pins in that study. Use a new TRIAL_DISKS directory.
2. Set V64 to the **completed private build directory** of the
   [rc.3 Wasm recipe](../../distribution/rc3/wasm.sh). Follow the
   [security refresh](../../distribution/rc3/SECURITY.md) for source,
   the six v64 patches, corrected Zstandard and the builder inputs.
   Keep rustup, Rust 1.97.0 and wasm32-unknown-unknown on PATH.
   Retain the original notices as described in the
   [review history](../../../docs/licensing/review-history.md#2026-12-17--private-kernel-timing-and-page-compilation-study).
3. Do not update the pins on a mismatch. Investigate source or toolchain
   drift. Use a new scratch directory for another attempt.

```sh
set -eu
umask 077
p=platform/experiments/kernel-startup
mkdir -m 700 "$OUT"
export TMPDIR="$OUT"
python3 -B -m unittest discover -s "$p"
node --check "$p/counters.js"
node --check "$p/progress.js"
bash "$p/build.sh" "$V64" "$TRIAL_DISKS/core"
```

The build script checks a sorted SHA-256 list of all selected inputs
before compiling in each of three separate directories. It reuses
verified C objects, generated Rust files and the linker wrapper. It
rebuilds the stock module and checks its exact digest before building
the threshold variant twice offline. Compare both the bytes and pins.
This is a reproducibility test for the Rust stage. Full release assembly
and review remain separate.

## Timing

The runner reuses the [private harness](../debian-startup/bench.py),
loopback HTTP and [guest tests](../debian-startup/trial.cjs). Each
measurement uses a new browser, fresh RAM and a fresh filesystem.
No browser request interception or persistent VM state. Host caches
may persist. Read the trial order from [results.csv](results.csv).
Keep failed records and logs. Trial 10's boot succeeded but the original
observer started too early. Running it now exercises the corrected
observer, as in 13 and 18. Trial 01 includes initcall_debug. Trial 11
matches the verbosity of 03. Compare the thresholds within the same
instrumentation level, 14 with 15 and 16 with 17 and 19 with 20. Do not pool diagnostic
and plain boots.

```sh
set -eu
p=platform/experiments/kernel-startup
while IFS=, read -r id variant profile rest; do
    if [ "$id" = id ]; then continue; fi
    python3 -B "$p/experiment.py" "$SITE" "$variant" "$profile" \
        >"$OUT/$id.json" 2>"$OUT/$id.log"
done <"$p/results.csv"
python3 -B platform/experiments/debian-startup/report.py "$OUT" >"$OUT/results.csv"
python3 -B "$p/compare.py" "$OUT/results.csv"
python3 -B "$p/diagnostics.py" "$OUT" >"$OUT/counters.csv" 2>"$OUT/probes.txt"
```

The exporter prints a warning for missing or incomplete sample windows.
A successful guest run alone cannot establish successful sampling.
Only numeric evidence and the resulting conclusions belong in source
control. The original 12 trials preceded the private core rebuild.
No browser run overlapped the Rust builds.

## Reading the measurements

All times in results.csv are ms since navigation, except repeat_duration
which is the interval after first success. The first build includes source
creation and a guest-agent ping in the elapsed total. Subtract source
from first to obtain the individual first command time. Peak renderer RSS
is sampled at 300 ms intervals, may double-count shared pages and may miss
brief peaks. Bytes are the sum of same-origin Resource Timing encoded
body sizes at the prompt and first result. Missing favicons can return
404 without affecting guest success. The prior diagnostic and script
timeouts remain unchanged.

Counters are cumulative readings of the verified v64 x64 page tier,
via jit_stat, at serial markers. The routine records generated functions,
including recompilations, guest instruction retirement, address-cache
misses, page-table walks and related counts. These are emulator counters,
not timings or Linux page-fault counts. See counters.js for indices.
The probe checks guest RAM at 25 ms requested intervals, with asynchronous
SHA-256 checks and scheduler delays. The probe never writes guest RAM.

For integration checks after the timed runs, start the existing
[Browser Linux exercise](../musl-boot/debian/browser.cjs) on the
experimental core at 16,000. Leave every integrity check enabled.

```sh
python3 -B platform/experiments/kernel-startup/experiment.py "$SITE" heat16000 accept
```
