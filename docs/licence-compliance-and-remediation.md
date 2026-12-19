# Licence compliance and remediation

## Report a concern

**For private reports and source requests**

Email [chsnow123@gmail.com](mailto:chsnow123@gmail.com) to report a
licence concern privately or request missing source. Use the subject
“Snowch Labs licence report” and include the lab or download URL,
release or commit, profile and affected file if known. A short description
is enough. You do not need to establish a legal violation to request help.

For a non-sensitive problem such as a broken source link, you can also
[open a GitHub issue](https://github.com/snowch-labs/course-and-lab-shared/issues/new).
Issues are public. Keep personal details, private correspondence and
disputed files out of them. Never send credentials. If evidence is
sensitive, ask the maintainer to arrange a secure transfer first.

## Prevent avoidable mistakes

This policy covers source, lessons, media, dependencies, generated files,
guest images, downloadable archives and hosted copies. It also applies
when a course adapts or mirrors shared materials. The project owner is the sole maintainer
for all versions and handles reports directly. There is no deputy.
Before public distribution, verify that a monitored private reporting
route is listed here and reachable from the distribution.

- Follow the [licence checklist](licensing-checklist.md) before importing
  material. Preserve provenance, permissions, modifications and notices.
  Resolve missing rights or conflicting terms before distributing.
- Check the actual files a learner receives. Match binaries to exact
  sources, packaging, build scripts, configuration, licence texts,
  acknowledgements and any required replacement or relinking materials.
  Test access without signing in or starting the guest.
- Keep the [release checks](../platform/distribution/RELEASE.md) mandatory.
  Do not bypass failed checks, relax a test or replace a digest solely to
  obtain a pass. Require independent review of changed inputs and pins.
  A successful build establishes technical evidence. It grants no rights
  or permission to publish.

## Source and binary delivery

Distribute each binary release as a self-contained archive containing
its complete corresponding source, build instructions, notices and
required relinking materials. Publish the same complete source as a
direct download on the same versioned release page alongside the bundle.
Verify the embedded and standalone source against the same reviewed
SHA-256. Never offer a binary-only interval. Source-only corrections
remain available independently of withdrawn binaries.

The owner maintains the versioned release assets and monitors the private
reporting route. No second maintainer, storage backup, independent
custodian or offsite restore is required. Temporary CI restoration tests
still verify archive integrity. Loss of the release host can interrupt
access. Preserve versioned source, notices and checksums for as long as
the binaries are offered and longer where licence terms or commitments
require it.

Host the current release only. Once a new release is live and verified,
retire the one it replaces by withdrawing its bundle and its source
together. Three limits apply.

- Keep any source that a binary still being served depends on. This
  includes a base source copy that a later release or course site points to.
- Keep the rc.1 and rc.2 source-only corrections. They answer for binaries
  that were withdrawn without their source.
- Keep a retired version's source longer where a licence term, a written
  offer or another commitment requires it.

Record each retirement in the [decisions](licensing/decisions.md) with the
tag, the date and what was checked first.

Before release, test the exact bundle and source together. At publication,
after moves and weekly while served, verify anonymous retrieval, hashes,
archive contents and keyboard access without launching a guest. If access
or correspondence fails, suspend affected binary delivery immediately,
keep lawful source available and follow the incident procedure below.
Verify the corrected delivery before resuming.

This policy supersedes staffing and backup requirements in earlier
[retention instructions](../platform/correspondence/RETENTION.md) and
archived release guides, including the [rc.4 build guide](../platform/fast-release/README.md).
It grants no publication or deployment approval.

## Independent licensing review

For each candidate and correction, use an independent licensing subagent
for the project's routine licensing review. This replaces the standing
requirement for human licensing sign-off. The review is automated and
can miss problems. It provides technical evidence and cannot grant
permission, reinstate rights or give a legal opinion.

1. Assign a fresh, read-only reviewer with a separate context and no
   role in preparing the change. Supply the exact commit, version,
   profiles, inventory SHA-256, archives, proposed channels and CI
   evidence. Give access to primary evidence so the reviewer can
   challenge the builder's conclusions.
2. Inspect the delivered files, licence terms, static and dynamic
   links, exceptions, notices, documentation and intended communications.
   Trace source, scripts and relinking paths. Check anonymous access,
   recovery and obligations to earlier recipients. Distinguish local
   simulations from tests of the actual distribution route.
3. Record the review date, reviewer role and independence, identifiers,
   CI run, checks and skips, file-level findings, severity, evidence,
   corrective actions and responsible parties in the PR. Report a
   technical pass or hold and list outstanding distribution decisions
   separately. Keep confidential details private.
4. Require passing full CI, reproducibility checks and a current
   independent pass before distribution. Missing evidence, a disagreement
   or any unresolved blocker keeps the affected distribution on hold.
   Fix findings and repeat CI and independent review for a changed
   candidate, including changes to delivery, notices or reviewed pins.
   Keep earlier verdicts with their original scope.

The owner obtains qualified advice for unresolved rights questions,
including conflicting terms, termination and reinstatement. Record
the basis for resolving each issue. The owner must separately approve
publication and deployment of the exact reviewed materials. CI tests
the build and the publication hold. The maintainer must verify the
independent report and owner decisions before requesting distribution.

## Respond to a report or failed check

1. **Acknowledge and assign.** The maintainer records the receipt time,
   assigns a case owner and acknowledges promptly, aiming for two
   working days. Give the reporter a reference and a date for the next
   update. Escalate formal notices, deadlines and active distribution
   risks to the project owner immediately. Do not wait for acknowledgement
   to contain a problem.
2. **Preserve evidence.** In restricted storage, keep the original report,
   exact distributed files and hashes, licence versions, source links,
   build logs and relevant communications. Record dates in UTC. Limit
   access and personal data to what is needed. Keep private reports out
   of Git, public issues, CI logs and public build artifacts.
3. **Establish scope.** Reproduce the issue from a clean client. Compare
   the affected version and profile with its inventory and upstream terms.
   Check earlier releases, mirrors, course exports, caches and offline
   copies. Separate verified facts from unresolved questions.
4. **Contain.** Block new distribution of affected material during review.
   If required source is unavailable or there is credible evidence of
   unauthorised distribution, the owner or authorised operator must
   promptly suspend affected downloads and deployments. Keep lawful
   source access available. Record when each channel stopped serving the
   affected files. Agents must escalate to the owner for actions outside
   their authority.
5. **Correct and verify.** Recover the exact reviewed source from
   the release bundle or reproduce it against the recorded digest,
   or prepare a separately versioned correction. Preserve original
   release identities. Include missing notices, permissions, source
   or build materials as needed. Add a regression test for the failure,
   rerun applicable CI and full distribution checks, and have another
   reviewer verify the fix against the affected version.
6. **Reach previous recipients.** Identify affected courses, mirrors and
   recipients using existing lawful records. Prepare a correction with
   affected versions, impact, exact source location, hashes and any
   action needed. Obtain approval before contacting others or publishing.
   If individual contact is impractical, review an accessible correction
   notice at the original distribution points with the owner. Record
   delivery, unresolved copies and follow-up. A successor release alone
   cannot correct earlier distributions.

## Confirm rights before resuming

The owner obtains qualified advice on uncertain permissions, termination,
reinstatement or claims. Assess each applicable licence, copyright holder,
work and notice separately. Record the dates of notice, cessation and
correction, the basis for restored or continuing rights, and any remaining
conditions. There is no assumed warning period or exemption for accidental
mistakes or educational use.

[GPLv2 section 4](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html#section4)
provides for automatic termination without a general cure period.
[GPLv3 section 8](https://www.gnu.org/licenses/gpl-3.0.en.html#section8)
provides conditional reinstatement. Its first-notice and cessation rules
have different triggers. The [Linux kernel enforcement statement](https://docs.kernel.org/process/kernel-enforcement-statement.html)
covers participating holders within its stated scope. Never presume it
covers every contributor or another project. Treat response targets in
this policy as internal practice. Follow applicable legal deadlines.

Resume only after documenting rights, independent verification, passing
checks, the response to previous recipients and explicit owner approval
for the specific distribution. Verify public access immediately after
any authorised restoration. If verification fails, suspend affected
delivery again. Approval to merge is separate from publication and deployment.

## Close and learn

Record the finding, reasoning, evidence, reviewer, corrective actions,
approvals and outstanding follow-up with names and due dates. If no
violation is established, record why. Give the reporter a suitable
outcome update through the agreed channel. Retain the decision and
verification evidence for future reviews, honour legal preservation
requirements and remove unnecessary personal information when permitted.
Share a sanitised lesson and update the checklist or tests so the next
maintainer can prevent a recurrence.
