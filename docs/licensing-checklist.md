# Licence review before import and distribution

For a missing source, suspected violation or failed check, follow the
[licence compliance and remediation policy](licence-compliance-and-remediation.md).

- Inspect names and intended sources first. Exclude secrets, private history,
  generated binaries and unverified CUDA interfaces. Resolve unknown rights
  before copying. Public availability alone grants no redistribution permission.
- Inventory code, text, diagrams, fonts, icons, fixtures, tools, transitive
  dependencies, patches and generated outputs. For each record origin URL or
  authorship, exact revision, digest, copyright, licence text, modifications,
  scope (build, test or shipped) and obligations. Check compatibility for
  the intended use. Preserve required notices and attribution.
- Does a source archive have files taken out? Check the four points of the
  [rule](licensing/decisions.md#source-with-files-taken-out). Check first that
  no licence in the archive asks for the full source.
- Review staged diffs and the actual served tree. The starter allows only
  inventoried UTF-8 files under site with the original MIT notice. After
  rights review compare `sha256sum site/*` for the flat example with
  SITE.sha256. Change only reviewed entries in sorted path order. Include
  nested and hidden files if added. A new licence or binary requires an
  appropriate inventory and independent checks before expanding the policy.
- For rc.4 on Pages start with [Pages assembly and verification](../pages/README.md)
  and the [distribution notice](../platform/distribution/NOTICE.md).
  The [rc.2 obligations](../platform/distribution/rc2/NOTICE.md) apply to historical review. Verify source,
  build instructions, notices, checksums and applicable acknowledgements on
  the actual host. Keep corresponding source accessible for the required
  period, including after upgrades. Document retention and responsibility.
- For release candidates and corrections, follow the
  [independent review procedure](licence-compliance-and-remediation.md#independent-licensing-review).
- Record reviewer, scope, decision and evidence in the PR. Any missing rights,
  incompatible terms, unverified inputs or unavailable required sources block
  distribution. Escalate uncertainty to the owner for qualified review.

**Example record.** For the starter’s site/app.mjs, record the shared
commit, Christopher Snow’s MIT notice in site/LICENSE, the matching
SITE.sha256 entry and the result of comparing the served file. Leave the
record pending until the comparison passes and the notice is present.

A digest detects changed bytes. It cannot establish authorship or licence
compatibility. Review changes to inventories, test dependencies and the checks
themselves independently. Re-run [acceptance](lab-acceptance.md) after changes.
