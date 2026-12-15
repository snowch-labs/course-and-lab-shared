# C development on Browser Linux

Use this optional second disk with the [reviewed v64 base](../distribution/).
It gives labs a common Debian Bookworm amd64 environment with GCC 12.2
(`gcc` and `cc`), Clang 14, Make 4.3, Binutils 2.40, GDB 13.1, glibc 2.36
development headers, nano and pkgconf 1.8.1 (both pkg-config and pkgconf). The base remains unchanged. This is a
private build for evaluation. **Binary publication is on hold.** The disk
is outside the current release inventory.

The current LZ4 SquashFS disk is 215,617,536 bytes (about 206 MiB).
Its SHA-256 is
`fbaed0eda103c67090fe3643f0f864a5272cacb2b831f1d223847f76787157bf`.
Only the disk from this layer is mounted at runtime. Keep its companion files for
review and eventual distribution.

See [rc.2 static delivery](../distribution/rc2/README.md) for the
verified on-demand loader, build steps and mandatory source sites.
The historical performance measurements below refer to rc.1.

## Reproduce locally

Use a trusted checkout on Linux and a private work directory outside it.
The steps below run from `platform/c-dev`. Set `RUNTIME` to the root of
an extracted, verified [offline candidate](../distribution/README.md)
containing `runtime/` and `licences/`. Keep the original candidate intact.
Use Python 3.12, dpkg-deb and sqfstar 4.6.1. Allow several GiB of free
space for the cache, two outputs and temporary files.

```sh
set -eu
: "${RUNTIME:?Set RUNTIME to the verified bundle directory}"
work=$(mktemp -d)
python3 -m unittest discover
python3 layer.py --runtime "$RUNTIME" --cache "$work/cache" "$work/first"
python3 layer.py --runtime "$RUNTIME" --cache "$work/cache" --offline "$work/second"
cmp "$work/first/SHA256SUMS" "$work/second/SHA256SUMS"
```

The first build fetches SHA-256 pinned packages and matching source files
from Debian mirrors with a snapshot fallback. Both builds extract package
data without running maintainer scripts. They check a fixed inventory
digest and the bytes of every output before moving the directory into
place. A missing cache entry stops the offline build. Never repin to
work around a mismatch.

## Exercise the guest

With Playwright and its Chromium installation available to Node.js
(tested with Node 24 and Playwright 1.62.1), run

```sh
node --test parts.test.cjs startup.test.mjs
node smoke.cjs "$RUNTIME" "$work/second"
```

The harness verifies the companion inventory, hashes each runtime asset
and intercepts browser requests locally. It boots one x86-64 vCPU with
768 MiB of guest RAM. It reads both `base.sqfs` (`hda`) and
`c-dev.sqfs` (`hdb`) on demand. The guest overlays the read-only disks
with writable temporary storage. Allow several minutes for a cold run.

The test builds a static library and a threaded program with Make, GCC
and ar. It checks 64-bit pointers, a local socket pair and output of 42,
then repeats the program with Clang. It checks a GDB breakpoint and a
compiler error with a source location. It edits the answer to 73, saves
the VM, destroys it and restores it with both disks before rebuilding.
A second edit changes 73 to 81. This time Make rebuilds the library
and relinks the program. The test fails if it recompiles unchanged
`main.c`. Keep the VM alive and use ordinary `make` during editing.
Reserve forced builds for checking a clean result.

The restore test checks an in-memory handoff. Reloading a page still needs application
storage. Never reuse a snapshot across machine or disk changes.

## Starting a fresh browser from a prepared guest

For an isolated timing comparison, run the same test with

```sh
node smoke.cjs "$RUNTIME" "$work/second" --prepared
```

First, Chromium boots Linux and pings the guest agent. Before any lesson
command runs, the harness takes a snapshot, compresses it in memory and
closes that browser. A second Chromium process then starts with a fresh
profile and the same verified machine and disks. It fetches the emulator,
firmware and prepared state in parallel. [startup.mjs](startup.mjs)
checks the compressed bytes against the preparer's SHA-256 before
decompression. The guest must answer a fresh ping before the timer stops.
The test then runs the same toolchain, debugger and edit checks.

The default command always boots Linux. The prepared path skips kernel
and initramfs downloads on the second launch. An invalid prepared state
fails the test. Rerun without `--prepared` for a full boot.

**Keep this experiment local.** All requests to `guest.invalid`, including
the snapshot handoff, are intercepted inside Playwright. The harness
takes no external snapshot input and writes no snapshot artifact.
The state can include RAM, clock and random generator state. Never share
it across learners. Any future distribution needs a separate review of
licensing, provenance, machine compatibility, privacy and per-guest
initialization. The current release inventory excludes saved states.

## Loading the disks on demand

The browser uses v64's part reader. The trusted local test process
keeps both verified images in memory and slices them as requested.
For the C disk the v64 configuration is

```js
const hdb = {
  url: '/c-dev.sqfs',
  size: 215568384,
  async: true,
  use_parts: true,
  fixed_chunk_size: 262144,
};
```

The first request for offset zero uses `/c-dev-0-262144.sqfs`. The
end offset is exclusive and the last response may be shorter.
[parts.cjs](parts.cjs) validates offsets and returns a view of the
verified bytes. The base uses the same convention with `/base-` and
its own image length. The harness rejects whole-disk requests. A full
boot allows up to 8 MiB of base reads through guest readiness. The
prepared launch must reach that point without reading either disk.
The cumulative C-disk guards allow 2 MiB by guest readiness, 96 MiB
through the GCC exercise and 160 MiB through the entire test.
Counts include repeated requests and exclude the base, emulator,
firmware and kernel. Logged times include local request handling.
A real network adds latency to each uncached request.

This private harness does not establish trust in a remote server.
Before remote delivery, bind the parts to the approved disk with a
reviewed digest manifest and verify each part before use. Never mix
parts or snapshots across disk revisions. The complete LZ4 disk takes
more storage than the previous gzip image. Compare the full offline
cost separately from the bytes read in a browser session.

### Browser startup measurements

Two local Chromium 156 trials on the same four-CPU quota, including
a run with the final startup module, measured the following. Each
trial used one browser process for preparation and a new process for
the prepared start. Timing begins inside the page before imports and
ends with the agent ping. It excludes host verification, browser
launch and preparation of the saved state for the second process.

| Start | Agent ready | Base reads | C disk reads | Compressed snapshot |
| --- | ---: | ---: | ---: | ---: |
| Full Linux boot | 42.7–44.6 s | 5.55 MiB | 0.58 MiB | None |
| Prepared, fresh browser | 4.9–5.0 s | 0 | 0 | 33.8 MiB |

Preparation still costs a full boot plus capture. Running both steps
on the learner's critical path would make them wait longer. The
prepared path helps when that work can happen in advance. It trades
CPU time for more bytes and the first compile still has to warm the
emulator. These local figures do not include real network latency.

### Earlier baseline

These results were recorded at `c972111` with Chromium 156, a four-CPU
quota, a preloaded base disk and no concurrent builds. That timer started
after importing v64 and before fetching guest assets. The current timer
also includes the module imports. Host-side verification is outside the timer.
Times are per step and C-disk reads are cumulative.

| Step | Seconds | C disk MiB | Requests |
| --- | ---: | ---: | ---: |
| Cold boot to guest agent | 40.8 | 0.58 | 3 |
| Make, GCC, library and program | 27.0 | 64.6 | 259 |
| Clang and program | 19.8 | 83.3 | 334 |
| GDB breakpoint | 27.8 | 100.3 | 402 |
| Restore after editing | 5.9 | 100.3 | 402 |
| Forced rebuild after restore | 26.2 | 100.4 | 403 |
| Next edit and incremental rebuild | 5.5 | 100.4 | 403 |

The incremental step benefits from a warm VM as well as the Makefile.
Do not assume a 5.5-second first build. The in-memory snapshot took
3.0 seconds to save and occupied 117 MiB. Measure local storage and
network costs separately before designing lesson persistence.

## Provenance and licence review

The lock covers 88 additional packages plus two character conversion
files for GDB from the base's exact libc6 package. The disk omits
accelerator-specific headers by path and most documentation. It adds
compiler aliases and a layer marker. Package copyright notices, including
those shared with gcc-12-base, are preserved separately.

To independently audit the lock, retain the original Debian metadata
outside Git. For each of `bookworm` and `bookworm-security`, take these
files under `dists/<suite>/` from the matching archive snapshot and name
them as follows in a single directory.

| Archive path | Local name |
| --- | --- |
| InRelease | `<suite>.InRelease` |
| main/binary-amd64/Packages.xz | `<suite>.Packages.xz` |
| main/source/Sources.xz | `<suite>.Sources.xz` |

Run `python3 audit_indices.py "$INDEX_DIR" --keyring "$DEBIAN_KEYRING"`
with sqv and a trusted Debian archive keyring. The audit checks the six
locked hashes, signed release metadata and binary-to-source mappings.
It verifies historical provenance. Security freshness needs a separate
review before deployment. Public CI runs source checks and syntax tests
only. It has no private runtime, metadata archive or package cache.

Keep the whole output together. `packages.csv` links 89 package versions
and binary hashes to notices and 49 Debian source descriptors. The
156 source files include original archives and Debian packaging. For
each descriptor the builder checks the source, version, sizes and hashes
of its parts. Use `dpkg-source -x` on a descriptor for source review.
The inventory also covers 17 common licence texts and the complete lock.

Before distribution, review the individual grants and exceptions,
including GCC runtime libraries, LLVM, GDB, Binutils and glibc. Include
the applicable terms, corresponding sources and build instructions in
the final distribution alongside the base materials. Review the combined
inventory and reproduce the final bundle before requesting publication
approval. The repository MIT licence covers the original scripts. The
third-party packages retain their own terms.

## C Foundry migration boundary

Keep C Foundry on its current guest until the shared runtime is cleared
for delivery. Its current 32-bit musl examples can differ on amd64 glibc.
Check pointer and long sizes, format strings, compiler diagnostics and
debugger transcripts. Measure cold startup and memory on learner devices,
then test reset and saved edits across real lessons before switching.
