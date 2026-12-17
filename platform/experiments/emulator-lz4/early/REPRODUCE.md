# Repeating the early Linux comparison

Start with the [parent build and pin checks](../REPRODUCE.md) and
[follow-up measurement conventions](../followup/REPRODUCE.md).
Use the parent verified t10 build, the checked hardened kernel, helper
archive and disks. No paging change, compiled module reuse, read-ahead
or delay injection. Set SITE, CORE, HARDENED, TRIAL_DISKS, CHROMIUM
and NODE_PATH as in the parent. Set CACHE to the pinned Debian source
cache for Linux 6.1.195. Keep all inputs, notices and raw results
in private storage outside Git. Use an unused absolute directory for
WORK. Run one browser at a time on an idle Linux machine.

From the worktree root with Python 3.10+ and Node 22+ run

```sh
set -eu
umask 077
g=platform/experiments/emulator-lz4/early
mkdir "$WORK"
export TMPDIR="$WORK"
python3 -B -m unittest discover -s "$g"
python3 -B "$g/verify.py" "$CACHE"
for name in verbose calls
do
    python3 -B "$g/early.py" "$name" screen >"$WORK/$name.json" 2>"$WORK/$name.log"
done
bash "$g/batch.sh" "$WORK/diagnose" screen calls-0 calls-16 calls-64 \
    verbose-0 normal normal-0 normal-4 normal-16 normal-0 normal
bash "$g/batch.sh" "$WORK/pairs" full normal normal-4 normal-4 normal \
    normal normal-4 normal-4 normal normal normal-4
bash "$g/batch.sh" "$WORK/diag4" screen calls-4
bash "$g/batch.sh" "$WORK/terminals" terminal normal-4 normal normal-0
bash "$g/batch.sh" "$WORK/capacity" full compact-4 normal-4 normal-4 \
    compact-4 compact-4 normal-4
bash "$g/batch.sh" "$WORK/acceptance" accept normal-4
bash "$g/batch.sh" "$WORK/prompts" screen normal-4 normal normal normal-4 \
    normal-4 normal normal normal-4 normal-4 normal normal normal-4
mkdir "$WORK/export"
python3 -B "$g/early_report.py" "$WORK" "$WORK/export"
```

For the separate read-only course check set COURSE to the authorised
[pinned course inputs](../../harden-linux/REPRODUCE.md) and run
`bash "$g/batch.sh" "$WORK/lesson" lesson normal-4`. No course assets
are required for the other checks. No course archive or raw log may
enter the worktree.

The batch stops on failure and retains the attempt. Inspect stderr in
private, keep failures separate and start a new directory for any rerun.
The acceptance and lesson drivers have their own output formats.
Review these and the terminal checks separately. Only the two initial
diagnostics and the five named timing batches enter the CSV export.
The exporter checks names, success, counters, milestones, browser
consistency and required initcall markers. It exports fixed labels and
numeric data only. Repeat against the same raw records for byte-for-byte
CSV comparison. Fresh boots vary.

The browser gets a fresh context, process, emulator and writable state.
The host file cache can persist. Time starts at navigation, after browser
launch and private loopback setup. Resource counts include completed
base and C disk block requests. Bytes are same-origin resource body
sizes excluding headers and navigation. Renderer CPU sums threads and
can exceed elapsed time. Peak renderer RSS is sampled every 300 ms and
can count shared pages twice. Empty cells indicate unmeasured quantities.
Intervals from serial reports include logging overhead. The emulator
counter is a 32-bit activity proxy. Page walks are emulated page-table
walks. Neither is a native host performance counter.

The offline verification also checks all three Linux source package
parts, the emulator licence files, the parent assembly pins and a
second in-memory assembly of the same baseline. It prints the digest
of each timed loader for comparison. It reuses previously built
artifacts. Rebuild them separately as described in the parent study
for a full source-to-binary reproduction.

Expected in-memory loader SHA-256 output from the verified private
inputs on 17 December 2026

```text
normal 865e41ec3d152daa7156abffa99a4ac6f11381affbb00428b474993d3bcf9121
normal-4 344ebe520f3f68a6e370fa0bb94dd4f2cb80bdf9517b839470bcc2afc10af5f8
compact-4 69d4021be21929ade9cb8d33975da0291d725d735a3c2f6e3ce6813324a115d1
```
