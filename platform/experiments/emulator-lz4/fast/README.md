# LZ4 Fast for C development

17 December 2026 · Private validation on `perf/v64-lz4-emulator`

[Reproduce](REPRODUCE.md) · [Measurements](results.csv) ·
[Inventory](inventory.json) · [Work log](PROGRESS.md)

**Use LZ4 Fast as the leading private release candidate for C labs.**
Keep the existing direct disk path available. Leave persistent storage
off by default. No production profile, public site or release changed.

The candidate uses the hardened Linux 6.1.195 LZ4 kernel, fresh Bash
guest with 256 MiB and one emulated core, [full opcode index](../opcode/README.md)
and the [measured delivery plan](../ceiling/working.json). It fetches one
boot pack (27 blocks). A C workload then fetches four compiler packs
(113 blocks in total) in parallel. These gzip transfers are
separate from kernel compression. The guest keeps both original disks
and all development tools. Uncovered blocks load on demand. The existing
pack decoder checks the container and every block. Missing packs with
supported temporary HTTP statuses or missing decompression support fall
back to the original disk. A digest mismatch from the network is fatal.

## What a learner experiences

### Android tablet, five LZ4 Fast starts

The [tablet summary](tablet.csv) covers exactly the five distinct
`LZ4 Fast` rows with v64 and 256 MiB in the latest cumulative export.
The four new starts join the original observation, counted once.
Other Debian, Alpine and older gzip rows are excluded.

| Android tablet | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Visible prompt | 5.147 s | 5.415 s | 5.719 s |
| Verified Bash command | 5.234 s | 5.489 s | 5.777 s |
| First program including startup | 11.518 s | 11.982 s | 12.683 s |
| First command after Bash | 6.029 s | 6.205 s | 7.317 s |
| Repeat compile and run | 0.834 s | 0.842 s | 0.869 s |

All five launches reached a usable shell in under six seconds and
first output in under 13 seconds. Each verified 39,780,947 bytes
with five verified disk requests and no failed requests. The earlier
768 MiB Debian LZ4 observation immediately before Fast had 139 disk
requests, 11.144 s to checked Bash and 55.924 s to first output.
Several variables changed together. This comparison cannot assign
the improvement to any one change.

These are VM starts in a returning browser on the short dashboard
workload, without the new storage adapter. They do not establish
cold-browser performance or measure the full course. The dashboard
times from Start. The separate desktop trials below time from navigation.

### C Foundry on loopback

The pinned course archive, support tools and actual startup script ran over
virtio-9p. Time starts at browser navigation, before importing the loader
and fetching course inputs. Browser process launch is outside the interval.
A prompt precedes course installation. Workspace readiness requires the
course signal and the Bash prompt. First result means successful
`make example EXAMPLE=first-program-1 RUN_ONLY=1` with verified output.
Repeat is the duration of the next invocation.

| One run each, seconds | Bash prompt | Workspace | First result | Repeat | Body MB to first |
| --- | ---: | ---: | ---: | ---: | ---: |
| Indexed LZ4, direct disk | 9.316 | 30.834 | 57.304 | 5.588 | 58.20 |
| Fast, original pack loader | 7.380 | 28.595 | 58.043 | 7.515 | 52.47 |
| Fast, exact loader with reuse off | 7.800 | 30.396 | 56.508 | 7.937 | 52.48 |
| Fast, opt-in empty cache | 8.390 | 32.397 | 57.745 | 5.389 | 52.47 |
| Fast, same storage after restart | 10.217 | 35.562 | 64.316 | 6.641 | 2.02 |

The first two trials predate the optional storage adapter. They isolate
delivery on the same indexed core and disks. The last two use the exact
[inventory](inventory.json), an additional fresh-guest isolation probe,
a new Chromium process per run and a single temporary browser profile.
Peak summed renderer RSS for that pair was 898 and 825 MiB, sampled every
300 ms. Shared pages may be counted twice. This measures the browser as
well as guest memory. Compare like workloads only.

The first Fast run spent 1.129 s from agent ready to installation, 19.930 s
from upload to a usable workspace and 29.448 s on the first make command.
It passed Chapter 38's library exercise at 100.367 s, then all 27 distinct
Part 1 examples by 161.888 s, plus the kernel policy and entropy probes.
The library test checks ABI and output, including the pkg-config workflow.
The direct run stopped after the repeat.

Fast requested 23 more blocks by workspace readiness and 41 by first output
versus 180 total for direct loading. Chapter 38 alone added another 159
outside the bundles. The course restart avoided all five pack requests
and reused 52 objects totalling 50,459,035 bytes. Resource bodies through
first output fell 96.2%. On loopback the restart took 6.571 s longer.
A single pair cannot establish whether caching caused this difference.
A fast prompt does not predict time to a working course.

### Exact candidate with persistent storage off

The default path rechecked the first and repeat commands, Chapter 38,
the 27 distinct Part 1 examples, hardening and entropy. All six unedited
exercise starters produced the intended failure feedback. The six
corresponding course reference solutions then passed 24 distinct checks
within their respective exercises. Only the disposable guest was edited.
The full sequence took 196.543 s, with 1,368 MiB peak summed renderer RSS.
This covers the guest workflow. It does not test the course UI, all
chapters or a multi-guest class. Compare peak memory over similar test
durations before sizing a device.

### Small program with simulated network delay

Five new temporary browser profiles each ran cold and then restarted
Chromium with the same profile and loopback origin. The driver used a
286 ms Chromium network latency setting, no throughput limit and no HTTP
response caching. This setting models added latency. It does not replay
the tablet's bandwidth or CPU. Each run created a new VM, checked that
a previous marker was absent, verified Bash, compiled and ran a small
C program twice and verified both outputs. Resource body counts exclude
navigation and headers. Repeat duration excludes the first run.

| Median (min–max), seconds | Cold | Restart |
| --- | ---: | ---: |
| Prompt | 9.599 (9.242–11.139) | 8.278 (8.234–9.177) |
| Checked Bash | 10.134 (9.839–11.745) | 8.864 (8.811–9.760) |
| First C output | 19.949 (19.433–21.924) | 17.817 (17.045–19.490) |
| Repeat | 2.457 (2.274–3.153) | 2.847 (2.442–2.904) |
| Body bytes through repeat | 39,796,248 | 85,117 |

All five restarts improved checked Bash and first output. Median savings
within pairs were 1.318 and 2.434 s respectively. Repeat was 0.079 s
slower on the median paired difference. The restart fetched the current
loader and manifest, then reverified 39,711,131 bytes from 11 objects.
Runs took place on a shared host. All warm runs necessarily came second.
Browser state other than the explicit store may survive a restart. These
are end-to-end observations with a small sample, without a causal estimate
for storage alone.

## Cache scope and failure behavior

- The experiment requires explicit `enableReuse()`. It uses Cache Storage
  for six authenticated runtime inputs, verified compressed bundles and
  requested immutable blocks. Keys contain the exact C profile digest
  and the content digest. Manifests still load and verify on each boot.
  It never stores a VM snapshot, RAM, writable overlay, shell history,
  lesson inputs, solutions or credentials. Scripts sharing the origin
  may read or alter storage. The current trusted loader must be protected.
- A fresh guest does all boot, setup, compilation and linking. On a hit
  the loader checks metadata, length and SHA-256, including inner disk
  blocks. Corrupt data is discarded before one verified network retry.
  A damaged boot pack and a separately evicted pack each required one
  5,374,322-byte refetch. The other ten entries remained usable. Clearing
  the namespace preserved another cache. The following default boot
  wrote nothing. Unit tests cover denied storage and quota failures.
- No offline, durability or multi-user isolation promise follows. This
  prototype has no storage budget across releases, automatic retirement,
  multi-tab coordination or learner controls. Before wider testing, bound
  total retained bytes, handle eviction and version cleanup, provide a
  visible opt-in and removal control and check Android storage behavior.
  Keep matching sources, notices and recovery available for retained
  versions. Storage eviction is independent of source retention policy.

## Next steps

1. Test repeated launches and separate cold browser sessions on physical
   devices. Record slow or failed boots. Keep guest memory configurable
   for larger courses and measure concurrent guest memory separately.
2. Profile guest-side extraction, setup and first make invocation on the
   actual course. Signal shell, installing course and workspace ready
   independently. Only enable lesson controls when the workspace is ready.
3. Measure a separate C Foundry startup pack for the 23 extra blocks.
   Check whether they recur on other revisions before shipping one.
   Request compiler data only for a C workload, and library data only
   when justified. Base-only labs should pay neither cost.
4. Before distribution, reproduce a complete release with its exact
   corresponding sources, notices, relinking instructions and backups.
   Obtain independent clearance and separate owner approval. This private
   experiment creates no distributable archive.

## Technical and licence checks

Both browser profiles passed the existing acceptance driver. The base
case requested 50 base chunks and zero C chunks. The C case exercised
9p, Bash editing and recovery, Python, static and shared libraries,
pthread, pkg-config 1.8.1, positive and negative compiler cases and
service restart. The favicon was the only HTTP 404 in those checks.
The guest lacks perf, so a systems performance lab needs its own profile.

Two new locked offline indexed WebAssembly builds reproduced the pinned
module. Both retained hardened kernel outputs and configs matched.
The loader, runtime inventory and bundles reproduced in two assemblies
against the rebuilt core. The original and two indexed native decoder
harnesses each passed 17 tests. The previously missing upstream legacy
decoder test module remains outside these tests. These results do not
constitute a fresh production rebuild or licence clearance. See the
[review record](../../../../docs/licensing/review-history.md).

See [cancellable Fast sessions](SESSIONS.md) for the separate private loader and recovery tests.
