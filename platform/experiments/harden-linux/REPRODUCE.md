# Repeat the hardened kernel and lesson comparison

Use private working directories and a clean checkout of this investigation
branch. Nothing here creates a production site. No C Foundry files may
be committed to this repository. Keep logs and generated inputs outside
Git. This harness uses Chromium on Linux, local HTTP and v64 only.

## Prepare the inputs

1. Reproduce [the previous private study](../small-linux/REPRODUCE.md).
   Keep the verified rc.3 site, original small gzip and LZ4 images and
   configs, built.cpio, built.sqfs and the existing direct disk in the
   locations specified there. Keep the toolchain, matching source,
   notices and licence files. Set SITE, CACHE, CHROMIUM, NODE_PATH and
   TRIAL_DISKS as in that study. For the kernel build use its private
   Debian host tools including the libelf headers, objtool dependencies
   and LZ4. Do not override source or tool pins to accommodate drift.
2. Set COURSE to a **separate authorised read-only** C Foundry input root
   at snowch-labs/C-foundry-tmp revision
   `f2298336513007893a62746c25871af55816d7cd`. Only paths in
   [the course input register](course.json) are required. A sparse
   directory containing exactly those paths is sufficient. Preserve
   LICENSE. These are rights-reserved course inputs. No public release
   or downloading by this script is intended.
3. Set WORK to a new absolute directory outside the shared checkout.
   Use an executable filesystem with several GiB of scratch space. Run
   from the repository root. The build changes only the private kernel
   tree. It checks the same Debian source components and licences as
   the prior study, applies the hardening settings, checks the resolved
   config, and compares both decoded kernels before allowing tests.

```sh
set -eu
umask 077
h=platform/experiments/harden-linux
mkdir -m 700 "$WORK" "$WORK/a" "$WORK/b" "$WORK/results"
export TMPDIR="$WORK"
python3 -B -m unittest discover -s "$h"
node --check "$h/trial.cjs"
for build in a b
do
    python3 -B "$h/build.py" "$CACHE" "$WORK/$build" > "$WORK/$build.log" 2>&1
done
for file in gzip.config gzip.bin lz4.config lz4.bin
do
    cmp "$WORK/a/check/$file" "$WORK/b/check/$file"
done
export HARDENED="$WORK/a/check"
unset CPATH LIBRARY_PATH HOSTCFLAGS
```

The SHA-256 pins in [pins.json](pins.json) are independent of timing.
The previous kernels remain the reference images. Even the trial loader
starts from the prior verified inputs. It replaces the kernel in memory
and rebinds the two profile manifest digests. Only the hardened trials
change the mitigation and randomness command-line options. The
browser still verifies every fetched chunk and receives a fresh VM.

## Run

Use a quiet machine. Do not overlap timing with kernel builds. Retain
each trial's log, including partial failures. The last two runs extend
the workload after the repeat measurement. They can take several minutes.

```sh
export COURSE TRIAL_DISKS NODE_PATH CHROMIUM
for item in 01:lz4 02:gzip 03:control 04:gzip 05:lz4 06:lz4 \
            07:gzip 08:control 09:gzip 10:lz4 11:lz4 12:gzip
do
    id=${item%:*}
    codec=${item#*:}
    mode=lesson
    case "$id" in 11|12) mode=extended ;; esac
    python3 -B "$h/run.py" "$SITE" "$codec" "$mode" \
        > "$WORK/results/$id.json" 2> "$WORK/results/$id.log" || echo "Failed $id"
done
python3 -B "$h/report.py" "$WORK/results" > "$WORK/timings.csv"
for codec in gzip lz4
do
    python3 -B "$h/run.py" "$SITE" "$codec" accept
done
```

All digest failures are blockers. Inspect input differences and any
failed or missing trial before aggregation. Timings vary on shared
hosts. The CSV contains counters only. Preserve the course copyright
and third-party notices in the private input archive. The unmodified
course assets are never copied to the shared site.

Generate the [statistics](summary.csv) with
`python3 -B "$h/stats.py" "$WORK/timings.csv"`. Compare 01 with 02,
05 with 04, 06 with 07, 10 with 09 and 11 with 12. Only the final pair
continues beyond the repeat command. Exclude its longer-running peak
memory samples from the short-run comparison. Keep 03 and 08 as
separate controls for the prior LZ4 settings.
