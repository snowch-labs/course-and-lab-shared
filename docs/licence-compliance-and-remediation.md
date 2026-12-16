# Licence compliance and remediation

## Report a concern

For a broken source link, missing credit or other non-sensitive concern,
[open an issue with the maintainers](https://github.com/snowch-labs/course-and-lab-shared/issues/new).
Include the lab or download URL, release or commit, profile, affected file
and what you expected to find. A short description is enough. You do not
need to establish a legal violation to request help.

GitHub issues are public. To request private follow-up, post only
“Please arrange a private licence discussion” and a safe way to reach
you, such as a public project contact page. Wait for the maintainer to
agree a private channel before sending evidence. Never post personal
data, private correspondence, credentials or disputed files in an issue.

## Prevent avoidable mistakes

This policy covers source, lessons, media, dependencies, generated files,
guest images, downloadable archives and hosted copies. It also applies
when a course adapts or mirrors shared materials. The project owner
appoints a maintainer for each distribution and a backup for reports.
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
- Retain versioned source, notices, checksums and a separately controlled
  recovery copy. Check anonymous downloads at release, after migrations
  and weekly while served. Test restoration and record results. Apply
  the [retention procedure](../platform/correspondence/RETENTION.md)
  and any longer obligations of the actual licence or offer.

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
5. **Correct and verify.** Restore the exact reviewed source from backup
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
