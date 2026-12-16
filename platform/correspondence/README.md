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

## Second checkpoint

The [private candidate lock](review-lock.json) identifies the original runtime
and hypothetical review tag. No such assets were uploaded. File inventories
are in inventories/. Two local generations under different destination paths
produced identical SHA-256 lists. Full readback verified every hardlink target
and regular member digest. Both the public release digest and the historical
NOTICE remain unchanged. Review assets are separate and **not approved**.

| Asset | Tar bytes | Entries before checksums | Unique data members |
| --- | ---: | ---: | ---: |
| Base | 528,189,440 | 591 | 542 |
| C supplement | 684,083,200 | 339 | 289 |
| Complete sources | 856,104,960 | 856 | 688 |
| Offline | 1,137,274,880 | 871 | 703 |
| Corrective supplement | 80,537,600 | 317 | 268 |

Hardlinks preserve conventional descriptor-relative filenames for identical
bytes with matching modes. The original offline runtime members appear only
in the offline variant. The selected v64 source export includes generators,
vendored source and the upstream test file needed by the patches. All six
patches applied in order in an empty extraction. The initial omission of
tests/devices/acpi_tables.js was caught before generating these candidates.
Cargo.lock in the matching local build names just v86. This does not
enumerate Rust standard library inclusions. The latter remain a review gate.

The BusyBox build initially failed on removed networking declarations in
host kernel headers. With the pinned rc.2 linux-libc-dev package and the
u14 sysroot, Debian's static configuration built and ran a smoke command.
The link map selected u14 libc.a. The resulting binary hash was
`73590775db4af714190deb24435785b12d701a3a4ac4099e8aa937be74e8aaf4`.
This verifies a rebuild route, not equivalence with Debian's build.
Keep the original binaries. Test removal of tini-static on a separate
guest revision with boot, PID 1, signals, process reaping and package
inventory regression checks before any such change.

The [ELF inventory](elf.json) covers four SquashFS images, with 659
dynamic candidates, 441 other ELF objects, 34 archives and two static
candidates, the dynamic loader and tini-static. The earlier CPIO probe
separately covers BusyBox. The scan checks ELF dependencies, not every
incorporated object or every file in the CPIO.

The proposed [notice](NOTICE.txt) includes the CMU SASL acknowledgement
and the exact Bill Paul statement from the shipped C header crypt.x,
alongside the existing NetBSD statement. [Open issues](obligations.json)
distinguish clauses requiring more evidence. No copyright finding follows
just from a keyword in a package notice. The raw package notices and
licence texts stay available on the local review site.

The local modular preview is 259,444,940 bytes. Chromium keyboard access
to the notices and both direct download links passed before any boot.
All five local acceptance groups passed, including synthetic responses
and real archive readback. The links target unpublished assets. Anonymous
public source availability, independent reproducibility, static object
classification, delivery approval and retention remain unresolved.
