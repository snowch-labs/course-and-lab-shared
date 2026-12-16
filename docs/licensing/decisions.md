# Distribution decisions and review triggers

**Status on 2026-12-16.** The owner has not approved public distribution
of rc.3. No hosting option below is cleared. See the [evidence](review-history.md)
and [delivery requirements](source-distribution.md).

## Engineering choices

| Choice | Status and rationale | Reconsider when |
|---|---|---|
| Fresh base and optional C layer | Implemented on the integration branch. Removed BusyBox and static tini from the final guest, avoiding those historical static combinations. Keep pinned build inputs and test both profiles. | A dependency, binary, link mode, compiler, feature or disk changes |
| GitHub Pages for runtime and GitHub Releases for source | Preferred proposal. The roughly 257 MB runtime fits the [1 GB site limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). Versioned source downloads avoid creating three repositories per release. Browser code would fetch verified chunks from Pages. Ordinary source download links avoid a dependency on Releases supporting browser fetch. | GPLv2 review raises concerns, access tests fail, or retained runtimes approach storage or bandwidth limits |
| Sibling site and source directories | Implemented privately. Preserves a fallback with adjacent source access. The full set exceeds one Pages site. | A split host fails review or delivery checks. Stage and verify all sources before moving binary traffic. |
| Cloudflare R2 or another object store | Deferred. Can accommodate a shared hostname and configurable CORS but adds infrastructure, access policy and recovery work. | Capacity, caching, origin requirements or review justify the operational cost |
| Offline bundle | Built and checked privately. Contains complete source once and the runtime. At about 1.07 GB it is unsuitable for a single Pages site. | Any runtime, source, notice or build recipe changes |

## Decisions required before distribution

| Responsible party | Open question | Evidence to record |
|---|---|---|
| Owner and qualified reviewer | How should prior rc.2 recipients receive corrections, and what rights remain or require reinstatement? | Exact files, historical linkage and exception analysis, affected channels, approved correction and notification plan |
| Independent reviewer | Are actual linked components, notices, documentation, advertising statements and exceptions covered for each proposed profile? | File-specific assessment against the [obligations register](../../platform/distribution/rc3/obligations.json), including GCC eligibility and library replacement rights |
| Owner and qualified reviewer | Does the proposed network route satisfy every applicable licence, particularly GPLv2 §3? | Reviewed URLs, screens, licence route, access terms and fallback decision |
| Release maintainer | Is delivery reliable and supported? | Security review of pinned versions, anonymous checks, monitoring owner, retention commitments and recovery drill |
| Owner | May these precise materials be distributed? | Reviewed digest, CI run, approved destinations and explicit, separately recorded publication and deployment decisions |

Keep the affected distribution on hold if a decision remains unresolved.
Reopen the relevant entries on a new report, upstream terms change, mirror
move, source outage or new downstream use. Record the old and new
assessment and the reason for the change in the [history](review-history.md).
