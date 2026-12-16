# Browser Linux source correction, private review

Base c551413180a5d572c84c0bae7aab056d59a0895c is the modular staging
proposal in PR #11. Keep rc.2, PR #10, PR #11 and hosting unchanged.
The investigation branch is a separate worktree. Nothing here clears a
release. No guest binaries or third-party sources are committed here.

## First audit checkpoint

The anonymous HTTPS release download streamed to SHA-256
`d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a`.
The matching private archive passed 780 internal digest checks. All 210
binary package cache entries matched their recorded digests, version and
notice pins. [Package evidence](packages.json) covers 121 guest and 89
development inputs. Three installed files were compared byte-for-byte
against files inside the matching .deb. These checks cannot prove all
upstream terms or rule out additional static incorporations.

| Installed file | Evidence | Consequence |
| --- | --- | --- |
| boot.cpio bin/busybox | Static ELF. Package Built-Using specifies glibc 2.36-9+deb12u14 | Supply u14 and relinking materials |
| base usr/bin/tini-static | Static ELF. Build record matches binary package digest and names libc6-dev 2.36-9+deb12u12 | Supply u12. Verify builder signature independently. Evaluate removal in a new image only |
| gpu-infra usr/sbin/runc | Dynamic ELF with compiled Go code. 21 Built-Using entries. Module strings identify the program but no complete dependency list | Preserve all 21 source sets pending linkage review. Do not infer every tool is embedded |

The ordinary glibc u15 source cannot substitute for either historical
revision. Debian archive signature verification via sqv and pinned index
digests established both historical source packages and both development
archives. [Historical records](historic.json), [development packages](dev.json)
and [64 files for 21 runc inputs](extra.json) record the digests.
The historical snapshot dates intentionally precede current package
versions. This verifies archived signatures and hashes, not freshness
for installation today. The buildinfo came from the listed HTTPS archive.
Its digest and matching binary hash alone do not authenticate the builder.

The relink probe compiled tini 0.19.0 with host GCC and Linux headers,
using the authenticated u12 sysroot. The same object linked twice against
each selected libc.a with identical outputs per revision. All four reported
version 0.19.0. Output digests were
`7f925e6095e69ed6157f1f019159b766ace614bb03039e8e00ad756266c38a63`
and `ad12b7eb1f7ea8e749774b1a8cf1362d27fe5617218a57029a20dea80e8fde4e`.
This demonstrates replacement, without reproducing Debian's exact binary.

Remaining work includes other static inputs and exceptions, package-specific
notices, additional relinking verification, source-only bundles, local Pages
staging, retention and rejection tests. Keep all binary publication on hold.
