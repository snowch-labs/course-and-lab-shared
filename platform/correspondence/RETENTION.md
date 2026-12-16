# Source access and correction procedure

**Hold distribution.** PR #10's three sibling sites are unavailable and
PR #11's combined-archive proposal needs a separate decision. This work
does not authorise release, deployment, downstream use or data collection.

## Current release recipients

1. Preserve the public rc.2 identity and evidence. The current release
   includes glibc u15. Treat the absent u12 and u14 and additional runc
   dependencies as a present issue for recipients of the offline archive,
   even if the public website never starts Linux. Escalate promptly for
   qualified review of permissions, prior distribution and whether further
   downloads should be paused. There is no assumed warning or cure period.
2. Retain the original archive and original NOTICE. Independently verify
   all source and notice decisions, binary linkage, rebuild instructions
   and replacement rights. Review the actual intended communications.
   The draft supplement supplies two historical glibc packages, additional
   source sets, the selected emulator source, notices and scripts. It
   depends on the original release. See inventories/ for exact contents.
3. After explicit approval only, provide a separate immutable corrective
   release. Prefer also offering complete standalone source. Verify the
   anonymous public downloads, then add version-specific correction links
   to the shared documentation and affected distribution locations with
   owner approval. Prepare notifications for prior recipients and mirrors.
   No contact or publication is part of the audit.
4. Record the issue, affected versions, source checksums, dates and checks,
   failures and corrected URLs. Seek advice on reinstatement if needed.
   Supplying missing files does not itself establish restored rights.

## Proposed delivery for future builds

The relevant licence terms vary. GPLv2 section 3(a) discusses equivalent
access from the same designated place. A different hostname is not
explicitly mentioned. Treat GitHub Pages plus direct GitHub Releases links
as a proposal pending review of the actual download experience. Other
projects' practice does not resolve that question. Review GPLv3 section 6
and applicable LGPL options separately. Include configuration, scripts,
source for incorporated code and relinking materials where required.
Preserve the applicable notices, permissions and replacement rights.
Do not impose a universal three-year term for network distribution.

The following are project controls proposed for approval.

- Bind each runtime, manifest, source and notice bundle to a release,
  target profile, reviewed digest and exact URL. Never repoint a version.
  Keep each available anonymously while its binaries are distributed and
  longer as required by the chosen licence route, prior commitments and
  downstream use. Preserve superseded versions and a recovery copy under
  separate control. Test restoration against retained digests.
- Assign a maintainer per retained version. On release, after migrations
  and weekly, fetch every direct source asset from a clean client without
  credentials, following only normal HTTPS release redirects. Stream each
  to its size and digest, verify membership and links and check keyboard
  access without starting a VM. A HEAD request or logged-in test alone
  is insufficient. Do not cache temporary redirect destinations.
- On missing material, failed anonymous access or a credible licensing
  report, block new distribution, preserve evidence, escalate to the
  owner and qualified reviewer, and request a decision on suspending
  affected existing distribution. Restore only previously reviewed bytes.
  Verify the corrected paths independently before resuming. Contact
  reporters or recipients only with appropriate authority.
- If separate-host delivery is challenged, use the unchanged
  platform/c-dev/site_export.py for the original sibling layout, add the
  separately reviewed corrections, and regenerate inventories. For a new
  runtime use that version's matching exporter. Stage sources first, verify
  all sibling links and files externally, then switch the reviewed local
  index and launch links. Never switch to uncorrected rc.2 or assume a
  sibling layout alone resolves incomplete source.
- Rehosting courses and mirrors are distributors. Check the exact files
  served, terms, contributor notices, advertising and source availability
  independently. Retain a copy or make another reviewed arrangement.
  A shared link does not transfer responsibility. Offline copies need all
  applicable source, build materials, licences and corrections alongside
  binaries. A read-ahead hint file can be shipped separately as project
  code if rights and exact pins are verified. It neither changes the
  guest nor fixes its source obligations.

## Proposed public wording after review

> Browser Linux v64 uses third-party software. Licences, build instructions
> and corresponding source are available without launching Linux or signing
> in. Choose the complete source archive for the C development profile.
> The C supplement requires the matching base archive. Verify each download
> against the SHA-256 shown beside it. The correction for v0.1.0-rc.2
> supplements the original distribution and includes historical library
> sources used by its static programs.

Append the applicable acknowledgements from the reviewed NOTICE.txt,
actual download links and digest table. Do not use this wording until
the described access and all applicable statements have been confirmed.
