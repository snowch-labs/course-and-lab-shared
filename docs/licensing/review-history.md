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

## 2026-12-16 · Private OpenBSD comparison

[OpenBSD 8.0 in v64](../../platform/experiments/openbsd/README.md)
booted and ran a compiled C program twice. The [technical assessment](../../platform/experiments/openbsd/REVIEW.md)
covers the signed source and binary sets, selected files, CD boot path,
toolchain and existing firmware. Tests reject changed signed data, missing
inputs, changed browser loader, manifest and disk bytes. A staging mismatch
was traced to four empty directories. Matching the original directory
layout reproduced the same hash without changing the verified files.

There is no production input or policy change. The maintainer must trace
the remaining objects and prepare notices including applicable TooLs GmbH
advertising and Carnegie Mellon documentation terms. The owner retains
the rights and distribution decisions. No independent candidate review,
release build or public-host check applies to this isolated experiment.
The historical archive readback lacks the full private ASSETS fixture.
Keep the earlier remediation and distribution holds in place.

## 2026-12-16 · Direct OpenBSD boot and verified disk reads

The [private investigation](../../platform/experiments/openbsd/OPTIMISATION.md)
uses the same signed OpenBSD 8.0 kernel, userland selection, compiler and
verified v64 kit. A project-authored adapter and a data-only CD remove
the two CD boot programs from direct and small modes. The legacy modes
retain them. [Component evidence](../../platform/experiments/openbsd/REVIEW.md#direct-boot-scope)
covers the interfaces, kernel CD mount code and remaining gaps. Both new
manifests reproduced the same ISO. The separate gzip and raw kernel hashes,
116 selected source records, ISO inventory, fresh boot entropy and native
compilation were checked privately. Disk compression changes transfer
encoding only. Private tests rejected altered inputs and kernel bytes,
damaged CD parts and traces for the wrong disk. Local preflight passed.
The historical archive readback was skipped without the full ASSETS set.

The maintainer must complete the kernel, adapter, firmware, toolchain,
linked-object and notice review. The owner retains decisions on rights
and distribution. No production inputs, existing remediation decisions
or holds change. Upstream rebuild, independent candidate review, release
build and public delivery checks remain outside this private test.

## 2026-12-16 · Private OpenBSD compilation trials

The [compile-time study](../../platform/experiments/openbsd/COMPILATION.md)
keeps the signed guest, runtime, firmware, system compiler and linker
unchanged. The [review scope](../../platform/experiments/openbsd/REVIEW.md#compile-time-trials)
covers the new project-authored experiments. Full private readback
verified both signed input lists and sets, the rc.3 offline kit, 116
selected evidence files for each image, the separate compressed and
raw kernel, emulator and ROMs. All 876 and 3,503 respective CD parts
reconstruct the same reviewed ISO. Compilation and diagnostics run in
the guest with no external compiler. No new components are shipped.

The maintainer must finish component tracing, attribution, build and
firmware obligations before considering a distribution. The owner
retains rights and approval decisions. No release build, independent
candidate review or public host check applies to these private trials.
The existing distribution and historical remediation holds continue.

Local preflight and the private preview checks passed. Historical
test_real_archives was skipped because the complete ASSETS fixture was
unavailable. All 12 OpenBSD unit tests passed, including the real kernel
test. Both chunk sizes with compression and the optional cache rejected
tampered input, loader, manifest, kernel, disk and invalid trace cases.
No public workflow or distribution was triggered for these measurements.

## 2026-12-16 · Private OpenBSD tool launch study

The [scope and evidence](../../platform/experiments/openbsd/REVIEW.md#tool-initialisation)
cover original probes, tests and trace analysis on the same pinned
guest. The direct link diagnostic keeps the cc driver's original CRT,
compiler-rt, libc and interpreter. No new third-party code or binary
inputs were added. The signed sets, rc.3 private kit, both layouts,
evidence files and complete CDs passed private readback before testing.
The analyser checked the cc and ld executable hashes against the
inspected extents. Transcripts and images stay outside version control.

The maintainer still needs to trace incorporated components and
finish upstream notices, firmware, build and source review. The owner
retains rights and distribution decisions. This experiment changes no
release materials or public offer. Release CI, independent candidate
review and public-host checks remain outside this private study.
All distribution and historical remediation holds continue.

Local preflight and private preview checks passed with one skip.
The historical Linux test_real_archives requires the full ASSETS set,
which was unavailable. All 19 OpenBSD tests passed with the real kernel.
Both layouts rejected missing and replaced inputs, signature changes,
altered loader, disk, manifest and kernel bytes and invalid read-ahead
traces. A separate repeat confirmed the full driver link command. See
[measurements and remaining work](../../platform/experiments/openbsd/INITIALISATION.md).

## 2026-12-16 · OpenBSD direct guest and private static console

[Independent baseline review and obligations](../../platform/experiments/openbsd/READINESS.md)
for 6d0146f8b9ee4a635fa77d19bab669681b5ed692 returned **HOLD** for both
GitHub Releases and Pages. The 884-file reviewed inventory excludes
the new local console. No candidate CI or public source verification
has taken place. The [CPU experiments](../../platform/experiments/openbsd/CPU.md)
introduce no third-party binaries.

The userland check matched 47 files and a symlink against signed sets,
15 headers, 67 selected records and 172 compiler-runtime source
candidates. A separate scan matched 24 embedded kernel arrays.
Two kernel inventory runs were identical. Both shared ROMs reproduced
byte for byte. The JavaScript and Wasm matched the kit without a new
source rebuild. The kernel and userland notice drafts stay private.

The maintainer must trace remaining incorporated code, resolve sequencer
source revisions, complete notices and applicable acknowledgements,
provide source and replacement instructions and verify recovery.
Review the shared ROM findings for every affected profile. The owner
should seek qualified advice on unresolved terms including the DSDT and
IBM notices. Require a fresh independent review of the final build and
proposed communications, full CI and separate approvals. Earlier Linux
recipient remediation remains open.

The two local Chromium console tests passed. All 32 OpenBSD, kernel and
firmware tests and 50 shared shell tests passed. Both CD layouts rejected
altered input and invalid traces. Local preflight and private preview
checks passed with one skip. The historical Linux test_real_archives
lacked the complete ASSETS fixture. No binary or draft notice bundle is
in Git. No public offer, deployment or release was made.

## 2026-12-16 · Private reduced OpenBSD kernel and LLVM investigation

**Hold distribution.** Starting from `103496746deaa3770c1e519ba88552b7529b5d1b`,
we tested [relinked kernels](../../platform/experiments/openbsd/relink/README.md)
with the same signed OpenBSD inputs, guest tools and direct CD. The
[host bootstrap](../../platform/experiments/openbsd/lean-kernel/README.md)
uses pinned Debian tools. GCC compiled generated attachment data.
Host binutils and the pinned LLD linked the modified kernels. All tools,
extracted originals, modified build files, reports and outputs stay
private. The source-only changes introduce no release asset.

Three configuration runs agreed on six plans. Two local relinks matched
for GENERIC, NOAMD and CORE. Of 24 identified arrays, all four Spleen
fonts remain and all 20 hardware sequences are absent from CORE.
The separate [X86 registration probe](../../platform/experiments/openbsd/lean-llvm/README.md)
reproduced its report. No native LLVM rebuild, complete source rebuild,
cross-host reproduction or final notice review was possible here.
The maintainer must obtain native link maps, check all incorporated
code, compiler exceptions, generated tables, modifications, hardening,
source access, replacement and remaining acknowledgements.

An independent read-only assessment of the private scripts found a
stack overlap risk and unpinned CFILES evidence. We moved the Q35 stub,
pinned all six lists, checked every executable section of ioconf.o and
enforced the LLVM report digest. The corrected CORE lesson passed in
Chromium without fetching either external ROM. Existing shared ROM
questions remain open. The owner must require a fresh independent
candidate review, protected checks and separate approvals for any
distribution. Historical Linux obligations remain separate.

All 46 local OpenBSD tests passed. Browser mutation checks rejected
the altered CORE kernel and wrong raw digest. Direct guest rejection
tests also passed for upstream input changes, trace errors, loader,
manifest, kernel and disk corruption. The broader checks ran out of
scratch space copying a test site, then passed on a larger temporary
volume with the same preview and gates. The Linux rc.2 test_real_archives
was skipped because its five matching ASSETS archives were unavailable.
The rc.3 kit is a different input. No protected production build or
distribution review was run for this experiment.
