# Browser Linux rc.4 offline review

This review covers the base and C development profiles with the supplied
v64 emulator. It does not authorise a release, hosted runtime or downstream
integration. The [delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery)
requires a single versioned page offering the self-contained offline tar
and its identical complete source as a direct download.

## Scope and checks

The owner confirmed monitoring of the private reporting mailbox on
18 December 2026. The owner handles maintenance and reports alone.
Check the version, size, digest, notices and source membership on the
actual delivery route. Test keyboard access before boot without credentials
at publication, after moves and weekly while served. Stop affected binary
access immediately on failure. Keep lawful source available.

Use the [candidate inventory](../../platform/fast-release/output.sha256)
to authenticate SHA256SUMS. Verify the tar files against that list. The
offline bundle contains sources/complete-corresponding-source.tar.
The direct download must match it byte for byte. The C supplement needs
the base source and cannot substitute for the complete download.
The [private verification job](../../platform/fast-ci/README.md) has no
release step. The embedded approval flag stays false.

## Licensing routes

A fresh independent read-only review found support for the following
routes on the unchanged executable files. This assessment is technical.
Escalate incompatible terms, missing source or any dependence on an
unverified exception before distribution.

- Use GPLv3 for the combined kmod tools and the LGPLv3 option for the
  internal library and shared helpers. Retain the original later-version
  grants. Upstream kmod README and the Debian wildcard licence cover
  the helpers, including headers without individual grants. The two
  Debian patches change aliases and manuals. Makefile.am and libraries.json
  show the internal link and dynamic OpenSSL 3 use. Keep Apache-2.0 terms
  and notices, GPL-3 and LGPL-3, build inputs, application source and the
  [libkmod replacement test](../../platform/distribution/rc3/relink-kmod.sh).
  Preserve modification and debugging rights. See
  [LGPLv3 sections 3 and 4](https://www.gnu.org/licenses/lgpl-3.0.html#section4)
  and [GNU's Apache compatibility guidance](https://www.gnu.org/licenses/license-list.html#apache2).
- Use ordinary GPLv3 conveyance with source for compatible combinations
  containing GPLv3 GCC runtime code. The ELF inventory lists 36 direct
  libgcc_s or libstdc++ clients in C development and none in base.
  The init and setup maps show only musl and the helper objects.
  Historical BusyBox and static tini maps cannot prove current linkage.
  Preserve standalone tool and library terms, soft-fp linking permissions,
  GCC Runtime Library Exception notices, LLVM and Apache notices.
  Do not claim [GCC exception](https://www.gnu.org/licenses/gcc-exception-3.1.html)
  eligibility for arbitrary compiler pipelines. Reassess any distribution
  that depends on an exception or alters the linking arrangement.
- The complete source includes USC Kerberos ksu and Berkeley material.
  Carry both acknowledgements in the notices and relevant communications,
  alongside the existing credits. Preserve Berkeley DB source instructions,
  the firmware licence texts and build inputs. The Rust 1.97.0 library
  lockfile and vendored dlmalloc 0.2.13 and hashbrown 0.17.1 are in the
  supplied rust-src archive. The exported root v64 package has no direct
  crate dependencies. Its manifest now points to the library lockfile.

## Security assessment on 18 December 2026

The signed Bookworm main and security amd64 indexes dated 11 July and
17 December matched all 171 Debian binary records by package, version
and SHA-256. The custom kernel is built separately from verified Debian
6.1.195-1 sources. The custom image, configuration and Zstandard patch
matched the reviewed digests. These are snapshot checks. Refresh them
before any later publication.

[Debian tracker](https://security-tracker.debian.org/tracker/) screening
found 1,238 source-level matches including 821 for Linux. Most lacked
assigned urgency. Package names and advisory subjects alone cannot
establish reachability. The single match in the 17 December
[CISA catalogue](https://github.com/cisagov/kev-data), CVE-2026-123158,
requires musl without PAM. The pinned Debian sshd uses glibc.

Limit this candidate to trusted, local educational workloads in a current
browser. Both guests boot as root. At startup the local Chromium tests
observed loopback and sit0, no TCP or UDP sockets, no sshd and no external
page requests. The supplied loader disables the network device and verifies
disk chunks. Guest root, imported files and the host integration remain
security boundaries to review. Do not use the guest to isolate hostile
code, connect untrusted devices or import arbitrary machine state.

- Both guests mounted 9p over Virtio. Feature bit 34 was clear. The
  packed-ring and socket or RDMA paths in CVE-2026-97997 and
  CVE-2026-143397 were not observed. Reassess other transports.

## Kernel changes for the four reviewed advisories

The signed Bookworm security input remains Linux 6.1.195-1. The final
guest reports **6.1.195-lab-rc4**. Neither the Debian package version nor
the archived research kernel identifies the final image on its own.

| Advisory | Disposition for the rc.4 guest |
|---|---|
| [CVE-2026-143299](https://www.cve.org/CVERecord?id=CVE-2026-143299) | Applied a project backport of the upstream Virtio split-ring fix to the 6.1 driver. |
| [CVE-2023-54030](https://www.cve.org/CVERecord?id=CVE-2023-54030) | Compiled out io_uring, including its network operations. |
| [CVE-2024-39508](https://www.cve.org/CVERecord?id=CVE-2024-39508) | Compiled out io_uring and its worker queue. |
| [CVE-2025-21836](https://www.cve.org/CVERecord?id=CVE-2025-21836) | Compiled out io_uring, including buffer registration. |

The [upstream change](https://git.kernel.org/stable/c/e498eb93f961db1a1dfdabd373500f0d4019c9a4)
uses driver-owned flags. The [6.1 adaptation](../../platform/fast-release/virtio-split.patch)
also keeps the final descriptor's shadow flags in sync when DMA mapping
is off. The driver retains its GPL-2.0-or-later identifier and upstream
copyright. The patch identifies the author, revision and modification
date. Keep it alongside the unmodified Debian source inputs, final
configuration and [build script](../../platform/fast-release/kernel_update.py).

The build checks the exact preimage, patch, result, resolved configuration
and compressed kernel. The offline verifier checks the embedded source,
both manifests and the loader inventory. Chromium checks the running
kernel revision on both profiles. The C development exercise transfers
files over 9p, runs Python and builds static and shared clients.

Applications requiring io_uring need a fallback to supported interfaces.
Reassess the three related advisories before enabling it again. These
dispositions cover only the identified guest build. They do not cover
arbitrary imports, other advisory matches, archived study kernels or
other distributions. Refresh the security assessment if any input,
trust assumption or intended workload changes.
