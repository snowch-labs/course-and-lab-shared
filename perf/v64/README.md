# Measuring Browser Linux startup

[Read the results and limitations](INVESTIGATION.md). This is a private, loopback performance harness. It stages the published C
development release and drives real serial commands in Chromium. Nothing here
modifies a release, a course checkout or a Pages deployment.

## Prepare

Use a quiet Linux host with cgroup v2, Python 3.11+, Node 22+, npm, Chromium,
Git, the authenticated GitHub CLI and about 4 GB spare disk. Run Bash at the shared repository root.
Choose a new, private, non-synchronised directory outside Git. Keep all three
exported directories together. Do not expose the server beyond loopback.

```bash
set -euo pipefail
root=$PWD
lab=$root/perf/v64
work=$(mktemp -d)
rc=platform/distribution/rc2
archive=v64-c-dev-0.1.0-rc.2.tar
gh release download v0.1.0-rc.2 -R snowch-labs/course-and-lab-shared -p "$archive" -D "$work"
python3 platform/c-dev/site_export.py "$work/$archive" "$(cut -d' ' -f1 "$rc/SHA256SUMS")" "$work/sites"
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
export NODE_PATH=$root/templates/minimal-lab/tests/node_modules
export CHROMIUM=/usr/bin/chromium
```

With course access, use a local Git object database containing revision
`f2298336513007893a62746c25871af55816d7cd`. The stager only reads a
fixed list of files at that revision. The private workspace and support code
are used at run time and excluded from the results and this repository. Do not redistribute them.

```bash
git clone --no-checkout \
  https://github.com/snowch-labs/C-foundry-tmp.git "$work/course"
python3 "$lab/stage.py" "$work/sites" "$work/course"
```

Without course access omit the clone, run `python3 "$lab/stage.py" "$work/sites"`
and skip the course variants. Start the static server once per staging directory.
It sends a one-day immutable caching header. Always restart with a fresh profile
after any staging change.

```bash
(cd "$work/sites" && exec python3 "$lab/server.py" 8411) &
server=$!
trap 'kill "$server"' EXIT
cd "$work"
run() {
  node "$lab/run.cjs" "$@" >> "$1.jsonl" 2>> "$1.log"
}
sleep 1
# With private course access only
run baseline 1
run extended 5
```

Each pair launches a fresh Chromium process with a new profile, closes
Chromium, then relaunches with the same profile. No guest, process, JS heap,
compiled guest programs or in-memory disk map survive. Browser-managed HTTP
and code caches can survive. The host OS file cache is never flushed.
Only completed resources with nonzero Resource Timing transfer size count as
network payload. Renderers use the same fresh, locally served document for
each launch. The blank document and navigation headers are excluded from byte
totals. There is no service worker, request interception or injected cache.
Keep every JSON line, including timeouts. Check the error field before
interpreting results. The third argument sets the first pair number, the
fourth sets cache labels (use `cold` for a single run). Never label a new
profile warm.

## Conditions

- **baseline** uses the course machine adapter, actual archive, support and
  start scripts. Its original 240 s startup watchdog is active.
- **extended** keeps those same bytes. The harness records the adapter's
  240 s expiry as a deadline mark and lets startup continue up to 480 s.
  A late result is diagnostic and would miss the original deadline.
- Both measure through the serial console. The outer course UI, iframe,
  terminal layout and keyboard event path are excluded. The workspace is
  prepared by the real guest scripts. A successful shell must answer a
  command, then the first program must exit successfully with the expected
  greeting twice. Both invocations use the same Make command and capture
  output via base64. A repeat measures the command including any build-system
  reuse. It does not force recompilation.
- **base** omits only the C disk. **minimal** loads both disks and writes
  a short C program from the shell before invoking GCC directly.
  **trace** adds Linux early serial and informational logging. Its timestamps
  are diagnostic because extra output changes execution.
- **prefetch** learns a working set from the first cold run. Each disk
  starts up to four reads at a time through the loader's existing
  per-chunk SHA-256 verifier. **sync** requests synchronous publication of
  translated code using the emulator's existing option.
- **snapshot** captures one clean, private, idle guest before creating the
  program. It stops and destroys the donor and uses a fresh verified boot
  loader in the same page. The compressed buffer and its digest are retained
  in memory only. Nothing is persisted or loaded from a state file. Never
  share captured RAM or restore untrusted data.
- **early** sends input at emulator-ready as a negative control. Other
  fresh restores wait for emulator-started and a new challenge response.
- **reuse** captures a local state, builds the minimal program twice,
  restores in place, checks that both files disappeared and rebuilds.
  **sparse** repeats it with verified selective clearing of guest RAM.
  **sparseHandoff** applies that strategy to **handoff**.
- **mounts** adds serial markers to the shared init script in a separately
  hashed, disposable initramfs. The generator verifies the original image
  and script and the alternate loader checks the new image. No release
  file changes. Do not distribute this private profiling build.
- **extract** transfers the verified course archive, times guest extraction
  and a native tree copy, and compares host expansion followed by guest tar
  with a second gzip extraction into another empty directory. No workers.
- **handoff** uses the same one-use snapshot experiment, then verifies and
  installs the three pinned private files on the restored machine before
  running Make twice. The reference adapter expects a one-time agent-ready
  event, so this experiment explicitly transfers files and sources the
  unmodified guest startup script after the restored shell responds.
  Its input hashes are specific to the reviewed course and support tar.

Generate experimental loaders in the private directory. For prefetch the
optional second argument must start with a run that reached the agent.
For a shared-only run use `run minimal 1 1 cold` first and pass
`minimal.jsonl` instead. Omit the second argument and skip prefetch if no
such trace exists. The negative control takes eight minutes to time out.
Run sequentially on an idle host. The optional worker probe in baseline
pairs 2 and 3 polls the guest share every 200 ms after worker launch.

```bash
python3 "$lab/variants.py" "$work/sites" "$work/baseline.jsonl"
python3 "$lab/mounts.py" "$work/sites"
# Skip private extract, handoff, sparseHandoff, baseline and extended analysis without course access.
for variant in base minimal trace extract prefetch sync early; do
  run "$variant" 1 1 cold
done
run snapshot 1 2 cold
run reuse 1 1 cold
run minimal 1 2 cold
run mounts 1 1 cold
run baseline 1 2 cold
run handoff 1 1 cold
run baseline 1 3 cold
run sparseHandoff 1 1 cold
run sparse 1 1 cold
python3 "$lab/chunks.py" "$work/sites" extended.jsonl
python3 "$lab/report.py" ./*.jsonl > summary.csv
```

The report writer also emits runs.csv. Time columns use seconds from launch
unless labelled as durations. See the investigation notes for interpretation.
Stop the local server and dispose of private staging and profiles after use.

## Provenance and handling

Original benchmark scripts use the shared MIT terms. They depend on the
existing locked Playwright Core test dependency (Apache-2.0) and browser
installed by the operator. The shared release is pinned by the
[archive digest](../../platform/distribution/rc2/SHA256SUMS) with its
[licence and source requirements](../../platform/distribution/rc2/NOTICE.md).
The original loader is checked before generating private experimental
variants. The pinned course materials are separately owned, for authorised
local testing only. No private source, terminal transcripts, snapshots,
binaries or generated disk images belong in Git. Review traces before sharing.

## Audit the recorded evidence without course access

From the repository root run the following in Bash.

```bash
python3 -B perf/v64/check.py
lab=$PWD/perf/v64
out=$(mktemp -d)
(cd "$out" && python3 "$lab/report.py" "$lab/evidence/runs.jsonl" > summary.csv)
```

The [observations](evidence/runs.jsonl) omit absolute start dates.
Each file tuple holds relative resource name, request start and response end
in ms since browser launch, encoded bytes and transfer size. Marks give
elapsed ms, cumulative digest time in ms, instantiation and fetch counters,
renderer CPU seconds and RSS in MiB where available. Host CPU and throttled
time are cgroup deltas in seconds. The initial pilot lacks these host counters.
The first failed restore is labelled `early` for the old trigger. The
[interruption](evidence/interrupted.txt) has no complete resource record.

In runs.csv, times use seconds, body and state sizes use bytes, RSS uses
MiB and disk counts are completed part requests. The first baseline pair
is the original watchdog pilot. Later cold baseline probes appear as
`reference-cold`. summary.csv excludes errors and counts observations per
field. Compare like workloads. In restore rows, shell refers to the donor,
resume to the restored shell and courseShell to the prepared course.
