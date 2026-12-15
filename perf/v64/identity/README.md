# Can we safely repeat a Browser Linux checkpoint?

Investigation on `perf/v64-startup-investigation`, continuing from
`71e2c86ea7123b0ce72a9520c4f70965ae7543cd`. Keep rc.2 and PR #11 unchanged.
No new binary or snapshot is approved for distribution.

## First result

Two ordinary independent Chromium 156 boots of the published C guest
produced different streams. Both were byte-stable when saved twice without
resuming. Across boots 23,397 physical 4 KiB pages switched between zero
and populated. Of the pages populated in both captures, 8,500 differed and
4,380 matched at the same physical address. Nine top-level state entries
and 18 other buffer records differed. [Measurements](normal.json)

Changing timestamps alone cannot make these states reproducible. Do not
mask pages or skip integrity checks. The count compares page addresses,
not semantic content. Relocation can move identical contents. No comparison
here implies a specific cause or certifies the absence of private material.

The diagnostic reader is specific to trusted, independently pinned v64
version 11 captures. It checks the local whole-file digest and uses system
zstd to unpack compressed records. It exports aggregate counts only.
See the [original environment](../cold/evidence/environment.json) for
release pins and [prior results](../cold/RESULTS.md) for the motivation.

## Boundary experiment

With one deterministic virtual CPU at 100,000 instructions/ms, synchronous
translation publication and a fixed calendar, the first full boot exceeded
180 seconds (exit 124). The ordinary runs used the stock settings.
These are diagnostic runs with some concurrent experiments, not speed trials.

Stopping earlier at emulator-ready with autostart disabled yielded
[identical RAM and buffers](early.json). Only state slot 45 differed.
The three fields at 45/9/0/0/8–10 correspond to the empty 9p root's
creation, access and modification timestamps. Freezing the builder page's
Date at 2026-01-01 UTC before constructing that empty filesystem produced
[two byte-identical 10,362,269-byte streams](epoch.json) in independent
browser processes. No bytes were edited after capture. This checks the
serializer and construction boundary on one host. It saves no Linux boot
work and cannot justify shipping a live image. Never freeze the learner clock.

## Reproduction

Use the [cold prerequisites](../cold/README.md) including its locked
Playwright installation. Install zstd and set archive to the local rc.2
tar file. Use Bash from the repository root on a trusted isolated machine.
All RAM is sensitive. Keep the private directory outside Git, serve only
on loopback, close the server and discard the directory after testing.
The loader generator checks the original loader hash before changing
options in the private copy. Keep the normal runtime for restore tests.

```bash
set -eu
umask 077
d=$(mktemp -d)
lab=$PWD/perf/v64
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
python3 platform/c-dev/site_export.py "$archive" "$(cut -d' ' -f1 platform/distribution/rc2/SHA256SUMS)" "$d/sites"
python3 "$lab/stage.py" "$d/sites"
python3 "$lab/variants.py" "$d/sites"
(cd "$d/sites" && exec python3 "$lab/server.py" 8422) >"$d/server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$server"
python3 perf/v64/identity/prepare.py "$d/sites"
for pair in '1 normal' '2 normal' '3 fixed' '4 fixed' '5 early' '6 early' '7 epoch' '8 epoch'
do
  set -- $pair
  timeout 180 node perf/v64/cold/capture.cjs "$d" "donor$1" "$2" || echo "$pair exit $?"
done
for n in 1 3 5 7
do
  test -f "$d/donor$n.json" && test -f "$d/donor$((n+1)).json" || continue
  python3 perf/v64/identity/compare.py "$d" "$n" "$((n+1))"
done
```

Next check the second fixed run and test a fail-closed restore protocol.

## Admission experiment

Run in the same shell with the server still running and a normal donor.

```bash
node perf/v64/identity/gate.cjs "$d" invalid
node perf/v64/identity/gate.cjs "$d"
```

The negative run expects exit 21 from the guest and no shell-ready event.
The other run restores the same verified donor twice in one Chromium page
and pauses guest one for 4.5 seconds. The harness keeps both consoles private.
It does not release a machine to a course. A failed check ends the browser
session. The guest receives per-instance Web Crypto input via a fresh 9p
share. It overwrites and removes the input file, mixes 64 bytes via urandom,
requests a kernel reseed, and uses a separate 16 bytes for machine identity.
It does not claim entropy credit. Overwriting a file cannot guarantee removal
of copies in browser or kernel memory. Never capture the provisioned guest.

[Initial observations](pilot.jsonl) include a zero-filled input rejection,
two distinct hostnames and machine IDs, distinct boot IDs and random samples,
and successful independent 9p and /tmp marker checks. With other probes
running, shells took 23.75 and 32.51 seconds from their respective starts.
Browser wall time minus guest time in whole seconds went from 281 and 305 to
an absolute error of one second each. After resuming, the measured gap went
from six seconds to zero. This tests Linux realtime only. It cannot establish
that RTC, pending timers, monotonic time or pre-existing kernel secrets are safe.

Remaining work includes repeating without contention, reducing Python startup
cost, testing repeatable guest time and checking the second fixed-clock run.

## Native helper and calendar follow-up

Both full fixed-clock attempts exceeded 180 seconds (exit 124). No live
state was recovered from either run. Synchronous publication and the clock
setting changed together, so these failures cannot isolate their effects.

For the lightweight path use x86-64 Debian GCC 14.2.0-19 and Linux UAPI
headers. Run in the same shell after the ordinary capture. This project
helper is original freestanding C, linked without runtime libraries. It
uses the Linux system call ABI and runs only against a guest 9p input.
Two local builds must match each other and the reviewed SHA-256 pinned in
gate.cjs. No executable is included. A different compiler may produce
different bytes. Review the difference before trusting another build.

```bash
bash perf/v64/identity/build.sh "$d"
node perf/v64/identity/gate.cjs "$d" invalid --native
node perf/v64/identity/gate.cjs "$d" --native
node perf/v64/identity/gate.cjs "$d" --native --compile
```

[Development runs](iterations.jsonl) in order, with elapsed times from
before Chromium launch for guest one and from its startup request for guest two.

| Test | Guest one | Guest two | Observation |
| --- | ---: | ---: | --- |
| Python repeat | 23.89 s | 23.44 s | Overlapped diagnostic boot |
| Native invalid input | blocked | skipped | Guest exit 21 |
| Native with Linux clock correction | 11.93 s | 10.65 s | Both guests passed |
| Native with Linux and device correction | 11.85 s | 10.02 s | Both guests passed |

The last test also aligned the emulated RTC and virtual wall epoch to the
browser clock. RTC errors of 467.400 and 478.755 seconds fell to zero at
millisecond resolution. After a 4.5 s pause the RTC lag was 4.500 s and
the Linux clock lag was six whole seconds. Both corrected to zero at the
respective sampling resolutions. The harness checks emulator fields
directly, rejects pending RTC alarms and leaves the time base used for
interrupts alone. This relies on private emulator APIs. There is no
independent guest hardware readback or validation of every timer.
The native test fetched 81,037,397 encoded body bytes across the page
versus 86,939,733 for Python. These include two restores, exclude locally
injected helper bytes (12,912 for native) and are not site size estimates.
The Python and native workloads were under different contention. Use the
numbers as feasibility evidence only.

Next verify compilation through the gate and retest without contention.
