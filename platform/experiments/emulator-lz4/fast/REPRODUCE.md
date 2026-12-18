# Reproduce the private LZ4 Fast validation

Run in the shared checkout on Linux. Keep builds, profiles, logs, course
content and release inputs in private scratch outside Git. Run the browser
trials serially. They launch Chromium on a temporary loopback origin.
No external website, request interception, browser security exception,
service worker or snapshot is required. Do not publish the scratch tree.

1. Prepare the [two hardened kernel builds](../../harden-linux/REPRODUCE.md)
   and the [emulator inputs](../REPRODUCE.md). Preserve all source, notice,
   licence, tool and output pins. Use the [opcode study](../opcode/REPRODUCE.md)
   through the native decoder checks. Only index is needed for timing.
   The differential tests also need compact. Keep the verified SITE, CACHE,
   TRIAL_DISKS, V64, HARDENED, CORE, BUILDS, CHROMIUM, NODE_PATH, TMPDIR,
   SOURCE_TAR and OUT variables described there. Use Chromium 160.0.8195.19,
   Node 24, Python 3.12, the pinned Rust toolchain and an executable TMPDIR.
2. For the course cases use a separately authorised COURSE tree at
   C Foundry revision `f2298336513007893a62746c25871af55816d7cd`.
   Include the [pinned inputs and licence](../../harden-linux/course.json)
   plus the original `dist/lessons.js` from the same commit. Set LESSONS to
   its absolute path. The practice driver checks SHA-256
   `e2720a906f33ff8c504626ebc26b74d75bbe99685ccbb1498416e93f804f7815`
   and parses data without running the script. Keep all rights-reserved
   inputs separate. The shared repository includes no course solutions.
3. Set RUN to a fresh absolute path outside Git. Use at least 1 GiB of
   private free space beyond the input trees. Retain incomplete runs and
   stderr separately. Never overwrite a failed run or refresh a failed pin.

```sh
set -eu
umask 077
g=platform/experiments/emulator-lz4/fast
mkdir "$RUN"
python3 -B "$g/../early/verify.py" "$CACHE"
python3 -B "$g/../diagnostic/evidence.py" "$SITE" "$SOURCE_TAR" "$OUT/bin1" "$OUT/bin2"
python3 -B "$g/../opcode/native.py"
unset CPATH LIBRARY_PATH HOSTCFLAGS
bash "$g/../opcode/build.sh" "$RUN/index" index
cmp "$BUILDS/index/a.wasm" "$RUN/index/a.wasm"
BUILDS="$RUN" python3 -B "$g/assemble.py" > "$RUN/recheck.json"
cmp "$RUN/recheck.json" "$g/inventory.json"
python3 -B -m unittest discover -s "$g"
node --test "$g/cache.test.mjs" "$g/../ceiling/pack.test.cjs"

python3 -B "$g/fast.py" fast extended > "$RUN/extended.json" 2> "$RUN/extended.log"
python3 -B "$g/fast.py" direct lesson > "$RUN/direct.json" 2> "$RUN/direct.log"
python3 -B "$g/restart.py" "$RUN/course" course
for name in short recover short2 short3 short4 short5
do
    python3 -B "$g/restart.py" "$RUN/$name" "${name%%[0-9]}"
done
python3 -B "$g/accept.py" > "$RUN/accept.log" 2>&1
python3 -B "$g/practice.py" > "$RUN/practice.json" 2> "$RUN/practice.log"
python3 -B "$g/results.py" "$RUN" > "$RUN/results.csv"
```

Without course access, omit fast.py, practice.py, the course restart and
the combined CSV. Keep the resulting evidence labelled partial. The short
test exercises direct compilation and a repeat. It does not install a lab.
For the five cold/warm pairs, take the median of each timing column within
each condition. For paired changes subtract the second row of each pair
from its first, then take the median. Exclude the recovery sequence.
Results vary with browser and machine load. Only build bytes must compare
exactly.

The normal repository gates still apply. Follow [AGENTS.md](../../../../AGENTS.md)
after staging intended changes. The private experiment inventory covers
the versioned loader, profiles, runtime files and delivery bundles. Disk
chunk pins are transitive through the manifests. The inventory cannot
stand in for a release inventory with source, notices and recovery assets.

For a separate physical-device summary run
`python3 -B "$g/tablet.py" "$TABLET_CSV"` on **one** cumulative dashboard
export from the same device. Do not concatenate earlier exports. The
script rejects duplicate identifiers, filters by runtime, method and RAM
and emits only aggregate numeric data. The original export stays private.
