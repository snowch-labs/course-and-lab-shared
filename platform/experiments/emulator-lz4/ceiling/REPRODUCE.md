# Repeat the private memory, delivery and CPU study

Start at the repository root on Linux. Use the [parent verified inputs](../REPRODUCE.md)
through the two matching builds of the hardened LZ4 kernel and adjustable
core. Retain the original licence and source materials. No TLB variant,
course, production change or checkpoint is required. Set SITE, CORE,
TRIAL_DISKS, HARDENED, CHROMIUM and NODE_PATH as in that study. The
parent [counter harness](../followup/REPRODUCE.md) is reused with
256 MiB guest RAM here. Use Python 3.12.14 with zlib 1.3.2 for the
exact gzip bytes, Node 24.22.3, Chromium 160.0.8195.19 and the existing
pinned Playwright installation. Use a private, executable temporary
directory and an unused absolute OUT outside this worktree. Supply
separate scratch space for the repository checks in AGENTS.md.

Run one trial at a time. Each invocation of batch.sh creates a directory
and stops on errors. Preserve failures privately. Inspect stderr and the
ok flag, including after a timeout. The only intentionally failing case
is the corrupt pack. Private HTTP is loopback only. There is no route
interception. Do not expose this server, generated files or the logs.

```sh
set -eu
umask 077
x=platform/experiments/emulator-lz4/ceiling
mkdir "$OUT"
cmp "$CORE/stock/LICENSE" "$SITE/licences/emulator/LICENSE"
cmp "$CORE/stock/LICENSE.MIT" "$SITE/licences/emulator/LICENSE.MIT"
python3 -B -m unittest discover -s "$x"
node --test "$x/pack.test.cjs"
node --check "$x/public.cjs"
bash -n "$x/batch.sh"
python3 -B "$x/rebuild.py"
bash "$x/batch.sh" "$OUT/ceiling" ram-full-0 demand-full-0 demand-full-0 ram-full-0 ram-full-0 demand-full-0
python3 -B "$x/bundles.py" "$OUT/ceiling/01-ram-full-0.json" > "$OUT/training.json"
diff -u "$x/working.json" "$OUT/training.json" || echo "Inspect read order and coverage before proceeding"
```

The checked-in trace is the fixed input. The order of reads from another
boot can vary. A different plan requires a new review. Do not rewrite
pins to force a passing comparison. Assembly runs twice from the verified
blocks and compares all bytes and the reviewed digests. The private
server recreates the packs in memory for each packed trial. Its setup
is analogous to preparing a static site before navigation.

```sh
bash "$x/batch.sh" "$OUT/pilot" pack-full-0
bash "$x/batch.sh" "$OUT/latency" demand-full-290 pack-full-290 pack-full-290 demand-full-290
bash "$x/batch.sh" "$OUT/cpu" fast-screen-0 stock-full-0 no32-screen-0 sync-screen-0 diagnostic-screen-0 firmware-screen-0
bash "$x/batch.sh" "$OUT/interp" interp-screen-0
bash "$x/batch.sh" "$OUT/jit" profile-full-0
bash "$x/batch.sh" "$OUT/hot" pack-reload-0
bash "$x/batch.sh" "$OUT/recovery" fallback-full-0
if bash "$x/batch.sh" "$OUT/reject" damaged-screen-0
then
    echo "Damaged bundle accepted" >&2
    exit 1
fi
grep -q 'Block SHA-256 mismatch' "$OUT/reject/01-damaged-screen-0.log"
bash "$x/batch.sh" "$OUT/shell" boot-screen-290
bash "$x/batch.sh" "$OUT/acceptance" pack-accept-0
```

The optional external comparison requires internet access. Use ordinary
console interaction on the [public Alpine demo](https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256).
Do not collect response bodies, copy the guest or emulator or disable
network security. Run sparingly. The service can change independently.
The first pair builds before reload. The next four reload as soon as the
first prompt appears. The final two target the recorded typing interval.

```sh
node "$x/public.cjs" > "$OUT/reference1.jsonl"
for i in 2 3
do
    node "$x/public.cjs" --reload-first > "$OUT/reference$i.jsonl"
done
for i in 4 5
do
    node "$x/public.cjs" --reload-first --tablet-gap > "$OUT/reference$i.jsonl"
done
python3 -B "$x/report.py" "$OUT" "$OUT"
```

The exporter expects the full fixed layout and rejects missing results
and unexpected demand misses on the exact packed workload. Keep the
private records for investigating any differences. CSV times are
milliseconds. Events are cumulative from navigation except named
durations. The resident columns subtract ready. Only all-RAM trials
establish a zero-network interval. The public repeat is measured from
the second Enter, local repeat from the first command's completion.
Public bytes are completed CDP encoded transfers. Local body bytes
use same-origin Resource Timing. The local transferred column includes
headers through the final check, with cache hits counted separately.
Individual counts include all original disk block requests, including
preload. Misses count requests outside the prepared map.
