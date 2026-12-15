# Fresh Linux boot with verified read-ahead

Private experiment on perf/v64-startup-investigation. See the
[checkpoint constraints](../identity/README.md). Boot a new kernel on each
run with fresh RAM, ordinary rc.2 clock and unconditional SHA-256 checks.
No saved guest, pre-generated identity, altered disk or new source archive.

Two earlier [minimal workload traces](../evidence/runs.jsonl) agreed on
37 distinct parts through the shell and another 102 through first GCC
output. The generator intersects the traces and sorts by combined request
rank with a path tie-breaker. Four asynchronous readers share the existing
verified per-disk promise caches with demand reads. Start the first group
when constructing the VM. Trigger the second only when the minimal
workspace is installed and the benchmark is about to invoke GCC. Time
both phases. The regular demand path remains available for every other
chunk. Every failed speculative read is fatal in this prototype.

## Results

[Four fresh runs](runs.jsonl) all succeeded. Time to the shell fell
from a median of 49.306 to 40.776 seconds (17%). Time to the first
successful C program fell from 74.660 to 52.812 seconds (29%).
The first-result target of 60 seconds was met twice. The 30-second
cold shell target remains open. There is no restore or checkpoint cost.

| Run | Shell s | First s | Shell to first s | Repeat s | Shell MiB | Peak MiB | Renderer CPU s at first | Body bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 minimal | 49.438 | 75.956 | 26.518 | 3.534 | 633 | 847 | 154.23 | 53687455 |
| 2 planned | 41.190 | 53.402 | 12.212 | 3.048 | 628 | 842 | 136.31 | 53689989 |
| 3 planned | 40.362 | 52.221 | 11.859 | 3.063 | 644 | 866 | 131.99 | 53689989 |
| 4 minimal | 49.174 | 73.364 | 24.190 | 2.927 | 640 | 882 | 147.06 | 53687455 |

All four fetched exactly the same 37 disk parts through shell and 139
through first output, with 44 and 146 digests respectively. No extra
disk reads on repeat. The 2,534 extra body bytes are the larger loader.
Median shell RSS was within 1 MiB and peak ranges overlap. The 50 ms
timer probe saw maximum delays of 123 and 126 ms for controls, 92 and
103 ms for planned boots. Renderer CPU includes concurrent threads.
Do not attribute the whole change to disk wait. Scheduling and CPU
consumption also varied.

## Remaining work

1. The controls started their first non-header reads at 33.781 and
   34.645 seconds. Moving those requests earlier cannot remove the work
   before demand. Profile kernel decompression, translation and driver
   initialization under the same network settings next.
2. Repeat on slower links and devices, warm caches and different courses.
   Preserve on-demand reads on metered connections. Trigger the second
   stage only on explicit compiler intent. Test interruptions, obsolete
   plans and a retry that must still pass the original digest.
3. Keep this as an experiment. A production implementation needs reviewed
   per-profile plans bound to the manifest and independent reproducible
   builds. Keep the live checkpoint distribution hold.

## Conditions and limits

Fresh Chromium 156.0.8078.79 processes and profiles on Linux, four CPUs
of quota. The host file cache was left warm. CDP simulated 80 ms latency
and 50 Mbps in both directions over the static HTTP export. No request
interception, course files, service worker, release edits or public site.
The checks include real shell echo, copying a minimal stdio program and
two direct GCC invocations with successful output. Times start before
browser launch. The loader was prepared offline like any other static
site asset. Measured time includes fetching it, all disk reads, SHA-256
checks and compilation. Sampled renderer RSS sums processes, so shared
pages may count twice. Brief analysis and local reader checks overlapped
some runs. The suite and package installation ran outside timed boots.

Use the two controls on either side of the planned runs to check the
direction of change. Two observations per condition cannot establish
a population speedup. Network emulation models one connection, and
read-ahead moves traffic earlier. A learner who leaves before the prompt
can download more data. A learner who only uses the shell never triggers
the second list. The test measures this specific GCC command, with no
claim about Clang, other course tools or a different release.

## Verification

Two generations in separate directories with different hash seeds
produced the same loader SHA-256
`6486ba8cb42b2ddc51e09701dc195a020790fea8227784ebc98c59d242f7e34b`.
These are repeat builds on one host. The local HTTP test accepts valid
last chunks, shares pending promises and rejects both an incorrect digest
and an incorrect expected length on each disk. Demand reads cannot consume
failed speculative entries. The original helper still verifies the pinned
manifest and every requested part. This experiment adds no redistributable
guest material. Existing source, licence and notice obligations still apply.

## Reproduce

From the repository root on Linux use Bash, Node 22+, Python 3.11+,
Chromium, the existing Playwright lock file and the published
v64-c-dev-0.1.0-rc.2.tar as "$archive". Use a trusted private temporary
directory. The static HTTP server listens on loopback only.

```bash
set -eu
umask 077
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
d=$(mktemp -d)
lab=$PWD/perf/v64
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
unset VM_FLAGS SITE DIAGNOSTIC
python3 platform/c-dev/site_export.py "$archive" "$(cut -d' ' -f1 platform/distribution/rc2/SHA256SUMS)" "$d/sites"
python3 "$lab/stage.py" "$d/sites"
python3 "$lab/working-set/build.py" "$d/sites"
cp "$d/sites/course/linux/planned.mjs" "$d/expected"
PYTHONHASHSEED=196 python3 "$lab/working-set/build.py" "$d/sites"
cmp "$d/expected" "$d/sites/course/linux/planned.mjs"
(cd "$d/sites" && exec python3 "$lab/server.py" 8411) &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$server"
node "$lab/working-set/integrity.mjs" "$d/sites"
export NET=80,50
n=0
for variant in minimal planned planned minimal; do
  n=$((n+1))
  node "$lab/run.cjs" "$variant" 1 "$n" cold >> "$d/results.jsonl"
done
python3 -B "$lab/working-set/check.py"
V64_TRIALS="$d/results.jsonl" python3 -B "$lab/working-set/check.py"
```

The last two commands check the saved and fresh traces respectively. Inspect all results
including errors, stop the server and discard the disposable export.
