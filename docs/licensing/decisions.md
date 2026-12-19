# Distribution decisions and review triggers

**Only approved versions and channels are in scope.** Follow the
[independent subagent review procedure](../licence-compliance-and-remediation.md#independent-licensing-review)
for each candidate.

## Current owner decision for rc.4 and retained versions

On 2026-12-18 the owner adopted the [joint delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery).
The owner alone maintains releases and handles reports. No deputy or
separate storage backup is required. The owner confirmed monitoring the
reporting mailbox. Retain the temporary integrity tests. See the
[rc.4 offline review](rc4-offline.md) for licensing routes, security
scope and remaining delivery checks.

The [rc.4 prerelease](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4)
offers the self-contained offline bundle and identical complete source.
[Publication verification](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/50303042785)
retrieved both anonymously. The owner separately approved merging and
deploying the [Bash and GCC demo](../../pages/README.md#linux-rc4)
after CI and independent review. Offer the complete source beside Start
on the same site. The historical split-host preference applied to rc.3.

## Retiring superseded releases

On 2026-12-19 the owner decided to host the current release only. The
project cannot host every version it builds. Once a new release is live
and verified, the release it replaces is retired, bundle and source
together. The [delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery)
states the three limits. This replaces the earlier instruction to preserve
superseded versions.

rc.6 replaces rc.4. There is no rc.5 release. Nothing has been retired yet.
Before rc.4 is retired:

- rc.6 must be live on the C Foundry site and pass its hosted check.
- The rc.4 base source copy on the shared site must stay. The rc.6 guest
  is built on it and the C Foundry site offers it as the matching source.
- An independent licensing review must confirm that withdrawing the rc.4
  bundle and source together meets the licence terms for people who
  already downloaded them.

## Downstream delivery of unchanged rc.4

A downstream lab may propose the [shared source arrangement](source-distribution.md#downstream-rc4-source-access)
for an unchanged runtime. The course and the complete source must be on
the same public site under one responsible operator. The source can be
served from the shared project path on that site. Also provide a direct
versioned GitHub Release download. A course can omit its duplicate archive
only after independent review of that exact arrangement. Record the
downstream inventory and both URLs in the course PR.

This option leaves the shared demo and self-contained release unchanged.
It grants no blanket clearance for linking to a separate host alone.
A different origin, operator, version, binary or licensing arrangement
requires a new assessment. Keep a course-local copy if eligibility is
uncertain. Approval of a change to this policy is separate from approval
to distribute any particular build.

## Owner decisions for rc.3

| Approved scope | What this means |
|---|---|
| Engineering direction | Continue with the BusyBox-free v64 base and optional C development layer, verified on-demand loading and mandatory licensing and reproducibility checks. |
| Hosting preference | Plan for GitHub Pages to serve the runtime and local notices with direct, versioned links to corresponding source on GitHub Releases. Review equivalent access under GPLv2 §3 and test the actual delivery route before deployment. |
| Original retention policy | Superseded by the current owner decision above. The [history](review-history.md#owner-decisions-for-rc3) preserves the original decision. |

## Engineering choices

| Choice | Status and rationale | Reconsider when |
|---|---|---|
| Fresh base and optional C layer | Implemented on main in [PR #12](https://github.com/snowch-labs/course-and-lab-shared/pull/12). Removed BusyBox and static tini from the final guest, avoiding those historical static combinations. Keep pinned build inputs and test both profiles. | A dependency, binary, link mode, compiler, feature or disk changes |
| GitHub Pages runtime with source only on GitHub Releases | Historical rc.3 proposal. See the [current downstream conditions](#downstream-delivery-of-unchanged-rc4) for rc.4. | Reassess equivalent access and continued availability for each new channel. |
| Sibling site and source directories | Implemented privately. Preserves a fallback with adjacent source access. The full set exceeds one Pages site. | A split host fails review or delivery checks. Stage and verify all sources before moving binary traffic. |
| Cloudflare R2 or another object store | Deferred. Can accommodate a shared hostname and configurable CORS but adds infrastructure, access policy and recovery work. | Capacity, caching, origin requirements or review justify the operational cost |
| Offline bundle | Built and checked privately. Contains complete source once and the runtime. At about 1.07 GB it is unsuitable for a single Pages site. | Any runtime, source, notice or build recipe changes |

## Decisions required before distribution

| Responsible party | Open question | Evidence to record |
|---|---|---|
| Owner and qualified reviewer | If a historical issue affects this distribution, what permissions or remedies are needed? | Exact files, historical linkage and exception analysis, affected channels, published corrections and any applicable notices |
| Independent licensing subagent | Are actual linked components, notices, documentation, advertising statements and exceptions covered for each proposed profile? | File-specific assessment against the [obligations register](../../platform/distribution/rc3/obligations.json), including GCC eligibility and library replacement rights |
| Owner and qualified reviewer | Does the proposed network route satisfy every applicable licence, particularly GPLv2 §3? | Reviewed URLs, screens, licence route, access terms and fallback decision |
| Owner as sole maintainer | Is delivery reliable and supported? | Security review, monitored reporting route, anonymous checks, versioned inventories and embedded source comparison |
| Owner | May these precise materials be distributed? | Reviewed digest, CI run, approved destinations and explicit, separately recorded publication and deployment decisions |

Keep the affected distribution on hold if a decision remains unresolved.
Reopen the relevant entries on a new report, upstream terms change, mirror
move, source outage or new downstream use. Record the old and new
assessment and the reason for the change in the [history](review-history.md).

## Historical source-only decision

The source-only corrections are available on the original
[rc.1](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.1)
and [rc.2](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.2)
tags. Keep those downloads available. The earlier [single-tag workflow](../../platform/source-release/decision.json)
remains held. Do not dispatch it for these corrections. Keep historical
rights questions on record for any affected distribution review.

## rc.3 GitHub Releases proposal

Both [stage decisions](../../platform/binary-release/decision.json) are
held. The proposed sources and offline prereleases require separate
approvals. The original private assembly remains ineligible.
Independent review of the separate delivery archives, resolution
of the issues above, security assessment, source retrieval checks
and fresh review of the actual materials remain necessary. Public source
access must be verified before binary delivery. Pages deployment remains
a separate decision.
