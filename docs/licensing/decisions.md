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
on the same site. Earlier delivery proposals below apply only to rc.3.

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
| GitHub Pages for runtime and GitHub Releases for source | Owner-approved preference. The roughly 257 MB runtime fits the [1 GB site limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). Versioned source downloads avoid creating three repositories per release. Browser code would fetch verified chunks from Pages. Ordinary source download links avoid a dependency on Releases supporting browser fetch. | GPLv2 review raises concerns, access tests fail, or retained runtimes approach storage or bandwidth limits |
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
