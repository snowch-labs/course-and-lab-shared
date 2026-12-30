# Browser Linux licensing due diligence

For rc.4 see the [approved channels and limits](decisions.md).
Earlier binaries remain withdrawn and rc.3 remains private. This review
does not cover downstream deployments.
[Report a concern or missing source](../licence-compliance-and-remediation.md#report-a-concern).

| Question | Record |
|---|---|
| What was tested and when? | [Review history and evidence](review-history.md) |
| What blocks Linux rc.3 on Pages? | [Rights, delivery work and project safeguards](rc3-pages.md) · [Browser examples](source-distribution.md#browser-examples) |
| Could we host JSLinux x86-64? | [Emulator and guest rights](../../platform/experiments/linux-compare/SELF-HOST.md) · [Private v64 comparison](../../platform/experiments/linux-compare/README.md) |
| What changed in the Debian startup tests? | [Private setup and linking evidence](review-history.md#2026-12-17--debian-startup-performance-probes) |
| How was the public terminal studied? | [Black-box evidence and limits](../../platform/experiments/jslinux-study/README.md) |
| How were kernel and JIT changes tested? | [Private emulator rebuild and obligations](review-history.md#2026-12-17--private-kernel-timing-and-page-compilation-study) |
| Where should source be offered? | [Licence provisions, distribution examples and tests](source-distribution.md) |
| What happens if we make a mistake? | [Enforcement and reinstatement](enforcement.md) |
| How does a course ship manual pages and project manuals? | [Rules for reference material](../licensing-checklist.md#reference-material-shipped-with-a-course) · [Shared manual-set tool](../../platform/manuals/README.md) |
| How does a course check its served files, licences and sources in CI? | [Shared licence check](../../platform/licence-check/README.md) · [The rule](../licensing-checklist.md) (LC-27) |
| Who still needs to decide what? | [Decisions and open risks](decisions.md) |

## Verified technical findings

**rc.1 and rc.2.** The [shared affected images](historical-source.md)
match across both withdrawn versions. Each archive supplied glibc 2.36-9+deb12u15. Static
BusyBox incorporated u14 and static tini incorporated u12. The offline
infrastructure disk also needed a review of runc's 21 Built-Using inputs.
The [historical assessment](../../platform/correspondence/ASSESSMENT.md)
and [correction inventory](../../platform/correspondence/review-lock.json)
cover the exact rebuilds, relinking tests, extra materials and remaining
questions. Both original release pages now provide the same source correction.
Availability does not establish individual receipt.

**rc.3.** The runtime replaces both BusyBox executables with an MIT
init and supervisor linked with musl, Bash with bundled Readline, dash
and selected utilities. Only dynamic tini remains. The historical build
intermediate still contains the original programs. Never distribute it.
Linux, GNU tools and other third-party works retain their own terms.
Review the [component obligations](../../platform/distribution/rc3/obligations.json)
and [build results](../../platform/distribution/rc3/RESULTS.md). The
83 base and 89 additional C package records map to source descriptors
and notices. The checks reproduce assembly from pinned inputs. They do
not establish the rights to every incorporated file or independently
compile every Debian package.

The final disks supply the dynamic client list in libraries.json.
Inspect internal links separately. Debian kmod 30+20221128-1 links
tools/kmod with shared/libshared.la and libkmod/libkmod-internal.la
in Makefile.am. The Debian copyright file lists tools under GPL-2+
and library files under LGPL-2.1+. The guest executable loads libcrypto
3, liblzma, libzstd and libc. Check the compatibility of the elected
terms, including OpenSSL, before distribution. Use the
[relinking test](../../platform/distribution/rc3/relink-kmod.sh) and
the source instructions for changes to the library.

## Project controls

The [independent subagent review](../licence-compliance-and-remediation.md#independent-licensing-review)
replaces routine human licensing sign-off. Retain qualified escalation
for unresolved rights and separate owner control over publication.

Follow the [import checklist](../licensing-checklist.md) and the
[remediation policy](../licence-compliance-and-remediation.md).
[Preflight](../../.github/workflows/release-checks.yml) requires successful
production verification for pull requests touching the listed production
paths. The [read-only build](../../.github/workflows/v64-release.yml)
checks signed inputs, source correspondence, reproducibility, integrity
and real browser behaviour. Documentation-only preflight can pass without
running that build. Record the actual checks, skips and evidence for each
change. A green workflow cannot clear the [open decisions](decisions.md).

When updating this record, distinguish a measured result from an
interpretation, an engineering proposal from an approved decision, and
a project safeguard from a licence condition. Preserve earlier findings
and explain what new evidence changes the assessment.

## Historical source delivery controls

The [source-only procedure](../../platform/source-release/README.md)
binds both historical versions to one reviewed source tar, its external
checksum and a fixed notice. The private backup has a separate digest.
The existing guard on runtime distribution and the historical source
recipe are unchanged. The original single-tag workflow remains held.
The [current decision](decisions.md) records the two public corrections.
Earlier custody requirements no longer apply.

## Protected rc.3 distribution

The [protected workflow](../../platform/binary-release/README.md) proposes
two versioned GitHub Releases. The separate source prerelease permits a
full anonymous download check before offering the offline binary. The
binary itself carries the complete source. Compare its embedded digest
with the standalone tar and retain the outer inventory and detached
digest alongside the offline archive. Review both release descriptions,
including acknowledgements, recovery and licence links. No Pages route
is enabled or cleared by this procedure. The historical corrective source
and current private guest build retain their own review boundaries.

## Security refresh

The [rc.3 security inputs](../../platform/distribution/rc3/SECURITY.md)
identify the kernel, matching development headers, emulator correction and
builder versions. Use the latest private assembly and delivery inventories.
The previous backup covers different bytes. The historical correction uses
its original recipe and keeps its existing digest and separate decisions.

## Purpose-built Linux performance study

The [small Linux trials](../../platform/experiments/small-linux/README.md)
use the reviewed Debian source revision with a different kernel configuration,
built-in drivers, two reduced startup helpers and a repacked private disk.
Keep the [source, decoder and tool evidence](../../platform/experiments/small-linux/REPRODUCE.md)
with the study. Existing rc.3 materials describe a different build. The
experiment grants no additional redistribution clearance. See the
[review record](review-history.md#2026-12-17--purpose-built-linux-and-kernel-compression).

## Private course workload and hardened kernel

The [follow-up study](../../platform/experiments/harden-linux/README.md)
changes the resolved Linux security options and uses rights-reserved
course inputs for private testing. The [input register](../../platform/experiments/harden-linux/course.json)
identifies the specific test inputs without importing the material.
Do not include them in shared archives or Pages. These different kernel
images would require fresh corresponding-source and notice evidence.
See the [dated record](review-history.md#2026-12-17--hardened-kernel-and-c-foundry-workloads).

## Private Fast candidate

The [rc.4 offline review](rc4-offline.md) records the chosen kmod
and compiler terms for the current candidate, Rust provenance,
security limits and the owner-confirmed reporting route.

[The rc.4 build](../../platform/fast-release/README.md) uses the pinned
rc.3 source and site as intermediates. Review the actual Fast kernel,
emulator transformations, reduced startup programs and delivered notices
against the new inventory. Earlier approvals cannot cover changed binaries.
The offline bundle carries its matching complete source. The separate
source downloads are local fixtures. Follow the [current delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery)
for the bundle and standalone source. Verify both against the same digest.

The following commands exercise archive integrity in temporary private
scratch outside Git. Compare the digest with reviewed build evidence.
No storage backup or separate restore record is required.

```sh
python3 -B platform/fast-release/recovery.py backup "$RESULT" "$BACKUP"
python3 -B platform/fast-release/recovery.py check "$RESULT" "$BACKUP" --digest "$DIGEST"
```

For the corrected Fast inventory, use fast-evidence/wasm-evidence.json
for current Rust paths and verify the learner-facing emulator manifest
against actual shipped files. Keep the historical trace separately.
Use the disposable modified-library exercise in the private browser gate
to check that replacement still works without precomputed disk packs.

## Fast verification boundary

The [rc.4 CI wrapper](../../platform/fast-ci/README.md) adds no runtime
component or public distribution channel. The pinned parent recipe and
candidate source inputs remain unchanged. Build tools are used only
inside a disposable environment. Check tool provenance and the exact
output pin on each clean run. Log only public build evidence. Keep
historical corrections, hosting and publication
decisions separate from the protected verification approval.
