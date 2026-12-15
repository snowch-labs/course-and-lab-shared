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
