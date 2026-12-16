# Private input review, 16 December 2026

**Hold distribution.** This experiment adds project-authored scripts, loader
settings, file names, checksums and observations under the repository
licence. The browser configuration follows the existing shared loader.
No upstream implementation, text of a third-party licence, guest byte,
package or key is imported into Git. No change to any production profile,
workflow or publication decision. The technical review below covers
private testing only.

## What the gates establish

[build.py](build.py) binds the inputs from the [reproduction instructions](README.md#private-reproduction)
to exact digests. A new isolated keyring verified the FreeBSD release
signature using the project key for Colin Percival, fingerprint
`82563B84D0620EDC0DFB86413897F2E22E65AD3F`. GPG reported a good signature.
Identity relies on the pinned FreeBSD project key and fingerprint. There
was no independent local web-of-trust certification. The signed SHA-256
covers the boot-only ISO. Its embedded /usr/freebsd-dist/MANIFEST
matched the separately downloaded manifest and authenticated all three
sets. The boot-only ISO is verification input only.

The root copyright record from base matched the one from source. The
builder checks [eight selected source records](terms.sha256) and retains
them outside the local web root. It requires the full private Debian kit
and the exact FreeBSD source set even though neither is served. Three
local image assemblies, including the build with the added terms check,
matched byte for byte on the same toolchain. The CD has 696 chunks.
This reproduces assembly from official sets. Rebuilding those sets from
source and testing cross-host determinism remain open.

| Evidence | SHA-256 |
|---|---|
| Signed release checksum file | `c8e711814ae213232afb04c17fd70363d2f61c803486eb41d1aad36a1664522d` |
| Embedded MANIFEST | `9db56d800e62929587237bd80d062689dfce96c84f5b9cee984c2a7eaa576435` |
| FreeBSD CD image | `d9963f226ebe96b1bbe84042eb90c462d27b14b850ec68bceacd225b3e1ee127` |
| CD chunk manifest | `53ce5ea4ea631922e1204c7620daf5f69bc92628855cd3bf9df212ea1f587849` |
| Shared v64 WebAssembly | `b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35` |

## Evidence and gaps by component

| Component | Evidence in authenticated inputs | Action before distribution |
|---|---|---|
| System compilation | FreeBSD Project COPYRIGHT and Berkeley terms including the 1999 addendum | Preserve copyright, terms and disclaimers. The Berkeley advertising change has limited scope. Check other authors individually. |
| Boot and kernel | John Baldwin's cdboot.S and Michael Smith's loader main.c carry two-condition terms. GENERIC amd64 identifies revision 4099b5c82880. No separate modules were staged. | Inventory actual linked drivers, firmware, embedded code and notices. A kernel configuration alone cannot clear these. |
| ZFS in loader_simp | The binary contains ZFS read diagnostics and feature names. stand/i386/loader_simp includes the loader makefile. stand/libsa/zfs/Makefile.inc selects OpenZFS inputs. Doug Rabson's zfs.c has two-condition terms. sys/contrib/openzfs/LICENSE defaults to CDDL 1.0 subject to per-file exceptions. | Trace linked objects. For covered software meet §3.1 source access, notification and licence requirements. Investigate rebuilding without unused ZFS support. Booting CD9660 does not exclude linked code. |
| Clang, LLD, LLVM, libc++, compiler-rt, libunwind | Project licence files identify Apache 2.0 with LLVM exceptions and component notices. libgcc.a points to libcompiler_rt.a. lib/libgcc_s/Makefile includes libcompiler_rt and libgcc_eh rules which reference LLVM builtins and libunwind. | Check included third-party files, NOTICE, preserved legacy and exception terms against actual objects. A filename cannot establish GCC provenance. |
| Other tools, headers and libraries | [Base paths](base.list) include sh, init, mount, rtld, libc, startup objects, libcxxrt, edit, curses, compression and utility libraries. The hard-link sources for cc and rm are clang-cpp and unlink. | Complete per-file and static-link attribution, configuration and build evidence. Verify rebuilding and rights for any replacement components. |
| Emulator and firmware | Same v64 and SeaBIOS inputs as the [existing kit](../../distribution/NOTICE.md), including embedded dependencies, GPL and LGPL records | Carry forward matching sources, scripts, notices and replacement rights. A guest OS change cannot clear unresolved firmware or historical distribution questions. |
| Build and test tools | Debian cdrkit 1.1.11-3.4 and xorriso 1.5.4-4 from the Debian package index, GnuPG, GNU tar, Python, and the repository's locked browser tooling | Host use only. No bundled tool executables. Boot bytes come from the selected FreeBSD cdboot file. Reassess if distributing a builder. |

The maintainer must map the actual binaries, review remaining rights,
prepare complete notices and matching build/source materials, and arrange
fresh independent review and owner approval before any distribution.
Keep the [existing holds](../../../docs/licensing/decisions.md) in force.
