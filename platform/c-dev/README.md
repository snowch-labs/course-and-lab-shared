# C development on Browser Linux

Use this optional second disk with the [reviewed v64 base](../distribution/).
It gives labs a common Debian Bookworm amd64 environment with GCC 12.2
(`gcc` and `cc`), Clang 14, Make 4.3, Binutils 2.40, GDB 13.1, glibc 2.36
development headers and nano. The base remains unchanged. This is a
private build for evaluation. **Binary publication is on hold.** The disk
is outside the current release inventory.

The current gzip SquashFS disk is 179,949,568 bytes (about 172 MiB).
Its SHA-256 is
`c921e859885dbb6489305f141724cdb8fad66187358fb504db7bb3e1696752a5`.
Only the disk from this layer is mounted at runtime. Keep its companion files for
review and eventual distribution.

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
node smoke.cjs "$RUNTIME" "$work/second"
```

The harness verifies the companion inventory, hashes each runtime asset
and intercepts browser requests locally. It preloads the disks into memory
and boots one x86-64 vCPU with 768 MiB of guest RAM. Attach `base.sqfs`
as `hda` and `c-dev.sqfs` as `hdb`. The guest overlays the read-only disks
with writable temporary storage. Allow several minutes for a cold run.

The test builds a static library and a threaded program with Make, GCC
and ar. It checks 64-bit pointers, a local socket pair and output of 42,
then repeats the program with Clang. It checks a GDB breakpoint and a
compiler error with a source location. It edits the answer to 73, saves
the VM, destroys it and restores it with both disks before rebuilding.
That checks an in-memory handoff. Reloading a page still needs application
storage. Never reuse a snapshot across machine or disk changes.

## Provenance and licence review

The lock covers 85 additional packages plus two character conversion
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

Keep the whole output together. `packages.csv` links 86 package versions
and binary hashes to notices and 48 Debian source descriptors. The
153 source files include original archives and Debian packaging. For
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
