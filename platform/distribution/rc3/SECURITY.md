# Security inputs for both rc.3 profiles

This is a private build. Original rc.2 inventories and the historical
correction describe different bytes. Work from the final packages.json,
security.json, boot and disk pins in refresh.py and emulator manifest.

## Linux and C headers

On 16 December 2026 we checked Debian Bookworm security's amd64
Packages and Sources indexes against the signed InRelease with sqv
and the Debian archive keyring. The InRelease dated 16:10:01 UTC and
its two compressed main indexes had the following SHA-256 values.

    309a4d2a117033fc127d5b555ca224ac556230993b158893011e47c31f071e0b  InRelease
    a30c5d811a5b6b8f00b859b7748725733034ba6de84466f18d0bb23a4a6c3700  main/binary-amd64/Packages.xz
    31debb0b874e83860456a3135844f601bf9224108a75081118a65d7cede2879d  main/source/Sources.xz

The seven pins in security.json are relative to
<https://deb.debian.org/debian-security/>. Linux 6.1.195-1 includes the
9p change for CVE-2026-143385. The signed image uses linux-signed-amd64
6.1.195+1 and declares Linux 6.1.195-1 in Built-Using. Preserve both
descriptors, all parts, Debian patches and configuration and the notices
for Linux and linux-libc-dev. The two binary packages supply identical
copyright files. Keep the applicable GPLv2 and file-specific terms.

The builder verifies each file against those reviewed pins. It replaces
all 14 early modules in dependency order, reselects the base modules,
regenerates indexes with guest kmod and rebuilds the development disk
from the locked C inputs with the matching linux-libc-dev substituted.
The C supplement and base each carry the kernel source under their own
descriptor paths. Only the complete and offline copies deduplicate them.
Recheck signed metadata and changes to scripts, modules, licences, source,
headers and guest behaviour before accepting future inputs.

## Emulator

[Meta's fix](https://github.com/facebook/zstd/commit/0c9d297531a9f15a717ff24604afc0843b3b1427)
for CVE-2026-124851 is supplied verbatim as sources/zstd.patch with
the Zstandard BSD licence and copyright records in licences/emulator.
Run wasm.sh with the review/v64-source.tar path, the patch path and a new
directory. It applies the six v64 patches, targets the embedded single-file
source with the upstream diff and checks the result and rebuilt module.
The Rust path and licence evidence is compared with the previously
reviewed components. The guest library retains Debian's separate fix.

## Build-only tools

Use node.json for the Linux x64 Node distribution and the ci npm lockfile
for Playwright Core 1.66.0 (Apache-2.0). The CI build checks Chrome for
Testing 160.0.8195.19 against its archive digest before extraction. The
browser and Node runtime stay on the disposable builder. Neither is a
release asset. The historical emulator build uses the new Node pin in a
working copy and must still reproduce all original output checksums.
Review current advisories and applicable terms before release. Restrict
the legacy extraction toolchain to verified data. Keep untrusted state
imports and public distribution off during review.
