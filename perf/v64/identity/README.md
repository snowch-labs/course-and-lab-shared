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

## Remaining work

Compare two fixed virtual clock boots with synchronous translation.
Test fresh time, entropy and identity provisioning before exposing a
restored shell. Verify isolation across guests, time after suspension and
failure handling. Keep all raw captures outside Git and dispose of them.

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

Reproduce using the [cold setup](../cold/README.md) through server startup,
with a private empty work directory, the same NODE_PATH and zstd installed.
From the repository root run the following with d set to that directory.

```sh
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
