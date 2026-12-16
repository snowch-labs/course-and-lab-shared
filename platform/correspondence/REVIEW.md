# Browser Linux v64 rc.2 distribution review

**Recommendation — keep the proposed deployment and new releases on hold.**
The current offline release has known source omissions. The immediate decision is how to address prior distribution, including whether to suspend downloads pending qualified review. There is no assumed cure period. No changes to the original release or existing sites were made during this work.

## Decisions still needed

Eleven of the original sixteen open entries now have technical assessments.
The [five remaining entries](obligations.json) concern the GPL/LGPL route
for Linux and BusyBox, historical glibc relinking, eligibility for GCC
exceptions, replacement of shared libraries and plugins, and documentation.
See the [evidence and limits](ASSESSMENT.md). Independent review must
also cover the proposed dispositions, including the new Rust and SASL notices.
The independent reviewer should record conclusions against the five digests
below. The owner still needs to address previous recipients and approve
the delivery model. The offline gate checks the register and rejects this
draft. It does not control GitHub permissions or the existing release workflow.

The [installed dependency scan](dependencies.json) matched 662 ELF files
to package contents and found two direct Berkeley DB clients. It also
matched 179 documentation files to supplied notices. The [source scan](upstream-notices.json)
found two standalone upstream notices in 44 runc and dependency archives.
The base, complete, corrective and offline drafts preserve both documents.
The C supplement relies on base for them.

## Technical review scope

The second pass used a separate [inventory comparison](reconcile.py) that does not call the archive writer. It reconciled the two profile sets with the complete source inventory and all 927 members of the offline projection against the original plus the corrective supplement. Both sets of tar files were generated from the same verified inputs on one host. This tests deterministic generation and coverage of known files. It cannot prove absence of unidentified incorporated code.

Fresh checks matched all 210 package pins and three installed executables, the 34 archive indexes, Go names, Wasm evidence, both firmware rebuilds and both static rebuild probes. All 23 additional Debian copyright records were extracted directly from the authenticated packaging tarballs. The Go set also matched the earlier per-package digests. The revised site exposes these records and correction build instructions without starting a VM.

**Independent human review remains pending.** The technical recheck was performed within the implementation workstream. No external reviewer was contacted. The non-release decision stands. The signed package changelog corroborates the tini dependency but does not authenticate the separate builder signature. The component register below lists the unresolved rights and exception questions.

## Evidence, ranked by priority

1. **Confirmed static source mismatch.** The BusyBox executable in the boot archive matches Debian busybox-static 1:1.35.0-4+deb12u1+b1, whose Built-Using names glibc u14. Installed tini-static matches tini 0.19.0-1+b3. The build record and authenticated Debian package changelog identify u12. Normal glibc u15 cannot replace either. The corresponding source candidates retain all three. The separate historical builder signature remains unverified.
2. **Confirmed extra code in the offline distribution.** The optional GPU infrastructure image contains runc. Its Debian package names 21 inputs. The installed Go function table contains matching prefixes for 18, with three undetermined. Preserve all 21 source sets until review. Do not conflate an optional image in the historical offline tar with an installed file in the proposed base profile.
3. **Open object and attribution review.** The C filesystem contains 34 Debian static archives, including six empty compatibility archives. Review the 4,843 listed members, generated code, Rust and LLVM helpers, library exceptions, documentation and the exact scope of acknowledgements. The draft has the NetBSD, CMU and Bill Paul statements. Other clauses remain under review.
4. **Separate delivery decision.** The proposed single Pages site has one on-demand profile loader, local licences and build information, keyboard-accessible controls and direct versioned source links. Sources would be on GitHub Releases. This requires a policy and legal review of equivalent access. Public URLs are proposals. There is no requirement to provision the three original sites to develop this approach.

## Reproduction and limits

The anonymous rc.2 download matched SHA-256 `d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a`. The audit verified 780 internal checksums and 210 package inputs. Both SeaBIOS ROMs rebuilt identically. Seven emulator outputs matched the manifest. Local comparisons covered five build outputs and application of the six patches. No complete independent Wasm or Debian binary rebuild is claimed.

The static BusyBox probe built using authenticated historical development inputs and Debian configuration with the pinned kernel headers. The link map selected u14. The tini probe relinked one object twice per libc revision and verified repeatable outputs and version reporting. These probes demonstrate a replacement route. Keep dynamic tini and test PID 1, signals and reaping before removing anything.

### Additional executable comparisons

[Reproduction code](rebuild.py) and [linker member evidence](rebuild.json)
use the verified package cache, historical sysroots and GCC 12 with
binutils 2.40. This independently checks the installed executables against
source without relying solely on build metadata. The compiler inputs
include rc.2 Linux headers, so this does not recreate the builder host.

- The u12 tini-static rebuild matched all 708,080 installed bytes.
- BusyBox built against u14 matched after removing the build ID and
  debug link from temporary comparison copies. The original and rebuilt
  full-file hashes differ. The comparison SHA-256 is
  `5501f0fada31cad04f8f9ffff481dbc54a423e58d2f36527d6e193f2202cc266`.
  Only the original pins are accepted for distribution verification.
- Both link maps select libc, libgcc and libgcc_eh. BusyBox also selects
  libresolv. The base source set includes the exact GCC 12 source
  descriptor and matching parts. The GCC Runtime Library Exception
  still requires review for the specific objects and compilation process.

### Follow-up probes

- [Static and dynamic library replacement](replacement.py) ran successfully
  [inside the guest](replacement.cjs). The u14 BusyBox full rebuild digest
  varied between scratch paths. It was
  `324bb23d7ac0d642cb61c3430ede99e00f74758bed1af99194dcda9f3690ba30`
  this time. All other rebuild.json fields matched, including the comparison
  digest. Draft archive reproducibility is separate from ELF reproducibility.
- A separate [boot test](boot_replacement.py) put the relinked BusyBox
  into a temporary initramfs and refreshed only private manifest and
  loader pins. The first harness run was stopped because it checked for
  an absent Debian version file. The corrected run observed 41 constructor
  markers before the prompt and confirmed the base guest could find tini
  and run dynamic BusyBox. This adds boot evidence beyond the packaged
  post-boot probe. It does not test signal handling or every shared library.
- [Eight libgcc members](object-terms.json) map by name to four candidate
  soft-fp sources with separate linking permission and four source files
  citing GCC Runtime Library Exception 3.1. The original process still
  needs review.
- [Closure comparison](closure-evidence.json) matched every shipped JS
  output with runtime injection and polyfill rewriting off. [Rust terms](rust-terms.json)
  preserve four upstream files and file-level comments from 72 files.
- [SASL probes](sasl-evidence.json) cover exported symbols, patched build
  rules, generated types and synthetic OpenSSL boundary tests. The proposed
  notice identifies software derived from the RSA Data Security, Inc. MD5 Message-Digest Algorithm
  and acknowledges the KTH-derived generator.

## Draft assets

Proposed identifier `v0.1.0-rc.2-sources.1`. Nothing uploaded. Two local builds matched. Each filename links to its exact member inventory, excluding the inventory file itself. Base covers the proposed base profile and includes extra materials. The C supplement depends on base. Complete is the standalone source choice for C. The corrective supplement depends on the original rc.2 archive.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| [base-corresponding-source.tar](./inventories/base-corresponding-source.tar.inventory) | 528,814,080 | `dc6ab7bea2483164889f1a17e51e341875fd17a0723088bedc775255ed2f96ea` |
| [c-dev-corresponding-source.tar](./inventories/c-dev-corresponding-source.tar.inventory) | 684,533,760 | `769a99134400fd3c96918a97cf3505ecf594b672aff2cb70ef25418eba434ee7` |
| [complete-corresponding-source.tar](./inventories/complete-corresponding-source.tar.inventory) | 856,729,600 | `b20f891f1cc9deaa0eff3c3fe41759213c2fad9be7f091ad473e6665dc779ce7` |
| [complete-offline-release.tar](./inventories/complete-offline-release.tar.inventory) | 1,137,899,520 | `0780ca567f4fc032bdb67a2b4f3af8449915525cb7eba43f7b8f5d469d03b854` |
| [supplement-corresponding-source.tar](./inventories/supplement-corresponding-source.tar.inventory) | 81,162,240 | `179fc2bd601f0573a0098eab0d41a442afc7c07a6924793474ff8d3b224c3726` |

Extract into separate empty directories using a hardlink-aware tar. Run `sha256sum -c SHA256SUMS` within each directory. Preserve conventional Debian filenames, including shared original tarballs. Copy a linked file separately before editing. Zstandard level 1 reduced the complete source tar to 830,785,877 bytes. Plain tar keeps the proposed extraction simpler.

## Component register

The table captures review decisions and remaining questions. The evidence above narrows several open items. A package-wide licence entry alone cannot prove that a clause applies to a particular binary or advertisement.

| Component | Terms to check | Evidence | Action | Review status |
| --- | --- | --- | --- | --- |
| Linux and BusyBox | GPL-2.0 and file-level exceptions | boot.cpio, linux.bin and modules | Keep original sources, Debian patches, configs, scripts and terms together. Include linux 6.1.194-1 alongside linux-signed-amd64. BusyBox also incorporates u14. | open: A. Confirm GPLv2 and LGPL route for the static u14 build, retaining original hashes |
| glibc | LGPL-2.1 and component exceptions | loader, shared libraries, development archives and static copies | Include glibc u12, u14 and u15. Allow library changes, debugging and relinking. Provide reusable objects or corresponding application source and scripts as applicable. | open: A. Static and dynamic replacement probes passed. Review the applicable terms and sufficiency of the supplied materials |
| tini | MIT plus incorporated glibc | usr/bin/tini and usr/bin/tini-static | Keep copyright and permission notice. Ship u12 and instructions for relinking the static variant. | assessed: Reproduced installed u12 static file byte for byte. Original builder signature unverified. See A for LGPL terms |
| SeaBIOS | LGPL-3.0 with component GPL terms | both replacement ROMs | Retain source, both configurations, scripts and terms. Preserve replacement and debugging rights. | assessed: Both ROMs reproduced from supplied source and configuration |
| v64 | BSD-2-Clause, MIT and bundled terms | libv86.mjs and v86.wasm | Keep both licences, SoftFloat and Zstandard notices, generators and local changes. Reference the exact upstream revision. | assessed: All four shipped JS digests reproduced with Closure runtime injection and polyfill rewriting disabled. See B for separate Wasm evidence |
| Rust library | MIT, Apache-2.0 with LLVM exception and file-specific terms | Wasm code compiled with Rust 1.97.0 | Retain existing crate notices plus compiler-builtins, libm, core_arch and the collected source notices in licences/incorporated/rust-* | assessed: Preserved terms from the pinned Rust 1.97.0 sources for observed path families. No inference about individual linked functions |
| runc | Apache-2.0 and dependency-specific terms | gpu-infra usr/sbin/runc | Retain Apache text, runc and go-systemd NOTICE files, Debian notices and all 21 exact source sets, including tool candidates. | assessed: All 21 declared source sets and Debian copyright records retained. Two original NOTICE files exposed. No exclusion by symbol absence |
| GCC and binutils | GPL-3.0, GCC Runtime Library Exception and file-specific terms | C tools and runtime archives | Include source and toolchain build files. Apply the exception only to covered runtime files and eligible compilation processes. | open: A. Check original compilation eligibility for four exception candidates and included headers. Four soft-fp sources have distinct linking permission |
| LLVM and Clang | Apache-2.0 with LLVM exceptions and component terms | C compiler and shared libraries | Retain licence, applicable notices, modifications and file-specific terms. Exceptions are scoped. | assessed: Retain full notices and sources for installed tools. No reliance on the embedded-output exception for redistribution of the compiler |
| Berkeley DB | Sleepycat and file-specific terms | libdb-5.3.so, Python _dbm and SASL libsasldb in C development | Retain copyright and conditions. Check source availability for programs using the library including SASL database modules. | assessed: Both direct consumers identified and mapped to complete source. Recheck plugin users and downstream additions before redistribution |
| Cyrus SASL | CMU BSD-4-Clause and file-specific terms | libsasl2.so.2.0.25 exports sasl_client_init and sasl_server_init | Retain CMU statement for every redistribution. Check the separate plugin and utility terms. | assessed: Retain CMU acknowledgement with every copy. See C for optional code |
| pkgconf | ISC, X11, BSD and GPL terms | pkgconf CLI and libpkgconf, cli/getopt_long.c in source | Keep upstream notices and existing project acknowledgement in relevant advertising. | assessed: Preserve NetBSD statement in relevant advertising and original terms |
| libtirpc | Bill Paul BSD-4-Clause | C image usr/include/tirpc/rpcsvc/crypt.x lines 1-19 | Reproduce the statement in advertising mentioning relevant features or use. The header itself contains this condition. | assessed: Preserve Bill Paul wording for shipped crypt.x in relevant advertising |
| libbsd | BSD variants | Niels Provos advertising clause on man/arc4random.3bsd | Manual absent from scanned installed paths. Preserve the clause in source. Export of arc4random alone does not prove the manual is incorporated. | assessed: Manual absent in guest. Preserve clause with source and review any promotion of source under C |
| TCP wrappers | TCP wrappers and BSD | Berkeley clause on strcasecmp.c | The installed libwrap imports strcasecmp from glibc. Preserve the file terms in the source. Check other Berkeley files separately. | assessed: libwrap imports glibc strcasecmp. Preserve upstream wording and apply communications review C |
| SASL optional files | KTH BSD-4-Clause, RSA-MD, OpenSSL and SSLeay | include/makemd5.c and common/crypto-compat.c | Preserve original notices, KTH generator credit and RSA identification. Recheck historical crypto conditions if adding plugins or promoting the bundled sources | assessed: Patched plugin rules, guarded implementation and symbol checks support excluding crypto-compat from the two installed libraries. Review source promotion separately |
| Kerberos | MIT and component terms | libkrb5 and GSSAPI notices include USC and Berkeley conditions | Check USC and Berkeley source files against actual linked objects and documentation before selecting acknowledgements. | assessed: No ksu or DB2 plugin found. Preserve source notices. Review source communications under C |
| Shared libraries | LGPL-2.0, LGPL-2.1 and LGPL-3.0 as individually specified | per-package copyright files | Ship applicable texts and matching source. Permit modifications for own use and reverse engineering to debug modifications. Keep local rebuild and replacement paths usable. | open: A. Verify replacement rights and paths per LGPL-covered library, including runtime-loaded plugins |
| Documentation | GFDL, Creative Commons and package-specific grants | manuals, original documentation and notices | Keep attribution, applicable texts, history and invariant section information where required. Review manuals separately from executables. | open: C. Guest standard doc directories carry copyright records only. Check source manuals and any adapted documentation separately |
| Build tooling | tool-specific terms | Node, GCC, Closure, Rust compiler and development tools | Record versions and inputs. A build-only tool does not itself establish incorporation. Review emitted runtime helpers separately. | assessed: Host tools excluded as executables from this scope. Emitted helpers remain in B, linked runtimes in A |

## Correction and proposed wording

See [the correction sequence, retention responsibilities and proposed public wording](RETENTION.md) and [specific acknowledgements](NOTICE.txt). Before any successor release, integrate reviewed outcomes, rebuild the proposed archives and regenerate the locks. Keep the original rc.2 notice and tag unchanged.

## Verification status

Nineteen local review tests passed with the generated assets and website. Negative cases covered historical substitutions, missing source parts, missing licence or build materials, profile coverage, wrong links, changes to the site even after regenerating checksums and loss of retained sources. Redirect and future anonymous download checks used fixtures. The real original release download and local browser tests are separate checks. No new public downloads exist.

The local preflight suite ran 18 distribution tests, five CI tests including the offline review suite, ten C layer tests, six Node tests and the minimal browser exercise. The two review tests requiring local assets and the private site skip in fixture-only CI. Those two passed in the full local run. No protected release workflow was dispatched.

## Reproduction and evidence links

- [README.md](./README.md)
- [RETENTION.md](./RETENTION.md)
- [packages.json](./packages.json)
- [historic.json](./historic.json)
- [dev.json](./dev.json)
- [extra.json](./extra.json)
- [elf.json](./elf.json)
- [static-evidence.json](./static-evidence.json)
- [go-evidence.json](./go-evidence.json)
- [attribution.json](./attribution.json)
- [wasm-evidence.json](./wasm-evidence.json)
- [NOTICE.txt](./NOTICE.txt)
- [BUILD.txt](./BUILD.txt)
- [review-lock.json](./review-lock.json)
- [test_review.py](./test_review.py)

### Local Chromium checks

The existing Pages navigation, link, viewport and UTF-8 checks passed. The review site served both profiles over a real loopback HTTP server. All five Rust records and both upstream NOTICE links returned the expected bytes. Keyboard navigation reached licence information and the proposed download links before any VM requests. The profile API rejected invalid names and a deliberately wrong chunk digest. Base booted without a development disk or GCC and used 36 base and zero C requests including the integrity probe. C development used 40 base and 99 C requests, ran pkg-config and compiled and executed a program. The launch controls in this review site are smoke tests that close the guest after a response. They do not deliver the full interactive lesson. Proposed source URLs were checked locally without fetching unpublished assets.
