# Repeating the workspace experiment

Start at the repository root with the [verified emulator
build](../REPRODUCE.md), [hardened guest and authorised
course inputs](../../harden-linux/REPRODUCE.md). Use the same Chromium,
Node 22+, Playwright, Python 3.10+, Linux and pinned unsquashfs.
Export SITE, HARDENED, TRIAL_DISKS, CORE, COURSE, CHROMIUM and NODE_PATH.
COURSE must be outside this repository. The trial requires the separately
authorised read-only inputs pinned in harden-linux/course.json. Do not
copy them into the shared repository.

Set PACKAGED to the verified private rc.3 package directory. Set WORK
to an unused private absolute directory outside any worktree with at
least 350 MiB of scratch space. Keep the cache, all logs, diagnostic JSON
and generated data there. No deployment, remote runtime or cross-origin
request is involved. Use one Chromium process at a time. Avoid concurrent
work. If a batch fails, retain the evidence separately and diagnose
before rerunning. Never substitute a new digest for a failed check.

## Verify and build

```bash
set -eu
umask 077
j=platform/experiments/emulator-lz4/workspace
mkdir "$WORK"
export TMPDIR="$WORK"
python3 -B -m unittest discover -s "$j"
node --test "$j/inflate.test.cjs"
python3 -B platform/binary-release/candidate.py "$PACKAGED"
for id in a b
do
    python3 -B "$j/cache.py" "$WORK/$id.tar"
done
cmp "$WORK/a.tar" "$WORK/b.tar"
export MODULES="$WORK/a.tar"
sha256sum "$MODULES"
python3 -B "$j/audit.py" "$WORK" "$PACKAGED/c-dev-corresponding-source.tar"
```

The host never imports the guest cache. The pinned runtime's
Python imports the selected standard-library modules in two fresh
disposable C guests. These builds use no lesson files. Set a fixed
Python hash seed only for cache generation. Keep normal hash randomisation
in all learner runs. The guest writes a temporary cache to its writable
filesystem, then exports via 9p. Host packaging sorts the allowed paths
and normalises tar metadata, without executing imported bytecode.
The archive is a build input. Each cache trial counts fetching, hashing,
transfer and installation. Never run a hidden priming lesson.

The audit checks Python package parts and notices, the authorised loader
inventory, the pinned cache and the unmodified C disk's chunks. It checks
each bytecode path against a corresponding regular source file and
compares the Python magic, timestamp mode, mtime and source length. These
header checks alone cannot authenticate program content. Keep the full
SHA-256 check and the two guest builds. The confirmed source inventory
hash is recorded in the review history.

## Measure

```bash
bash "$j/../early/batch.sh" "$WORK/control" lesson normal
bash "$j/batch.sh" "$WORK/trace5" lesson trace
bash "$j/batch.sh" "$WORK/gzip" lesson inflate
bash "$j/batch.sh" "$WORK/pair" lesson cached baseline baseline cached
bash "$j/batch.sh" "$WORK/third" lesson baseline
bash "$j/batch.sh" "$WORK/functional" extended cached
mkdir "$WORK/export"
python3 -B "$j/results.py" "$WORK" "$WORK/export"
```

The numbered diagnostic name retains the record of earlier failed
attempts. Only the corrected diagnostic is used for the stage breakdown.
The extended commands follow the timed repeat. The last pair is excluded
from peak RSS comparisons because its workloads differ after the repeat.
All new processes start from fresh browser storage and guest memory.
OS file caches and host load may carry over. Raw timing values vary.
Regenerate the CSVs from the same inputs to check deterministic export.

Time starts at browser navigation. Browser launch, private server start
and manufacturing the pinned artifacts are separate. The control uses
the previous harness unchanged. Timed pairs add identical counter and
resource instrumentation. Setup runs from installation start to the
course-ready prompt. First and repeat command durations include command
submission, execution and receipt of the checked prompt. First elapsed
time includes startup. Body bytes are completed Resource Timing encoded
body sizes, including course files, excluding navigation and headers.
Disk counts refer to requests started within each interval. Peak renderer
RSS sums sampled processes every 300 ms, potentially double counting
shared pages. Counter deltas use unsigned 32-bit modular subtraction and
can miss whole wraps. Treat as approximate activity indicators.

The trace uses PATH wrappers inside the disposable guest for a separate
diagnostic only. Console markers include process overhead. Worker launches
overlap the foreground jobs. A launch marker does not establish readiness.
The browser expansion trial retains the original pinned gzip, verifies
the expanded bytes, then directs the setup tar invocation to that local
copy. All scripts in the course exchange remain as supplied.
