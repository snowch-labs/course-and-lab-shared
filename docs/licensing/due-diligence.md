# Browser Linux licensing due diligence

**Distribution remains on hold.** This record covers the withdrawn rc.2
and the private rc.3 base and C development profiles. It grants no
permission to ship a course, mirror, runtime or source supplement.
[Report a concern or request source](../licence-compliance-and-remediation.md#report-a-concern).

| Question | Record |
|---|---|
| What was tested and when? | [Review history and evidence](review-history.md) |
| Could OpenBSD reduce the obligations for a C guest? | [Private component review and gaps](../../platform/experiments/openbsd/REVIEW.md) and [direct boot scope](../../platform/experiments/openbsd/REVIEW.md#direct-boot-scope) · [compiler trials](../../platform/experiments/openbsd/REVIEW.md#compile-time-trials) · [Clang and linker probes](../../platform/experiments/openbsd/REVIEW.md#tool-initialisation) |
| What would a smaller OpenBSD build remove? | [Private relink and ROM omission](../../platform/experiments/openbsd/relink/README.md) · [Configuration evidence](../../platform/experiments/openbsd/lean-kernel/README.md) · [X86 LLVM probe](../../platform/experiments/openbsd/lean-llvm/README.md) |
| Can we ship the OpenBSD shell? | [Independent hold and remediation](../../platform/experiments/openbsd/READINESS.md) · [kernel](../../platform/experiments/openbsd/kernel/README.md) · [guest tools](../../platform/experiments/openbsd/userland/README.md) · [shared firmware findings](../../platform/experiments/openbsd/firmware/README.md) |
| Where should source be offered? | [Licence provisions, distribution examples and tests](source-distribution.md) |
| What happens if we make a mistake? | [Enforcement and reinstatement](enforcement.md) |
| Who still needs to decide what? | [Decisions and open risks](decisions.md) |

## Verified technical findings

**rc.1 and rc.2.** The [shared affected images](historical-source.md)
match across both withdrawn versions. Each archive supplied glibc 2.36-9+deb12u15. Static
BusyBox incorporated u14 and static tini incorporated u12. The offline
infrastructure disk also needed a review of runc's 21 Built-Using inputs.
The [historical assessment](../../platform/correspondence/ASSESSMENT.md)
and [correction inventory](../../platform/correspondence/review-lock.json)
cover the exact rebuilds, relinking tests, extra materials and remaining
questions. Withdrawal and a privately tested supplement leave delivery
to previous recipients unresolved.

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

**Shared firmware.** Later inspection for the OpenBSD study found the
generated ACPI table and IBM SHA routines in the reproduced system
BIOS. Revisit the table's licence version and the IBM notice mapping
before distributing these same ROMs in any profile, including Linux.
The [firmware evidence](../../platform/experiments/openbsd/firmware/README.md)
does not establish an infringement or resolve these questions.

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
recipe are unchanged. The owner must verify the evidence behind the
decision hashes, including continuing rights and an independent restore.
A hosted runner discards its local copy. A successful mock publication
does not establish public availability or reach earlier recipients.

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
