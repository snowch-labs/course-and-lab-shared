# Distribution decisions and review triggers

**Binary publication remains on hold.** Follow the
[independent subagent review procedure](../licence-compliance-and-remediation.md#independent-licensing-review)
for each candidate. The owner approved the following three decisions
on 2026-12-16. See the [decision history](review-history.md#owner-decisions-for-rc3)
and [delivery requirements](source-distribution.md).

## Owner decisions for rc.3

| Approved scope | What this means |
|---|---|
| Engineering direction | Continue with the BusyBox-free v64 base and optional C development layer, verified on-demand loading and mandatory licensing and reproducibility checks. |
| Hosting preference | Plan for GitHub Pages to serve the runtime and local notices with direct, versioned links to corresponding source on GitHub Releases. Review equivalent access under GPLv2 §3 and test the actual delivery route before deployment. |
| Retention policy | Keep immutable versioned sources, notices, checksums and separately controlled recovery copies. Assign a maintainer per version. Verify anonymous downloads at release, after migrations and weekly while served. Test restoration and follow the [remediation policy](../licence-compliance-and-remediation.md) if access fails. |

Keep matching source available while binaries are distributed and longer
where required by licence terms or existing commitments. Preserve superseded
versions. The [archived procedure](../../platform/correspondence/RETENTION.md)
describes the retention controls as proposed at the time of packaging.
This decision approves those controls. Implementation and recovery evidence
remain outstanding. The [historical correction](historical-source.md) and proposed public wording
still need separate decisions.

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
| Owner and qualified reviewer | How should prior rc.1 and rc.2 recipients receive corrections, and what rights remain or require reinstatement? | Exact files, historical linkage and exception analysis, affected channels, approved correction and notification plan |
| Independent licensing subagent | Are actual linked components, notices, documentation, advertising statements and exceptions covered for each proposed profile? | File-specific assessment against the [obligations register](../../platform/distribution/rc3/obligations.json), including GCC eligibility and library replacement rights |
| Owner and qualified reviewer | Does the proposed network route satisfy every applicable licence, particularly GPLv2 §3? | Reviewed URLs, screens, licence route, access terms and fallback decision |
| Release maintainer | Is delivery reliable and supported? | Security review of pinned versions, anonymous checks, named maintainer, retention records and recovery drill |
| Owner | May these precise materials be distributed? | Reviewed digest, CI run, approved destinations and explicit, separately recorded publication and deployment decisions |

Keep the affected distribution on hold if a decision remains unresolved.
Reopen the relevant entries on a new report, upstream terms change, mirror
move, source outage or new downstream use. Record the old and new
assessment and the reason for the change in the [history](review-history.md).

## Historical source-only decision

[Publication is held](../../platform/source-release/decision.json).
The protected channel and offline restore checks implement preparation
only. The owner must resolve continuing rights and reinstatement, approve
the recipient plan and notice, assign the retention maintainer and
authorise this exact source-only release separately. Require current
independent review and a documented restore from independent storage.
Keep all runtime distribution decisions separate.

## rc.3 GitHub Releases proposal

Both [stage decisions](../../platform/binary-release/decision.json) are
held. The proposed sources and offline prereleases require separate
approvals. The original private assembly remains ineligible.
Independent review of the separate delivery archives, resolution
of the issues above, security assessment, an independent recovery drill
and fresh review of the actual materials remain necessary. Public source
access must be verified before binary delivery. Pages deployment remains
a separate decision.
