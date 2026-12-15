# Cold startup and independent guest probes

This experiment measures a **fresh browser** restoring pre-existing machine
state. The [first investigation](../INVESTIGATION.md) timed a donor and
restore within one visit. Here donor generation is a separate, measured
producer step. All consumer downloads, verification, compilation and guest
work begin inside the measured run. This is a private feasibility study.

## Reproduce

Use a quiet, trusted Linux machine with cgroup v2, Node 22+, Chromium,
Python 3.11+, curl, Git and several GiB of spare disk. The four-guest
case was designed for a 16 GiB container. Reduce the matrix in extra.sh
if local resources are limited. The server uses loopback TCP 8422.
Use a private disposable environment. Other local processes may be able
to read loopback URLs. Never expose it publicly or reuse a learner session.
The benchmark does not require a running course site or external service.

From the investigation revision at the repository root run the following.
The first command uses the existing locked Playwright Core test install.

```bash
set -eu
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
private=$(mktemp -d)
archive=v64-c-dev-0.1.0-rc.2.tar
curl -fL --proto '=https' --retry 3 -o "$private/$archive" \
  "https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.2/$archive"
export CHROMIUM=/usr/bin/chromium
bash perf/v64/cold/run.sh "$private/$archive" "$private/study"
```

For the optional course regression, set `COURSE_DB` **before** invoking
run.sh to an absolute local Git checkout containing the read-only revision
`f2298336513007893a62746c25871af55816d7cd` of C-foundry-tmp. See the
[original staging instructions](../README.md). The run reads the pinned
archive, setup files, test names and six private reference answers. It
changes only a disposable guest filesystem. It neither edits the course
nor publishes scripts or solutions. Without access, skip this environment
variable. Private inputs and RAM never belong in Git.

The script verifies and stages the original release, starts a private HTTP
server, makes two clean captures and alternates the two paths for five
pairs each. Every pair uses a fresh temporary Chromium user directory,
then relaunches Chromium on it for the warm observation. No browser
process, guest, compilation output or JS object survives. OS file caches
are left alone. Browser HTTP and code cache policy is unchanged. The
server permits one day of immutable caching and uses ordinary full responses.
The controlled cases run serially. Budget tens of minutes. Check results
for errors even when a command completes. A failed browser run is recorded
and the series continues. Use fresh staging and profiles for any change.

## Individual experiments

While a matching server is running, use the following settings for focused
runs from another shell. Keep benchmarks sequential. Supply the scratch
path used above. Capture and loader metadata are trusted local inputs.
Never point the harness at someone else's state.

```bash
work="$private/study"
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
export SITE=http://127.0.0.1:8422/course/linux/
export DONOR="$work/donor1.json"
node perf/v64/run.cjs minimal 1 1
node perf/v64/run.cjs resume 1 1
NET=50,25 DIAGNOSTIC=1 node perf/v64/run.cjs resume 1 7 cold
node perf/v64/cold/fleet.cjs 2 concurrent shared
node perf/v64/cold/fleet.cjs 4 concurrent shared
node perf/v64/cold/fleet.cjs 5 cycle shared
node perf/v64/cold/failures.cjs "$work"
```

For private course checks, use
`PART1="$work/cf" node perf/v64/run.cjs resumeCourse 1 1 cold`.
Only enable PART1 with the authorised private inputs. Reference answers
are injected after both timed builds. Omit PART1 for the two Make runs
without regression checks. NET uses Chromium's per-page network emulation
with milliseconds and decimal Mbps. DIAGNOSTIC samples the public emulator
counters. Use extra.sh for the exact additional cases. An ordinary shared
C run needs no donor. For full manual setup, follow run.sh in order.

## Evidence and safety

Results are in results.jsonl, fleet.jsonl and failures.jsonl in private
scratch. The readings are elapsed milliseconds from before browser launch,
summed renderer RSS in MiB, CPU seconds, network payload bytes and Resource
Timing request counts. Logical disk requests count even on cache hits.
Timer slippage is measured against 50 ms, not a user input latency test.
The fleet monitor records operation-level events through an optional
browser callback, with a machine ID scoped to the current run. It reports
no commands, VM identifiers or actual entropy. Browser page closure is
the cancellation boundary. There is no new public runtime API.

```bash
python3 -B perf/v64/cold/tables.py "$work/results.jsonl" "$work"
```

Review numeric output before sharing. Dispose of the private staging area,
including both donors and any course inputs, after measurement. The donor
is created using the verified rc.2 loader and a pristine disconnected
C guest before the first user command. Do not distribute captured RAM.
A per-run SHA-256 is an integrity check against a trusted private producer.
It provides no general assurance of provenance, reproducibility or safe
reuse of kernel state. The experiment has no automatic fallback on a
failed digest, so failures remain visible.

This repository's MIT licence covers the new harness. It reuses the existing
locked test dependency, the local Chromium installation and rc.2's verified
loader, binaries and source trees. The generated adapters derive from
the MIT loader. See the [distribution terms](../../../platform/distribution/rc2/NOTICE.md).
No guest, firmware, third-party source, dependency or private lab payload
is imported by this change.

### Lifecycle confirmation

To repeat the five-cycle check after a failed serial response, record a
second independent run. Keep the original row, including its error.

```bash
node perf/v64/cold/fleet.cjs 5 cycle shared >> "$work/repeated.jsonl"
```

The experimental harness observes and reports progress through a per-page
callback. Use the same events through an existing course lifecycle manager
where possible. The only extra state held between cycles in shared mode is
the page's verified inputs, main module, trusted donor and ordinary browser
allocations. Destruction does not guarantee immediate garbage collection.

For the follow-up transport test keep the fresh, split-token shell check
and use the existing command agent on the second serial channel for
structured command output, exit code and timeout status.

```bash
node perf/v64/cold/fleet.cjs 5 cycle shared framed >> "$work/framed.jsonl"
```

The saved trials use the original page runner with flags added on this
branch. For every single-guest row, see environment.json for the shared
release, course and donor identifiers. Trial times are cumulative ms apart
from wasm, compile, again, stateFetch, stateCheck, restore and toShell,
which are intervals. CPU figures are seconds. The timer columns p95 and max
are per-run slippage in ms and over100 counts delayed ticks. SHA timings
are summed ms and can overlap. JIT fields are available only on the
instrumented network probes. Pair numbers 1–5 for minimal/resume identify
local blocks. Pairs 6–8 are distinct shaped trials and excluded from the
paired summaries. Course rows have a separate sequence. The course shell
is courseShell, after workspace setup. Error rows are never imputed.

Verify the recorded data without the private inputs or browser using
`python3 -B perf/v64/cold/check.py`. The harness tests the operational
guest path, not the course UI. Keep the historical failures when adding
new evidence. Do not mix these measurements with the original report.py
summaries, which predate the network conditions.
