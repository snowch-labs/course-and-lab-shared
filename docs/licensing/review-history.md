# Licensing review history

## 2026-12-16 — Browser Linux technical review

**Scope.** Technical evidence for the rc.2 correction, private rc.3
candidate and proposed hosting. Independent legal review and owner
distribution approval remain pending. These entries record the evidence
reviewed on this date, including earlier work.

| Evidence | Finding and action |
|---|---|
| [rc.2 assessment](../../platform/correspondence/ASSESSMENT.md) and [review lock](../../platform/correspondence/review-lock.json) | The withdrawn archive remains immutable. Historical glibc and runc material was assembled privately. Rebuilt all five locked archives and ran all 25 correspondence tests with ASSETS and PREVIEW on this review date. No correction was sent. |
| [Initial production run](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49775578472) at 6c6e940 | Hosted base disk differed. Reproduced the mismatch with five inherited set-ID flags. Normalised those modes and added rejection tests while retaining the original disk pin. |
| [Production verification](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49779544317) at edbe4ea | Passed after correction. Two clean assemblies matched the local inventory. Chromium verified both profiles and local source links. See [archive sizes, hashes and test limits](../../platform/distribution/rc3/RESULTS.md). No binary artifacts were uploaded. |
| [Policy preflight](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49785890152) at ef103d9 | Passed on the [remediation policy](../licence-compliance-and-remediation.md) branch. No distribution approval followed. |
| [Public package comparison](source-distribution.md) and [enforcement review](enforcement.md) | Checked Arch and Ubuntu package versions and archive hashes. Reviewed published licence texts and enforcement positions. Keep cross-host delivery pending a specific assessment. |

The reviewed rc.3 [output inventory](../../platform/distribution/rc3/output.sha256)
has SHA-256 `07fe35d5fcd7a76054adbb98bd9c5705603ef9619ba1946731987066c3c3d377`.
It identifies the full inventory. Individual archive digests differ.
See [outstanding decisions](decisions.md) before changing the hold.

## Recording the next review

Append a dated entry with reviewer and role, scope, revision, profile,
evidence links and digests, verification method, results and skips.
Separate observations from interpretations. Identify the corrective action,
remaining risk, responsible party and next review trigger. For approvals,
record the authorised scope, decision maker, date and decision reference,
or mark the decision pending. Keep private incident details outside Git.

## 2026-12-16 — Consolidated rc.3 technical cross-check

**Reviewer and scope.** Automated engineering review in [draft PR #12](https://github.com/snowch-labs/course-and-lab-shared/pull/12)
at 904a0ee, covering base and C development against the inventory above.
Separate local checks used the original rc.2 archive, pinned Debian packages
and rebuilt guest inputs. They did not rely solely on the archive writer's
package validator. Independent human sign-off is still pending.

### File and source evidence

- Reassembled both layer images from chunks and compared the chunks with
  the locked inventory. Used unsquashfs and compared regular files beginning
  with ELF or ar signatures against SHA-256 indexes of files streamed from
  digest-checked Debian packages with `dpkg-deb --fsys-tarfile`. Of 754 base
  and 242 C files, 995 matched package contents. The other file, base
  `/init`, matched the rebuilt project supervisor. The Debian kernel image
  and all 14 early boot modules also matched the pinned kernel package.
- Independently reconstructed the 172 package records and matched the site
  inventory digest for packages.json and each notice. There are 171 distinct
  names because both layers reference the same libc6 bytes. Checked the
  sizes and SHA-256 of 251 archive parts from 110 descriptor paths, including
  the Linux source identified by the signed kernel package.
  These counts refer to paths across both layers, before deduplication.
- Compared all 34 C archive member lists with
  [static evidence](../../platform/correspondence/static-evidence.json).
  All 4,843 entries matched in order. Six archives
  were empty. Preserve file-specific GCC, LLVM, glibc and other terms.
  The GCC runtime exception does not apply to the whole toolchain.
  The new init and supervisor link directly with musl startup objects and
  libc.a. Their maps selected 129 and 92 distinct member names respectively.
  Neither map listed libgcc or glibc. Keep the musl and project notices.
- Checked the [guest package terms](../../platform/experiments/musl-boot/debian/README.md)
  against installed notices. Bash and coreutils retain Berkeley attribution
  and non-endorsement clauses. Their cited UC texts omit the advertising
  condition. Retain the separate NetBSD, Bill Paul, CMU, KTH and RSA credits
  in [NOTICE.txt](../../platform/distribution/rc3/NOTICE.txt). The C disk
  still has two direct Berkeley DB clients, Python _dbm and the SASL database
  plugin. Provide the complete source for C. Revisit advertising conditions
  for actual public copy and review adapted manuals separately.

### Library replacement in Chromium 156 on Linux

Rebuilt upstream attr 2.5.1 and acl 2.3.1 from the pinned original tarballs
with local constructors writing distinct markers to stderr. Used the C
guest's glibc headers for acl because the host headers introduced a
GLIBC_2.38 dependency unavailable in the guest. Passed the modified
libattr.so.1 and libacl.so.1 through virtio-9p to each fresh profile over
loopback. Ran `/bin/cp -p` before, during and after setting
`LD_LIBRARY_PATH=/mnt/host` for one invocation. Only the middle invocation
emitted both markers. All three copies matched the input in both guests.
No production hash changed. This exercises ordinary dynamic replacement
for those two libraries. It does not test privileged execution, every ABI,
every LGPL component or any historical static combination.

### Decision

Keep distribution blocked. The check does not identify every inlined
source fragment, independently rebuild all Debian packages or verify a
public download route. The [open decisions](decisions.md) still apply.
The owner and qualified reviewer must address previous recipients,
applicable exceptions, intended communications and delivery terms.
Retain sibling source access for private testing. Review the complete
source with the matching checkout, which supplies the historical tests
and output pin. Repeat the review if files, build inputs or destinations
change. See the PR checks for the final production run.

## Owner decisions for rc.3

On 2026-12-16 the repository owner explicitly approved the engineering
direction, the GitHub Pages plus GitHub Releases hosting preference and
the retention policy. The [decision register](decisions.md#owner-decisions-for-rc3)
defines their scope. The owner instructed that independent human licensing
sign-off remain pending and binary publication stay on hold.

The [production verification on main](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49801994189)
at 1f74bef reproduced the reviewed inventory twice, including the real
archive and private site checks. The owner decisions change no build
inputs or distribution permissions. They do not authorise rc.2 corrective
delivery, recipient contact, rc.3 publication or runtime deployment.
The maintainer still needs to demonstrate retention and recovery. The
owner and qualified reviewer must resolve the outstanding licensing and
source access questions before any separate distribution decision.

## 2026-12-16 — Independent review procedure and source repair

The owner selected a separate read-only subagent for routine licensing
review. This supersedes the earlier pending human sign-off requirement.
The [procedure](../licence-compliance-and-remediation.md#independent-licensing-review)
retains full CI, escalation of uncertain rights and separate owner decisions.

The earlier technical review found missing build scripts and an internal
library link in kmod. The maintainer added source archive readback against
the CI recipe, a modified library relink, an ELF dependency list and full
anonymous loopback source downloads. See the [private results](../../platform/distribution/rc3/RESULTS.md)
and [candidate review record](https://github.com/snowch-labs/course-and-lab-shared/pull/14)
for the inventory, exact commit, CI evidence and independent assessment.
The historical correction checks passed privately. Public delivery,
recovery and recipient outreach were not exercised. The owner retains
the historical rights and delivery questions in the [register](decisions.md).
No publication or deployment is authorised.

### Notice correction after independent review

On 2026-12-16 the independent subagent placed a technical hold on
d692664. The summary inferred LGPL 2 or later from short Debian labels.
Both cp and mv import acl_get_file and attr_copy_file. In the exact
upstream sources, acl-2.3.1/libacl/acl_get_file.c and
attr-2.5.1/libattr/attr_copy_file.c grant LGPL 2.1 or later, as do
the full Debian paragraphs. The maintainer corrected the summary,
kept upstream notices intact and added regression checks for the grant
and summary. The private site now links the external inventory,
detached digest and reporting address. Offline recipients also need
those external verification files. See PR #14 for the replacement
candidate, fresh independent review, checks and remaining decisions.

## 2026-12-16 — Historical source correction for both withdrawn versions

The maintainer verified both original archive digests and compared their
769 and 780 inventory entries. The three affected images match byte for
byte. The C disks differ. The [proposed package](historical-source.md)
extends the original rc.2 source remediation to rc.1 with a verified
seven-file overlay. The packaging job retains the historical verification
and the reviewed rc.3 build. The [correction procedure](../../platform/corrections/README.md)
defines the release boundary and checks.

Available records do not establish the number or identity of recipients.
A search for public references cannot exclude private copies or mirrors.
The owner retains the decisions on continuing rights, qualification of
the corrective distribution and recipient outreach. No public delivery,
external contact or independent recovery drill is claimed. Record the
independent verdict and full CI against the exact PR head. Keep distribution
on hold pending the [open decisions](decisions.md).

## 2026-12-16 — Protected historical correction and recovery

The maintainer restored the [private recovery kit](../../platform/source-release/README.md),
compared both files and verified all 1,177 entries. The two historical
inventories, recipe, source digest and successor pins remain unchanged.
All 25 private correspondence tests passed with assets and preview.
Release API mutations and redirect handling use local simulations.
No live upload, anonymous release download or independently held copy
is claimed. Record full CI and the separate reviewer verdict at the
exact PR head. The owner retains the rights, recipient, retention and
publication decisions. The [source gate](../../platform/source-release/decision.json)
remains closed.

## 2026-12-16 — Protected rc.3 release preparation

Based on 85c8506. The private inventory remains
`b28362ed0c79d34ebd2e3f355e41e517fa22b2c45afe1510fcce0c21c28168d4`.
The separate delivery inventory is
`378e524fad923b7b5af691478e21078df637b9a9b93b84e920d35c2b8a380c43`.
The maintainer checked the six staged files, embedded complete source,
offline records and simulated full downloads locally. All 25 private
correspondence checks passed with ASSETS and PREVIEW. Publication tests
use synthetic API responses. No public release, live token test, external
recovery drill or Pages deployment occurred. The [procedure](../../platform/binary-release/README.md)
records the remaining public candidate work. The owner retains rights,
delivery, custody and approval decisions. Record hosted CI, skips and
independent findings on the exact PR head. Both stages remain on hold.

## 2026-12-16 · Browser examples and the Linux rc.3 Pages boundary

Documentation only, based on b105df2. The [browser examples](source-distribution.md#browser-examples)
record public navigation and a limited inspection of the live Alpine guest.
No third-party source, guest files, notice bundles or binaries were imported.
We found no matching offer on the examined JSLinux surfaces. This does
not establish noncompliance or indicate how likely enforcement would be.
The GPLv2 FAQ supports assessing an actively maintained cross-site offer.

The [Pages assessment](rc3-pages.md) separates permissions, policy
and missing implementation. We checked both inventory identities,
the four proposed archive digests, the offline link and the embedded
complete-source digest. Both decision checks stopped on publication hold.
The system BIOS pin matches later shared firmware findings. The owner
and qualified reviewer should assess the ACPI and IBM terms alongside
the earlier rights and linkage questions. The maintainer still needs
independent retrieval, security and live access evidence.

The [performance comparison](../linux-rc3-jslinux.md) exercised a
private rc.3 guest and a public third-party lab. It grants no approval.
Changes to this documentation affect the publisher's controls fingerprint.
Recalculate it only for a reviewed revision. No decision file, production
recipe, approved site inventory or deployment was changed. The local
verification scope includes candidate readback, preflight and the Pages
and starter browser tests. The historical rc.2 five-archive fixture is
unavailable here. See PR 19 for its earlier checks. A new production
build and a fresh distribution assessment remain outside this docs change.

## 2026-12-16 · Private security rebuild of both rc.3 profiles

Based on e8376b4. The maintainer checked the signed Debian indexes and
all seven [kernel and header inputs](../../platform/distribution/rc3/SECURITY.md).
The two copyright records match the prior text. Preserve the signed
kernel descriptor, Linux source, configurations, packaging and module
coverage. The WebAssembly core now includes the upstream Zstandard BSD
fix, its exact patch and unchanged copyright and licence records.
Rust path evidence and library labels matched. Node, Chrome and Playwright
are builder inputs only. The archived recipe for prior recipients stays
at e8376b4. Two local historical correction assemblies reproduced the
existing 851ce564 digest prefix. No old release was modified.

See the [updated inventory and private results](../../platform/distribution/rc3/RESULTS.md).
Record CI, any skipped checks and fresh independent review on the PR.
The maintainer must retest recovery for the new bytes. Owner decisions on
earlier recipients, rights, exceptions, distribution channels and separate
custody remain open. No public access or publication was exercised.

The first hosted attempt checked the browser digest and stopped before
extraction because the destination parent was missing. The revised CI
recipe creates it in clean containers. I checked that the staged guest
bytes stayed identical and repeated packaging for the changed build
script. The prior review and recovery kit cannot clear the revised files.

## 2026-12-16 — Private Linux comparison and JSLinux x86-64

Engineering investigation on perf/linux-emulator-comparison from 4725755,
using the refreshed private rc.3 C profile and two experimental musl
userlands. See the [comparison](../../platform/experiments/linux-compare/README.md)
and [publisher evidence](../../platform/experiments/linux-compare/SELF-HOST.md).
An independent read-only technical reviewer checked the TinyEMU source
limitations, Alpine signatures and init evidence. The 2019 TinyEMU archive
does not supply the current browser x86-64 CPU. No mirroring permission
was established for the current build or exact guest. Only the upstream
demo ran. No JSLinux code or media were imported into the project.

The [20-package inventory](../../platform/experiments/linux-compare/alpine/pins.json)
has SHA-256 b0be5bc64127a22d9aeeb928a7459cb15c4f8da90c97853915c57557a03aa445.
We verified the Alpine index, APK signatures, payloads, package metadata
and [two init builds](../../platform/experiments/linux-compare/init/README.md).
The initial trimmed selection had six residual BusyBox support files.
The measured disk excludes all seven BusyBox payload entries. Aggregate
package labels do not capture all component terms, including the GPLv3+
GCC driver and assembler. See [licence gaps](../../platform/experiments/linux-compare/alpine/README.md).
The maintainer would need to check all source, notices, linked components,
relinking rights and delivery before any candidate review. No new release
was built or cleared. The owner should seek qualified advice for unresolved
rights and repeat independent review if exact terms or inputs change.
All distribution, hosting and policy approvals for these experiments remain pending.

A clean extraction from the signed snapshot reproduced both 768 MiB
sites byte for byte. The five [manifest and loader pairs](../../platform/experiments/linux-compare/profiles.json)
have inventory SHA-256 06e2a57d42ea902cc96fbeee9a420f1559fa8006d6f392886d304684704dbd16.
The private rc.3 candidate verifier checked its archives, embedded source,
notices and d92b04f0 delivery inventory. Seven harness rejection tests
passed. This comparison excludes a new production build, reconstruction of
the external service and distribution clearance for experimental packages.

Local repository preflight and the template browser exercise passed.
One historical rc.2 test skipped full readback because the five separate
archives were unavailable as a set. This research changes no distribution
inputs. No hosted production workflow ran.

## 2026-12-17 — Debian startup performance probes

Engineering investigation on perf/debian-startup from faf26af. Both
private profiles use the security-refreshed rc.3 assembly (inventory
6c8255b28262e4a28185d858228c436333e92273642d0e60b6aeb0cb695f9c89).
[Method](../../platform/experiments/debian-startup/REPRODUCE.md) and
[results](../../platform/experiments/debian-startup/README.md).
Project-written MIT code. No new third-party package, firmware, guest
module, licence exception or source-delivery channel. The private
experiment replaces the one-time setup script in selected variants.
Linux, including the 9p modules, remains covered by the original review.
The tested images must not be distributed with the old source inventory.

The [link recipe](../../platform/experiments/debian-startup/link.sh)
uses the [reviewed musl 1.2.3 inputs](../../platform/experiments/musl-boot/minimal/README.md)
and checks all linked archives and startup objects, header paths,
unresolved symbols, static ELF type, link map and generated notices.
Two links per variant matched. The modprobe helper used 66 distinct
musl archive members, the direct helper 46. Their executable, member
and notice digests are in [link.sha256](../../platform/experiments/debian-startup/link.sha256)
and [direct.sha256](../../platform/experiments/debian-startup/direct.sha256).
Retain Rich Felker and contributors' musl COPYRIGHT and file-specific
terms with source and rebuild instructions. Recheck affected objects
against actual sources, include the new helper and build materials,
regenerate notices and inventories and review musl security currency
before any candidate. The private notice generator retains the existing
init notice set, including material which may not be linked by the helper.

No production or release workflow change. The maintainer must rerun
the full release gates and independent review on any future candidate.
The owner has not approved this for distribution or deployment.

All five private disk variants reproduced their reviewed SHA-256 pins
with the retained toolchain. Re-extraction checked files, symlinks and
modes. The first copy of a temporary native image ran out of workspace
before verification. It was discarded and never booted. The builder now
links the verified file into the same private folder without a second copy.
The stock rc.3 verifier passed against the d92b04f0 inventory with source
and notices. This confirms the unchanged baseline only. No hosted build
or legal clearance was attempted.

Both profiles passed the private browser exercise, including corrupt
block rejection. Repository preflight initially exhausted temporary
space copying the historical review site. We reran the unchanged checks
with sufficient scratch space. Full readback of the historical rc.2
five-archive set remains separate because those files are unavailable
as a set here.

## 2026-12-17 — Public terminal timing controls

The [black-box study](../../platform/experiments/jslinux-study/README.md)
adds original measurement scripts, tests, command inputs, documentation
and numerical facts under the project terms. The reference remains an
external service. No implementation, page resource, guest file, third-party
package, notice or licence was imported. The new CPU control is original
and executes only in fresh disposable guests. No new linked library or
distribution dependency was introduced. The host-only XZ test uses Python's
standard library in memory. Its decoded kernel never enters an export.

A separate observer checked public terminal facts. A v64-only investigator
checked local kernel provenance and a separate technical review challenged
the timing and rights claims. The recorded limits cover the browser
metadata, unequal input paths, delayed byte snapshots and clock origins.
The [self-host assessment](../../platform/experiments/linux-compare/SELF-HOST.md)
and the previous Debian linking review remain applicable. Preserve the
existing source, notices, firmware review and replacement rights. A
new kernel, new decoder or alternative guest requires fresh input, source
and licence review. The owner retains all adoption, hosting and publication
decisions. No release review or approval is implied.

The original rc.3 archive verifier passed for inventory
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`,
including embedded source and notice checks. This covers the unchanged
candidate only. The private trial disk reproduced its pin. Historical
rc.2 full archive readback remains unavailable here.

The study tests, source screening, required preflight, private preview,
release gate tests and starter browser exercise passed locally. One
historical archive test was skipped as described above. The observations
do not authorise distribution or change the publication hold.

## 2026-12-17 — Private kernel timing and page compilation study

The [experiment](../../platform/experiments/kernel-startup/README.md)
uses the existing verified rc.3 Debian inputs and the previous private
direct disk. No Linux, firmware, library, course or hosted asset change.
The kernel diagnostic computes digests from the checked image in memory.
No sample bytes, memory addresses, recordings or kernel output files
belong in Git. Keep the original source, configuration, notices and
replacement instructions. The previous direct disk limitations apply.

The new scripts, parameter changes and tests are project work. The
emulator experiment modifies only a scratch copy of two reviewed Rust
files in [v64](https://github.com/speedyHKjournalist/v64) revision
`0937c5bde65f49e890de740040a76f2d5d80faea` after the rc.3 patches.
The [change generator](../../platform/experiments/kernel-startup/threshold.py)
contains the original additions and minimal declaration matches. Keep
the v86 contributors' BSD-2-Clause notice and disclaimer from LICENSE,
LICENSE.MIT for QEMU-derived components, the SoftFloat and Zstandard
terms and the Rust notices in licences/emulator. Both licence files
matched the private site. No new linked dependency. The original Rust
build, the reviewed SoftFloat and corrected Zstandard objects and all
their licence obligations remain in scope. The harness runs privately
with the original manifest verification and separately pinned trial
manifests. The original delivery inventories do not cover this variant.

The stock Wasm reproduced the rc.3 pin. The stock archive verifier also
passed for inventory d92b04f0 with the embedded source and notices.
Any adoption would require the exact source changes and rebuild recipe,
new inventories and hashes, both profiles' full distribution and integrity
tests, new independent review and explicit owner approvals. No redistribution
decision follows from private timing experiments.

Both experimental Rust builds matched SHA-256
`d4596b03d4954ceca7a0dfaf537058305031b554b9ec128b6161db7a9375ed25`.
The post-change source file pins for the private copies were
`244ecc2429ce9f43e84e1c09b997332e5756d32d0777864702771d705690519b`
for jit_switches.rs and
`38e19bddba3408b5d2a6bc1757a53883970232a81fec977577f3af5804d5f321`
for x64/pages.rs. The licence evidence covers this research scope only.

Local source screening, preflight, the private preview, study tests,
prior timing controls and starter browser exercise passed. Both trial
profiles rejected a corrupt disk read and passed the browser acceptance
suite. The full historical rc.2 five-archive check was skipped because
the input set was unavailable. No hosted CI, new release assembly or
independent distribution approval was requested.

## 2026-12-17 — Purpose-built Linux and kernel compression

Private measurements on perf/jslinux-black-box, starting at 51e5b40.
The [experiment](../../platform/experiments/small-linux/README.md) adds
original project scripts, evidence, test data and instructions only.
No third-party implementation, firmware, image or host package is committed.
No external distribution or changes to production inputs. The rc.3 emulator,
firmware, C layer and notices remain unchanged. No external emulator code
was used to design the kernel.

| Material | Evidence and scope | Before any distribution |
|---|---|---|
| Linux 6.1.195-1 | Reviewed Debian security descriptor, orig and Debian tarball digests, applied patch series and Debian copyright. COPYING names GPLv2 only with Linux-syscall-note. Individual files retain their own terms. | Supply the exact complete patched source, original packaging, final configurations, build and installation scripts, licence texts and notices. Refresh the inventory for each built-in driver and generated input. |
| Boot decoders | [Checked files](../../platform/experiments/small-linux/decoder.sha256) include GPL-2.0-only LZ4 wrapper and BSD-2-Clause LZ4 decoder, public-domain XZ files, GPL-2.0 inflate and Zstandard wrappers, GPL-2.0-or-later LZO, LGPL-2.1-or-later LZMA and a bzip2 wrapper marked LGPLv2. | Preserve embedded notices including the BSD disclaimer. Trace actual linked code, selected terms and any LGPL obligations for the chosen image. This file sample does not cover the complete kernel. |
| PID 1 and setup | Project sources transformed privately. Verified musl 1.2.3 objects, static maps, header paths, prior member subsets and regenerated notices. The syscall note distinguishes ordinary user programs from kernel code. | Include both exact helper sources, transforms, musl sources, copyright and terms, maps, build instructions and updated guest inventory. Review the removed module files and retained package records. |
| Build host | [Additional package digests](../../platform/experiments/small-linux/build-tools.sha256) checked against signed Debian archive metadata. Host tools run privately. These packages are separate from the kernel decoder implementations. | Recheck generated code, host inputs and any incorporated code before proposing a release. |

Both private helper links used subsets of reviewed musl members
(86 for early init, 44 for setup). Repeated links, member lists,
notices, early archive and base repack compared byte for byte. Both
profiles passed the separate Chromium compatibility and corrupt-read
tests. Retain the rejected LZO observation only as evidence. The
timestamp-bearing stream is ineligible for a reproducible candidate.

Maintainers must review the resolved kernel security settings,
component-level attribution, package inventory, corresponding sources
and support matrix. A future candidate needs its own independent
review, protected checks and owner decisions. No release, hosting or
distribution approval is implied by these private measurements.

A fresh source extraction and build reproduced all six retained
kernel images and configurations exactly. Two LZO streams from the
same bytes decoded correctly but differed on disk despite a fixed
build epoch. LZO is blocked in the trial launcher.

Local staged source screening, distribution and rc.3 preflights, private
preview, study tests, release pipeline unit tests, C development tests
and starter browser exercise passed. The historical rc.2 five-archive
readback was skipped because that set was unavailable. Rechecked the
original private rc.3 delivery with candidate.py, including embedded
source and notices, against inventory
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`.
That evidence applies to stock rc.3 only. No hosted CI or independent
release approval was requested.

## 2026-12-17 — Hardened kernel and C Foundry workloads

Private follow-up on perf/jslinux-black-box from 1a30924. New project
code, build settings, digests, measurements and documentation only.
No product inputs, release, course or hosted content changed.

| Input | Evidence and use | Licence scope and remaining work |
|---|---|---|
| Linux and codecs | Same signed Debian security inputs and checked texts as the preceding study. Resolve CPU mitigations, allocator, usercopy, stack and memory checks. See [build recipe](../../platform/experiments/harden-linux/build.py) and [image pins](../../platform/experiments/harden-linux/pins.json). | Linux GPLv2 only with syscall note and individual file terms. Repeat the component review, including new built-ins, generated inputs, tool dependencies and decoder notices before any distribution. Preserve full original source and patches, configs, tool versions, build and installation scripts and licence materials for the actual images. |
| Existing private runtime | Original rc.3 v64 and firmware, previous private musl helper archive and base repack, unchanged C disk. Static hosting verification retained in the local tests. | Existing notices and sources stay with their original inputs. The prior delivery inventory does not cover a different kernel. |
| C Foundry | [Course input hashes](../../platform/experiments/harden-linux/course.json) at [the tested revision](https://github.com/snowch-labs/C-foundry-tmp/tree/f2298336513007893a62746c25871af55816d7cd). Verified selected Git blobs against the tree and checked the archived licence against the repository copy. Reconstructed the support archive with the matching shared warm-up script. | Original course material copyright 2026 Christopher Snow, all rights reserved. Existing third-party materials, including manuals, retain their own terms. Owner-requested private compatibility test only. No course files, private logs, transcripts or archived course text in this change. No downstream licence grant inferred. |

The initial private build stopped at the missing new pins. Before
booting, the builder compared both output inventories and configs,
checked the security features, independently decoded both payloads
against Kbuild and reviewed their common raw digest. The new pins
are separate from all previous and production records. All 12 course
trials completed, including both extended runs. This tests only the
guest workload through the private harness. The C Foundry UI and its
previous runtime adapter were outside the test.

Maintainers must still reconcile component inventories, actual linked
code, source delivery, notices and the security and isolation profile.
Any future candidate needs its own independent review, protected
verification and explicit owner approvals. No new distribution,
hosting or redistribution authority follows from this experiment.

Local source screening, release and rc.3 preflights, the private
preview, study tests, pipeline tests and starter browser exercise
passed. Both gzip and LZ4 passed separate base and C development
acceptance checks, including corrupt-read rejection. The historical
rc.2 archive readback was skipped because the original set was
unavailable. No hosted CI or fresh distribution approval.

Two clean source extractions reproduced both hardened kernels and
configs byte for byte. The original private rc.3 archives, embedded
source, notices and inventory were reverified after restoring duplicate
scratch copies. The unchanged inventory SHA-256 is
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`.
It covers the original delivery only.

## 2026-12-17 — Private v64 emulator settings on hardened LZ4

[Experiment](../../platform/experiments/emulator-lz4/README.md) on
perf/v64-lz4-emulator from 6cd8b91. This branch adds local measurement
code, tests, settings, data and documentation under the project's MIT
terms. The browser driver adapts the project's MIT Debian startup driver.
No external implementation, additional dependency, compiled asset,
course file, guest output, memory contents or session log was imported.
No changes to production profiles, delivery materials or hosted content.

- Reused the reviewed [v64 build](../../platform/experiments/kernel-startup/build.sh)
  at 0937c5bde65f49e890de740040a76f2d5d80faea with the rc.3 patches
  and the existing private threshold generator. The stock build and two
  offline adjustable builds reproduced their pins. Compared LICENSE
  and LICENSE.MIT with the private site's copies. Retain BSD-2-Clause,
  applicable MIT, Rust, SoftFloat and Zstandard notices and obligations
  as recorded in the kernel timing study above.
- Rechecked both previously built hardened LZ4 images and configs for
  equality. The original Linux, firmware, direct disk, Debian sources,
  scripts, relinking materials and component reviews remain in scope.
  This experiment neither rebuilds the entire distribution nor changes
  its inventory. The existing rc.3 source and delivery inventory covers
  the original build only.
- C Foundry inputs remain private, rights reserved, read only and pinned
  as in the preceding review. Maintainers must reconcile all linked
  components, notices, corresponding source, build inputs, security and
  delivery evidence for any future candidate. Fresh independent review,
  protected CI and separate owner approvals remain pending. No authority
  to distribute follows from the study.

Local checks passed for source screening, the two offline core rebuilds,
release and rc.3 preflight, private preview including tamper rejection,
release pipeline tests, C runtime tests and starter browser exercise.
Reverified stock rc.3 archives, embedded sources and notices against
inventory d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8.
The historical rc.2 five-archive readback was skipped for missing ASSETS.

The first private preview copy ran out of temporary space. The larger
temporary volume was mounted noexec. On that attempt the shell skipped
the simulated GitHub executable and the real client attempted a tag
lookup with a dummy token. The connection was refused before any upload.
Reran the three CI test modules separately with sufficient space for
the copy and executable scratch for the mocks. No gate, digest or
source check was relaxed. No hosted CI or distribution approval.

## 2026-12-17 — Private translation, module and disk loading probes

[Follow-up](../../platform/experiments/emulator-lz4/followup/README.md)
from e1f07c9. Changes comprise experimental settings, original project
MIT scripts and tests adapted from the parent study, observations and
a reviewed list of numeric disk indices with the manifest digest. No
third-party binary or replacement source is committed. The tablet
recording informed the target only. No implementation from the public
comparison service or private lesson materials was used in the probes.

The same v64 revision 0937c5bde65f49e890de740040a76f2d5d80faea,
rc.3 inputs and two-file threshold experiment remain in scope. The
additional [generator](../../platform/experiments/emulator-lz4/followup/expand.py)
edits the table capacity and slot mask in a pinned private copy of
src/rust/x64/paging.rs. The isolated Rust unit runner uses verified
definitions from state.rs and the upstream paging tests only in
temporary directories. The test collision stride is adjusted to match
the table. Both independent offline builds matched the same new pin.
LICENSE and LICENSE.MIT matched the staged originals. The parent
emulator, Rust, SoftFloat, Zstandard, firmware and guest obligations
still apply. The larger module has no production approval or source
archive of its own. Retain its inputs, licence notices, exact change
generator, patches, build and installation instructions for review.

All speculative loads go through the existing size and digest checks.
The private cache and delay simulation do not change any published
policy, asset or source location. The plan applies solely to the
experimental C manifest. Maintainers must review a future candidate's
actual linked components, source coverage, notices and security,
commission independent review, and obtain the necessary approvals
before any distribution. No independent release clearance is implied.

Local source screening, stock release and rc.3 preflights, private
preview and tamper checks, starter browser exercise, C tests, source
and binary pipeline simulations, study tests and both guest profiles
passed. Used the same split CI module invocation as the parent study,
with executable scratch for the mock tools. Verified original rc.3
archives, embedded source and notices against inventory
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`.
Historical rc.2 archive readback was skipped because ASSETS was
unavailable. No hosted CI or public distribution.

## 2026-12-17 — Private early Linux and terminal probes

Maintainer investigation under platform/experiments/emulator-lz4/early.
Original harness changes, a terminal test, documentation and selected
numeric observations. The local launcher varies a kernel command line
and guest RAM. No new package, binary, vendored implementation, guest
image, published loader, external asset or change to source delivery.

Checked the Linux 6.1.195 original tarball against the security inventory
(SHA-256 `4fc0d60867bad992a0e23f419bb9957b45b5f6d4710c32f69d75b5a3f106e9dc`).
Inspected drivers/tty/pty.c for the legacy count parameter and separate
Unix98 path. No Linux implementation was copied. Retain Linux GPL-2.0
terms, the syscall note, corresponding source, packaging, patches, exact
configuration and build instructions. The pinned hardened config and
kernel, helper archive, t10 emulator and existing two-profile obligations
remain as in the parent studies. Keep all logs, course inputs and generated
guest files private. The recorded numeric measurements do not include
third-party terminal output.

The owner and maintainers must revisit actual shipped inputs, security,
source coverage, notices, access and independent review for any future
candidate. This research grants no distribution clearance.

Local checks passed for tracked sources, preflights, research probes,
the starter, C tools, both profile browser exercises, private preview,
tamper checks and source and binary pipeline simulations. Ran the three
distribution CI modules separately for scratch space. Verified retained
rc.3 archives, embedded sources, notices and external inventory
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`.
Repeated in-memory assembly and CSV generation matched. Reused the
pinned parent builds. Historical rc.2 archive readback skipped because
ASSETS was unavailable. No hosted CI or independent release review.

## 2026-12-17 — Private workspace and Python startup measurements

The maintainer investigation in platform/experiments/emulator-lz4/workspace
uses the same local hardened kernel, emulator, guest inputs and pinned
read-only course exchange as the parent experiment. New files contain
original probes, tests, instructions and numeric observations. No lesson
sources, terminal logs, generated binaries or bytecode enter Git. Course
files and original scripts stay unchanged. The diagnostic observes tool
calls in a disposable guest. A separate browser experiment expands one
verified gzip and checks a second digest before guest extraction.

The bytecode trial changes the experimental inputs. Retain the complete
Python Software Foundation licence, historic terms, third-party notices,
copyrights and any required change summary. The experiment compiles
unmodified standard-library modules from the existing Debian Python
3.11.2-6+deb12u9 installation in the verified guest. For a future release
review each included module against its actual terms. Keep the exact
Python sources, Debian packaging, licence records, compiler identity and
generation and installation procedures. Existing linked-library, guest,
emulator, firmware and corresponding-source duties continue separately.

Checked the three Python 3.11 source parts (descriptor, orig and Debian
archive) in the private rc.3 C supplemental source tar. Checked notices
for libpython3.11-minimal, libpython3.11-stdlib and python3.11-minimal.
All three notice files matched SHA-256
`f1cbf908e1daa8789b389fdcf17811ed36b675d736b39a103591399861350382`.
The exact source part digests are in audit.py. Two fresh guest builds
gave the same 48-module canonical archive with SHA-256
`231b3031fa9ee21ff74bb6932157b00aa1b3f87aeb29309523c9718f2397760c`.
The matched source inventory digest is
`e48c1efd50ab899e2f852717412c5687e723df94a271abbcff9b41201a3679b5`.
The cache is executable content. Require the exact pin before use.
Never trust a Python timestamp as a substitute for a digest.

The historical rc.3 inventory does not cover the extra archive.
No cache publication is approved. The owner and maintainers must
review security, module terms, notices, reproducible builder provenance
and source access for a successor. Re-run full production verification,
commission independent review for that exact candidate and obtain
separate owner approval before distribution.

Local tracked-source, preflight, private preview, tamper, study, C and
starter checks and both release pipeline simulations passed. Ran the
three distribution CI modules separately for scratch space. Verified
original rc.3 archives, embedded sources and notices against inventory
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`.
Historical rc.2 readback skipped without ASSETS. Reused previous pinned
guest builds. No hosted CI, independent candidate clearance or deployment.

## 2026-12-17 — Private memory boot and block grouping experiment

Scope is [the local study](../../platform/experiments/emulator-lz4/ceiling/README.md)
on the prior hardened LZ4 and adjustable core experiments. The new
harness, fixtures, measurements and documents use the repository
licence. No new runtime dependency, guest program, emulator implementation
or third-party notice was imported. The public Alpine comparison only
uses the normal browser console and numeric timing and network metadata.
No upstream implementation, terminal transcript, third-party image or
video is incorporated. This conveys no right to mirror that service.

The private gzip files contain unchanged pieces of distributed programs.
Regrouping blocks does not remove any licensing or corresponding-source
obligation. Keep the generated files, logs and images outside Git and
off public hosts. The private C manifest SHA-256 is
`a5c6ff24238ec5a60c72de9bb5ba1f738e2e60fb6d3635603813f6215cfc5675`.
The pinned [selection](../../platform/experiments/emulator-lz4/ceiling/working.json)
was reproduced from the original successful training run. Both fresh
pack assemblies matched byte for byte. See [digests](../../platform/experiments/emulator-lz4/ceiling/pins.json).
Both stock emulator notice comparisons passed. Reused previously
checked guest and emulator builds. The experimental kernel and core
and these new delivery units are outside the original rc.3 inventory.

The owner and maintainers retain responsibility for notice coverage,
all affected source, configuration, patches, build and installation
scripts, security, retention and access for any proposed successor.
Require new inventory pins and full production builds, fresh independent
review of that exact candidate and separate owner authorisation before
any release or hosting change. No distribution approval here.

Local tracked-source and release preflights, private preview, C,
template, study, delivery tamper tests and both pipeline simulations
passed. Ran the three distribution CI modules separately to place the
large temporary copy in private scratch. Verified retained rc.3 archives,
embedded sources and notices against inventory SHA-256
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`.
Historical rc.2 archive readback skipped without ASSETS. No hosted CI,
new production build, independent release clearance or publication.

## 2026-12-17 — Private diagnostic guest and profiling probes

[Experiment and evidence](../../platform/experiments/emulator-lz4/diagnostic/README.md)
based on 102c4d4. Original project code, tests and numeric observations
use the repository MIT licence. No new third-party tracing tools or
libraries imported. The helper uses the guest's existing compiler,
system headers, process accounting and Linux trace interface for its
own child processes. No external workloads or public services involved.
The helper stays private. Two disposable guests produced byte-identical
16,520-byte dynamically linked binaries. readelf reported only libc.so.6.
The source SHA-256 is
`9acf036b213110a3f35efc7e70a4166c421ace858d2109e6e7a9ca8f1d9175c4`.
Binary SHA-256 is
`68973ab5972180dd490ef732745fc926f050aa6857374b9c630477e71459696b`.

The focused evidence check compared nine Debian C package notices
with the retained matching source archive and checked each mapped
descriptor's SHA-256 parts. This includes GCC defaults, GCC 12 and
its runtime exception materials, binutils, Linux userspace headers
and glibc development and runtime materials. Both prior emulator
notice comparisons and both adjustable core digests matched. Existing
kernel, guest and emulator provenance and licensing conditions remain.
The helper, experimental build and private profiles are outside
the original distribution inventory. No binary, raw trace, symbol
table or third-party code is added to Git. This is not a distribution
clearance. Before any release, maintainers and the owner must reassess
all source, notices, linkage and rebuild obligations, perform full
production verification and independent review of the exact candidate
and obtain separate approval.

Passed the local tracked-source checks, private preview, distribution
tests, both preflights, study tests, C and template checks, and source
and binary pipeline simulations. The distribution CI modules ran in
three groups to keep temporary copies in separate scratch. Verified
the retained rc.3 distribution and embedded evidence against SHA-256
`d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8`.
Historical rc.2 archive readback skipped without ASSETS. No hosted
CI, fresh production build, release review or publication.

## 2026-12-17 — Private v64 opcode lookup and compiler storage study

[Code, timings and limitations](../../platform/experiments/emulator-lz4/opcode/README.md)
on perf/v64-lz4-emulator from 717c8dd. Project-owned generators,
diagnostic harnesses, test scaffolding and observations use the
repository MIT licence. No guest or emulator binary, generated Rust
catalogue, table of upstream encodings, course, raw profile, third-party
implementation or new dependency was imported into Git.

- Reused the same v64 revision, rc.3 inputs and private threshold
  experiment recorded above. The index generator creates offsets
  from the reviewed catalogue only in private scratch. The original
  search remains for unmapped banks. The expanded TLB variant reuses
  the prior paging experiment. Each starts from a verified input list
  (SHA-256 477ff814709089b314070e4e396465f6a7cebeeb21ef61f225dcac34cdc418da).
  Compared all six copies of LICENSE and LICENSE.MIT to site materials.
  Keep the upstream BSD-2-Clause, applicable MIT, Rust, SoftFloat and
  Zstandard notices. All three pairs of independent locked offline
  builds were byte identical. See [module pins](../../platform/experiments/emulator-lz4/opcode/cores.json).
- The native tests use checked fragments and modules from the private
  Rust source in disposable directories. No native harness is linked
  into a browser module. Both independently built hardened Linux
  images and configs matched. The firmware, kernel, system and C
  software retain their original obligations including matching source,
  rebuild and installation scripts, applicable exceptions, notices
  and relinking rights. Repacking never creates a new licence grant.
- No production release is covered by this study. The retained rc.3
  inventory covers its original configuration only. For any successor,
  maintainers and owner must review modified source, generated inputs,
  patches, security, licence and hosting evidence and new inventories.
  Require protected reproduction, fresh independent review and separate
  authorisation before integration, distribution or deployment.
- Retained Linux 6.1.195 descriptor, upstream archive and Debian
  packaging matched the reviewed source pins. The diagnostic source
  check revalidated the retained complete source archive and original
  GCC, binutils, libc and Linux header source parts and nine package
  records against their notices. No guest software was added. Pinned
  SquashFS tools only run on the build host. The original image
  root mode must match in expanded output. A first attempt inherited
  the host scratch mode and was rejected before any browser trial.
- The native test harness lacks an external legacy decoder test
  module in these private inputs. Only the test harness omits its
  declaration. The unchanged catalogue and the differential checks
  cover this experiment but do not replace a full upstream test run.
- The first pseudo-file-only selective compression pilots reproduced
  the same disk and were discarded. The final generator uses real
  files only for a fixed set of reviewed paths in private scratch.
  Their contents, modes, times, ownership and all other entries must
  expand to the original pseudo-file stream. No extracted binaries
  enter Git or leave the private environment.
- All three corrected layouts matched in duplicate builds and
  expanded to SHA-256 954b8798cc5f79bf58675259dd06a2a351aa393c3d422d0947c65931b27d2365
  including metadata. The [disk records](../../platform/experiments/emulator-lz4/opcode/disks.json)
  apply only to these experiments. Existing receipt, source retention
  and distribution decisions remain unchanged.
- Staged local checks passed for tracked sources, distribution,
  correspondence preview, both preflights, C development, starter,
  experiments and source and binary release simulations. Verified
  the retained rc.3 archives, source, notices and external inventory
  d92b04f0f41b64ce2eaa9f769095ca500f8febcf8635165804814d19e23e19e8.
  Historical rc.2 real-archive readback was skipped because ASSETS
  was unavailable. No hosted run, fresh production build, independent
  release review or distribution clearance was requested or performed.

## 2026-12-17 — Private LZ4 Fast validation and opt-in storage

Selected [LZ4 Fast](../../platform/experiments/emulator-lz4/fast/README.md)
for private C lab validation on perf/v64-lz4-emulator from 7fd124c.
No release version, release workflow, hosted files, dependency, production
default or visibility change. This entry does not clear distribution.

- New harness, cache adapter, tests and documentation are original project
  work under the repository MIT licence. Numeric observations and SHA-256
  pins only. No third-party program text, browser storage, user identifiers,
  generated binaries or private logs added. The [runtime inventory](../../platform/experiments/emulator-lz4/fast/inventory.json)
  has SHA-256 90cc70d111e41c9172bd5bd71609e0b3fc81036126f0bec02d0536ad2d99caf4.
  Both profile digests bind disk pins. The experimental store caches only
  verified immutable runtime inputs and rechecks them before reuse.
- Linux 6.1.195 and LZ4 use the hardened kernel evidence above. Checked
  both retained configs and images, original Linux tar, Debian descriptor
  and packaging. Retain exact generated configuration, decoder and built-in
  notices, patches and compilation and installation scripts for this GPLv2
  kernel. A stock kernel source link alone cannot cover the changed build.
- Two new offline builds reproduced the prior indexed emulator SHA-256.
  Compared both upstream licences to the retained site. Preserve BSD-2-Clause,
  MIT, Rust, SoftFloat and Zstandard evidence from the opcode review. The
  missing upstream legacy decoder test suite remains a coverage gap.
  The firmware, private musl boot helper, repacked base and C disk retain
  the previous source, exception, notice and relinking obligations.
  Compression, regrouping and storage do not remove those obligations.
  Rechecked the nine package mappings and notice files in the diagnostic
  audit against retained source. No new linked library or modified disk.
- Private C Foundry inputs at f2298336513007893a62746c25871af55816d7cd
  remain rights-reserved. The existing exchange checks include LICENSE.
  The additional practice input dist/lessons.js was matched to Git blob
  834138dd718629e2f4f5e67728cd7ac2f23bcb00 and pinned by SHA-256 in the
  private driver. Only the authorised test process reads the solutions,
  which are supplied to a disposable guest. Neither fixtures nor answers
  belong in the distribution or the reusable cache.
- The earlier rc.3 archives are evidence for unchanged inputs only. Before
  distribution the builder must generate and independently reproduce an
  exact complete inventory, sources, notices, build and relinking materials
  and a tested recovery copy. Recheck retained-source access and historical
  remediation separately. The owner must resolve open rights and channel
  decisions and approve distribution. A separate read-only technical review
  of the exact commit is required. Keep the result with the private review
  evidence and carry it into a future PR. No hosted CI or release requested.
- Local validation covers both browser profiles, the C course suite,
  cache failure tests, deterministic assembly and the staged repository
  checks. See the private run record for pass/fail details. Historical
  rc.2 real-archive readback lacks ASSETS. No new release was built.

## 2026-12-17 — Shared lesson preparation and private library check

- The shared shell changes, test adapter, test cases and documentation are
  project work under the repository MIT licence. Existing attribution and
  origin records remain in the [shell inventory](../../platform/shell/manifest.json).
  No new dependencies, third-party code, fonts, binaries or notices were
  imported. Recheck the inventory and staged source screening on every change.
- The [loopback test](../../platform/experiments/lesson-preparation/README.md)
  requires separately authorised private inputs. C Foundry retains its own
  copyright and all-rights-reserved notice. The test reads it locally.
  Generated programs, course files, temporary changes and the instrumented
  page stay outside the tracked tree. The test selects the existing GCC
  archive and symbol wrappers in the same guest. It changes no distributed
  linkage, source offering, loader pin or release artifact.
- This is a shell feature and a test of existing inputs. No release build,
  publication, hosted CI or distribution approval is requested. The owner
  must review course adoption separately. Existing licensing and retention
  decisions remain open where previously recorded. Before any distribution,
  repeat full verification and independent review on the exact candidate.

## 2026-12-17 — Private Fast session recovery

- Shared runner changes, assembly code, tests and docs are project work
  under the repository MIT licence. The shell inventory retains existing
  attribution and source hashes. No new third-party material or dependency
  was added. Recheck the shell inventory and screen the staged paths.
- The [session test](../../platform/experiments/emulator-lz4/fast/SESSIONS.md)
  builds a separate loader from reviewed project sections of Fast at
  `c641408d890cefd0689116ddaa72a7990d62cfe2`. The original inventory
  SHA-256 is `90cc70d111e41c9172bd5bd71609e0b3fc81036126f0bec02d0536ad2d99caf4`.
  The new, private JS loader has SHA-256
  `e08856bad278070c17e9745adc65bda74c1ebca11d63083fbca8a3036a644b88`.
  Kernel, firmware, disk, toolchain, emulator bytes and linking are unchanged.
  The test fixture hashes the retained inputs before serving them locally.
- Private Chromium checks exercised cancellation, integrity errors, demand
  loading, GCC and independent guests. The three-lesson exercise uses the
  owner's separately authorised C Foundry material outside this tree.
  Preserve its copyright and restrictions. Keep all generated bytes,
  negative fixtures, edited course inputs and logs private.
- This is a development branch. No public delivery, hosted CI, new binary
  release build or release review took place. Earlier rc.3 evidence does
  not cover the Fast guest. Before distribution the owner still needs a
  reproducible production build, complete corresponding materials, recovery
  evidence, independent review of those exact bytes and separate approval.

## 2026-12-17 — Private Fast base and C development candidate

- Scope covers 0.1.0-rc.4. The SHA-256 of the four-archive inventory is
  `e87fbf9c318006d14d8840b79d959281cc83ea44b4f8486f7b3b63bc2f59e8f7`.
  The [assembly](../../platform/fast-release/candidate.py) binds the parent
  sources, custom Linux 6.1.195-1 configuration, musl startup inputs,
  static link records, emulator transformations and session loader. The
  C source supplement requires the matching base. The complete download
  is included in the offline archive. No course inputs are distributed.
- The local review checked four inventories, Debian descriptor references,
  172 package records, modified libkmod relinking, the extracted recipe
  and loader, three loopback downloads and both final Chromium guests.
  Compare the exact outputs again after independent builds. Retain
  recovery test evidence separately. See [due diligence](due-diligence.md#private-fast-candidate).
- No hosted build, public source access check or deployment was made.
  The release owner must retain the hold pending full clean CI, independent
  licensing and security review, resolution of historical issues, verified
  separate recovery and specific distribution approval. Record the checks
  and independent verdict against the final revision before proceeding.

## 2026-12-17 — Correct Fast emulator inventory and replacement path

- The independent technical reviewer held the preceding private inventory
  at `b43932e`. Its learner-facing manifest retained the parent Wasm
  digest, length and optional peripherals. The parent evidence was
  ambiguous, the replacement instructions omitted pack handling and
  manifest sizes, and the private reporting route was missing.
- The superseding private inventory SHA-256 is
  `e540fd5da8829f99152823a3a1c32df2d280a7d49f27271d22fe1b2692711cfc`.
  Preserve the original manifest under parent/. Match the four delivered
  emulator and firmware files, current Rust trace, matching notice and
  237 terms records. The library replacement exercise uses a private
  modified libc banner with fresh manifest pins and verified demand reads.
  It is separate from the source-level kmod relinking exercise.
- The release maintainer must repeat CI and independent review. Previous
  holds on distribution remain. The owner must verify the reporting
  mailbox is monitored before public delivery. No hosting changes.

## 2026-12-17 — Isolate the Fast replacement test

- Independent review held `49e0a85` after a Python module collision in
  the browser exercise. Fast now has a distinct driver name and a test
  for its origin. The instructions also explain how to use the disposable
  parent container before its build directory disappears.
- The latest private rc.4 inventory SHA-256 is
  `c4bdcf01da52b52c77b45f81b0bab44b6653dc93e80dae9451be61897a35627c`.
  Only the instructions and verification sources changed. Both modified
  profiles booted in a focused Chromium check. Require the complete test
  run, paired packaging, recovery and fresh independent review against
  this revision. The same owner decisions and distribution holds apply.

## 2026-12-17 — Protected private rc.4 verification

- A fresh independent technical reviewer passed private offline verification
  for `b94ddd2db594667e48bcd2b42af7fae477dea3f3`, both profiles, inventory
  `c4bdcf01da52b52c77b45f81b0bab44b6653dc93e80dae9451be61897a35627c`.
  The corrected local test ran both modified libc profiles and verified
  compilation without packs. The parent and Fast recipe pins are unchanged.
- Add a separate CI wrapper and require the production and Fast results
  for affected PRs. Local staging and rejection tests supplement the
  existing archive and relinking evidence. A full hosted run and review
  of that run remain pending. Do not carry the earlier pass to new bytes.
- The owner retains the historical remediation, rights, security,
  independently controlled recovery and delivery decisions. The protected
  job can verify only. No publication, upload or deployment is authorised.
- The full Pages check caught an earlier unrecorded change to the
  runtime profiles guide. Removing just the reviewed project-authored
  LZ4 Fast paragraph from the rendered page recovered the prior digest.
  Updated that single entry. No new software, external script or guest
  file enters the site. The original MIT terms and launch hold remain.

## 2026-12-18 — Sole maintainer and bundled source

The owner adopted the [delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery)
for rc.4 and assumed sole responsibility for retained versions and reports.
This supersedes the deputy, separate storage and independent restore
requirements. Host loss or maintainer unavailability can delay recovery.
Check anonymous access at release, after migration and weekly while served.
Suspend affected binary downloads if source is missing or mismatched.

At 80bdb338afdbc926dd127513c114ceb28a56a0b2 the private offline
rehearsal for base and C development verified the embedded complete
source against the standalone tar, SHA-256
`83727b70fbb21661217634dc186284e23d819d2eb20806ed8594170f5d2daad6`.
Chromium retrieved the source by keyboard before guest startup and
booted both Wasm profiles locally. The historical guide now points to
the verified source-only corrections on both original tags.

Only the policy guide changed in the MIT Pages output. Its new text and
links were reviewed before updating its digest. Preserve archived instructions as build
inputs and retain temporary CI integrity checks. Legacy publishers stay
held. No public rc.4 route was tested. Security and licence review,
verification of the reporting route and explicit owner approval for
publication remain outstanding.

All eight local preflight groups passed, including the Pages and starter
browser tests. Two historical fixture tests skipped without ASSETS and
PREVIEW. Both previously passed in the private build. No rc.4 package
inputs changed and no new production build was run for this policy edit.

## 2026-12-18 — Offline rc.4 notices and security review

The owner confirmed monitoring the private reporting address. A fresh
independent read-only licensing review of both profiles on 80bdb338
([earlier CI](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/50162087263))
supported the kmod and compiler routes subject to documenting them in
the delivered files. The [offline review](rc4-offline.md) records the
evidence, limitations and outstanding kernel disposition. The current
notice retains the original licence grants, credits USC and Berkeley
and describes library use and relinking. Corrected the Rust library
lockfile attribution and aligned the guide with the owner's delivery
policy. The negative tests reject missing credits and stale provenance.

Before repackaging, the local assembly from previously verified components
reproduced all six old files. Compared every member after repackaging.
Changes cover the notices, instructions, provenance, obligations,
packaging and verification inputs, rendered index and dependent digests.
Runtime files, disks, Wasm, firmware, kernel and package pins are unchanged.
The new SHA256SUMS digest is
`176133b9d293b7cfca8d88ad785c5cb78a9995acbade276919942358f8ad2506`.
Complete source is 816,814,080 bytes with SHA-256
`77e6d465fe4553141c7cadaba38b3b06bc40f4f1905b11855639b23e12d81a65`.

All eight local preflight groups passed. The historical ASSETS and PREVIEW
tests skipped in local preflight and require the full build. Local checks
covered four archive inventories, the embedded source, keyboard retrieval,
241 terms links and both Chromium Wasm guests. Repeat the full rebuild and
independent review on the final revision and record the results in PR #20.
No public delivery was tested. The release hold remains in force.

## 2026-12-18 — rc.4 kernel advisory update

The [offline assessment](rc4-offline.md#kernel-changes-for-the-four-reviewed-advisories)
records the exact scope. The Debian security index still identifies
6.1.195-1. Use the same authenticated source inputs. Build the earlier
hardened kernel as a checked intermediate, then produce 6.1.195-lab-rc4.
The project backport of Linux e498eb93f961 changes the Virtio split-ring
driver under its existing GPL-2.0-or-later terms. Preserve the notice,
upstream reference, dated changes, patch, script and resolved configuration
in the base and complete sources. Disable io_uring, which removes the
worker queue and makes this API unavailable to exercises.

The new compressed image is 4,301,824 bytes with SHA-256
`34aa27c4febdf473b8d02198a6d9ed083e19af925c4144bc8d775e79ef29d01d`.
Review of the four local archives confirmed source correspondence and
unchanged disk blocks, packs, emulator and firmware. The new inventory is
`db97f682979c05415454897623077f005ce0f6e852b2d2cc93de86f138fb4411`.
The local assembly used previously verified non-kernel components.
Full CI and a fresh independent review must cover this revision.
Record results, skips and gaps in PR #20. The owner remains responsible
for the release decision. No change to hosting, access terms or the hold.

## 2026-12-18 — Joint rc.4 publication

The owner requested publication of the base and C development offline
release from d7f8e9147ba1e0fd3b0661d0f6e1e55f413ea311. Its tree matches
the independent review in [PR 20](https://github.com/snowch-labs/course-and-lab-shared/pull/20)
and [run 50280015442](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/50280015442).
The [publisher](../../.github/workflows/rc4-publish.yml) retains the
[reviewed inventory](../../platform/fast-release/output.sha256), draft
notice, tag target and both archive digests. It grants no authority to
serve a hosted guest, ship rc.3 or change distribution terms.

Dispatch on protected main with its current revision, the reviewed inventory
digest and publish selected. The sole maintainer approves the release job.
Rebuild twice without supplying credentials to the container. Verify both
files before making the draft public. On failure inspect the draft and
public route before retrying. Keep source available and suspend affected
binary delivery on failed access checks. The owner checks anonymous
keyboard downloads on the release page at publication, after moves
and weekly. Local archive matching and simulated downloads passed.
Record the workflow review, hosted checks and live results separately.

## 2026-12-19 — Downstream rc.4 source access

Proposed reuse of the shared Pages source for unchanged C development
guests on the same origin under the same operator. Retain the adjacent
versioned release download and all local notices. Reviewed the demo
decision and separated it from the historical rc.3 hosting preference.
No release inputs, binaries or deployed files changed. Private corrective
asset checks are outside this documentation change. The owner must retain
the exact shared path and hashes while courses depend on them. See the
[source policy](source-distribution.md#downstream-rc4-source-access)
for recovery and monitoring. Record anonymous verification and fresh
independent review in the PRs. Owner approval of policy and separate
distribution approval remain pending.

## 2026-12-18 — RC.5 integration branch

Private source experiments based on bbde371 and the current shared main.
The opt-in serial channel changes the local benchmark only. No new release
archive, published version, source channel, hosting or distribution change.
The course experiment uses a separate Debian TinyCC executable and musl
SHA-256 source in a scratch guest. No guest payload is committed here.
Before any distribution the owner and independent reviewer must verify the
exact inventory, corresponding source, notices, linkage, relinking and CI
evidence including downstream additions. No release approval is claimed.

## 2026-12-18 — Private RC.5 C profile API v1

The new platform/experiments/rc5-profile loader adapts the project's runtime.mjs,
Fast session and ceiling pack decoder under the existing MIT terms.
The builder keeps the RC.4 machine pins. The offline input reader used
the published complete-offline-release.tar with SHA-256
0423afb6242fbd0dab8db1ab16158f88d0217785a92cb5745a1cb0ad234e3dca.
No guest payload, course source or third-party archive was imported here.
The private downstream build adds static musl and Jansson workers and a
standalone Debian TinyCC package to selected chapters. Scope the linking
exception in lib/libtcc1.c to that file. Check the other archive members,
notices and source paths separately. The downstream owner must establish
course rights and source access and retain the final corresponding inputs.

Local component verification and paired Chromium runs do not establish
archive correspondence, recipient recovery or live source availability.
Full ASSETS/PREVIEW readback, protected CI and independent final artifact
review remain open. Distribution is on hold. No RC.4 decision is extended.

## 2026-12-18 — Private RC.5 notice correction

Independent inspection of the first private build identified missing MIT
and font texts. No distribution occurred. The offline reader and profile
assembler now retain and verify the original MIT licence, notice files and
237 entries in the authenticated RC.4 terms list. The downstream builder
owns font, terminal, manual and course notices. Repeat independent review
on the corrected inventory. The rights, source, relinking, CI, readback
and owner decisions above remain open.

## 2026-12-18 — Private prepared state assessment

The opt-in v64 loader and original MIT session helper use the pinned
machine and a static musl 1.2.3 build. The consumer keeps clean base RAM
in memory only, before course installation. The default build includes
neither the helper binary nor RAM. Treat a saved state as a new artifact
containing potentially sensitive Linux and userspace bytes. The earlier
guest inventory does not clear redistribution of those bytes.

The maintainer must verify complete source and notice coverage including
the helper and static library, recovery and relinking. The owner must
resolve historical and course rights, and commission isolation, provenance
and device checks before considering distribution. Local digest, bounds,
challenge and fallback tests do not prove all cloned secrets are fresh.
Protected CI, live readback and independent release clearance remain open.
Keep distribution on hold independently of the conventional boot path.

## 2026-12-18 — Private initramfs overlay

The optional image builder derives an early init from the pinned MIT
source in the RC.4 source archive. It changes the C profile lower-layer
order, links musl 1.2.3 statically and preserves the original device
entries. The consumer owns the added course files, standalone compiler,
libraries, notices, file and image pins. Include the original source,
overlay script, build instructions and replacement inputs in any review.
The existing initial notices cover the upstream components. They do
not resolve delivery of the new combined image or its memory contents.

The maintainer must verify payload correspondence, selected image
identity, relinking, recovery and the exact distribution route. The
owner must resolve course and compiler rights and historical issues.
State now contains course and compiler material when an overlay is used.
Never retain learner input, RAM or session secrets as build evidence.
Protected CI, full delivery readback, independent review and owner approval
remain gates. Neither conventional images nor snapshots are cleared.

## 2026-12-18 — Browser Linux rc.4 on GitHub Pages

The owner requested a Bash and GCC demo and approved merge and deployment
after checks and independent review. Scope is the C development profile
from the [published rc.4 archives](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4)
under https://snowch-labs.github.io/course-and-lab-shared/linux/.
No other guest, network device, mirror or downstream course is included.

[Pages assembly](../../pages/README.md#linux-rc4) uses the original
runtime files and the site’s MIT interface with the existing MIT agent
client. Keep all upstream notices and the [rc.4 routes](rc4-offline.md).
The start control offers a gzip copy of the complete source on the
same site. It expands to SHA-256
`9979ae93bf509671d94be769a554af8a1d70cc9c28f0adfc15f3e3780a6a7e08`.
The release links provide the same tar and the standalone offline option.
Both the runtime index and the interface link to local source before boot.

Local Chromium tests exercised keyboard source retrieval, WebAssembly
startup, Bash, compilation, diagnostics, recovery and rejection of an
unavailable source and a damaged kernel. Independent inspection confirmed
the 140 omitted blocks match the verified packs. Changes to the runtime
directory's text files are limited to the source link page and file
inventory. No compilation inputs were changed. CI, deployment acceptance
near the size limit and live checks must be recorded on the PR. Desktop
results do not establish tablet or screen reader compatibility. The owner
checks access at deployment, weekly and after moves, and suspends affected
binary access on failure while retaining source on the release.

## 2026-12-18 · Pages teaching and source navigation

The owner requested a site-wide teaching update. Original MIT interface,
guide and exercise changes use existing dependencies. Pages now groups
the terms index and adds a labelled reading view of the supplied Rust
notices. The original remains linked. Verify terms.sha256 before and after
presentation changes and regenerate the Pages runtime inventory. The
approved channels, linked programs, pinned archives, source download and
sole maintainer remain unchanged. No new release is proposed.

Record CI, independent review, keyboard download, digest and live checks
in the PR. The owner authorised merge and deployment after checks. Keep
the existing suspension and rollback procedure. Device and learner evidence
remains separate from automated checks.

## 2026-12-18 · Browser Linux terminal controls

The shared terminal UI, styles, Bash adapter and Pages tests are original
MIT project code. No new dependency, guest program, archive or delivery
channel is introduced. The adapter uses Bash, env and serial ports already
present in the c-dev guest. No upstream terms or source routes change.
Review the shell manifest and Pages interface inventory together. Record
real guest and touch checks and device limitations before deployment.
The owner retains release and deployment decisions.

## 2026-12-18 · Shared text editor on Pages

The editor module and styles are original MIT project code using browser
APIs. The launcher still sends plain text to the same c-dev guest. No
dependency, guest component, archive, source access or hosting change.
Verify the shell manifest and static site inventory together and record
the browser, compilation and independent review evidence on the PR.
The owner authorised deployment after checks. Device validation remains
separate from emulated touch input.

## 2026-12-19 · Compact editor and Bash controls

Original MIT interface changes use existing browser APIs. No new dependency,
guest, external asset, licence term, release archive or delivery route.
Compare the shell manifest and Pages inventory, exercise the unchanged
rc.4 c-dev guest and record independent review, CI and device limitations
in the PR. The owner retains deployment authority and responsibility for
continued source availability.

## 2026-12-19 · Humanisation review for shared prose

The two updated Pages guides contain original project text under the
existing MIT licence. The guide names an editorial skill and describes
how to review prose when it is unavailable. No skill code or third-party
text ships with the site. The guest, notices, hosting and source routes
are unchanged. Record the Pages inventory, checks and any gaps in the PR.
The maintainer retains responsibility for publication and source access.

## 2026-12-19 · RC.6 local measurements

The [loopback experiment](../../platform/experiments/rc6/README.md)
compares verified raw and gzip state and optional installation of the
static session helper before capture. The machine uses the original
RC.4 v64 parts, including verified demand blocks recovered from packs.
The existing project helper was rebuilt against musl 1.2.3 and matched
SHA-256 891e7740366a7127d85744a5bf4fcbbb9d15d0db637e841e39b6dd6e24b2b0d9.
Only host source and documentation enter this change. The consuming
lab owns compiler choice and licensing. Capture excludes student files.
No guest state, static image or toolchain is submitted for publication.

Keep conventional RC.4 delivery unchanged. The maintainer must check
component permissions, replacement inputs, sources and notices for the
actual captured bytes. Review reused kernel secrets and device identity
before any wider use. Unit checks and local recovery tests cannot establish
those properties. Historical corrective readbacks, physical device checks
and independent distribution review remain outside this research run.
The owner must approve any new distribution route and contents separately.

## 2026-12-19 · RC.6 transfer and readiness trials

Local tests overlap the same verified machine and state downloads
and exercise the existing serial ping protocol. The benchmark server
can gzip two unchanged emulator resources. The browser checks the
original decoded bytes. These tests add no guest or third-party inputs.
The maintainer still needs an independent distribution review of the
actual guest, source offer and delivery route before publication.
The production inventory and hosting configuration stay unchanged.

## 2026-12-19 · RC.6 private static verification

The local v64 C development trial stages an opt-in prepared state on
private tmpfs. It retains conventional boot. The consumer adds Debian
TinyCC, headers, libtcc1 and the static musl session helper. Review the
actual guest, companion sources, notices, replacement instructions and
the proposed delivery route before any distribution. The approved RC.4
base offer alone does not cover these additions. No upload, public
route or source change is proposed here. The owner retains authority
over distribution. Keep the independent verdict and exact inventory
with the private test evidence. Full CI and physical device testing
remain pending. Local checks cannot grant clearance.

## RC.6 integration review scope

The source change adds a local two-guest probe. It returns booleans only.
The consumer owns any compiler additions and private source supplement.
The PR covers source and local tests only. No additional guest image,
source hosting route or release tag is approved. Recheck the exact
paired inventory separately before distributing any capture.

## 2026-12-19 · RC.6 compiler replacement and source scope

The earlier static trial above describes the superseded downstream
build. The revised local profile uses a source-built TinyCC driver
and a one-line declaration for puts. It omits TinyCC runtime objects
and package headers from the guest. The driver links libtcc.a and
musl. The starter uses the original guest startup objects and libc.
The helper links musl. Keep the supplement and all notices paired
with the exact base offer and verify replacement and relinking.

Independent review found a non-profit restriction in an unused
upstream test in the first private source supplement. Exclude that
test from downstream packaging and repeat the audit before any
distribution. No archive, compiler or prepared machine is included
here. The owner retains the publication decision. Physical devices,
security and the actual delivery route still require review.

## 2026-12-19 · RC.6 hosted restore review

Shared adds an optional binding for one staged HTTPS directory and
descriptor. Capture stays local. The consumer supplies the delivery
location, owns its compiler choices and must verify the exact guest,
source, notices, replacement path and recovery. Shared code retains
the MIT notice. No RC.4 inventory or distribution decision changes.
The owner selected the RC.4 paired archive model for RC.6. Keep public
distribution pending independent review and explicit approval. Record
candidate hashes, checks, gaps and the responsible operator in the PR.

### 2026-12-19 · RC.6 publication handoff

The [manual publisher](../../.github/workflows/rc6-publish.yml) uses the sealed
C Foundry first-program bundle. A new capture would invalidate the reviewed
hashes. The owner can stage that bundle on the private draft or supply a
short-lived, read-only HTTPS link in the release environment secret
`RC6_BUNDLE_URL`. Keep staging private and expire the link after use.

The [publisher](../../platform/rc6-publish/publisher.py) checks the bundle,
web inventory and embedded source before uploading any missing files.
Local checks matched the sealed pair and draft metadata. Live uploads and
anonymous downloads remain pending. The owner must approve the protected
run after CI and independent review. If public verification fails, suspend
the bundle and keep source available. This change leaves licences, release
inputs and separate Pages approval unchanged.

### 2026-12-19 · Private Actions build and publication review

The owner requested a new capture in Actions. This supersedes the manual
handoff above. The [build](../../platform/rc6-build/capture.sh) uses a clean
Debian container without external networking for compilation and capture.
[Run 50506544803](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/50506544803)
rebuilt the same source archive and uploaded both files to a private draft.
Both downloads matched the GitHub digests. The snapshot, its descriptor and
the hosted profile binding changed. All other 1,218 inventory rows matched.

The [publisher](../../platform/rc6-publish/publisher.py) checks that run,
downloads the reviewed pair and verifies it before uploading to the original
release draft. It applies the [new notes](../../platform/rc6-publish/RELEASE.md)
when publishing. The owner must approve the exact candidate in GitHub after
CI and independent review. Public download checks and separate course
deployment remain pending. Keep source available if the binary is withdrawn.

Run 50506544803 ran once from the `feature/rc6-build` branch at commit
`dd7df4d` to test the capture. The publisher accepts only that run and its
two digests. Any later capture must run from protected `main` and wait for
the owner's approval in the `release` environment. A later capture produces
new hashes, which need a new review and new publisher pins.

## 2026-12-19 · Release on merge

The owner chose on 2026-12-19 to make the merge of a reviewed pull request
to `main` the only approval for a release. The
[release pipeline](../../platform/release/README.md) builds, checks,
publishes and verifies the pair after the push checks pass. It uses no
`release` environment approval, no workflow inputs and no copied hashes.
Nobody sees the exact file bytes before they are public. The owner
accepted this.

A release is now a change to `platform/release/manifest.json` and a notes
template. Licensing review, the independent review and any owner decision
must be complete in the pull request before the merge. The pipeline
still checks that the embedded source matches the standalone source,
that the bundle carries its notices and licence texts, that the lessons
match the course's reviewed `course.sha256` on the course's `main`, and
that the notes keep the trusted-code and secrets warnings and the
digests. If any definite check fails after publication, it withdraws the
bundle and keeps the source. If GitHub does not answer for a minute, it
fails and withdraws nothing.

Main is protected by a ruleset with no required approvals and only the
`preflight` check required. Tags have no protection. Anyone with write
access can therefore publish. The pipeline is mock-tested only. RC.6 and
earlier releases keep their own workflows and decisions.

A second independent review of 96f0bb2 found that a writer could publish
the tag during the build and have the real run accept that release. The
pipeline now attests both file digests with GitHub artifact attestations
before publication, from the publish job only. The build job runs course
code and cannot attest. A run that built a pair fails and changes nothing
if the tag or a published release already exists. A run that only verifies
an earlier release also checks its attestation, so a release published by
hand never passes. Consumers verify the attestation instead of looking for
a successful run. Cancellation, a download outage or no answer from GitHub
no longer withdraws the bundle. Its source was published in the same
change and stays beside it. The plan now checks the course home page rule
and that the course's shared harness commit is on `main` before the build.
This is still mock-tested only. The attestation step has not run against
GitHub. The independent licensing review for each release is unchanged.

A third independent review of 2571cc5 and an end-to-end simulation found
that shared could publish a pair that C Foundry refuses, and so burn a tag.
Before it attests, the publish job now runs C Foundry's own checks on the
pair. Every inventory row must be where C Foundry looks for it, as a
regular file with the listed digest. The guest notices page must be listed.
The shared source row must be in `source.tar` with its digest, and shared
Pages must serve it directly. `source.tar` must be a tar, and every path
must be in safe normal form. This matters for source access: C Foundry
deploys only while shared Pages serves the complete source that the bundle
lists. The [README](../../platform/release/README.md#contract-with-c-foundry)
now lists the contract in one place. Consumers verify the attestation with
the exact certificate identity of `release.yml` on `main`, not a prefix
match. A second run for the same commit now verifies the release an
earlier run published, instead of reporting an incident. A course home
page over 1 MiB is refused with a clear message. The entry above said a
release published by hand never passes. That was wrong for C Foundry. The
attestation binds the files to a commit on `main`, not to a release, so a
hand-published copy of attested files passes C Foundry's check. Only bytes
the pipeline built from `main` can be deployed. Two attested pairs can
exist for one commit if a run died after attesting. This is still
mock-tested only. The Pages check and the new verify command have not run
against GitHub. The owner's review of this change and the open branch
protection finding are pending. The independent licensing review for each
release is unchanged.

On 2026-12-19 a fourth independent review of 406c5c0 and a sandbox run on
GitHub led to these changes. A refused redirect or an unexpected status
on the public download no longer withdraws the bundle. It is retried and
then counts as no answer, so a new GitHub download host cannot use up a
tag. Only a complete download with the wrong bytes is definite. The
inventory must now list the licence texts, the added notices page, the
source supplement and `linux/release.mjs`, not only carry them in the
bundle. C Foundry requires the same rows, so a builder fault cannot leave
them off the deployed site. The tag must use ASCII digits without leading
zeros, as C Foundry's rule does. A re-check of a published release now
requires the notes that publish renders for the downloaded files, from
the template at the tagged commit, so the trusted-code and secrets
warnings cannot be dropped. The README now recommends "Re-run failed
jobs", which reuses the attested pair. "Re-run all jobs" before
publication builds and attests a second pair. An attestation check that
does not pass while verifying an earlier run's release is no longer
reported as an incident, because `gh` fails the same way during an
outage. The README now describes what the sandbox showed. Re-running
the checks run makes a building release run fail at stage, and the run
it starts publishes. Two quick pushes can skip one run. Cancelling a run
may not stop a publication. An unprotected `main` fails every run. The
sandbox used a synthetic bundle and substituted repository names. The
real build, the real pins and "Re-run failed jobs" have not run on
GitHub. The owner's review of this change is pending. The independent
licensing review for each release is unchanged.
On 2026-12-20 a fifth review found that a ruleset now blocks updating
and deleting `v*` tags, so the README now says that a stray tag uses up
its version and gives the build job's timeout instead of a build time.

On 2026-12-20 an independent automated review checked the notes and
manifest for v0.1.0-rc.7 against the course build at 5b98be0 and found
nothing blocking. It is the first release by the pipeline. The notes
keep the source download, the notices and relinking statement, both
warnings and the link for concerns and source requests. After the
review, the notes name where the base source and the supplement sit and
point to the supplement's README for rebuilding, relinking and replacing
components. They no longer say that OFFLINE.md describes rebuilding, and
they say that the release reports no new measurements. The manifest pins
no digests, because this is the first build of this pair. The guest
design is the one reviewed for RC.6. Two follow-ups remain open. The
decisions record still asks for a reviewed digest before distribution
and has no entry for releases by the pipeline. C Foundry's OFFLINE.md
still tells readers to check digests against a review record. The review
is automated and is not a legal opinion. Merging this change is the
owner's decision to publish.

On 2026-12-20 the owner asked to reword the invitation on the licensing
page. It said that anyone who received an earlier release could request
corresponding source. An independent automated review of the runtime
release contract had noted that this reads like an open-ended offer. The
page now says that source is offered as a download beside each release
and asks readers to report source they cannot find. The reporting route, the
rc.1 and rc.2 corrections and every source download are unchanged. The
owner also asked for the same change on the policy page and in the link
labels. They now say "report missing source". That covers the policy
page, the site's landing page and demo page, the README, the due
diligence page and the release notes example. Four places keep the old
words. The page for rc.1 and rc.2 recipients keeps them because that
correction was a specific commitment. The published RC.6 and RC.7 notes
and the rc.3 assembly script are records of what was released. An independent automated review of this
change found that no past release relied on the invitation or on a
written offer. It advised against a sentence saying that the page makes
no offer of source on request, because the rc.1 and rc.2 page and the
incident duties still stand. That sentence was removed.

On 2026-12-20 an independent automated review checked the notes and
manifest for v0.1.0-rc.8 against the course build at 2110b8b and found
nothing blocking. RC.8 fixes the clean snapshot option, which in RC.7
compared the compressed Content-Length with the supplement's size. The
lesson now checks the decoded size and the SHA-256 of the supplement. It
still refuses to start the snapshot when the supplement is missing, the
wrong size or the wrong digest. The rest of the notes match the reviewed
RC.7 notes, including the source download, the notices and relinking
statement and both warnings. The reporting link now reads "Report a
concern or missing source", as the owner asked on the same day. After
the review, the notes say that the fix has not yet run on the hosted
site. C Foundry's OFFLINE.md now points to the digests in the release
notes, which closes one RC.7 follow-up. The decisions record still asks
for a reviewed digest and has no entry for releases by the pipeline, and
the manifest again pins no digests. The review is automated and is not a
legal opinion. Merging this change is the owner's decision to publish.

## 2026-12-20 · Runtime release amendments

The owner made these decisions on 2026-12-20, in conversation, for the
[runtime release contract](../design/runtime-release-contract.md). They
are recorded in the [decisions](decisions.md#runtime-releases).

- A runtime's source is offered only as files on its GitHub release,
  with exact links, size and SHA-256 beside each hosted binary and each
  course launch control. No copy on the same site is required. The basis
  is the FSF FAQ on binaries and source on different sites, which the
  decisions record quotes.
- The owner answered the GPL-2.0 "same place" question for runtime
  releases alone, without a qualified opinion. No lawyer reviewed it. The
  FAQ is the FSF's view and other copyright holders may not share it.
  The earlier requirement for a qualified reviewer stays in the record
  with a dated note. The owner may seek an opinion later.
- No written offer under GPLv2 §3(b) or LGPL-2.1 §6(c) is made.
- Release source files are never deleted or replaced. This replaces the
  contract's earlier "at least three years". It is a practice. It adds
  no promise or offer beyond what the licences, the rc.1 and rc.2
  corrections and the rc.4 operator commitment already require.
- For runtime releases, merging a reviewed change to `release/hosted.json`
  or to a course's `runtime.json` also approves the matching Pages
  deploy. A deploy of a runtime's Pages site that only removes hosted
  versions never waits for approval. A deploy that removes source, or
  the rc.4 runtime or base source from shared Pages, is a retirement and
  is neither approved by a merge nor exempt. Other deploys, including
  the current shared site, keep the separate approval.
- Only current versions are to be hosted. A retired version's binary
  comes down first and its source stays. This replaces PR #36, closed
  without merging, which would have withdrawn bundle and source
  together. rc.8 supersedes rc.4, rc.6 and rc.7, there is no rc.5 and
  nothing has been retired.

The decisions record also gains an entry for releases by the release
pipeline. It closes the follow-up from the rc.7 and rc.8 reviews. No
digest is reviewed before publication. The attestation and the digests
in the release notes identify what was distributed.

This change updates `AGENTS.md`, the decisions record,
[source-distribution.md](source-distribution.md), the delivery policy in
[licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md)
and the contract. The delivery policy is rendered on Pages, so
`pages/SITE.sha256` records the new
`licence-compliance-and-remediation.html`. No release, download or
deployed site changed. The public policy page changes only when the
shared Pages site is next deployed, which still needs the owner's
separate approval.

An independent automated licensing review checked the first draft of
the contract at 31da8de. Its conditions were applied, except the written
offer it recommended as a fallback, which the owner declined, and its
three-year retention period, which the owner replaced with never
deleting release source. It rated release-only source as moderate risk
on the literal "same place" wording for the GPL-2.0-only kernel and the
LGPL-2.1 glibc and TinyCC, and low to moderate only with a written
offer. The owner accepted that risk. A second automated review checked
the revised contract and these amendments at 0c26ede on 2026-12-20 and
found nothing blocking. Its findings were applied in this change. They
scope the removal-only exemption, record suspensions, align the 24-hour
grace for transient failures with the delivery policy, narrow the "no
promise" wording, correct the written-offer reason for LGPL-2.1, and add
missing rows to the contract's starting licence list. Neither review is
a legal opinion.

The contract now states who distributes the runtime's files. It is the
project's working position, not a legal conclusion. Whether a third
party's page that causes a fetch has duties of its own stays an open
question for a qualified opinion.

Later on 2026-12-20 the owner decided the six points the second review
left open. They are recorded in the [decisions](decisions.md#release-source)
and the contract.

- A published release's source file may be removed only on the owner's
  recorded decision in an incident, under "Contain", with a corrected,
  separately named source file beside it and the binary suspended if it
  no longer corresponds.
- Never deleting source covers every published release. Shared and each
  runtime repository stay public and are never made private, deleted or
  transferred.
- Under the runtime release contract, merging a reviewed change to the
  protected `main` of a runtime or course repository approves the Pages
  deploy of that commit, lesson-only edits included, after its checks
  pass. This widens the first decision above. A deploy that removes
  source, or the rc.4 runtime or base source from shared Pages, and a
  deploy that restores a suspended version, are still not approved by a
  merge alone. Shared's own Pages site and legacy workflows keep the
  separate approval until its demo becomes a consumer.
- On retirement the offline bundle comes down with the hosted copy. The
  source stays.
- The rc.4 copy on shared Pages may come down later, only by the owner's
  recorded retirement decision, after no served binary depends on it.
  The rc.4 release file stays as the source. source-distribution.md has
  a dated note amending its earlier "both sources" commitment.

On 2026-12-20 the owner also decided the last open point. The rc.1 and
rc.2 page now says "report missing source or a concern", to match the
no written offer rule. The correction is unchanged: both release pages
keep the source files and the private contact for missing source.
Published release notes and the rc.3 assembler keep their old words.

## 2026-12-20 · Runtime release contract spike results

An automated agent ran tests 1 to 5 of section 7 of the
[runtime release contract](../design/runtime-release-contract.md) on
2026-12-20, in the public sandbox repositories
`snowch-labs/pipeline-sandbox-shared` and
`snowch-labs/pipeline-sandbox-course`. They are measurements, not a
legal opinion. The contract records the results in section 7. Nothing
was changed in this repository's releases, its Pages site or any course.

- Test 1, partly. The RC.7 runtime boots in cooperative mode from a
  sibling path with no shim. A service worker shim gives cross-origin
  isolation. Parallel mode did not start, because the RC.7 runtime has
  no parallel build and its kernel has SMP off.
- Test 2, pass with a deviation. The existing RC.7 capture was rebound
  by editing one string. The capture process for a runtime path is not
  yet proven.
- Test 3, pass with findings. Pages accepted 1.05 GB and 1.10 GB sites,
  so the project's own 1 GB check is the only guard. A deploy can
  report success before Pages serves the new files, and old and new
  content alternated for about three minutes once. A removed file was
  still served from cache on about one request in three for at least
  11 minutes after a removal-only deploy.
- Test 4, pass. An attestation made inside a reusable workflow names
  that workflow, so the attest step stays in the runtime's own
  `release.yml`.
- Test 5, partly. Every RC.7 source file downloaded anonymously with
  matching bytes. Immutable releases were not tested: the setting is off
  and the test could not change it.

The contract now says that a removal deploy starts at once but a
removed file may be served from cache for roughly 10 to 15 minutes, and
that checks after a deploy wait and retry before a verdict. The delivery
policy in
[licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md)
says the same. It is rendered on Pages, so `pages/SITE.sha256` changes
with it. The public page changes only when the shared Pages site is
next deployed, which still needs the owner's separate approval.

Still open:

- Test 6, the runtime offline archive, which does not exist yet.
- Whether immutable releases block asset deletion.
- Parallel mode, which needs a new runtime build and its own test.
- A real snapshot capture for a runtime path.

On 2026-12-20 the owner decided two points from these results, recorded
in section 9 of the contract: `runtime-linux-v0.2.0-rc.1` ships
cooperative mode only with no shim, and checks after a Pages deploy
retry for up to 15 minutes.

On 2026-12-20 an independent automated review checked the notes and
manifest for v0.1.0-rc.9 against the course build at 53fdf6f and found
nothing blocking. RC.9 adds two chapter pages with ten lessons and two
tasks. They run GCC on the unchanged RC.4 base guest and link the RC.4
base source, which the release's source archive carries. Original course
work is now under the MIT licence, so the sentence that course content
rights are unchanged was removed. Third-party terms and the shared
runtime are unchanged since RC.8. The notes keep the source download,
the notices and relinking statement, both warnings and the reporting
link. After the review, the notes say where the MIT text is in the
source supplement, say what the hosted check covers, note that chapter
links ending in a folder fail in the offline preview, and correct what
the home lesson shares with the chapter pages. The course's licensing
review had held the chapter pages until the owner recorded provenance.
That record exists, but no one independent has confirmed the owner's
rights. The manifest again pins no digests. The review is automated and
is not a legal opinion. Merging this change is the owner's decision to
publish.

## 2026-12-20 · Offline copies of a pinned runtime

The runtime release contract, the offline design and the header design
were amended to record the owner's decisions of 2026-12-20 on issue #46.
The runtime saves itself through its own service worker at its version
path, with a manifest of path, size and SHA-256 for every file, checked
on decoded bytes. A course starts the runtime through the runtime's
frame and never stores runtime files. The save panel carries the same
runtime and source links as a launch control, and the runtime's offline
archive, as ordinary download links, because a page cannot read release
assets. A course's worker saving the
runtime (option B) is not used. A course copying the runtime onto its
site (option D) is rejected. When the page is online and sees that a
saved version was withdrawn for a rights reason, it does not start the
saved copy and offers the update. Offline, the copy keeps working until
the next online visit, because the page cannot know. The runtime's
address is one setting. The contract adds, from the review on #46, that
Repair and Update never fetch a retired or suspended version. The owner
later named the setting and decided which version an update moves to
(below).

The contract also records the storage facts measured on 2026-12-20, the
owner's decisions from `runtime-linux` pull requests #2 and #3, the
TinyCC header as open with the owner's direction, and the contract gaps
from both pull requests as open questions. The session helper was added to the MIT row of the licence
table, as pull request #2 found.

An independent automated licensing review on #46 compared options A to
F before the decision. It found no new distribution in options B and C
on its reading and recommended C with the archive linked. That review
covered the options, not this amendment.

An independent automated licensing review of this amendment, at
8a877c7, found nothing that needs a design change and asked for five
wording fixes before merge. The save panel must carry the same source
directions as a launch control. The saved copy must serve its notices
and licence texts offline and say how to get the source. Lawyer
question 6 must name the incident exception to never deleting source
and ask whether the page may refuse a withdrawn copy. Three points the
owner did not decide must be marked open: the name `base`, which
version an update moves to, and the Repair and Update rule, which came
from the review on #46. The open list must take in the owner's
decisions on `runtime-linux` pull request #3. It also recommended
licence rows for the project's web files, wording that the block is the
project's page and not a restriction on the covered works, rules that
keep `status.json` dependable, and clearer labels for untested facts. It
is not a legal opinion. The five fixes and the seven recommendations
were applied in the same pull request, before merge.

Later on 2026-12-20 the owner decided the three points the amendment
had left open (issue #46). A saved version retired only because a newer
one exists keeps running, and the update is offered, not forced. An
update moves to the version the course pins. If a version withdrawn for
a rights reason is still pinned, the page says that no update is
available until the course is updated. The address setting is named
`runtime_url`, not the draft's `base`. Still open: what the page shows
for a version suspended, or retired for another reason, when the reason
is not rights.

Still open for a qualified opinion (contract section 9, question 6):
whether a copy kept in a learner's browser at the learner's request is
a further distribution, and whether it matters whose code makes it; if
so, whether the source links offered at the moment of saving are
enough; what the project owes holders of saved copies if source is
removed under the incident exception, when it can reach them only
through `status.json`; and whether the project's page may refuse to
start a saved copy withdrawn for a rights reason. Not tested: phones,
Safari persistence across restarts, slow links and many learners saving
at once from one network address.

## 2026-12-20 · Proposed source link placement

**Scope.** A proposed change to where a course page shows the runtime's
source links, and the rc.4 links under the downstream source rules. No
binary, source file, release, host or deployed page changed.

**Proposal.** The full links once per page in a "Source and licences"
block, a link to it beside the control that starts the runtime, and the
same links in the first-start introduction. A lesson's Build and run
needs no links. See [Source link placement](decisions.md#source-link-placement).

**Checks.** Read GPLv2 section 3, GPLv3 section 6(d) and LGPL-2.1
sections 4 and 6 from the Debian copies in `/usr/share/common-licenses`.
The FSF FAQ was read later the same day, at about 23:11 UTC, from
`www.gnu.org`: the GPLv2 FAQ and the current GPL FAQ, entries
SourceAndBinaryOnDifferentSites, AnonFTPAndSendSources,
DoesTheGPLAllowDownloadFee and HowCanIMakeSureEachDownloadGetsSource.
The quotations in the decisions and the contract match word for word,
except that each had dropped its final full stop. See
[Source link placement](decisions.md#source-link-placement). Searched
the guidance, rules, checks and templates for the earlier rule. No
check in this repository tests placement beside each control. The
release pipeline checks only the course home page.

**Risks.** The earlier rule was a condition of the owner's decision on
runtime releases. The automated review of the contract rated the
release-only route as moderate risk on the literal "same place" wording
for GPL-2.0-only and LGPL-2.1 components. Fewer links on the page do
not change the place, but it is a weaker reading of "next to".

**Pending.** The owner's approval and an independent licensing review.
Until both are recorded, the earlier rule stands.

## 2026-12-20 · Answers to the runtime contract's open points

**Scope.** The owner approved answers to the open points of the runtime
release contract (section 9, decisions 20 to 36) and to the open guidance
questions. They are recorded in the contract, the
[decisions](decisions.md#runtime-release-answers-of-2026-12-20) and the
guidance. No binary, source file, release or deployed page changed.

**Licensing effect.** Three source files per release, the snapshot's
source rows, licence rows for TinyCC's headers and helper library, the
RC.4 notices kept under a new path, hard links stored as copies, the
directions comment in every entry module, redirect handling in the
source checks, the 24-hour limit for a failing weekly check, no use of
immutable releases, and a source list beside the capture artifact.

**Pending.** The next independent licensing review of the runtime
checks each of these against the built files. The choice between a warm
and a normal capture is open. The host list for build tools does not yet
name the Debian snapshot archive given as a fallback.

## 2026-12-20 · Independent review of the proposed source link placement

**Scope.** A fresh automated licensing review, with no part in drafting
the change, checked pull request #51 at a535438. It read GPLv2 section
3, GPLv3 section 6 and LGPL-2.1 sections 4 and 6 from the Debian copies
in `/usr/share/common-licenses`, the contract's licence list and the
obligation registers, and the shell's editor, terminal and runner code.
It could not fetch the FSF FAQ, because the review environment could
not reach `www.gnu.org`. It relied on the FAQ wording already quoted in
the decisions and the contract, and could not check that wording against
the site. The FAQ was read afterwards and the wording checked (see the
next entry). It is not a legal opinion.

**Verdict.** Fix first. The placement meets the licence texts: one block
and one link per page, no link on each Build and run, and the
first-start links once per browser. GPLv2 section 3 and LGPL-2.1
sections 4 and 6 are the strictest terms that apply, and the same block
meets the others.

**Fixed in the same pull request, not yet rechecked.** The new rules
HC-35 to HC-38, RRC-10 and RRC-11 now say they apply in addition to the
earlier rule until approved (at 7a30d73; the interim wording was removed
at ef8ea2d when the owner decided). Following the header link never changes the
lesson or route, and the header design's verification and the planned
browser checks test it. A full-screen view that can start the guest
carries a short link (HC-38). The block sits outside anything a lesson
change hides. The header design marks the header link and the
first-start links as proposed. The decision 36 summary now says a
definite failure suspends at once. Interim notes were added to the
recorded condition, the save panel sentence and the contract's FAQ
table. The other wording fixes were applied.

**Waiting for the owner.** The placement itself. Whether to separate a
course page's links from the runtime's binary when the recorded
condition is reworded (contract section 9, open 3). Whether to upload
the supplement source beside the capture artifact (open 4). The review
also offered two optional margins, not adopted: a link in the lesson's
status line while the runtime downloads, and showing the first-start
links again when the pinned version changes.

## 2026-12-20 · Owner decision on source link placement

**Decision.** After the independent review above, with its fixes applied
at 7a30d73, the owner approved the source link placement. Each course
page carries the full links once, a link to them sits beside the
control that starts the runtime, the first-start introduction carries
them, and a full-screen view that can start the guest carries one short
link. This replaces "beside each launch control", also in the condition
of the runtime releases decision. The owner also decided that a course
page lacking its links is fixed or turned off for that course, and the
runtime's binary does not come down for every course. See
[Source link placement](decisions.md#source-link-placement) and contract
decisions 37 and 38.

**Same day, for the runtime.** The capture run uploads the supplement
source file as an artifact with the same retention, linked from the
capture artifact with the base source and the repository archive
(decision 39). The capture on `main` is warm while GCC is the default
(decision 40).

**FAQ read again.** At about 23:11 UTC the GPLv2 FAQ and the current GPL
FAQ were fetched from `www.gnu.org`. The entries read were
SourceAndBinaryOnDifferentSites, AnonFTPAndSendSources,
DoesTheGPLAllowDownloadFee, DistributeWithSourceOnInternet,
DistributingSourceIsInconvenient and
HowCanIMakeSureEachDownloadGetsSource. The two quotations the owner
relied on are exact. Each had dropped its final full stop, now restored
in the decisions and the contract. AnonFTPAndSendSources adds an ease
test: "equally easy to get to" (GPLv2 FAQ) and "just as easy to access as
the object code" (current FAQ). The rule keeps the block one step away
and never in a closed panel for that reason. No entry asks for a link
at each control. The FAQ does not settle whether a header link meets
"next to the binaries" for a control far down a long page. The review
judged that the page is the place.

**Pending.** The next independent licensing review of the runtime
checks decisions 20 to 40. Still open:
the Debian snapshot host for build-only tools (contract section 9).

## 2026-12-20 · Recheck of the source link placement fixes

**Scope.** The reviewer of the entry "Independent review of the proposed
source link placement" rechecked pull request #51 at ef8ea2d. It read
the FSF FAQ directly from `www.gnu.org` (the GPLv2 FAQ and the current
FAQ, entries SourceAndBinaryOnDifferentSites, AnonFTPAndSendSources,
HowCanIMakeSureEachDownloadGetsSource and DistributeWithSourceOnInternet)
and ran the conformance check (204 rules match). It is not a legal
opinion.

**Result.** Nothing blocking. Each finding of the review was applied
correctly. The FAQ quotations in the decisions and the contract are
exact. The conclusion stands: no FAQ entry asks for a link at each
control. The ease test ("equally easy to get to") compares how easy the
servers are to reach, and an anonymous release download one step from
the page meets it. A header that stays in view, or a link in the
lesson's status line while the runtime downloads, is optional margin,
not a requirement. The reworded condition matches the owner's decision,
and decisions 37 to 40 agree across the contract, the decisions, this
history and the rules. Wording fixes were applied: the contract's FAQ
table names the full-screen link; the "recheck is to follow" notes
were replaced.

**Offered to the owner.** A time limit for fixing or turning off a
course page that lacks its links; the same per-course scope for rc.4
course pages; stating that the warm capture's throwaway build uses a
runtime file, never a course file. The owner adopted all three the same
day (next entry).

**For the runtime.** The capture run should put its source list in the
snapshot artifact, as decision 39 says, or the contract should name the
run summary. It should upload the supplement source before the snapshot.
Recorded as open 2 in the contract, section 9.

## 2026-12-20 · Owner decision on the recheck's optional points

**Decision.** The owner adopted the three optional points of the
recheck above. A course page that lacks its source block or link is
fixed, or its launch turned off, within 24 hours of the gap being found,
the same limit as for a transient failure in decision 36. At 24 hours
an unfixed page has its course's launch turned off until it is fixed
(contract decision 41). rc.4 course pages have the same per-course scope
as decision 38 (decision 42). The warm capture's throwaway build
compiles a file from the runtime repository, never a course file
(decision 43).

**Licensing effect.** During the 24 hours a course page may lack its
links while its course still starts the runtime. The runtime's notices
page, its source files and the first-start links are not affected. The
next independent licensing review of the runtime checks decision 43
against the capture.

**Still open.** The Debian snapshot host for build-only tools, and where
the capture run puts its source list (contract section 9, open 1 and 2).

## 2026-12-21 · v0.1.0-rc.10 release notes

On 2026-12-20 an independent automated review checked the notes and
manifest for v0.1.0-rc.10 at shared 049fea8, against C Foundry c2a8e03.
Its verdict was fix first. The release build would have failed. The home
lesson's clean snapshot checkbox had moved into a closed "Compiler
choice" section, and the course's `check.cjs` and its live
`release-browser.cjs` ticked it without opening that section. The
course's CI had only syntax-checked those scripts. The review also asked
for wording fixes: what RC.9's preview opened, how a failed start shows
on the home lesson, the Reset sentence, and where the source links sit.
It read the links' place after each Output as a question of the
project's own placement rule, not a licence breach. It found the licence
files and third-party terms unchanged at c2a8e03, every path the notes
cite present in the source supplement, and nothing retired by this
release. It noted that `OFFLINE.md` named the MIT text at a path found
only in the offline bundle.

The release was then held for C Foundry #12, and #51 changed the
placement rule. C Foundry #12 makes the course one document with the
shared app header, keeps one Linux across pages, and puts one "Source
and licences" block in each page's footer. It fixes both scripts and
`OFFLINE.md`, and adds a CI job that runs both scripts with the course's
pages laid over the published RC.9 offline bundle. It copies 13 shared
shell files unchanged, under MIT. One of them embeds Material Symbols
icons, © Google, under the Apache License 2.0, and the Apache text ships
beside it. On 2026-12-21 the same reviewer rechecked shared a61e4e3,
paired with C Foundry 32854cb. Both scripts passed on a local run over
the RC.9 bundle, and every other step of the release build was traced
against the new pages. The supplement carries the new site files, the
Apache text and `shell.sha256`. The course meets the placement rule on
`main`. This release's own source links appear only once the home lesson
has loaded them, which is the only page that can start this release's
guest. Those links show no size or SHA-256. The recheck read this as
short of the project's own wording, not a licence breach, and left it to
the owner. The recheck found nothing blocking. It asked for three
wording fixes: drop the timings taken on one machine, note the missing
digests, and say that the new course check used RC.9's runtime and
source. The three wording fixes were applied before merge. The manifest
pins no digests. Nothing is retired by this release. The reviews are
automated and are not a legal opinion. Merging is the owner's decision
to publish.

## 2026-12-21 · Owner decision on GCC start-up code in the supplement

**Decision.** GCC 14 links the supplement's static TinyCC compiler and
session helper with musl. Two of GCC's start-up objects, `crtbeginS.o`
and `crtendS.o`, are linked into each. On 2026-12-21 the owner decided
that for these two objects the project relies on the GCC Runtime
Library Exception, version 3.1, and does not ship GCC's source. This is
contract decision 44. It amends decision 26, which said every input
whose code ends up in a shipped file is in a release source file.

**What was built.** The runtime repository's supplement carries
`GCC-RUNTIME-NOTICE.txt` and `GCC-exception-3.1.txt`, the exception's
text from the GCC 14.2.0 source. The notice names the toolchain
(gcc-14 and libgcc-14-dev 14.2.0-19, binutils 2.44-3, musl 1.2.3), the
two objects with their SHA-256, and what they add: about 185 bytes of
code and a few bytes of data. It quotes sections 0 and 1 of the
exception and gives the Debian and GNU addresses of that GCC source.
The build relinks both programs with a link map, checks the results are
the shipped bytes, and runs `linkcheck.py` on the maps. It fails if any
other GCC file, any member of a GCC archive or any other file under
`/usr/` is linked in.

**Licensing effect.** The contract's build inputs text and its licence
table now name the exception. The base guest's GCC, binutils and GCC
runtime code are unchanged: they are conveyed under ordinary GPLv3 with
their source in the base source file. Whether the exception applies
rests on eligibility: TinyCC, the session helper and musl were compiled
by GCC alone. The next independent licensing review of the runtime
checks the notice and the link check against the built programs. This
is a careful reading, not legal advice.

## 2026-12-21 · Owner decision on the RC.10 source links

**Decision.** v0.1.0-rc.10 was published on 2026-12-21 at 05:45 UTC.
Its own three source links, to the course source, the source supplement
and the release page, show no size or SHA-256. A chapter page shows
them only once the home lesson has loaded in the same window. The
recheck of the release notes above left this to the owner. On
2026-12-21 the owner accepted it for RC.10 only, because the release
page lists both release files with their SHA-256. The fix is tracked
for the next release: the three links visible on every page, with sizes
and SHA-256.

**Licensing effect.** None found. The recheck read the gap as short of
the project's own placement rule, not a licence breach. The RC.4 source
files keep their sizes and SHA-256 on every page. The home lesson, the
only page that can start this release's guest, shows the three links.
The placement rule does not change. The review was automated and is
not a legal opinion.

## 2026-12-21 · Capture artifact retention as built

**Correction.** Decision 34 of the contract keeps the capture artifact
for 90 days, and decision 39 gave the supplement source artifact the
same retention. GitHub keeps an artifact for at most 90 days. As built,
a capture run on `main` keeps the snapshot artifact 89 days and the
supplement source artifact 90 days, so the source always outlives the
snapshot. The run uploads the supplement source first, and the snapshot
only if every later step passes. The source list is `digest.sources` in
the capture report, `capture.json`, inside the snapshot artifact, and
the run checks that each link answers. The contract, the decisions and
open question 10 now say so. This settles the recheck's note on where
the list sits and the order of uploads, which the contract had listed
as open 2.

**Licensing effect.** None beyond the correction. A snapshot artifact
is never downloadable without its source artifact.

## 2026-12-21 · Owner decision on the Debian snapshot host

**Decision.** Decision 26 of the contract named the Debian snapshot
archive as the fallback address for build-only tools, but the host list
in decision 24 did not include it. That was open 1 in section 9. On
2026-12-21 the owner added `snapshot.debian.org` to the host list as a
fallback behind `deb.debian.org` (decision 45). A build tries the
normal mirror first. Every Debian input is still checked by its pinned
SHA-256, whichever host served it. No point in section 9 now waits for
the owner.

**Licensing effect.** None found. The decision changes where a build
may fetch an input, not what ships. An input whose code ships is still
in a release source file (decision 26), and the pinned SHA-256 ties the
bytes to the reviewed input. The shared release build in
`platform/release/build.sh` still fetches from `deb.debian.org` only.
The independent recheck of v0.1.0-rc.11 below read the decision and
found that the text says what it changes and what it does not.

## 2026-12-21 · Course fix for the RC.10 source links

**Change.** C Foundry `c1f8d4e` fixes the gap the owner accepted for
RC.10 only (above). When the course deploys a release from that
revision, it writes the release's three source links, with sizes and
SHA-256, into the home lesson and both chapter pages as static HTML.
v0.1.0-rc.11 pairs that revision. The offline bundle's own pages are
built before the release files exist and do not change. There the
links still show only on the home lesson, after its release check, and
without sizes or SHA-256. Closing that needs a change to the shared
release build. The RC.10 acceptance does not cover it. The owner
accepted it for RC.11 only (below).

**Licensing effect.** None found. The independent recheck of
v0.1.0-rc.11 below read the offline gap as short of the project's own
placement rule, not a licence breach.

## 2026-12-21 · v0.1.0-rc.11 release notes

On 2026-12-21 an independent automated recheck read shared 0c5fa17,
paired with C Foundry c1f8d4e. Its verdict was nothing blocking. On the
course site, the deployment writes this release's three source links,
with sizes and SHA-256 taken from checked values, into the home lesson
and both chapter pages. It found that these meet the placement rule on
every page. It found the notes, decision 45 and the RC.10 close-out
accurate. It asked for one fix: the two entries above said that no
independent review had happened. They now cite this recheck. It made
two optional wording points for the notes: say that the links are on
each page of the course site, and say that the bundle carries the
complete paired source as source.tar. Both were applied. It ran the
course's release-candidate test locally over the published RC.9 bundle,
and it passed. It did not see a real deployment of RC.11, its capture
or source build, or the hosted check. It left the offline bundle's own
pages to the owner (below). It also found that C Foundry's Manuals
keyboard test fails on some runs on `main`. That test is in code this
release does not change, and it does not gate the release. The manifest
pins no digests. Nothing is retired by this release. The review is
automated and is not a legal opinion. Merging is the owner's decision
to publish.

## 2026-12-21 · Owner decision on the RC.11 offline bundle pages

**Decision.** In v0.1.0-rc.11 the offline bundle's own pages are built
before the release files exist. There the release's three source links
show only on the home lesson, after its release check, and without
sizes or SHA-256. The recheck above left this to the owner. On
2026-12-21 the owner accepted it for RC.11 only. The bundle carries the
complete paired source as `source.tar`, the same bytes as the
standalone source file. The course's deployment checks that the two
match, and `OFFLINE.md` tells the reader to extract it. The fix is
tracked: the offline pages will point at the bundle's own source files,
which the build can name without knowing their digests.

**Licensing effect.** None found. The recheck read the gap as short of
the project's own placement rule, not a licence breach, because whoever
has the bundle already has the source in the same archive. The hosted
pages meet the rule. The placement rule does not change. The review was
automated and is not a legal opinion.

## 2026-12-21 · First RC.11 release run failed in build

**What happened.** The first attempt of the release run for v0.1.0-rc.11
(run 50771980115, on 3b9dc89) failed in its build job at 09:40 UTC. The
course build downloads the rc.4 source file from this repository's
Pages site to check it. That download failed with curl exit code 56, a
failure while receiving data. A Pages deploy of the same commit had
started at 09:38 UTC, about two minutes earlier. The failed attempt
published nothing: the publish job was skipped. "Re-run failed jobs"
passed, and the release was published at 10:10 UTC. C Foundry then
deployed it and its hosted check passed.

**Gap.** The download is in the course's own `build.py` (`check_pages`),
which shared runs from the course checkout. It uses `curl` with
`--retry 2`, which retries only the errors curl treats as transient. The
log does not show whether it retried. A Pages deploy of the same commit
can overlap the build, so the download needs to wait out a deploy or
retry more errors. That fix belongs in the course repository and is not
made here.

**Licensing effect.** None. Nothing was published by the failed attempt,
and the source stayed available throughout.

## 2026-12-21 · Offline bundle pages in v0.1.0-rc.12

**Status.** Accepted by the owner for RC.12 only, on 2026-12-21.

**Finding.** v0.1.0-rc.12 pairs C Foundry `8adcfda`, which has one page
per lesson: 16 pages in place of three. The shared build ships them
unchanged, as it did for RC.11. A local browser check laid the pages of
`8adcfda` over the published RC.9 offline bundle, without the
deployment step. The release's three source links showed on the home
lesson once its release check ran, and stayed shown on pages opened
from it in the same window. A page loaded on its own, or reloaded,
showed none. With scripts off, no page showed them. No page showed a
size or SHA-256. The same check on `c1f8d4e` gave the same result. So
RC.11's pages also showed the links on pages opened from the home
lesson, which its record does not say. They showed on more pages than
that record says, not fewer.

**Decision.** The owner's acceptances covered RC.10 and RC.11 only. On
2026-12-21 the owner accepted the gap for RC.12 only, with the behaviour
above. The reason is the same as for RC.11. The bundle carries the
complete paired source as `source.tar`, the same bytes as the
standalone source file. The course's deployment checks that the two
match, and `OFFLINE.md` tells the reader to extract it. The fix is the
next piece of work after RC.12, before the course moves to a new
runtime: offline pages that point at the bundle's own source files.

**Licensing effect.** None found. As the RC.11 recheck read the same
gap, it is short of the project's own placement rule, not a licence
breach, because whoever has the bundle already has the source in the
same archive. The placement rule does not change. An independent
licensing recheck of RC.12 before its pull request repeated the browser
check and found the behaviour above. It agreed that the gap is short of
the placement rule, not a licence breach. This is a careful reading,
not legal advice.

## 2026-12-21 · v0.1.0-rc.12 release notes

On 2026-12-21 an independent automated recheck read shared c97d740,
paired with C Foundry 8adcfda, before the pull request. Its verdict was
nothing blocking. It found the notes accurate, and the runtime
unchanged since RC.11. On the course site, the deployment writes this
release's three source links, with sizes and SHA-256 taken from checked
values, into all 16 pages. The recheck kept the filled pages from a
local run of the course's release-candidate test over the published
RC.9 bundle. Each page has one visible static block, every relative
link resolves, and the 16 footers match, so a page change keeps the
block. At widths from 320 to 1280 pixels the block and every link and
digest stayed visible. It repeated the browser check of the offline
bundle's own pages and found the behaviour recorded above. It found
nothing new that needs a notice: no new fonts, icons, images or
third-party code, and the 13 new pages are in the source supplement. It
made two optional wording points: cite this recheck in the entry above,
and say where the supplement link resolves offline. Both were applied.
It did not see this release's capture, source files or digests, a real
phone or tablet, or another browser. The manifest pins no digests.
Nothing is retired by this release. The review is automated and is not
a legal opinion. Merging is the owner's decision to publish.

## 2026-12-21 · v0.1.0-rc.12 published

The pull request for v0.1.0-rc.12 was merged as 741b588. The release
run (50797405796) passed on its first attempt and published the release
at about 12:19 UTC. C Foundry then deployed it from course revision
8adcfda at about 12:25 UTC, and its hosted check passed. The manifest
is set back to `null` in a later pull request. The manifest pinned no
digests. Nothing was retired by this release.

## 2026-12-21 · Proposed amendment: keep as you go

**Decision.** The owner decided that a course pinning a runtime starts
at once with no prompt, and that the runtime keeps each file a lesson
fetches, checked against its SHA-256. After the first successful build
the course offers the rest for offline use. The answer is remembered in
settings, with what is saved and a way to remove it. The owner also
decided that the offer is not shown again after "Not now", that a
version change offers the update once, that a learner may turn keeping
off, that kept files carry the notices page, `terms.html` and the
licence texts, and that the save is split into sets with an add-on
guard. This is contract decision 46. It amends save rule 1, which said
nothing is saved except on the learner's explicit request.

**Licensing position as drafted.** Keeping stores only files the
runtime site already served to that browser, plus the offline manifest
and the notices of save rule 9. Every other download for offline use
needs the learner's yes. Source files and the offline archive stay
plain links beside every control that saves, and each offer carries a
"Source and licences" link. The core set holds every notice and licence
row.

**Pending, as first drafted.** A licensing recheck of the amendment, and
the owner's approval of the wording.

## 2026-12-21 · Owner choices and licensing recheck of keep as you go

**Owner choices.** The owner accepted three choices in the draft:
keeping may fetch the notices page, the terms and the licence texts, as
the one extra download it makes; the offer reads "Save this course for
offline use? About N MB more.", with N worked out from what is missing;
and Remove also removes the runtime version's kept and saved files,
after a warning that other courses will download them again.

**Recheck.** An independent licensing recheck read the draft at
08d3162. Its verdict was fix first. It found the basis sound: keeping
is not a new act of conveying, because it enables no other party to
receive a copy, and the conditions for the copy are the ones already
met for a saved copy, if the kept copy carries its notices. Splitting
the save into sets does not affect equivalent access to the source,
because the place and the source offered there do not change. It asked
for five fixes:

- Rule 9 should keep every `notice` and `licence` row, with the offline
  manifest, first and checked, and keep nothing more if one fails. The
  per-package notice files hold most copyright statements, and the
  notices page links to them. The draft also wrongly said that rule 9's
  files were the only ones keeping fetches beyond a start, leaving out
  the manifest.
- Decisions 5 and 20 must apply to a kept copy, so that a version
  withdrawn for a rights reason cannot start from kept files.
- Rule 1 must say that no start or fetch is made only to keep files.
- Every offer to save, add-on offers included, carries the "Source and
  licences" link.
- "Ready" reads more clearly as "Kept files alone never make a copy
  ready".

All five were applied in the same pull request. The recheck is a
careful reading, not legal advice.

**Owner decision on rule 9.** The owner chose every notice and licence
file, the recheck's recommended set: about 6.7 MB in 256 files, plus
the 185 KB manifest, for the current version before compression. This
replaces the earlier answer of the notices page, the terms and the
licence texts.

**Confirmation review.** A second review of the final wording asked for
three fixes. The published offline manifest has no `kind` field, so
rule 9 could not find the notice and licence rows; the manifest's row
in the file table now says each row carries its `kind`, and that the
first runtime version that keeps files adds it. Step 2 of the offline
design now names the manifest and the notice and licence files as the
only extra download. The size is now about 6.7 MB in 256 files, plus
the 185 KB manifest. All three were applied in the same pull request.

**Pending.** The owner's approval of the final wording in its pull
request.

## 2026-12-21 · Owner decision on a collapsed source block

**Decision.** The owner decided that the "Source and licences" block on
a course page becomes one line, closed by default, that opens to the
full links without scripts. Its content stays complete and stays in the
offline copy. The two warnings move out of the block, beside the
lesson's Build and run, in the course release that collapses the block.
The `details` wraps the block from outside, so
an element that a course build fills inside it does not change. See
[collapsed source block](decisions.md#collapsed-source-block) and
contract decision 47.

**Licensing effect.** Not yet reviewed. The decision gives up a margin
that the basis of source link placement relied on: the block "never in
a closed panel". It needs a licensing recheck before it applies, with
three questions: whether a closed disclosure is clear directions next
to the object code, whether the course's own MIT and Apache notices are
still met, and whether any earlier decision needs the open block. Until
the recheck, the block stays open.

## 2026-12-21 · Proposed licence text exception

**Proposal.** The course check refuses any course file whose SHA-256
matches a row of a runtime inventory. A course's own MIT `LICENSE.txt`
has the same bytes as the runtime's `LICENSE` row, of kind `licence`, so
the rule as written refuses it. The proposal allows a match on a
`licence` row when the course ships the file as a licence text, its own
or one for third-party code the course site serves. The check prints
each such match. Any other match fails, `notice` rows included. See
contract decision 48.

**Licensing effect.** Not yet reviewed. A licence text is not code, and
the licences ask that it travel with the work it covers. The proposal
waits for the owner's approval and a licensing recheck (contract
section 9, question 8).

## 2026-12-21 · Licensing recheck of the collapsed source block

**Verdict: fix first.** A fresh automated review checked decisions 47
and 48. It found that a closed block meets the licence texts on one
condition: the header link opens the block whenever scripts run. The
runtime needs scripts to start, so anyone who receives it has scripts
on, and the exact links stay one step from the control that starts it.
The course's own MIT and Apache notices may stay outside the block or
move inside. It confirmed that C Foundry's `LICENSE.txt` has the same
SHA-256 as the runtime's `LICENSE` row, kind `licence`, and found
decision 48 safe.

It asked for three wording fixes, all applied in the same pull request:

- Source link placement's basis named "never in a closed panel" as a
  condition of the ease test, so its amendment note, the collapsed
  block's basis and contract decision 47 now say what changes and why
  the test still holds.
- The header link and each full-screen view's short link open the
  block, by a small script where the browser does not, in every place
  the rule appears.
- A block that the header link does not open, with scripts on, counts
  as a missing link (decision 38).

Its optional wording for decision 48 was taken: the check prints the
course path and the row, and a person confirms the file is served as a
licence text. The course release that collapses the block is approved
only once its check refuses the warnings inside any `details` and a
block inside another closed panel. The review is not a legal opinion.

## 2026-12-21 · Owner decision on the course's source file check

**Decision.** On a pull request, the course checks that each source
file is reachable anonymously and has the listed size, from a HEAD
request or a one-byte range request. Before every deploy and weekly it
downloads each one in full with the listed bytes. This is contract
decision 49, the owner's answer to migration question 4.

**Licensing effect.** The accepted risk is that a source file with the
right size but wrong bytes passes a pull request. It is caught before
the next deploy or by the weekly run, so no deploy relies on a size
check alone. This was added after the licensing recheck of decisions 47
and 48. A second licensing recheck on 2026-12-21, of the rebased pull
request, found that it does not weaken equivalent access or the
withdrawal rules, and that the accepted risk is stated accurately. It
asked for one fix: a course deploy puts out pages that start the
runtime, not binaries, so decision 49 now says that no such page goes
out unless every source file was downloaded in full with the listed
bytes. The review is not a legal opinion.

## 2026-12-22 · Decisions 47 and 48 recorded as settled, decision 50 added

**What changed.** Records only. The contract no longer says that decision
47 waits for its recheck or that decision 48 waits for the owner. The
recheck of 2026-12-21 passed both. The owner confirmed decision 48, the
licence text exception, on 2026-12-22. RRC-18 no longer reads as
proposed. Decision 50 records that the runtime in this repository is
frozen and when its hosted copies come down. It also records that the
owner confirmed the switched course on a tablet and a phone on
2026-12-22.

**Licensing effect.** None for decisions 47 and 48: no rule changed, and
the first course built on them was reviewed with both in force.
Decision 50 takes nothing down by itself. A licensing check and the
list of what comes down are owed before any hosted copy is removed.

**Checks.** Conformance tests and the source check pass. No licensing
review was run for this entry. It is not a legal opinion.

## 2026-12-22 · Retirement of shared rc.6 to rc.12 prepared

**What changed.** Records only. No file has been removed. The [decisions](decisions.md#retirement-of-rc6-to-rc12)
first listed four files that come down: the `c-foundry-offline.tar` files on
shared `v0.1.0-rc.6`, `v0.1.0-rc.7`, `v0.1.0-rc.8` and `v0.1.0-rc.12`,
4,387,921,920 bytes in all. Three more were added the same day (below).
The release source files, everything of rc.4, and the rc.1 and rc.2 corrections stay.

**Why now.** The C Foundry course went live on `runtime-linux-v0.2.0-rc.1`
on 2026-12-22, and the owner confirmed it on a tablet and a phone. The
owner accepted that this ends the way back to the old site.

**Findings.**

- The plan of 2026-12-21 took source down with the binaries. That
  conflicts with the retirement policy, contract section 4 and
  `AGENTS.md`. Decision 50 now says that the bundles come down and the
  release source stays. The owner confirmed this on 2026-12-22.
- The published notes of rc.6 and rc.7 invite people to "request source",
  with no time limit. While the source files stay public, the project
  can meet such a request.
- `runtime-linux` downloads `c-foundry-source.tar` from rc.7 when it
  builds its base. Removing that file would stop its builds.
- rc.9, rc.10 and rc.11 are superseded but were not named in decision 50.
  See "Added the same day" below.
- No workflow here runs the weekly check of the served rc.4 source that
  the delivery policy asks for. C Foundry's scheduled release check
  covered that source only while a shared release was live there.

**Checks.** Release files, sizes and digests were read from the release
API on 2026-12-22. The four source files were downloaded in full without
signing in, and each matched its size and SHA-256. References to these
releases were searched on the main branches of the project's runtime,
course and sandbox repositories. The public Pages sites could not be
opened from the working session.

**Licensing review.** An independent automated review read this change at
abde4e0 on 2026-12-22. Its result: safe to proceed after four text fixes,
and nothing in the takedown itself calls for a hold. It downloaded the
source files and the bundles of rc.6 to rc.12. Each matched its published
digest, and the source inside each bundle was byte-identical to the
separate file. It could not open the live Pages sites and did not check
attestation signatures. The four fixes were applied in the same pull
request: correct decision 50 on source, make the retired line on each
release a required step, check the source files just before the removal,
and record the review here. The recheck below read the fixed text. The
review is not a legal opinion.

**Added the same day.** The owner decided that the offline bundles of
`v0.1.0-rc.9`, `v0.1.0-rc.10` and `v0.1.0-rc.11` come down in the same
step, 3,291,688,960 bytes, with their source kept. That makes seven
bundles, 7,679,610,880 bytes. The licensing review had recommended this
and had checked those files. The recheck below read the added text.

- All seven source files were downloaded in full without signing in on
  2026-12-22. Each matched its size and SHA-256.
- The main branches of the project's shared, runtime, course and sandbox
  repositories were searched again. No workflow there downloads the
  three added bundles.
- The design spike C Foundry #17, closed without merging on 2026-12-22,
  also downloaded the rc.9 bundle. Its checks would fail if someone ran
  them again.

**Licensing recheck.** An automated recheck read this change at 05cf807
on 2026-12-22. Its result: safe to proceed, with three text corrections.
They are a link split by a line break, C Foundry #17 still described as
open, and text that said the reviewer had not read the fixes. All three
were made in the same pull request. The recheck asked for no further
licensing review if nothing else changes. It confirmed the four earlier
fixes, all seven bundle sizes and digests, and the owner's steps. It
downloaded all seven source files without signing in. Each matched, and
each holds `OFFLINE.md`. It did not check the live Pages sites,
attestation signatures or use outside the project. It is not a legal
opinion.

**Pending.** The owner removes the files by hand after the merge.

## 2026-12-22 · Shared shell: keeping and saving runtime files on the learner's device

**What changed.** The shared shell's App status section and lesson
offers now work with a runtime that keeps files as the learner goes
(contract decision 46). This changes how runtime files are kept on a
learner's device, and the consent wording that decision 46 relied on:

- Each offer, row and button states what the click downloads, core
  files still missing included. A click that would download more than
  the page showed sends nothing.
- An interrupted save resumes only for the sets, and no more than the
  size, the learner agreed to.
- Sizes are shown, and compared before a save, to the nearest 10 MB. A
  growth too small to change the rounded figure does not stop the save.
- An offer the learner does not answer shows again after a later
  successful build. Not now hides it for good.
- The offer to update to a new runtime version also repeats until the
  learner answers. This changes decision 46, which said "once". The
  owner accepted the change on 2026-12-22 (contract save rule 13).
- Files kept from visits are called kept, never saved. Other versions'
  files are listed as files other courses on this site may use.
- The save panel puts the source files under "Complete corresponding
  source for exactly this version", as the contract's section 5 words
  it. Every offer keeps its "Source and licences" link.

**Licensing effect.** Not yet reviewed. No runtime version, source link
or licence text changes. An independent licensing review of this version
is required before the first release that carries it. The checks below
were not licensing reviews. This entry is not a legal opinion.

**Checks.** Unit and browser tests cover the sizes, the resume, the
wording and the source files in the panel. The same code ran against
the published files of runtime-linux v0.2.0-rc.1 and v0.2.0-rc.2 on a
local server. An independent review of the first version found the size,
resume and wording faults that this version fixes. An independent
recheck on 2026-12-22 found no fault left that had to be fixed.

**Not tested.** Firefox, Safari, a real phone, a screen reader, the live
Pages site, and a real course using the new offers.

## 2026-12-22 · Offline bundles of shared rc.6 to rc.12 removed

**What changed.** The owner removed `c-foundry-offline.tar` from the
seven shared releases `v0.1.0-rc.6` to `v0.1.0-rc.12`, 7,679,610,880
bytes, and marked each one retired. The
[decisions](decisions.md#retirement-of-rc6-to-rc12) hold the dates, sizes
and digests. This completes the entry "Retirement of shared rc.6 to rc.12
prepared" above.

**Checked before.** At 10:57 UTC each release's `c-foundry-source.tar`
downloaded in full without signing in, and its SHA-256 matched the
release notes. The owner's script checked the source again before it
removed each bundle, and removed a bundle only at the expected size.

**Checked after.** At 11:15 UTC each bundle link answered 404. Each source
link answered with the right size, and GitHub listed the same SHA-256 as
before. Each release listed only its source file, and its notes began
with the retired line. The source files were not downloaded in full again
after the removal.

**What continues.** The seven source files, the tags and the release
notes stay. rc.4 is not retired: its release files, and its runtime and
source on shared Pages, stay. The weekly check of the served rc.4 source
is still required. No workflow ran it on 2026-12-22, so it is still to be
set up.

**Licensing effect.** This carries out the retirement that the review and
recheck of 2026-12-22 found safe to proceed. No licensing review was run
for this entry. It is not a legal opinion.

## 2026-12-22 · Shared shell: source links in the first-start introduction become one closed line

**What changed.** The dialog "Code runs on your device" can now carry the
links of the page's "Source and licences" block in one line that is closed
by default. The owner decided this on 2026-12-22, with the same reasoning
as the collapsed block on lesson pages
([collapsed source block](decisions.md#collapsed-source-block), contract
decision 47 as amended). The shell builds the line when a course turns the
option on. Until now a course built an open list itself.

- The line is a `details` element. Its summary reads "Source and licences",
  is always visible in the dialog and is not inside another closed panel.
- Every link of the block is in the page while the line is closed. The
  addresses are copied unchanged.
- A file link reads as a plain label with the file name after it, when the
  course gives a label. The shell makes up no label.
- If the page has no source links, the runner does not mount, so nothing
  starts without them.
- The header is one row on phones. The "Source and licences" link beside
  Code runner keeps its visible text at every width from 320 px.
- With large text on a phone, or on a low screen, the line starts below the
  fold of the dialog, after the text. An independent technical review on
  2026-12-22 found that fixed buttons covered the runner's status there, so
  the buttons and this line now scroll when they do not fit.

**Licensing effect.** One margin is given up. At the first download the
exact links were on screen. Now the dialog names the source and is one step
from them. The header link beside the control that starts the runtime does
not change. Nor does the block on the same page, with its sizes and SHA-256
values. The basis of decision 47 rests on those two. No binary, source
file, notice or address changes. No learner sees this until a course pins
this version of the shell.

**Checks.** Browser tests in Chromium check that the line is closed at
first, that its summary is in view at 390 by 844 and 320 by 568 px, that it
is in no other closed or hidden element, that it opens by keyboard, that a
screen reader is told it is collapsed, and that its links match the block's
while it is closed. They check the header link's text and size at ten
widths from 320 to 1280 px. The conformance and source checks pass.

**Not tested.** Firefox, Safari, a real phone or tablet, a real screen
reader, and a published course.

**Pending.** A licensing review of this change is requested before the
first course release that carries it. It has not been done. The question
for it is in the contract, section 9, question 7.

## 2026-12-22 · Linux demo moved to a pinned runtime, prepared

**What changed.** The demo page on shared Pages starts
`runtime-linux-v0.2.0-rc.2` from that runtime's own Pages site, under the
runtime release contract. It no longer loads the shared `v0.1.0-rc.4`
runtime. This site gains no runtime file. See the
[decision and the two steps](decisions.md#linux-demo-on-a-pinned-runtime).

- The demo page carries the contract's source block for exactly that
  version, the header link, the two warnings, and the links in the
  first-start introduction, the runner panel, App status and both
  full-screen views.
- The page now ships the shared shell's header icons, Material Symbols
  under Apache-2.0, with their licence file.
- The introduction shows those links in one closed line, as the shared
  shell now builds it (entry above). This page would be the first public
  one to carry that shell. The review below covers it.
- The acknowledgements the page carried for rc.4 stay. The rc.2 notices
  hold the same ones.
- A new workflow runs the contract's course checks on pull requests,
  weekly and before each deploy.

**What stays.** The rc.4 runtime, notices, licence texts and compressed
source are still built into this site and linked. The rc.4 release files
stay. The weekly check of the served rc.4 source is still required, and
no workflow runs it.

**Checks.** The browser test ran the built page with the published files
of runtime-linux v0.2.0-rc.2, each checked against the release's
inventory, at their real addresses on a local server. The release's
source files answered without signing in at the listed sizes. The
attestation is checked by the workflow, not in the working session.

**Not checked.** The live Pages sites could not be opened from the working
session. Firefox, Safari, a real phone and a screen reader were not
tried. runtime-linux v0.2.0-rc.2 has not been confirmed on the owner's devices.

**Licensing review.** An independent automated licensing review of
2026-12-22 read this change at commit `3849026`
([review](https://github.com/snowch-labs/course-and-lab-shared/pull/67#issuecomment-7955100423)).
It found it safe to merge, with nothing to fix first. It is careful
reading, not a legal opinion.

- The demo page's source block, links and warnings are correct and
  complete for runtime-linux v0.2.0-rc.2. What the page says about shared
  v0.1.0-rc.4 is enough while that is still served.
- The closed "Source and licences" line in the first-start dialog is
  enough for the licences. Its rule said "always visible", which was not
  true at 200% text on a phone. The owner agreed on 2026-12-22 to change the
  words ([collapsed source block](decisions.md#collapsed-source-block)).
- Merge as approval is consistent with the owner's record. It asked to
  record that the owner's yes covers this first deploy, what to do when an
  urgent deploy is blocked, and to correct an old sentence in contract
  section 1. All three are done in the same pull request.
- "This site holds none of its files" was wrong: rc.4 shares most of its
  files with runtime-linux v0.2.0-rc.2. The wording is corrected.
- Still open: the weekly check of the served rc.4 source, the list of
  consumers in runtime-linux, and a check that stops a removal of rc.4
  without a recorded decision. rc.4's removal needs its own review.

The changes made after `3849026` have not been reviewed yet.

**Pending.** A short recheck of those changes, the owner's merge, which also deploys, and a check of the live demo.

## 2026-12-22 · Shared shell: one Settings control in the header

**What changed.** One Settings control with a gear icon replaces the Offline
(or App status) and Theme controls in the shared header. The owner decided
this on 2026-12-22. Its panel holds the theme choice and, unchanged, what App
status held.

**Source links.** The header's "Source and licences" link stays in the header
with its visible text, at every width from 320 px. It is in no menu or panel.
Two things around it change:

- After the link come Manuals and Settings. Before, they were Manuals, Offline
  and Theme. The link still follows Code runner.
- Below 480 px its icon may hide, where that lets the course name show. Its
  words never hide. Until now the icon could hide below 360 px only.

The set of source items beside the save button stays in the same dialog, which
is now titled Settings. The theme group is above it. The links, sizes, SHA-256
values and addresses do not change. The page's source block and the line in the
first-start introduction do not change either.

**Icons.** The official Material Symbols Rounded `settings` icon is added, ©
Google, Apache License 2.0, from the same revision as the others. Four icons
that nothing uses any more are removed. The
[notices](../../platform/shell/licenses/NOTICES.md) list what is left. The
licence text does not change and still ships beside the file.

**Checks.** Browser tests in Chromium check the link's text, size and place in
the header at ten widths from 320 to 1280 px, and that Settings holds one
native modal. The checks ran in both themes. This entry is not a legal opinion.

**Not tested.** Firefox, Safari, a real phone or tablet, a real screen reader,
and a published course.

**Pending.** The licensing review requested in the entry before this one, for
the first course release that carries this shell, should cover this change too.
It did, on the same day: see "Licensing review of the Settings panel and the
warnings" below.

## 2026-12-22 · The place of the two safety warnings

**What changed.** "Use trusted code only" and "Keep secrets out of the guest"
no longer sit beside Build and run on every lesson. The owner decided this on
2026-12-22, because text that repeats on every page is not read. They are safety
notes for the learner, not licence terms.

They now appear:

- in the first-start introduction, right under the status line, outside every
  closed panel, before the learner's first program runs;
- as static text at the start of the "Source and licences" block's content, on
  every page that can start the runtime. That block is one line, closed by
  default;
- on the runtime's own notices page, as before.

This replaces one part of decision 47: a course's check no longer refuses the
warnings inside a `details`. It now refuses a page whose block does not start
with them. The [contract](../design/runtime-release-contract.md#its-own-html)
carries the rule. The release pipeline's home page check needed no change: it
already counts text inside a closed `details`.

**Source links.** Nothing changes. The block keeps its links, sizes and SHA-256
values, and the header link and the introduction's own line stay.

**Open for the review before the first course release that carries this.** Is a
closed block plus the first-start introduction enough?

- A learner sees the introduction until they close it once in that browser.
  After that they do not see it again, and neither does someone else who uses
  the same browser.
- A learner who closed it before this change saw it without the warnings. The
  course can raise its introduction version so that it shows once more. The
  shell's README asks for that.
- Without scripts there is no introduction. The runtime does not start then
  either, and the warnings are inside the block, which opens without scripts.

The contract, section 9, question 9 asks this and records the answer. The review
is the last entry below. This entry is not a legal opinion.

**Also in this change.** The choice of compiler moves from a checkbox on every
lesson to Settings (decision 21). Output still names the compiler when it is
TinyCC. No binary, notice or source file changes.

**Checks.** Browser tests in Chromium check that the introduction shows both
warnings in view, without scrolling, at 320 by 568, 390 by 844 and 820 by 1180
px, before the first program runs, and that a screen reader is given them with
the dialog. A unit test checks that the release pipeline accepts them in a closed
block. No course page has changed yet.

## 2026-12-22 · The source items in Settings behind one closed line

**What changed.** In the panel that saves the runtime for offline use, the full
set of source items was open under the save button. The owner decided on
2026-12-22 to put it behind one line, "Source and licences", closed by default.
On a phone the open list, with its sizes and SHA-256 values, filled the panel.

- The line stands directly under the save button, with nothing between them. It
  is in no other closed element.
- It opens in place, by keyboard. The whole set is in the page while closed: the
  notices, each source file with its size and SHA-256 value, the release page,
  the reporting route and the offline archive. No address changes.
- While a save runs or is paused, the pause or resume button stands in the save
  button's place. With a complete copy no save button is shown. The line stays
  where it is in each case.
- The file links use the same labels as the first-start introduction.
- The separate link from the panel to the page's block is gone, because the line
  takes its place. The offers in a lesson keep their link to the block.

The [contract](../design/runtime-release-contract.md#its-own-html) carries the
rule.

**The review's answer, 2026-12-22.** An automated review on pull request 67 read
the licences on this point. It is not a legal opinion, and it did not review this
change itself. It found that no licence requires the list to be open. It asked
for these, which this change carries:

- the runtime's name and exact version, the size of each save, and the effect of
  Remove on other courses stay in plain sight. The last is a new line beside
  Remove; before, only the question after pressing it said so;
- the line stands by the save button and above the add-ons' buttons, in no other
  closed element;
- the whole list is in the page and works by keyboard;
- each short offer to save keeps its own link.

**The add-ons behind a closed line.** After that answer, on 2026-12-22, the owner
put the add-ons in the panel behind one closed line, to bring Remove nearer on a
phone. The runtime's own size stays in plain sight. An add-on's size now shows
with its save button and its own "Source and licences" link, once the line is
open. The panel's source line stays above it, in no closed element.

At 200% text the line in the first-start introduction started two to four screens
down. It now comes right after the status, the warnings and the two buttons, which
is one to one and a half screens down on the phones tested. The owner had chosen to
change the contract's words and not to move the line. This change moves it as well,
and the words stay as the owner agreed them.

**The introduction after a failed start.** The two safety warnings live in the
introduction. A failed start could replace it with the reload dialog, and it did
not come back on that page. Now it counts as seen only when the learner closes
it. A course whose header has no place for the control does not start, because it
would have no introduction. A page without the introduction shows the warnings
beside its own start control.

**Checks.** Browser tests in Chromium, at 320 and 390 px in both themes, check
that the line is closed, in view with the button and directly under it, that it
is in no other closed or hidden element, that every link of the page's block is
there in the introduction's words, and that it opens by keyboard. Firefox, Safari,
a real device, a real screen reader and a published course are not tested.

## 2026-12-22 · Licensing review of the Settings panel and the warnings

An independent automated licensing review read pull request 68 at `139d9ea` and
drove its pages in Chrome. It is careful reading, not a legal opinion. It found no
licence reason against the design and asked for changes first.

**Its answers.**

- The place of the two warnings is enough for the licences: it found no term that
  asks for them. For the project's own rules it is enough on four conditions, which
  the contract now lists (section 5).
- The panel met the conditions for the closed source line in each state it tried,
  except that the size went missing while a save stalled.
- The add-ons may sit behind one closed line, on conditions. It said this before
  that line was built. Its recheck, below, looked at the result.
- runtime-linux v0.2.0-rc.2 keeps all its notices in every paused state it tried
  that held a runtime file. v0.2.0-rc.1 saves in name order: paused at about 300
  files it had 6 of its 256 notices. This shell must not go live on a course that
  pins v0.2.0-rc.1.

**What changed after it.**

- The demo takes this shell. It copies every shell file the page loads, and a check
  now follows each file the built page names. Its two warnings moved from beside
  Start to the start of its source block. The first-start introduction shows them
  too, with a raised version. The build check asks for them in that place.
- Rule CDG-72 and rule HC-39 say the same as the contract.
- With large text the introduction keeps both warnings in view, and its buttons
  never cover them.
- An older saved version links its own release page, with its source files, and its
  notices page where the copy has one.
- The size and the count stay while a save stalls.
- The shell refuses a pin of runtime-linux v0.2.0-rc.1.
- The panel is shorter. The line for no kept files is gone, the check and the space
  left show only when they matter, and an add-on's button says "Save", with its
  full name for a screen reader. What a rule keeps in plain sight stays there: the
  name and version, what the main save downloads, that add-ons are not in it, the
  source line, and the effect of Remove on other courses. So does the line that
  clearing the site's data also removes the learner's work. Rule OU-17 changed for
  this. No licence rule did.

**The recheck.** The same review read `be8dbb1` on the same day and found nothing to
fix first. It drove the built add-ons line through 17 states in Chrome and found
every condition met. It built the demo page and ran its full check with the
published runtime-linux v0.2.0-rc.2. It agreed that the change of rule OU-17 is a
matter of layout. Afterwards an older version's link was tied to the runtime's name
as well as its version, because a page may link two runtimes that share a version.

No binary, notice, licence text or source file changes.

**Not tested.** Firefox, Safari, a real phone, a real screen reader, and a
published course.

## 2026-12-22 · Second emulator for the RISC-V course, prepared

**Scope.** Text only. The v64 rule gains one exception, for a course that
teaches a processor v64 cannot run. The runtime release contract gains
decisions 51 to 54 and a licence table for `runtime-riscv`. No runtime file,
source file or site changes with it.

- GCC's and Emscripten's source is on each `runtime-riscv` release, with no
  exception to the source rule. The project does rely on the GCC Runtime
  Library Exception, version 3.1, and on the linking permission in the LGPL
  files, to combine GCC's objects with the programs. BusyBox needs this,
  because it is GPL version 2 only. Decision 44, which also leaves GCC's
  source out, still covers `runtime-linux` only.
- The owner accepted decisions 53 (each runtime keeps its own list of source
  files and build hosts) and 54 (a saved machine that always comes out the
  same is built again and compared at release) on 2026-12-22.

**Checks.** The conformance check passes. The licence table was taken from
`release/components.json` in `runtime-riscv` pull request 4.

**Licensing review.** An independent automated licensing review of 2026-12-22
read the first `runtime-riscv` release files and this text at `6be9693`
([review](https://github.com/snowch-labs/runtime-riscv/pull/4#issuecomment-7964595932)).
It is careful reading, not a legal opinion.

- The release files are safe to release, and their list of components and
  licences is right and complete.
- This text said that `runtime-riscv` does not rely on the GCC Runtime Library
  Exception. That was wrong. It is corrected above, in decision 51 and in
  contract section 2.
- The rules must allow the second emulator before the RISC-V course goes
  public. The runtime release may come first.

The same review then read this text at `4ece6a5` and found nothing to correct
([recheck](https://github.com/snowch-labs/runtime-riscv/pull/4#issuecomment-7966114123)).
Its wording on licences has not changed since.

**Also on this branch, outside licensing.** The owner decided on 2026-12-22 that a
course whose runtime starts fast on a phone may start a fresh machine on each
lesson page (rule SE-31, with SE-8, SE-28, CDG-37 and CDG-66 reworded). The owner
accepted its limits the same day: 2 seconds until ready and 3 seconds until the
first result. `runtime-riscv` starts in 0.3 to 0.5 seconds on a build machine. No
phone has been measured yet. This part changes no file, source or notice that is
shipped, so it needs no licensing review.

## The source link beside Run

2026-12-22. The owner decided that the "Source and licences" link leaves the
header of a course page and stands beside the main Run (or Build and run)
button. The shell's style, the demo page, the course check, rules HC-13, HC-29,
HC-35, HC-36, RRC-10, RRC-12, RRC-16, CDG-72, SD-1 and SD-4, and the contract
change with it. No runtime file, source file, notice or licence changes.

An automated licensing review of the idea found it safe on seven conditions
([decisions](decisions.md#source-link-placement)). It is careful reading, not a
legal opinion.

A second look read the wording and the built demo page at `da66d39`
([record](https://github.com/snowch-labs/course-and-lab-shared/pull/71#issuecomment-7974659148)).
It found the conditions met and nothing in licensing that blocks the change. On its
advice, a page with a separate button that only starts the runtime has the
link near that button too. On the demo page the sentence below Start Linux has it.

The course check now accepts a link beside a Run button, or a header link, and
refuses a page with neither. It cannot tell which Run button is the main one, so
each course needs a browser test of its own. The header link stops passing when every course has
moved it.

## 2026-12-23 · When a passing fault takes a version down, and the archive of runtime-linux v0.2.0-rc.1

**What changed.** The owner decided two points on 2026-12-23. No runtime
file, source file, notice or release changes with this text.

- **The 24 hours of a passing fault.** They are 24 hours of failed checks of
  that version, one after the other, and no longer 24 hours after the issue
  opens. Contract decision 36, sections 4 and 6, the delivery policy and the
  [decisions](decisions.md#runtime-release-answers-of-2026-12-20) say so now. The text was written
  from `tools/release/watch.py` on `main` of `runtime-linux` (`bc2b56c`) and
  `runtime-riscv` (`1528b84`). They differ in three points, and contract
  section 4 names them. One is about a takedown: `runtime-linux` writes the
  issue before it asks for the removal, so a refused write means no removal in
  that run. That program needs its own fix, which is not part of this text.
- **The offline archive of runtime-linux v0.2.0-rc.1.** It may stay on its
  release page after the hosted copy comes down, until C Foundry works on
  v0.2.0-rc.3, and at the latest until 2027-01-20 ([decisions](decisions.md#the-offline-archive-of-runtime-linux-v020-rc1)).
  Its source stays for good.

**Licensing effect.** A passing fault can now take longer to bring a version
down, because one passed check starts the count again. The archive is offered
for some weeks more, with its complete source beside it on the same release.
An independent look at this text on 2026-12-23
([record](https://github.com/snowch-labs/course-and-lab-shared/pull/72#issuecomment-7987848065))
found the 24 hours described as both programs count them, and the archive
exception no wider than the owner's answer. It asked for two corrections, the
three differences above and the archive in section 4, and both are in this text.
It is careful reading, not a legal opinion.

## 2026-12-24 · The runtime's version in the save panel moves inside the closed line

**What changed.** The owner decided on 2026-12-24 that the runtime's name and
exact version no longer stand in plain sight in the panel that saves the
runtime. They are the first line inside "Source and licences", next to the
source files that they belong to. The questions before Remove and the offer of
an update say "Linux" without a version. The row of an older saved version
still names its version. This replaces one condition of the automated review of
2026-12-22 (contract, question 10). The other conditions stay.

**Licensing effect.** None found. An independent automated look read the change
at `fc4320f`. No licence term that it read asks for a version number in view
outside the closed line. The line stays directly under the save button, and its
links, sizes and SHA-256 values do not change. The saved copy's own notices page
names its version, also without a connection. The condition was a rule of the
project and not of a licence. It is careful reading, not a legal opinion.

No runtime file, source file, notice or licence changes.

## 2026-12-27 · Simulated GPU as an add-on of runtime-linux (decisions only)

- **Scope.** Contract decisions 56 to 58 and the section "Simulated GPU for C
  programs" in the decisions. No runtime, source file, binary or site changes
  here.
- **Evidence.** Two automated reviewers with no part in the work read the
  library, its program files and the draft notices on 2026-12-27. Commits are those of
  `runtime-gpu`, branch `native/x86-64`.

  | Reviewer | Commit | Library, SHA-256 | Verdict |
  |---|---|---|---|
  | first | `8a9f95b` | `39d08fae…` | hold |
  | first | `d661af2` | `b9a73a84…` | hold |
  | first | `a705d57` | `b9a73a84…` | pass |
  | first | `911fd17` | `b9a73a84…` | pass |
  | first | `09fcd68` | `29553c95…` | pass |
  | second | `55d2ba2` | `29553c95…` | library, program files and texts pass as drafts; hold for wording and a missing comparison |
  | second | `45ab464` | `29553c95…` | the same, wording corrected; hold until the comparison is recorded |

  Both tested each condition of the GCC exception against the link map, the
  objects and the headers. The second also read this change and the draft change
  of `runtime-linux`, and its findings led to corrections in both. This is
  technical evidence, not a legal opinion.
- **Gaps.** The reviewers rebuilt nothing. GitHub's own machine built the library
  with the same bytes. They read licences and origin, and no other legal question.
- **Pending.** A review of the exact files of any release, the owner's yes to it,
  and the reviewed change in `runtime-linux`.

## 2026-12-27 · A newer expat on the runtime-linux C disk

- **What:** the next `runtime-linux` version takes Debian's security update of
  expat, `libexpat1` 2.5.0-1+deb12u6, on the C development disk. The change is
  [runtime-linux pull request 23](https://github.com/snowch-labs/runtime-linux/pull/23).
- **Terms:** expat stays under the MIT licence. The package's copyright file is
  byte for byte the same as before.
- **Source:** the disk changed, so its old source file may not be carried
  forward (rule 7 of the release contract). A new file, `linux-base-source.tar`,
  holds the old one unchanged, Debian's source of the new expat and a README.
  Decision 59 of the contract gives it its name.
- **Checked:** Debian's signature on its package lists, the package and source
  against those lists, and that the same steps on unchanged files give the
  released disk byte for byte. Two automated reviewers with no part in the work
  read it. The first read `runtime-linux` at `2217a78` and asked for the
  contract point. The second read this change at `39ad0ac`, with
  `runtime-linux` at `1ec8d9c`, and found it safe to merge. Its suggestions on
  the wording are in. This is technical evidence, not a legal opinion.
- **Pending:** the snapshot captured on `main` needs its own independent
  licensing review, and the release needs the owner's yes. Nothing is
  distributed by this entry.

## 2026-12-27 · The Linux demo moves to runtime-linux v0.2.0-rc.3

- **What:** `runtime.json`, the demo page's source block and the offline archive
  that Settings names go from v0.2.0-rc.2 to v0.2.0-rc.3, a published version that
  had its own licensing review. No runtime file is on this site.
- **Source:** the block lists the four source files of exactly that release, with
  the sizes and SHA-256 of its attested inventory. `pages/runtime_pin.py` wrote it.
- **Checked:** the tag, commit, inventory and archive against the published
  release, and the page in Chrome with the published runtime files, faults
  included. This is technical evidence, not a legal opinion.

## 2026-12-27 · The Linux demo moves to runtime-linux v0.2.0-rc.4

- **What:** `runtime.json`, the demo page's source block and the offline archive
  that Settings names go from v0.2.0-rc.3 to v0.2.0-rc.4. That version brings
  Debian's security update of expat. An independent automated review passed its
  capture and a trial release on 2026-12-27. No runtime file is on this site.
- **Source:** the block lists the four source files of exactly that release, with
  `linux-base-source.tar` as the base source (contract decision 59).
  `pages/runtime_pin.py` wrote it from the published inventory.
- **Checked:** the tag, commit, inventory and archive against the published
  release, and the page in Chrome with the published runtime files, faults
  included. This is technical evidence, not a legal opinion.

## 2026-12-27 · Files taken out of zlib's source for the simulated GPU

- **What:** contract decision 60, for the draft of the first runtime-linux version
  with the simulated GPU. The release would carry the files at the top of zlib's
  archive and a list of the others. No version has it yet.
- **Checked:** the library built from the shortened archive has the same bytes
  as the published one. An independent automated review compared the 44 kept files
  with the original, and the list with the 209 files taken out, in a trial
  release. This is technical evidence, not a legal opinion.
- **Pending:** the owner's decision, by the merge, and the review of the exact
  release.

## 2026-12-27 · Rules for reference material a course ships

- **What:** a new section of the [licensing checklist](../licensing-checklist.md#reference-material-shipped-with-a-course),
  rules LC-4 to LC-10, and a conformance condition, `ships-references`. They say
  how a course ships manual pages, project manuals, kernel documentation or
  standards: the document's own licence governs, each page shows its notice and a
  dated note of changes, the text is kept, the unmodified source and every licence
  text ship with it, an unclear page is left out, and a build check enforces this.
- **Evidence:** Network Lab's manual set (network-lab pull request 4), 35 manual
  pages and the kernel's ip-sysctl document from Debian 12. The lead session checked
  its notice blocks and licence texts against the committed sources: nft(8) under
  CC BY-SA 4.0, the man-pages project's VERBATIM_ONE_PARA header kept verbatim with
  the author and date of the change, sysctl(8) under its header's GPL-2.0-or-later,
  and the advertising acknowledgement for tcpdump(8) and pcap-filter(7). This is
  technical evidence, not a legal opinion.
- **Pending:** the owner's approval of the rules. A course that moves to a shared
  revision with this change must give `ships-references` a value in its
  `CONFORMANCE.json`. Nothing is distributed by this entry.

## 2026-12-27 · The Linux demo moves to runtime-linux v0.2.0-rc.5, with a test page for the simulated GPU

- **What:** `runtime.json`, the demo page's source block and the offline archive
  that Settings names go from v0.2.0-rc.4 to v0.2.0-rc.5. That version adds the
  simulated GPU as an add-on. A new page, `linux/gpu-check.html`, starts the same
  runtime and tries the add-on on the reader's device. No runtime file is on this
  site. The page's test programs are our own, under this repository's MIT licence.
- **Source:** the block of both pages lists the eleven source files of exactly
  that release, the add-on's among them. `pages/runtime_pin.py` wrote it from the
  published inventory, and now checks both pages.
- **Words:** both pages say that the project is independent of NVIDIA, and that
  the simulation says nothing about the speed of a real GPU.
- **Licence text:** v0.2.0-rc.5 serves our MIT licence twice, once as a `licence`
  row and once among the add-on's notices. This site's own MIT licence has the same
  bytes. Contract decision 63 allows that, and only that.
- **Checked:** the tag, commit, inventory and archive against the published
  release, and both pages in Chrome with the published runtime files. This is
  technical evidence, not a legal opinion.
- **Independent review:** an automated reviewer with no part in the change read
  a41b897 on 2026-12-27 and held it: the demo page's Settings offers the add-on, and
  only the new page had the sentence about NVIDIA. The demo page has it now, and
  the contract's text on decision 63 is as narrow as the check. The recheck is in
  the pull request.
- **Pending:** the test on a real phone and tablet. The merge deploys the page,
  and the owner decides on it.

## 2026-12-27 · The inventory rules say what the releases do

- **What:** contract decisions 61 and 62. Rule 1 now gives the paths that every
  published inventory has. Rule 7 compares the programs inside a snapshot, not
  the snapshot. No release, notice or source file changes.
- **Checked:** rule 7 in the new form, on the published runtime-linux
  v0.2.0-rc.4 and the reviewed trial of v0.2.0-rc.5: the TinyCC source is kept,
  and its programs are the pinned ones. This is technical evidence, not a legal
  opinion.
- **Pending:** the owner's decision, by the merge.

## 2026-12-28 · A start while the learner reads

- **What:** the shared environment design now lets a course start the environment
  without being asked ("Start while the learner reads", rule SE-32). No release,
  notice, source file or hosting changes.
- **Licensing:** such a start comes only after the learner has closed the
  first-start introduction, which carries both warnings and the source links. It
  downloads nothing new for a slow runtime: it reads files that an earlier start
  kept for the same version, which contract decision 46 allows without a question
  ("No extra download, so no consent needed"). Every page keeps its Source and
  licences block, as before.
- **Checked:** in C Foundry, against the published runtime-linux v0.2.0-rc.5 in
  Chromium: a first visit started nothing; after one start, the frame's `usage`
  reported 281 kept files (38 MB), and a later visit started from them. This is
  technical evidence, not a legal opinion.
- **Pending:** the owner's decision, by the merge.

## 2026-12-28 · A lesson starts its environment for every learner

- **What:** the owner changed "Start while the learner reads" (rule SE-32) the
  same day: a course whose learners run code starts its environment quietly when
  a lesson with a Run control opens, on a first visit too. The shell gains a
  quiet start, which keeps the first-start introduction for the learner's first
  Run or header Start. No release, notice, source file or hosting changes.
- **Licensing:** the start fetches only what a Run would fetch, and keeps it as
  contract decision 46 says ("Start at once, as now. No prompt."). Every page keeps
  its Source and licences block, so the sources are one link away before anything
  downloads. The introduction, with both warnings and the source links, still
  shows before the first program the learner runs.
- **Checked:** the shell's browser tests: a quiet start opens no dialog, and the
  first Run opens it, while the start is under way and after it is ready. This is
  technical evidence, not a legal opinion.
- **Pending:** the owner's decision, by the merge.

## 2026-12-28 · A shared tool for the manual sets courses ship

- **What:** `platform/manuals/`, Network Lab's manual-set build made general, so
  that C Foundry, the RISC-V lab and others can ship reference material under rules
  LC-4 to LC-10. A course keeps its `pages.json` and `packages.lock` and calls the
  tool. It handles Debian 12 manual pages, chapters of project manuals in AsciiDoc
  from a pinned Git commit (converted with Debian's Asciidoctor 2.0.18, pinned by
  version and SHA-256), and source files shown as code. Pages of Sphinx projects (for
  the GPU Python lab: Numba, NumPy and Python documentation) are built with Sphinx,
  every Python package of the build pinned by SHA-256 and, where a build names one,
  a Python version installed by a pinned uv. The module files that autodoc reads
  docstrings from are committed and must match the pinned commit, and a build stops if
  a forbidden package (`numba-cuda`, whose docstrings are NVIDIA's) is installed. Nothing is distributed by
  this entry: no course's set is built or changed here.
- **Inputs it adds:** the CC BY 4.0 and CC BY-SA 4.0 texts, from the npm package
  `spdx-license-list` 6.12.0 (SPDX License List data, CC0; tarball SHA-256
  `54cc8d13086187333ca1457c8edaa06d9a412144f076aa7f7c1b59c4f3b0a1ef`). The CC BY-SA
  file has the same bytes as Network Lab's. The test fixtures were written for this
  repository and are under its MIT licence.
- **Checked:** Network Lab's set, rebuilt with the shared tool from its own pinned
  inputs at network-lab `ec7d5b8`, is byte for byte the committed set (all 36 pages,
  `index.json`, `search.json`, `licences/`, `source/`, `NOTICE.md`, `LICENCES.md`).
  The shared check, which converts each committed source again, passes on that set.
  A scratch build of write(2) from `manpages-dev` 6.03-2, the RISC-V assembly
  manual and two xv6-riscv files ran end to end in Docker and passed the check; it
  was not committed. A scratch build of the Sphinx fixture, with `UPDATE_LOCK=1`
  pinning Sphinx 7.4.7 and its 21 dependencies, rendered both
  pages; the check's only problems were the fixture's local `file://` URL. A scratch
  trial of four pages from the GPU Python lab's draft list (Numba's memory page, NumPy's
  `numpy.ones` and Scalars, Python's `math`), with its pinned commits and its own
  configuration files, built in Docker and passed the check. References to sections
  outside the set show upstream's titles, and the Scalars page states the machine its
  platform text comes from. Nothing from it was committed.
- **Finding:** in Debian 12, most section 2 and 3 pages of the Linux man-pages
  project carry only an SPDX line, not their licence text. The text is in the
  `manpages` source package's `LICENSES/` directory, so the tool ships it from
  there. libc pages are under several licences (`Linux-man-pages-copyleft`,
  `GPL-2.0-or-later`, `BSD-4-Clause-UC` and others): each page's header must be read.
- **Limits:** Asciidoctor runs without the projects' own extensions, so diagrams,
  formulas and citations show as their source text, and each page's notes say so.
  The text check compares the converter's output with the page after ids and links
  are added; it trusts the converter. This is technical evidence, not a legal opinion.
- **Independent review:** a review of the tool (same day) found 15 gaps. Each is fixed
  in its own commit, with a test that shows it. The fixes: no intersphinx and no
  network while rendering. Each line of 16 or more characters of a documented
  object's docstring must be found in a file the page lists, which is pinned and
  committed. A line may fill a template line of that file. The configuration that
  ran is committed with its page. A left-out name is matched against a page's id, its
  man-page name (with or without its section), its package and upstream paths, its
  Git path and its work's title. Page text is
  compared exactly in every build, and every committed file is checked against a
  digest. A man page's notice must name copyright holders, with its header kept
  verbatim. A GFDL page needs a recorded approval, since the tool does not keep the
  GFDL's invariant-section and cover-text rules. PSF-2.0 pages carry their licence and
  copyright line. Markup is read with an HTML parser, docutils reads no files,
  symbolic links cannot leave a repository, paths and URLs are validated, and the
  image is pinned by digest. Network Lab's set still rebuilds byte for byte, except
  for `search.json`: C Foundry's adoption showed that search excerpts could end in a
  scrap of markup. Network Lab's committed file has 984 of them, and the tool no longer
  makes them. A second review found one gap: a docstring passed if any one of its
  lines was in a listed file. That is fixed as described above, with tests. No rule in
  `conformance/rules.json` changed.
- **Pages:** the checklist's new paragraph changes the published guide
  `licensing-checklist.html`; `pages/SITE.sha256` changes for that file only (checked by
  building the site and comparing every other digest).
- **Pending:** each course's own page list and licence evidence, reviewed in its
  repository, and the owner's decision by the merge.

## 2026-12-28 · The shell's manual reader, and its test fixture

- **What:** `platform/shell/src/manual-reader.mjs`, a reader that shows a course's
  manual set inside the Manuals panel, generalised from Network Lab's own. It changes
  no release, notice or source file of a published version, and no course.
- **Fixture:** `platform/shell/tests/fixtures/manual-set/` copies three of Network
  Lab's reviewed pages (ip(8), ip-route(8): GPL-2.0-only; ping(8): BSD-3-Clause)
  unchanged from network-lab `ec7d5b8`, with their licence texts, Debian copyright
  files and unmodified sources, and lists them in its `NOTICE.md`. The shell's
  `licenses/NOTICES.md` names them. The other fixture pages are our own, MIT.
- **Reader and the checklist:** the reader shows a page only with its notice at the
  end, and changes no text (see "Reference material shipped with a course" in the
  [licensing checklist](../licensing-checklist.md#reference-material-shipped-with-a-course)).
  Its browser test checks both on the fixture.
- **Reader code:** the parts generalised from network-lab carry network-lab's
  copyright line, "Copyright (c) 2026 Snowch Labs", and its MIT licence is kept
  unchanged in `platform/shell/licenses/network-lab.LICENSE.txt`, as the MIT
  licence asks (after the independent review of #120).
- **Hosting:** none. The fixture is a test input in this public repository, served
  only by the tests on localhost.
- **Checked:** the copied files are byte-identical to network-lab `ec7d5b8`. The
  manifest records them as `third-party`, with their source, SHA-256 and licence.
  This is technical evidence, not a legal opinion.
- **Pending:** the owner's decision, by the merge.

## 2026-12-28 · Every licensing rule has a check or a reason; GFDL material needs the owner's approval

- **Decision:** asked how GFDL material should be handled, the owner answered on
  2026-12-28: "We should have automation that ensures we comply with licenses." The
  decision recorded from it: a manual under the GNU Free Documentation Licence ships
  only with the owner's explicit approval, and automation enforces that rule. It is
  now rule LC-11 in the [licensing checklist](../licensing-checklist.md).
- **How it is enforced:** the approval is recorded for each page in the course's
  `pages.json`, as `licence.gfdl_approved`: `{"by", "date", "kept"}`, who approved it,
  the date and where the course keeps the GFDL's rules for it. Without such a record
  (`true` or `"x"` is not one), `platform/manuals/render.py` stops on a page under
  `GFDL-*` or whose source names the licence, and `platform/manuals/check.py` fails on
  a built set with such a page, looking in its committed sources too. Tests:
  `test_gfdl_refused`, `test_gfdl_marker_in_source` and `test_gfdl_approval_record` for
  the build; `test_gfdl_without_approval`, `test_gfdl_approval_needs_who_when_and_where`
  and `test_gfdl_marker_in_committed_source` for the check.
- **Rule the owner asked for:** the owner then asked for that principle to be saved
  in shared ("Save to shared"). It is rule LC-12, at the top of the checklist:
  every licensing rule has a check, or says why it needs a person. Each list item,
  table row and bold-led paragraph of the checklist, the compliance and remediation
  policy and Offering corresponding source has an entry in `conformance/rules.json`;
  obligations still written as plain paragraphs are
  [#135](https://github.com/snowch-labs/course-and-lab-shared/issues/135). A rule is automated only when, for every
  course its `applies_when` selects, a check runs in CI that the course cannot skip
  and that fails when the rule is broken; it names that script (which names the rule)
  and a test that proves it. Any other one gives a reason, of a few words at least:
  the gap and the issue that closes it, or the human step that covers it.
  `conformance/check.py` fails on a rule with neither; on a list item, table row or
  bold-led paragraph of the three documents with no rule; on a
  licensing rule retired without naming its successor or the owner's decision; and on
  one moved to another document without its reason. LC-15 to LC-25, LCR-4 to LCR-18
  and SD-5 to SD-15 register the documents' other items, adding no obligation. Most
  rules a person checks are judgements, steps of the independent review or the
  incident procedure, or checks on a live host, each with its reason (the weekly host
  check is [#130](https://github.com/snowch-labs/course-and-lab-shared/issues/130)).
  LC-5 to LC-8, LC-10, LC-11, LC-13 and LC-19 are enforced by the manual-set check
  for a set built with the shared tool; they stay checked by a person until every
  course uses it ([#123](https://github.com/snowch-labs/course-and-lab-shared/issues/123)).
  Network Lab's own pipeline has no GFDL check: it knows a fixed list of seven
  licences, none of them the GFDL, so a page labelled GFDL stops its build, but a
  mislabelled one would not. It ships no GFDL page.
- **Python's documentation:** on rule LC-13 the owner wrote the same day "1 seems
  like a no brainer?". The lead agent took that as approval and reported so to the
  owner. The rule: a page from Python's documentation shows CPython's whole
  licence text and the PSF copyright line in its notice. The manual-set tool stops
  the build without `copyright.inline_licence` or a copyright line, and its check
  fails when the notice does not reproduce the page's licence file verbatim or has
  no copyright line outside that licence text (tests `test_psf_without_copyright_line`
  and `test_psf_licence_inline_without_the_flag`). It does not yet check that the file is CPython's `LICENSE`
  ([#128](https://github.com/snowch-labs/course-and-lab-shared/issues/128)).
- **One build tool:** on rule LC-14 the owner wrote the same day "2 let's do things
  properly evening [even if] that means correcting technical debt (or having a
  ticket to do so)". The rule: a course that ships reference material builds it with `platform/manuals`
  and runs its check in CI. A person checks it for now, because the conformance
  validator cannot see a course's workflows
  ([#124](https://github.com/snowch-labs/course-and-lab-shared/issues/124)).
  Network Lab still uses its own copy of the pipeline and answers "partly" until
  it moves ([network-lab#54](https://github.com/snowch-labs/network-lab/issues/54)).
  The debt the reviews of #119 left is in
  [#125](https://github.com/snowch-labs/course-and-lab-shared/issues/125) (N3),
  [#126](https://github.com/snowch-labs/course-and-lab-shared/issues/126) (N5) and
  [#127](https://github.com/snowch-labs/course-and-lab-shared/issues/127) (docstring
  lines).
- **Limits:** the GFDL check confirms that an approval is recorded in full, not who
  wrote it. That it is the owner's is confirmed in the pull request that adds it. Nothing
  is distributed by this entry. This is technical evidence, not a legal opinion.

## 2026-12-28 · Manual sets: diagrams, citations and a project's own extension

- **What:** the manual-set tool (`platform/manuals/`) draws a document's register
  diagrams (WaveDrom) and bytefield diagrams (bytefield-svg) as static SVG, formats
  its citations with the tool's own BibTeX reader (`bib.rb`), and runs a project's own
  Asciidoctor extension when a page lists it. The work is for the RISC-V lab's ISA
  manual (riscv/riscv-isa-manual at `2c955229b05f39d2dd4762eb2d96d3b7e4051f75`, CC BY 4.0).
  This entry distributes nothing: no course's set is built or changed here.
- **Owner's decisions (2026-12-28, given in the session that built PR #131):**
  1. Run upstream's own `src/lib/macros.rb` as a pinned, committed project extension.
     This changes the tool's rule that no project extension is run. The approval is for
     that one file: `render.py`'s `APPROVED_EXTENSIONS` lists it by repository, path and
     SHA-256 (`f15ac2c37b22f3373dec0af74bf80473897fd651a261e8c12ed755f9abb09993`, at
     `2c955229`), and `render.py` and `check.py` refuse any other. Each new extension,
     or a new pin that changes this one, needs the owner's approval, recorded there and
     here.
  2. Citations: the tool's own BibTeX formatter (option B), not asciidoctor-bibtex.
     asciidoctor-bibtex 0.9.0 is under the uncommon OWL licence, and its dependencies
     include bibtex-ruby 6.2.0 and latex-decode 0.5.0 (GPL-3.0-or-later) and csl-styles
     (CC BY-SA 3.0), as rubygems.org states them. None of that code runs.
  3. bytefield-svg 1.12.0 (EPL-2.0, with bundled EPL-1.0 code) may run at build time
     only, with nothing of it shipped.
- **Pins and licences:** each npm package is pinned in `render.py` by the SHA-256 of
  its tarball. Each tarball's sha512 was checked against the registry's integrity value
  when the pin was added. The build checks, in each unpacked package, the version and
  the licence that its `package.json` states.
  - WaveDrom 3.11.1: wavedrom, bit-field 1.12.0, onml 2.5.0, json5 2.2.3, tspan 0.4.0
    and logidrom 1.3.0 are MIT; estraverse 5.3.0 is BSD-2-Clause; sax 1.8.1 is
    BlueOak-1.0.0.
  - bytefield-svg 1.12.0: its `lib.js` is one compiled bundle (shadow-cljs, from
    ClojureScript). How the inventory was found:
    - its `deps.edn` lists shadow-cljs 3.5.11, Clojure 1.12.6, tools.reader 1.6.0,
      analemma 1.1.0 and SCI 0.15.59;
    - `lib.js` itself holds ClojureScript's core library (`cljs.core`, named in the
      bundle's own strings, such as `cljs/core.cljs`) and parts of the Google Closure
      Library (`goog.string`, `goog.math`, `goog.Uri`);
    - the bundle's only licence notice is the Closure Library's, which the compiler
      keeps: "Copyright The Closure Library Authors. SPDX-License-Identifier:
      Apache-2.0". So the Closure Library parts are Apache-2.0, as that notice says.
    - The other bundled projects' licences, as their own licence files state them:
      - ClojureScript: EPL-1.0 (`LICENSE`, `epl-v10.html`; its README says "same
        license as Clojure");
      - Clojure, tools.reader and SCI: EPL-1.0;
      - shadow-cljs: EPL, "either version 1.0 or (at your option) any later version";
      - analemma: EPL, version unstated (its README says "the Eclipse Public License,
        the same as Clojure").
      These are the "bundled EPL-1.0 code" of the owner's decision. None was read from
      `lib.js`, which names no licence for them. The builder could not fetch the
      projects' POMs (Clojars is not reachable from its session, and Maven Central
      refused with HTTP 429). The independent re-review of `142326f` (2026-12-29) read
      each project's licence file in its own repository, at the project's current head,
      not at the version bundled in bytefield-svg 1.12.0.
    - Nothing of the bundle ships (below), so none of this changes an obligation; it
      completes the inventory.
    - Its two npm dependencies are for its command line, which is not used, and are not
      fetched.
  - Node: Debian 12's `nodejs` 18.20.4+dfsg-1~deb12u3 holds the `node` command; the
    engine is in `libnode108` at the same version, which `nodejs` depends on exactly.
    Both are pinned with `tool` lines, so `stage.sh` checks each `.deb`'s SHA-256, and
    the build requires both. (Before the review, only `nodejs` had a line, and
    `libnode108` was held to its version only by that exact dependency, checked by apt
    against the signed index.) `libnode108` depends on `node-acorn`,
    `node-cjs-module-lexer` and `node-undici`, which install at the archive's versions
    into `/usr/share/nodejs`, where Node looks for modules. `draw.js` refuses to load any
    module outside the pinned folder, through `require()` (its CommonJS guard) or through
    `import()` and ES modules (`draw-guard.mjs`, a resolve hook it registers before any
    tool loads), so none of them runs; and `render.py` refuses an `npm` lock line that is
    not a tool's pin. The re-review of `142326f` found that `import()` of an absolute path
    passed the first, CommonJS-only guard (no pinned package uses `import(`); the hook
    closes it, and was tried with Debian's Node 18.20.4 in the render image.
- **Why bytefield-svg ships nothing (technical evidence, not a legal opinion):**
  - It runs only in the build's network-less render container. Its code is not
    committed, not in the set, and not served to learners.
  - What reaches a page is SVG that `draw.js` rebuilds from a parse of the tool's
    output. Only drawing elements and presentation attributes are kept, each value of
    its kind in `svg-rules.json`, and anything else stops the build. No script, style
    sheet, comment, title, description or class name of the tool reaches the page.
  - `check.py` checks every drawn diagram itself, so that the claim does not rest on
    `draw.js` alone:
    - only the elements and attributes of `svg-rules.json`, each value of its kind
      (numbers, colours, keywords, transforms, and an allowlist of characters for path
      data and font names), with no `url(`, `expression` or `javascript` anywhere;
    - no comment, processing instruction, declaration or CDATA section;
    - text that is only numbers or text found in the page's committed source;
    - no word that names a tool, its makers or a licence, in the diagram's text or
      attributes. Before the review, a word was skipped when the page's source held it,
      and every page that draws names its tool there; now no exception is made.
    - It also checks that `pages/` holds only pages, so no style sheet, font or script
      of a tool can ship.
    - The ISA trial pages pass all of these.
  - The diagrams' content is the manual's own (CC BY 4.0) and is credited with the page.
    `LICENCES.md` and `NOTICE.md` name every tool that drew a diagram, with its version
    and licence, and `check.py` fails when they do not.
- **Project extension:** `macros.rb` is part of the pinned, CC BY 4.0 repository. It
  is pinned with a `file` line, committed with each page that uses it, and linked from
  that page's notice. The page's notes say it ran, and `check.py` checks this and its
  approval. The independent review read it at the pin: it defines inline macros and a
  postprocessor that reads the document's catalogue, and does no file or network I/O.
- **Citations:** the `.bib` is pinned with a `file` line and committed with the page.
  `check.py` checks that it is listed and that the notes say this tool formatted the
  citations from it. The notes also say which fields the list shows, and name any other
  field of a cited entry that it does not show. That list is worked out, for each cited
  entry, from the fields its reference actually read. The re-review of `142326f` found
  that `volume`, `number`, `series`, `edition` and `type` were shown only for some kinds
  of entry, yet the notes said they were shown; 26 entries of the ISA manual's
  `riscv-spec.bib` lost one (such as `Kim-micro2005`'s `series`). They are now shown for
  every kind of entry that has them, and tests cover the review's cases.
- **Checked:**
  - Unit tests run a fixture chapter with a register diagram, a bytefield diagram,
    citations and a project macro, plus the stops and check failures.
  - Network Lab's set rebuilds as before (CI's `network-lab` job).
  - A scratch build of four ISA chapters (rv32, M, Zicsr and Volume II's machine-level
    ISA) in Docker passed the check, including the in-container `--reconvert`. The
    reader from PR #120 showed all four in Chromium without refusing any.
  - All 371 WaveDrom blocks and 161 bytefield blocks in the ISA manual's sources at
    `2c955229` draw with `draw.js`, its module and value rules included, and none fails.
    (This record first said 363: that count missed blocks with a line between the block's
    attributes and its delimiter.)
  - An independent review of `4261b4e` (2026-12-28) found the gaps that these changes
    close: extensions not tied to the approved file, modules loadable from outside the
    pins, and the `check.py` gaps above. It also applied 38 mutations to the checks.
    Each mutation that no test caught then now has a test.
- **Not covered:** maths (neither RISC-V manual uses it at its pinned commit, #132) and
  Graphviz (one appendix, #133). A script to move the npm pins is #134.
- **Pending:** the independent licence review's approval of the final head of PR #131.
  The review of `4261b4e` and the re-review of `142326f` both asked for small changes,
  which the later commits make; neither has yet approved.

## 2026-12-29 · Manual sets: what Network Lab's set needs since chapter 8

- **What:** the manual-set tool (`platform/manuals/`) gains what Network Lab's own
  build added after shared's proof at network-lab `4494c7e`, so that network-lab#101
  (for network-lab#54) can build its set with this tool. Every change is a port of
  network-lab `bdd7282:manuals/render.py`. Changes made after the review are also
  listed below. This entry distributes nothing: the set that network-lab#101 commits is
  reviewed there.
- **Build inputs:**
  - A man page's `upstream` files are now read from a Debian source that is unpacked
    in part (`partial_sources`, default `linux`): bpftool's `.rst` files in Network
    Lab's set. `stage.sh` takes those files from the source and stops when a Debian
    patch touches one, the same guard as for the other files that the set reads.
    Network Lab's own `stage.sh` guarded only `ip-sysctl.rst`, so this is stricter.
  - No converter changes. network-lab#101 pins the converters that its build already
    used, with `tool` lines written by `UPDATE_LOCK=1`: mandoc 1.14.6-1+b1 (i386) and
    python3-docutils 0.19+dfsg-6. Both SHA-256 values match Debian 12's signed
    Packages index.
- **Output:**
  - A man page may give its own `converted_on`, the date in its note of changes. It
    must be `YYYY-MM-DD`. A document, a source page or Network Lab's kernel document
    cannot have one. `check.py` compares each note's date with `pages.json`.
  - A page's header may start below its title line (unbound(8)).
  - mdoc's section links point to the section's id.
  - mandoc's `<dd style="width: auto;">` becomes `<dd>`.
- **Stricter:** a page whose notice shows its header must have a copyright line in it,
  the word "copyright" as a whole word in any case. `render.py` stops without one and
  `check.py` fails (LC-5). A missing committed source is now a listed problem in
  `check.py`, not a traceback. No check is loosened, and GFDL material still needs
  the owner's approval (LC-11).
- **Checked:**
  - Unit tests cover each change. The 7 tests added first all fail on `f7e5bbe`.
  - Network Lab's set at network-lab#101 rebuilds byte for byte (CI's `network-lab`
    job).
  - C Foundry's set rebuilds unchanged with `build.sh --verify`. That was a local run,
    repeated by the review; there is no CI job for it.
  - The independent review of `0f8ba3d` (2026-12-29) approved the tool changes
    technically and asked for this entry (M1) and for the follow-ups below (L1 to L4,
    I1). Those are in later commits:
    - a test that a date must be `YYYY-MM-DD`;
    - the kernel document refuses a date of its own;
    - `check.py` checks the note's date;
    - the copyright line is a word match in both scripts;
    - a missing source is an error, not a traceback.
- **Pending:** the independent licence review's approval of the final head of PR #141.

## 2026-12-30 · Manual sets: fetching a pinned package Debian no longer lists

- **Who and what kind of review:** this was an automated engineering and licensing review. It was done by an independent, read-only review session, then followed up by the session that wrote the change. It is not a legal opinion and does not authorise distribution. The responsible party is the owner.
- **What changed:** before #149, the manual-set tool (`platform/manuals/`) fetched every Debian file through apt alone. Now, when apt's index no longer lists a pinned version, `stage.sh` runs the new `fetch_pinned.py`. It takes the same file from Debian's pool on deb.debian.org (`debian` and `debian-security`), or else from snapshot.debian.org. The trigger was that bookworm-security dropped `bpftool 7.1.0+6.1.195-1` on 2026-12-30, so Network Lab's set could no longer be rebuilt (network-lab#125).
- **Source access:** a new place to fetch from, but no new bytes.
  - The only files kept are the ones that `packages.lock` already pins: the `.deb` by its SHA-256, and the `.dsc` by its SHA-256 together with the files the `.dsc` lists by theirs.
  - Corresponding source therefore stays exactly what it was: the same `.dsc` and the same upstream and Debian tarballs. The licence texts, `debian/copyright` and the committed `source/` copies do not change.
  - No page, notice or licence entry of any course changes.
  - No evidence or decision in `due-diligence.md` or `decisions.md` describes how the tool fetches files, so none needed updating.
- **How it checks:**
  - Nothing is requested without a well-formed pin (package, version and a 64-hex SHA-256).
  - A file from snapshot must also have the SHA-1 and size that snapshot lists, and still needs its SHA-256. SHA-1 is never enough on its own.
  - The names in a `.dsc` cannot be paths.
  - TLS uses the container's CA bundle and keeps verification on. Redirects are followed only to https.
  - When no place has the pinned bytes, the build stops and names the pin.
  - `stage.sh` still checks every `.deb` and `.dsc` with `sha256sum -c`. `dpkg-source -x` or `render.py verify-dsc` checks a source's files again.
- **Results:**
  - The unit tests mock the network. They cover:
    - an index hit, where `fetch_pinned.py` does not run;
    - the pool, including after a failure at one place;
    - snapshot, for a `.deb` and for a source package;
    - a wrong SHA-256, SHA-1 or size;
    - an unsafe name in a `.dsc`;
    - a listing that is not one;
    - nothing found;
    - no pin;
    - a redirect to http.
  - Network Lab's set rebuilt byte for byte with the fallback, both in CI (network-lab#125, run 52779461678, and this repository's `network-lab` job) and locally in Docker.
  - Live checks against the pool by the independent review:
    - bpftool 7.1.0+6.1.195-1 (i386) came from the `debian-security` pool with the pinned SHA-256. The amd64 file was refused.
    - Source linux 6.1.195-1: its `.dsc`, orig and debian tarballs came from the pool, and each matched its pin or its `.dsc`.
- **Skipped:** snapshot.debian.org was not tested live, because the proxy of the sandbox where the work was done blocks it. That path is tested only against mocks of its `/mr/` API.
- **Risks:**
  - The pool keeps an old file only while something in the archive still refers to it.
  - snapshot.debian.org may be unreachable or slow from a build host.
  - Either way the build stops rather than taking other bytes, so the risk is a failed rebuild, not a wrong page or a wrong source.
  - network-lab#126 proposes keeping the course's own checked copies of every pinned input.
- **Pending:** the owner's review and merge of #149.
- **Next review:** when the tool fetches from any other place, when a lock stops pinning a file by SHA-256, or on any licence finding about a manual set's sources.

## 2026-12-30 · Course source releases published by shared's workflow

PR #148 adds [course-source-release.yml](../../.github/workflows/course-source-release.yml)
and [course.py](../../platform/source-release/course.py). A course calls the workflow,
and a merge to the course's `main` publishes the source of the binaries it serves as a
release of its own repository. Network Lab is the first course to use it
(network-lab#122, issue network-lab#117).

- **Reviewer and role:** automated engineering and licensing reviews in separate
  contexts, with no part in the work. They are not legal opinions. Independent human
  sign-off is not recorded.
- **Scope:** the reusable workflow, `course.py`, the reused parts of `publish.py` and
  `platform/release/pipeline.py`, the README, and the new
  [Course source releases](decisions.md#course-source-releases) decisions.
- **Decisions:** the owner made three decisions on 2026-12-30: a course source release
  is never deleted or replaced; merging is the only approval; and the full anonymous
  download happens once at publication and then weekly, with the API listing and
  digests checked before each later deploy. The "Release source" section now extends
  never-delete to course repositories.
- **How it checks:** the publish job runs only shared's code and needs `main` and a
  non-PR event. It checks every pinned file by name, size and SHA-256 before upload,
  checks the draft through the paginated assets endpoint, publishes it not latest, and
  downloads every file without signing in. A commit status records that download, and
  until one succeeds every run on `main` downloads again. A published release that
  differs from the inventory, or a tag without a release, fails.
- **Results:** four reviews. The first (at `4c7a022`) found nothing blocking and asked
  for three fixes: a re-run could skip the anonymous download, the README overstated
  that the v64 correction was unaffected, and Network Lab had no check that its pin is
  on shared's main. All three are fixed. The second (at `18440fa`) found the
  "Retiring superseded versions" heading lost, fixed at `44b877c`; no CI check caught
  it (issue #150). The third (at `44b877c`) found the heading restored, the retirement
  section identical to `main`'s, and nothing blocking. A fourth check covered this
  entry. Tests: 29 in `platform/source-release`, the release pipeline tests,
  and the conformance check.
- **Effect on the v64 correction:** its fingerprint now covers the two new files.
  `decision.json` holds `null` with status hold, so no recorded approval changes. A
  future v64 sign-off would also cover these files.
- **Skips and risks:** no real publish has run yet; the first will be network-lab#122's
  merge. The status can be set by anyone with write access to the course repository.
  Where `main` is unprotected, as on Network Lab today, they can already push to it. A Debian security update can drop a pinned
  source version before a publish (network-lab#126 proposes keeping our own copies).
- **Responsible party and next review:** the owner. Review again after the first real
  publish, and whenever the workflow or a course's inventory changes.

## 2026-12-30 · A shared licence check that every course runs in CI

- **What:** the owner approved, on 2026-12-30, one licence check that every course
  calls in CI, and asked for LC-27 to be checked by a machine. The check is the
  reusable workflow `.github/workflows/course-licence-check.yml`, with
  `platform/licence-check/check.py` and `callers.py`. The new rule LC-27 in the
  licensing checklist says a course runs it on every pull request and every push to
  `main`, pinned to a commit on shared's `main`, and that its deploy waits for it.
  `.github/workflows/licence-check-courses.yml` runs `courses.py` from shared on
  every pull request, every push to `main` and once a day; it reads every course's
  workflows and checks LC-27. This change distributes nothing. No course calls the
  check yet: all six courses are pending, each with an open adoption issue.
- **What the check enforces:**
  - Every served file is in the course's `served-files.json`, with an SPDX licence and
    its origin (course, generated with its inputs, upstream with its source URL,
    licence text, or source file). A file that is not listed fails.
  - A file has a pinned source when its licence is copyleft or not on the check's
    list of licences that need none (`NOASSERTION`, free text and unknown ids need
    one). The source is pinned in the course's source release inventory (the format
    of `course-source-release.yml`, PR #148), or it is a served file whose SHA-256
    the inventory pins.
  - A binary, an archive or minified code is named alone unless the build makes it
    from named inputs; a picture under a pattern must start with its format's bytes.
    `self` as a source is only for text that people edit.
  - Every page outside a manual set links one of the course's notices and can reach
    the reporting route. Every bundle of others' work has a notice in its folder
    that gives the route.
  - A manual set passes the shared manual-set tool's check.
  - `CONFORMANCE.json` passes the validator, with the rules of the shared revision
    it pins, which must be on shared's `main`.
  - The course's workflows call the check on every pull request and push to `main`,
    with no `if` on the calling job or the jobs it needs, and every deploy waits for
    its success.
  - From shared: each adopted course in `courses.json` passes `callers.py`; each
    pending course has an open adoption issue and does not claim LC-27 met; no
    public repository with Pages or a `CONFORMANCE.json`, and no course on the
    organisation's home page, is missing from the registry.
- **What it does not establish:** whether a licence was read correctly, whether a
  source builds the binary it is listed for, or whether a file marked as the
  course's own is. Whether a listed licence is the file's real licence is not
  checked. These stay with LC-1 to LC-3, LC-25 and the independent licensing
  review. A pending course does not yet run the check; its adoption issue tracks
  that. Private repositories are not seen by the check from shared.
- **Revision:** the commit that merges PR #151. Independent reviews read the branch
  at `de514d5`, `bae4760` and `d00ddc4`; their findings were fixed on the same branch before
  merge, and the PR lists the ones left as follow-ups.
- **Checked:**
  - Unit tests: a passing course and each failure, the registry, pending and adopted
    courses, a closed or missing adoption issue, and API errors, which fail the run.
  - The workflow reader gives the same result as PyYAML on every workflow of shared,
    Network Lab, C Foundry, RISC-V, xv6 and GPU Python, and fails on the YAML it does
    not read.
  - `courses.py` read the six courses' real workflows and adoption issues through
    the API before the PR was pushed; the organisation listing was checked by hand.
  - Trial runs, with draft inventories kept outside Git, on the main builds of
    Network Lab and C Foundry and on Network Lab's PR #122. They are reported in
    PR #151.
- **Responsible:** the owner, for LC-27 and for each course's adoption. Each
  course's inventory is reviewed in that course's own pull request.
- **Skipped:** the reusable workflow has not run as a called workflow: no course
  calls it yet. The daily run's issue step has not run, since it runs only on a
  schedule or by hand from `main`. Network Lab's and RISC-V's builds and xv6's
  toolchains were not run again after the review's fixes. Humanizer was not
  available; the text was checked by hand.
- **Pending:** adoption pull requests in all six courses, which the owner plans
  right after this merges, each marking its course adopted in `courses.json`. No
  deadline is set: a pending course passes while its adoption issue is open, and
  the report shows it as pending, never as passing. Follow-ups #153 to #155.
- **Next review:** when the first course calls the workflow (its first run is
  checked against this entry), at the first daily run on `main`, or when a course
  needs a licence added to `PERMISSIVE` or `COPYLEFT`.

## 2026-12-30 · Manual sets: pages whose Debian copyright file is not machine-readable

- **Who and what kind of review:** an engineering change by a builder session, with
  checks run by that session. It is not a legal opinion and does not authorise
  distribution. An independent review follows. The responsible party is the owner.
- **Why:** Load Balancing Lab's set fails shared's manual-set check on four pages under
  LC-5 (load-balancing-lab#56). nfs-utils' exports(5) and nfs(5) name no one, and
  Debian 12's copyright file for nfs-utils is not machine-readable (DEP-5), so no
  option of the tool could name their copyright holders. ipvsadm(8) names its authors
  in its header on an `Authors:` line but has no copyright line. ab(1)'s header is a
  generator's banner. The owner chose a change to the tool over leaving pages out.
- **What changed in `platform/manuals/`:**
  - New `copyright.debian_file`, for a man page or a Debian document. The notice shows
    Debian's copyright file whole and verbatim, after a sentence that says the file is
    not machine-readable and names the package's holders, not this page's alone. The
    page's row in `LICENCES.md` says the same, and `check.py` requires both. The
    file must not be machine-readable (a DEP-5 file has a stanza for the page:
    `debian_stanza`; `Format-Specification:`, a lower-case field name and a byte order
    mark are recognised). It must have a copyright line for the package itself: the
    word "copyright" and a year, not the FSF's line of a pasted licence text and not
    the Debian packaging's. `debian_stanza` and `debian_file` cannot both be set. A Git
    page cannot have it.
  - A header shown in a notice may name its authors on a comment line that starts
    `Author:` or `Authors:` instead of a copyright line. "Written by" and other prose
    still do not count. The value must start with a letter, have a word of two or more
    letters and hold no placeholder (FIXME, TODO, TBD, unknown in four languages, none,
    "see", "your name", John Doe, the word author and the like, or a bare "name",
    "various", "maintainer" or "root"), and no author line counts in a generator's header (`Generator:`,
    "DO NOT EDIT", "Generated from/by"). **This loosens one check**, which the
    2026-12-29 entry made stricter: a header with such an author line and no copyright
    line now passes. The authors the header names are shown verbatim, as before.
  - **Stricter:** `debian_stanza` on a file that is not machine-readable stopped
    nothing before. The tool found no stanza and the notice named no one. Now the
    build stops and `check.py` fails. `check.py` also compares the copyright lines a
    notice shows from a stanza with the committed copy of the file, and compares a
    whole file shown with `debian_file` with that copy. A notice that shows a whole
    file that `pages.json` does not ask for fails.
  - The tool never writes a name of its own. When nothing credible names anyone, the
    build stops and the page must be left out with its reason.
- **Distribution:** no course's served files change with this commit. A set that uses
  `debian_file` shows Debian's copyright file, already shipped in `licences/debian/`,
  in its pages' notices too.
- **Independent review:** the review of `e45c5dd` asked for changes, made on the same
  branch: placeholder and generated `Author:` lines passed (blocking); a file whose only
  dated copyright line was the FSF's or the Debian packaging's passed; `check.py` did not
  check the sentence that marks the file as the package's, or the `LICENCES.md` note; the
  proposed LC-5 wording did not match the tool; and DEP-5 detection was a bare
  `Format:` prefix test. Two notes stay open, in the pull request: `check.py` trusts the
  committed copy of the copyright file (only a rebuild compares it with the source
  package), and the tool does not check that a named stanza is the one that covers the
  page's path.
- **Checked:**
  - Unit tests: 18 new tests in `CopyrightSources`. The first 11 all failed on `main` at
    `5c592c3`; the 6 added after the review each fail on `e45c5dd`, and the one added after
    the delta review (more author placeholders) fails on `7ce34ec`.
    They cover a header with an author line, placeholder and generated author lines
    (DocBook's FIXME line stops the build), DEP-5 detection, a file shown whole (the
    nfs-utils case), a file whose only dated lines are the GPL's or the packaging's,
    the sentence and the `LICENCES.md` note removed with `checksums.json` written again,
    each `check.py` failure, a file that names no one, a page that nothing credits
    (it still stops the build under each option), a machine-readable file with
    `debian_file`, a stanza on a file that is not machine-readable, both options
    together, and a Git page. The whole suite passes. Tests that need Ruby,
    Sphinx or the diagram tools were skipped locally, as before; CI runs them.
  - Committed sets at this commit: `check.py` passes Network Lab's (57 pages, 29 with
    a stanza, every one now compared) and C Foundry's (22 pages), with no change, at
    the first head and again after the review's fixes.
    Neither uses `debian_file`, and neither has a stanza on a file that is not
    machine-readable, so a rebuild makes the same bytes. Load Balancing Lab's set,
    built with shared `7d5628e`, needs rebuilding: see load-balancing-lab#56 and the
    pull request. A scratch build of its six affected pages from the pinned packages,
    put into a copy of its set, passes its own check: 58 pages, no problems.
- **Skipped:** Docker was not available to the builder session, so `build.sh` and
  `network_lab_rebuild.sh` were not run here. CI's `network-lab` job runs the
  byte-for-byte rebuild. Humanizer was not available; the text was checked by hand.
- **Rule text:** LC-5's text was reworded, approved by the owner on 2026-12-31, together
  with the `Author:`/`Authors:` rule. It now says the copyright and authors come from the
  page's source or from its package's Debian copyright file: the Copyright field of the
  stanza that `pages.json` names when the file is machine-readable, and otherwise the
  whole file, verbatim, marked as naming the package's holders rather than the page's
  alone. `docs/licensing-checklist.md` says the same, and `conformance/README.md`
  records the change. LC-5 stays a human rule; its quote and section are unchanged.
- **Delta review:** the review of `7ce34ec` found the fixes sound and listed minor gaps.
  The author placeholders it named are now refused too. Two stay open as notes in the
  pull request: a free-form holder line with a year but no name (`Copyright 2001`) still
  counts, and `check.py` does not check the words that lead into the fixed sentence.
- **Pending:** Load Balancing Lab's rebuilt set, reviewed in that course.

## 2026-12-31 · Licence check: others' marks and text in the course's own files

- **Why:** load-balancing-lab#58's review found five served copies of
  `shared-manual.mjs` holding about 210 lines of HAProxy's GPL-2.0-or-later manual
  under the MIT pattern `lessons/*/*.mjs`. `check.py` passed because it trusts the
  inventory. A scanner kept in that course was then reviewed and missed most of what
  it claimed to catch. Issue #161 asks shared's check to cover every course.
- **What changed:** `platform/licence-check/others.py`, run by `check.py`, reads
  every text file whose entry is origin `course` or `generated`, by pattern or by its
  own path. It fails on another work's licence or copyright mark, and on a run of
  20 words that the course also ships as others' text (its manual sets' rendered
  pages and sources, and its `upstream` files). A course resolves a finding with an
  exact `upstream` entry, with `embeds` for permissive text a page holds, or with an
  exception for one exact text, with a reason. A site with no files, or a scan that
  read nothing, fails. The README has the details.
- **Lessons from the #58 scanner, and what this does instead:**
  - It compared against raw roff and XML sources, which matched 1 to 50% of the
    rendered text. This scan compares the rendered pages, with tags and the notice
    taken out, as well as the sources. It also reads served HTML with its tags
    taken out.
  - Its exemption switched the mark test off for a whole page. Here an exception
    cuts out one exact text and reads the rest of the file.
  - It missed other holders' copyright lines, Apache, BSD, MPL and Creative Commons
    notices and "Licensed under". These are all marks here.
  - It never read files with exact entries of origin `course`. These are read here.
  - It passed on a missing site. This fails on a missing or empty site, and on a
    scan that read nothing.
- **Choosing the run length:** measured on 2026-12-31 on the published sites of
  xv6-lab, riscv-assembly-lab, network-lab, c-foundry and gpu-python-lab (text files
  fetched by their `course-files.json` paths and checked against those digests).
  Load-balancing-lab was a local build of #58's head, 5a8b348. The table counts
  files with a run of at least N words that is also in the course's own others'
  text:

  | Course | N = 8 | 12 | 16 | 20 | 25 | Longest |
  |---|---|---|---|---|---|---|
  | xv6-lab | 87 | 86 | 85 | 84 | 84 | 2464 |
  | riscv-assembly-lab | 0 | 0 | 0 | 0 | 0 | 0 |
  | network-lab | 16 | 2 | 2 | 0 | 0 | 19 |
  | c-foundry | 17 | 1 | 0 | 0 | 0 | 12 |
  | gpu-python-lab | 0 | 0 | 0 | 0 | 0 | 0 |
  | load-balancing-lab (#58) | 16 | 6 | 3 | 0 | 0 | 17 |
  | load-balancing-lab, `shared-manual.mjs` under the pattern again | 20 | 11 | 8 | 5 | 5 | 330 |

  - Every xv6-lab file is a lesson page that holds xv6 kernel source from the
    served `kernel-sources.json` or `headers.json`.
  - At 8 to 12 words, the runs are C `#include` lines, numbers and command lines.
  - At 16 to 19 words, there are three. Network Lab's `manuals/index.html` lists
    its pages' NAME lines (19 words). A lesson quotes ping's `-q` (16 words). A
    HAProxy configuration line in lesson 12-2 is 17 words.
  - The copied passages ran to 150 words or more.
  - 20 is the shortest length with none of those, and it still finds any quote
    of a full sentence or two. A run of up to 19 words copied from a manual
    passes.
- **Checked:**
  - Unit tests: `test_others.py` has 85 tests; the licence-check suite (187 tests) passes.
  - Every case that #58's delta review planted was planted again in the
    load-balancing-lab build and run through `check.py`, one at a time:
    - a GPL-2.0 SPDX line, another holder's copyright line and an Apache notice in
      `lessons/2-1/1.mjs`;
    - 40 words each of haproxy `mode`, ipvsadm(8), keepalived.conf(5) and nginx
      `proxy_pass` in `lessons/2-1/index.html`;
    - ipvsadm(8) and a GPL-3.0 SPDX line on the credits page, with its credit
      exception in place;
    - a GPL header in `how-it-works/index.html` and `course.css`, and a haproxy
      paragraph in `index.html` (all three are exact `course` or `generated` entries);
    - a missing site.

    Every one fails. With `shared-manual.mjs` under the MIT pattern again, the
    check fails on all five copies, both for the GPL mark in the header and for
    the copied text.
  - Results on each course and the fix each needs are in the pull request.
- **What it does not establish:** a pass does not prove that a file of the
  course's own is the course's. Text copied from a source the course does not
  ship, with its marks taken out, passes. Archives the course builds are not
  opened. These stay with LC-1 and the independent licensing review.
- **Rule text:** LC-27's text did not mention this part of the check. Its new text
  and LC-1's new reason are recorded below.
- **Rollout:** a course runs the check at the shared commit it pins, so merging this
  breaks no course. Each course picks the scan up when it moves its pin, with the
  fixes listed in the pull request.
- **Independent review of #162, and what changed after it:** the review asked for
  changes. Each finding has a test in `test_others.py` (`ReviewTest`):
  - A file of the course's own that was not UTF-8, or held a NUL byte, was skipped
    without a word. It is now read (UTF-8, else Latin-1 for a text file name, NUL
    read as a space), and one that cannot be read as text, and is not a picture
    or an archive, fails.
  - Attribute text was dropped with the tags. The text of `title`, `alt`,
    `aria-*`, `placeholder`, `value`, `label`, `content` and `data-*` is now read.
  - An exception could hide copyleft text: it cut every occurrence, by substring,
    and several could cover a quote piece by piece. Now an exception is matched
    on word boundaries, appears at most `count` times (default 1), and allows a
    mark or a run only when it lies wholly inside it. A file's exceptions cover at
    most 60 words together. An exception cannot hold a copyleft licence's wording
    or header, a copyleft SPDX id, "licence of this text" or "licensed under" a
    copyleft licence, and cannot overlap a run that is also in copyleft text. It
    may still name a copyleft licence, because the credits of the courses do
    (HAProxy's in load-balancing-lab, TinyCC's in xv6-lab, the DHCP client's
    output in network-lab); that is narrower than the review's wording, and is
    said here so the next review can judge it.
  - A pattern's exception must be a sentence of at least 8 words.
  - The notice carve-out applied to any file in `notices`. It now applies only
    to a notice with an exact entry of origin `licence-text`, and a pattern
    cannot be of that origin. The course-written notices need that entry.
  - A holder matched by its first words, so "Example Course Fans United" passed
    for "Example Course". The match is now the whole name. A holder needs two
    words or more and cannot be a well-known holder of others' work, and only
    the first copyright block of the course's `LICENSE` gives holders.
  - Others' text that was not UTF-8 was left out of the comparison, and files
    over the limit were dropped. Both are now read or named in the report.
  - Smaller findings: Unicode is normalised (NFKC) and invisible format
    characters dropped before matching; `Copr.` and `Copyright Some Name` with no
    year are copyright lines; a run in both an embedded file and copyleft text
    fails, whichever is read first; a file that a page embeds needs a notice
    that each such page links. CSS escapes, strings split in a word, base64,
    look-alike letters and other languages are stated limits in the README.
  - Measured again on 2026-12-31 on the published sites of all six courses
    (load-balancing-lab's published site, since the #58 build was deleted for
    disk; its fixes were checked on that build before). With the revised fixes in
    the pull request, every course passes the scan at 20 words; at 16, six files
    in three courses would need an exception. The notice-link check found that
    every xv6-lab lesson page links `runtime/v0.0.11/NOTICE.html`.
- **Second review of #162, and what changed after it:** the first-round fixes
  held; the review asked for more. Each finding has a test in `test_others.py`
  (`SecondReviewTest`), and each test fails on the earlier head:
  - An exact entry of origin `licence-text` switched the scan off for its file
    unless it was in `notices`, and a page listed there passed with GPL marks.
    Now every `licence-text` file is read. The origin is valid only for an exact
    entry of a plain-text file or a notice page with no script, frame or form,
    that is one of the course's notices or that a notice links or names; a page
    must be a notice itself. Licence wording that the entry's licence does not
    name fails, and so does an SPDX line. Runs count, except runs that are
    mostly licence wording, since the same licence texts are in the manual
    sets' sources. Debian's copyright files therefore name the licences they
    hold. (The third review replaced the licence-wording test; see below.)
  - A UTF-16 file was read as single letters and passed. A byte-order mark now
    names the encoding, and a file with more than 2% NUL bytes is read as UTF-16
    or UTF-32 when its bytes say so, and fails otherwise.
  - Attributes were read from an allow-list. Now every attribute is read except
    addresses, sizes and drawing data, and `srcdoc` is read as a page.
  - A holder matched the deny-list only as a whole name, and the inventory could
    list any third party. The deny-list now matches by prefix. A name not on the
    root `LICENSE`'s copyright line needs a reason of six words or more, and
    cannot be a holder of others' work the course ships.
  - A common variant of the GNU header ("you may redistribute it", "as
    published by the Free Software Foundation; either version 3, or (at your
    option) any later version") fitted in an exception. Those phrases are now
    marks and are refused in exceptions.
  - A text file named `.zip` was skipped. Archives are now known by their first
    bytes.
  - The README says that two exceptions which together hold one longer run
    fail, which errs on the strict side.
  - Measured again on the six published sites (load-balancing-lab's now
    carries #58, merged). With the revised fixes in the pull request, every
    course passes the scan at 20 words, and the new rules in `check_site` report
    nothing; at 16, six files in three courses would need an exception.
- **Third review of #162, and what changed after it:** one blocking finding and a
  short final round; the reviewer saw no further rounds worth the cost after it.
  Each finding has a test (`ThirdReviewTest`, and the licence-text tests in
  `SecondReviewTest`), and each fails on the earlier head:
  - A file whose first bytes looked like an archive (`PK`, `MZ`, `BZh`,
    `070701`, `ustar`) was skipped, whatever its name; `MZ` and `BZh` are
    ordinary text. Now a file is an archive only when its first bytes or its
    name say so and it does not read as text, and a course pattern uses the
    same test.
  - A run in a licence text was allowed when half its words stood in sentences
    with licence words, which "under these terms." added to each sentence
    could meet. Now a run there is allowed only when every word of it stands in
    licence text the course ships: licence, copying, notice and copyright
    files, a manual set's `licences/` folder, a manual page's notice, and a
    manual page's own COPYRIGHT or LICENSE section. This is narrower than the
    review's wording in one way: the course's other licence texts do not count,
    so two cannot vouch for each other. The man-page sections were needed for
    network-lab's guest copyright files, whose GPL pointer and GFDL grant are
    otherwise only in bird(8)'s COPYRIGHT section.
  - An exception could hold the MPL, EPL, GFDL or an LGPL header. One that
    names a copyleft licence now cannot hold a grant's wording.
  - NUL characters are dropped, as browsers drop them, not read as spaces.
  - A notice page with an event handler, a refresh or a `javascript:` link is
    refused like one with a script.
  - The README lists the limits the review accepted.
  - Measured again on the six published sites: no fix in the pull request
    changed; every course passes at 20 words, and the new rules in `check_site`
    report nothing.
- **Confirming review:** passed at 8ad6c8b; its follow-ups are in shared #164.
- **Wording check of LC-27 and LC-1:** an independent, read-only check of the
  proposed rule text, clause by clause against the code. It found the long
  proposal (328 words) should not be approved as written:
  - it said that `embeds` excuses marks, which it does not: it excuses runs only;
  - it called every failing mark "another work's", though the course's own
    "all rights reserved", "released under" with no licence named, and a
    copyright line that does not match the course's holders word for word all
    fail;
  - it was too narrow on notice pages, which must be among the notices and
    without any active content;
  - it left out the failures for no holder, a scan that read nothing, the
    64 MB limit and the limits on exceptions.

  It recommended a short LC-27 in the style of LC-14, pointing to a full list
  of failures in the licence check's README, and a clearer LC-1 reason. The
  owner approved the short LC-27 and the new LC-1 reason on 2026-12-31, after
  that check, and asked for a guard on the list:
  - `conformance/rules.json` has the approved text word for word;
  - the README has a "What fails" section, each item naming the tests that
    prove it (five new tests in `WhatFailsTest` fill the gaps), and the records
    exemption moved there;
  - its description of upstream text now matches the code: upstream files
    covered by a pattern count too;
  - `conformance/check.py` fails an item that names no test or a missing test,
    and, with `--base`, a change to the section without a new dated entry
    naming LC-27 in `conformance/README.md` (tested in
    `conformance/test_check.py::WhatFailsTest`);
  - the checklist's LC-27 item says the same as the rule, and
    `pages/SITE.sha256` has the rebuilt page.

  All six courses' `CONFORMANCE.json` still validate. Each answered LC-27 at an
  earlier shared commit, so each answer is re-read when the course moves its
  pin here.
- **Review of the applied wording:** an independent, read-only review found
  the rule text exact and the list complete in substance, but the guard could
  be dodged: by editing the existing dated LC-27 entry, by a new entry with an
  older date, by an entry in another list of `conformance/README.md`, by a
  second "What fails" section, and by an item written with `*`, `+` or `1.`
  that names no test. Fixed in the same pull request:
  - with `--base`, a change to the section passes only if every dated LC-27
    entry of the base is still in the list of changes, unchanged; there are
    more of them; and each new one is dated no earlier than the latest of the
    base. Only the list of changes counts;
  - "What fails" may be a heading only once, and every list marker, nested
    ones too, starts an item that must name a test that exists (tested in
    `conformance/test_check.py::WhatFailsTest`);
  - the list now also has the form errors it lacked: an inventory that is
    missing or not JSON, a part without a name or licence, a source file no
    entry names, a notice that is not UTF-8 text, and `notice` on an entry
    that is neither a bundle nor embedded, each with a test (four new). This
    completes the list the owner approved on 2026-12-31 in the same pull
    request that adds it, so it needs no dated entry of its own. Main already
    has one dated LC-27 entry (2026-12-30, when LC-27 was added); this pull
    request's 2026-12-31 entry is the second, which is what `check.py --base
    origin/main` requires;
  - the archive item points to shared #164, the notice-page error names the
    script, frame, form, event handler, refresh or `javascript:` link it
    found, the licence-text test is named for what it proves, and the
    checklist links the list.
- **Re-check of the guard:** found no must-fix, but entries a reader cannot
  see (in an HTML comment, a fenced or indented code block) still counted, a
  future date was accepted, a second heading in setext or HTML form, or with
  `&nbsp;`, was not counted, and a quoted item, an HTML list or a plain
  paragraph in the section needed no test. Fixed in the same pull request:
  - the list of changes is read as rendered, without comments or code, and
    only its top-level entries count;
  - a new LC-27 entry dated after tomorrow (UTC) fails;
  - "What fails" is counted as an ATX heading with or without closing #s, a
    setext heading or an HTML heading, after decoding entities;
  - after its introduction the section holds only `###` subheadings (its
    groups, which were plain lines), list items and paragraphs, each naming a
    test that exists; HTML, quotes and code fail. This found that
    `Copyright <holder> and contributors` rendered without `<holder>`; it is
    now code;
  - the guard fails when LC-27's text no longer names the README and "What
    fails", so the list cannot move without the guard;
  - the notice-page error reads "an" before `<iframe>`, `<object>`,
    `<embed>` and `<input>`.
- **Pending:** none for this change. The follow-ups are in shared #164.

## 2026-12-31 · Licence check: a run in which no word contains a letter never fails

- **Why:** gpu-python-lab#68 failed with 65 runs made only of numbers: editor line
  numbers (`1 2 … 23`) and tables of zeros in `content/ready.json`, which matched
  counted lists and zero arrays in NumPy's sources. None was copied text (shared #169).
- **What changed:** the scan of a course's own files (`others.py`, entry
  "Licence check: others' marks and text in the course's own files" above) no longer
  fails on a run in which no word contains a letter, that is, only digits 0 to 9.
  The same holds for runs in notices and under `embeds`. A run with at least one word
  that holds a letter is judged as before, every word counted. A value such as `0x1F`
  or `1e5` is a word with a letter. That entry's "a run of 20 words" now reads with
  this exception. Licence-text coverage (`covered()`) is unchanged.
- **New limit:** a copy in which no word contains a letter, such as a table of decimal
  figures, now passes. It is listed under "What it cannot find" in the check's README.
  An `others_text` exception that only excused such a run now fails as unneeded; no
  course has one.
- **Reviews:** two independent design reviews of #169. The first replaced a proposal
  that dropped numbers from the tokens, which made load-balancing-lab fail. The second
  found two holes in the next sketch: a count on a slice of the page that `İ` could
  shift, and a skipped stretch that hid a run starting inside it. The owner chose the
  narrow rule and approved its wording on 2026-12-31. An independent review of the pull
  request (#174) found the code and tests sound and asked for wording changes, made
  in the same pull request; the owner approved the "What it cannot find" line the
  same day. Tests cover each case, both holes included.
- **Evidence:** the licence-check and conformance suites pass, as does
  `conformance/check.py --base origin/main`. With this branch, `check.py` passes
  gpu-python-lab#68's site (65 run errors on main, none here, nothing else changed),
  and load-balancing-lab and riscv-assembly-lab main pass with the same output as on main.
- **Pending:** none for this change. A related problem that main already has, `İ`
  shifting where an exception is placed, is in shared #164.
- This is technical evidence, not a legal opinion.

## 2026-12-31 · LC-28: NVIDIA text ships only where NVIDIA publishes it under an open licence

- **Why:** the owner approved the rule "no NVIDIA text unless NVIDIA publishes it under an open
  licence", to be added if an independent review found it sound. gpu-python-lab left Numba's
  kernel.html and host.html out on its earlier policy that NVIDIA text is never copied
  (gpu-python-lab#48, #68). The same words are in NVIDIA's own BSD-2-Clause files of NVIDIA/numba-cuda.
- **What changed:** a new checklist item, "NVIDIA text", and its rule LC-28 (human). It amends the
  owner's earlier course decisions in gpu-python-lab#48 and #68, and their links-only decision, for
  text that NVIDIA publishes under an open licence. It also opens NVIDIA's other open documentation,
  such as numba-cuda's and cuda-python's, on the same terms. NVIDIA's documentation sites and PDFs stay
  linked only, and LC-23 is unchanged. The reason given for refusing `numba-cuda` in a Numba build
  (`platform/manuals/render.py` and its README) is now the version reason: the pages would document
  numba-cuda's version, not the pinned Numba's. The entry of 2026-12-28 gave the licence as the reason;
  the refusal itself is unchanged.
- **Review:** an independent, read-only review of 2026-12-31 found the rule sound, "OK with these
  changes". It asked for a per-file licence test, a closed list of licences, run-by-run evidence,
  NVIDIA's notice on the copy, the exclusions kept, and the words "owner's policy, not a legal
  judgement". The rule text, rules.json entry and change-log entry are its wording. It measured runs
  of 6 or more words against a reference set of NVIDIA pages; no NVIDIA text is quoted in it or here.
  It found every run of 11 or more words on both pages and in the runtime in NVIDIA-copyright,
  SPDX BSD-2-Clause files of NVIDIA/numba-cuda at tag v0.30.4 (enums.py at v0.20.0). Two 8-word runs
  in runtime docstrings are not found and are judged as before.
- **Evidence:** `conformance/check.py --base origin/main` and the conformance and manuals suites pass.
  `pages/SITE.sha256` changes in one line, `licensing-checklist.html`, which the Pages site renders
  from the checklist; `pages/check.py` matches the rebuilt site to it.
- **Pending:** gpu-python-lab answers LC-28 and points LC-9 and LC-23 to it, after it moves its pin
  to this change. Shipping kernel.html and host.html is a separate step that needs a build, an
  independent licensing review of the built pages and the owner's go-ahead. A coverage checker may
  follow; until then LC-28 is checked by a person.
- This is technical evidence, not a legal opinion.

## 2026-12-31 · LC-28 reworded: covering files, runs not found, LC-23

- **Why:** shared #176 listed follow-ups from the review of #175. LC-28 did not say which files can
  show that NVIDIA publishes a run, and it judged a run that is not found "as before".
- **Draft and review:** a draft of the wording was written first. An independent, read-only review
  of the draft on 2026-12-31 found it "ready with listed changes". It asked for plainer, shorter
  sentences, no contradiction about Python copies of the CUDA interface, a decision recorded by the
  owner, and rst and Markdown code examples kept as documentation. It checked the headers of
  numba-cuda's `cudadrv/enums.py` and `cudadrv/drvapi.py` at ed5d280b96d0443df981e4140f02d6f648d5b6c5:
  both carry an NVIDIA SPDX BSD-2-Clause line, and neither says it is generated. It quoted no NVIDIA
  documentation text; it gave one 6-word excerpt of the `enums.py` docstring to show what the file
  says it follows. Its replacement wording is used here, with the owner's choices below.
- **Owner's choices, 2026-12-31:** (1) docstrings and comments in any open file count, Cython `.pyx`
  and stub `.pyi` files included; headers (`.h`, `.hpp`, `.cuh`), C, C++ and CUDA source files, their
  comments included, and generated files never count. (2) Cython `.pxd` files are treated as headers
  and never count. (3) One owner decision may cover several runs, if it names each run's length, file
  and line. (4) A decision does not carry over to another version of the copy; a new version is
  decided again. (5) A licence's own text, shipped as a notice, is not NVIDIA text; this is new
  policy. The owner did not adopt any further rule on quoting runs in a decision.
- **Second review and the tighter choice 5, 2026-12-31:** an independent review of the pull request
  (#177) found choice 5 too loose: read literally, it covered NVIDIA's own licences and agreements,
  extra text in a LICENSE or NOTICE file, and changed licence text. The owner approved the reviewer's
  tighter sentence the same day, and it replaces choice 5's wording: the text of a licence listed in
  the item, or of one the owner has approved, is not NVIDIA text where it ships whole and unchanged,
  apart from its copyright lines, as the licence or notice of something the course ships. It covers
  no other text in the same file, and no NVIDIA licence, agreement or proprietary notice. The copy
  still carries NVIDIA's copyright line and licence text.
- **What changed:** the checklist item "NVIDIA text", LC-28's text and reason, LC-23's text and the
  checklist's vendor-manual row, which now point to LC-28 as the one exception. "Judged as before" is
  gone: a matching run of 6 or more words that is not found ships only with the owner's decision. LC-28
  says "full commit", names "NVIDIA organisations" in decisions.md as the owner's record of other
  organisations (a new section; none is listed), and says it is the owner's policy, not a legal
  judgement. Quotes and sections are unchanged. The rules that exclude CUDA interface replacements and
  headers from a course are unchanged.
- **Evidence:** `conformance/check.py --base origin/main`, the conformance unit tests and
  `--write-brief` pass. `pages/SITE.sha256` changes in one line, `licensing-checklist.html`, which the
  Pages site renders from the checklist; the site was rebuilt and `pages/check.py` matches it.
- **Pending:** before gpu-python-lab moves its pin to this change, it measures the runtime's runs of 6
  to 10 words, and the owner records decisions for any run that is not found, such as the two 8-word
  runs in the hlog and hsqrt docstrings. Under the tighter choice 5, the 7- and 6-word runs of BSD
  disclaimer wording on numba-memory need no decision where they are Numba's BSD licence text,
  whole and unchanged apart from copyright lines, shipped as its licence or notice; its three 8-word
  import-line runs still need to be found or decided.
- This is technical evidence, not a legal opinion.

## 2027-01-02 · LC-28 binds each runtime release (LC-29)

- **Why:** two independent reviews (2026-12-31 and 2027-01-01) found that the records did not say
  whether LC-28 binds a runtime release. rules.json selects courses only, and the checklist spoke of
  what "the course ships". The remediation policy covers hosted copies and asks to follow the
  checklist, and holds a release for missing evidence. The owner decided on 2027-01-01 to publish
  runtime-gpu v0.1.0-rc.8 as an interim decision (runtime-gpu issue #25), and approved drafting a
  rule change that binds each runtime release from the next one.
- **What changed:** a new checklist item, "NVIDIA text in a runtime release", and its rule LC-29
  (human, `pinned-runtime`). LC-28 binds each runtime release tagged on or after 2027-01-02 (UTC).
  The runtime repository keeps one record for each release in `release/nvidia-text/<version>.json`,
  with the version that `release/manifest.json` gives, at the tagged commit. The record covers the
  files a learner's browser receives or the offline archive holds, apart from the source archives
  the release offers. The release's independent licensing review checks it before the release pull
  request merges. A record found incomplete after the tag is a failed check, handled under the
  incident procedure. An entry for a file whose SHA-256, and the change the build makes to it, are
  unchanged may be copied from an earlier record. A course that pins the release cites that record
  and measures only its own text. For an earlier release, the course answers for the runtime's text
  as before, at its pin move. LC-28 was reworded: a decision names the copy by project, version and
  the SHA-256 of each file that holds a run, as the copy's source archive holds it. It covers those
  files in every course and runtime release that ships or builds from those exact bytes with no
  change to a docstring or comment. Another version of the project, or a file with another SHA-256,
  is decided again. The licence-text sentence also covers what a runtime release ships. LCR-4 says
  that LC-28 binds each runtime release from LC-29's date, and LCR-12 that a missing or incomplete
  record is missing evidence that holds the release. Quotes and sections of existing rules are
  unchanged.
- **Not changed:** runtime-gpu v0.1.0-rc.6 to rc.8 follow the interim decision in #25. Releases
  tagged before 2027-01-02 are not held by LC-29. The runtime release contract is unchanged.
- **Evidence:** `conformance/check.py --base origin/main`, the conformance unit tests and
  `--write-brief` pass. `pages/SITE.sha256` changes in two lines, `licensing-checklist.html` and
  `licence-compliance-and-remediation.html`. This is a content change: the Pages site renders both
  pages from the changed documents. The site was rebuilt, and the site check in `pages/check.py`
  (`verify`) matches it. The full `pages/check.py` runs in this pull request's CI.
- **Review and approval:** an independent, read-only review of the draft on 2027-01-02 found five
  wording gaps and asked for must-fix changes: LC-28 only, not the whole checklist, in LCR-4; a
  start date "on or after" the merge date; one definition of the file SHA-256 and of "unchanged";
  which files the record covers; and the record's exact file name. Its re-check of the revised draft
  the same day found it ready, with two optional nits, which are applied. Approved by the owner on
  2027-01-02, with the reviewer's nine recommendations: the upstream copy and file SHA-256s; the
  merge date; a record file at the tagged commit; a person's check for now, with a machine check as
  a follow-up; file SHA-256s in #25's decision; these records dated; LC-28 only in LCR-4; the
  files a learner's browser receives or the offline archive holds, not the offered source archives;
  and the runtime release contract unchanged for now.
- **Start date check, 2027-01-02:** the latest tags are runtime-gpu v0.1.0-rc.8 (published
  2027-01-01), runtime-linux v0.2.0-rc.5 (commit of 2026-12-27) and runtime-riscv v0.1.0-rc.6
  (commit of 2026-12-29). None is tagged on or after 2027-01-02. runtime-gpu has no open pull
  request; its next release is the first one bound. runtime-linux's and runtime-riscv's open pull
  requests could not be listed from the session that made this change.
- **Pending:** a record-shape check in each runtime's release tools is a follow-up in each runtime
  repository; until then LC-29 is checked by a person. No runtime has a record yet. runtime-linux's
  first bound release needs a record for the Numba copy in its GPU add-on, built from runtime-gpu
  v0.1.0-rc.4. #25 does not cover it.
- This is technical evidence, not a legal opinion.

## 2027-01-02 · LC-28 exception for number lists and unbroken strings

- **Why:** under LC-28 and LC-29 as merged in #178, runtime-gpu
  v0.1.0-rc.9 would need an owner decision for about 2,100 runs that are
  number lists or code strings, such as LLVM's NVPTX intrinsic names and
  PTX instruction strings. Such a decision lapses whenever LLVM or Pyodide
  changes. An independent review of the measurement proposed a class of
  machine strings. A second independent review of that approach found the
  class wider and more judgement-based than needed, and proposed a
  mechanical test instead, with the wording this change uses.
- **Owner's approval:** on 2027-01-02 the owner approved the revised
  approach: "Y if a licensing reviewer agent approves". This pull request
  (#179) is held for that independent review.
- **What changed:** LC-28's checklist item and `text` gain a deliberate
  exception. In a copy from a project outside snowch-labs, a number or
  letter list and an unbroken string need no covering file and no
  decision. A list is a run in which every word is a number or has one or
  two characters, or which uses no more than two different words. An
  unbroken string holds no space, tab, line break or slash, and no hyphen
  joins two words of three or more letters in it. The licence review gives
  the count of each kind per file, with the SHA-256 of the file as it
  ships and the version of the sorting tool. LC-29's item and `text` say
  that a runtime release's record gives the same counts, with the SHA-256
  of the file as it ships. The new `conformance/nvidia_text_shape.py`
  (version 1.0.0) sorts a run's span into `list`, `unbroken` or `other`,
  with unit tests in `conformance/test_nvidia_text_shape.py`. Its tests use
  made-up strings only. The record also names the Python version and the
  Unicode database version the tool ran with.
- **Not changed:** every other run, every run in a course's or runtime's
  own files, and every run in text that a snowch-labs build or patch adds
  to a copy, is found or decided as before. A run with a space in it, as in
  prose, a message or a docstring, stays as strict as before, unless it is
  a number or letter list. An unbroken string is counted wherever it sits
  in the copy, a docstring or comment included. The draft's "declaration
  or argument list" is not in the rule. Quotes and sections of existing
  rules, and the rule count, are unchanged.
- **Stricter than the words, on purpose:** the tool reads any whitespace,
  control or invisible format character, and the blank-looking fillers and
  joiners its notes name, as a space. It reads the slash look-alikes its
  notes name as a slash, and any dash in Unicode category Pd, or one of the
  minus and hyphen look-alikes its notes name, as a hyphen. Only the
  characters named there are treated as look-alikes. A span with no words
  is `other`. A span is one whole run, cut from the same text the words
  were counted in.
- **Evidence:** run over the 2,489 grouped runs of the rc.9 measurement,
  rebuilt in memory from rc.9's served bytes (all 21 files match the
  measurement's SHA-256), version 1.0.0, on Python 3.13.18 with Unicode
  15.1.0, gives counts only:
  - group A (2,136): 251 list, 1,864 unbroken, 21 other;
  - groups B (335), B2 (9) and C (9): all other.
  - On the 2,105 A runs in the four files the second review tested, it
    gives 226 list, 1,863 unbroken and 16 other, the same as that review.
    No B or C run is a list or unbroken.
  - The list class agrees with the measurement's `trivial` flag on every
    run.
  `conformance/check.py --base origin/main`, the conformance unit tests and
  `--write-brief` pass. `pages/SITE.sha256` changes in one line,
  `licensing-checklist.html`, because the Pages site renders that page
  from the changed checklist.
- **Independent review:** a fresh, read-only licensing review of #179 on
  2027-01-02 found the approach, the tool and the rc.9 counts sound, and
  asked for must-fix changes: "a project outside snowch-labs" in place of
  "another project", with text that a snowch-labs build or patch adds kept
  strict; this entry's account of docstrings; and more look-alike
  characters in the tool, with the notes naming them. It also asked that
  LC-29 say "the SHA-256 of the file as it ships", that the record name
  the Python and Unicode database versions, and that a span be one whole
  run. All are applied, and the rc.9 counts are unchanged. The review
  approves the change with them.
- **Pending:** the owner's merge. The rc.9 record is written to the new
  rule after it merges. A change to how the tool sorts runs is a change to
  LC-28 and is reviewed as one.
- This is technical evidence, not a legal opinion.
