# Reproduce the private follow-up

Use the [parent experiment](../REPRODUCE.md) through its verified
emulator and hardened Linux inputs. Use the original 768 MiB C guest,
one emulated CPU, Rust 1.97.0, Linux Chromium and the same Playwright.
Set SITE, TRIAL_DISKS, HARDENED, CORE, V64, CHROMIUM and NODE_PATH.
Keep sources, notices, configs, toolchains and generated binaries in
private storage. Run serially on an idle host from the repository root.
Set WORK to an unused absolute path outside Git with room for temporary
builds and execution enabled. No course files or internet downloads are
needed once these inputs exist. Keep failed attempts separately.

## Verify sources and compile

```sh
set -eu
umask 077
f=platform/experiments/emulator-lz4/followup
mkdir "$WORK"
export TMPDIR="$WORK" TLBS="$WORK/translation"
unset CPATH LIBRARY_PATH HOSTCFLAGS
bash "$f/rebuild.sh" "$V64" "$TLBS"
cmp "$TLBS/a/LICENSE" "$SITE/licences/emulator/LICENSE"
cmp "$TLBS/a/LICENSE.MIT" "$SITE/licences/emulator/LICENSE.MIT"
python3 -B "$f/paging_tests.py" "$CORE/a" "$TLBS/a"
python3 -B -m unittest discover -s "$f"
node --test "$f/schedule.test.cjs"
node --check "$f/trial.cjs"
```

The build checks the original input inventory in both new directories,
then uses the parent threshold patch and a two-site change to paging.rs.
The paging unit harness verifies both source pins. It creates a temporary
native Rust test crate using the upstream types and canonical check and
the actual paging module. The original collision test assumes a stride
of 256 slots. The expanded test uses the table capacity for the stride
so two distinct tags still collide. This test-only adjustment never
enters the emulator build. Never update pins to accommodate a mismatch.

## Reproduce the trials

```sh
bash "$f/batch.sh" "$WORK/cpu" train-full-0 large-screen-0 t10-screen-0 stock-screen-0 simple-screen-0 eager-screen-0 small-screen-0 t10-screen-0 large-screen-0 large-full-0
python3 -B "$f/plan.py" "$SITE" "$WORK/cpu/01-train-full-0.json" > "$WORK/observed.json"
bash "$f/batch.sh" "$WORK/link" ahead-full-290 t10-full-290 start-screen-290 t10-screen-290 t10-full-290 ahead-full-290
bash "$f/batch.sh" "$WORK/warm" plain-double-0 t10-double-0 reuse-double-0 reuse-double-0 t10-double-0
bash "$f/batch.sh" "$WORK/intent" intent-full-290 intent-screen-290 intent-full-290
python3 -B "$f/report.py" "$WORK" "$WORK"
python3 -B "$f/run.py" intent accept 0
for mode in t10 stock
do
    python3 -B "$f/trace.py" "$mode" > "$WORK/trace-$mode.json"
done
```

The plan generator sorts observed requests by start time and separates
requests before the agent echo from the additional ones before the first
program finishes. Given identical input data it must yield identical
output. Guest scheduling, layout randomisation and concurrent reads can
change the trace on another machine. Compare newly observed plans with
[the measured list](plan.json) and investigate differences. The loader
uses only the reviewed list, including its exact manifest hash. It still
reads missing blocks on demand. Do not substitute a newly trained plan
without reviewing the inventory, binding and results.

Run the parent study's preflights and the [working rules](../../../../AGENTS.md).
Use a writable executable scratch directory for publisher simulations.
Keep credentials out of test processes. No distribution files should
be created or changed by this benchmark.

## Data definitions

Each process starts a new browser, disables service workers and measures
from navigation. The second guest of a double run starts at the new boot
request in that document. No prior snapshot or guest filesystem is
restored. Only explicitly cached immutable assets and the optional
compiled module can carry over in addition to ordinary browser caches.
Process launch, builds and preparing the loopback server are excluded.

- timings.csv contains elapsed milliseconds and per-command durations.
  The version command ran after a successful Bash command and agent echo.
  first includes version, source entry and verified output. repeat_ms
  measures a second compile and execution. The additional version query
  differs from the parent study. Empty cells mean unmeasured.
- prompt_body_B sums completed same-origin resource encoded body sizes
  by the prompt. transfer_B includes resource transfer overhead through
  the last test. cache_hits counts resources with a positive encoded
  body and zero transfer size. CPU is summed renderer time from before
  navigation. Peak RSS is sampled every 300 ms over that browser run,
  including both guests for a double. Shared memory can be counted twice.
- tiers.csv adds cumulative counters from the verified core. generated_B
  counts WebAssembly bytes emitted by the page translator. retired counts
  its native retired instructions, steps counts its interpreter-step
  calls and counter is the emulator's 32-bit instruction counter. Read
  it as a broad activity indicator subject to wraparound. walks counts
  emulated page-table walks. It does not count guest page faults.
- trace.py adds early serial logging only to a separate diagnostic.
  Each phases entry contains elapsed ms, guest counter, translation
  count, walks and generated bytes. Console buffering and logging delay
  markers. Keep this output separate from the timing comparison.
