# What stands between Linux rc.3 and GitHub Pages?

**Hold both profiles.** Assessment on 16 December 2026 against
[main b105df2](https://github.com/snowch-labs/course-and-lab-shared/tree/b105df23c5eda446be0f3e5837f1f2cfe15b170f).
The [owner approved the hosting preference](decisions.md). Rights to
distribute specific components, the actual download path and release
authorisations remain open. This is an engineering assessment.

## What would break if we copied the site today?

The [Pages build](../../pages/build.mjs) includes guides and the UTF-8 lab.
The [protected publisher](../../.github/workflows/rc3-publish.yml) creates
GitHub Releases only. Neither builds a public Linux terminal with the
reviewed source links. The [current site check](../../pages/check.py)
rejects additional assets and decodes every file as UTF-8. Introduce a
separate pinned binary inventory and verifier. Preserve the strict
text-only boundary for the guides and starter. The [older terminal
proposal](https://github.com/snowch-labs/course-and-lab-shared/pull/10) targets withdrawn rc.2.

We verified the four private distribution tars against the [delivery
inventory](../../platform/binary-release/decision.json) beginning
`d92b04f0`. The offline site's 1,155 members total 255,053,852 bytes.
Its index links to `../sources/complete-corresponding-source.tar`.
Copying only the site drops that file. Adding the file brings the total
to 1,071,325,212 bytes before the existing guides and lab. Check the
[Pages limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
against the complete deployment. The online design avoids relying on this
margin. The embedded source matched the standalone complete tar, SHA-256
`69132ba410db854f4237ced83b5ba0e3f8487fc088f7a28378bbe668409f878a`.

The private build inventory beginning `6c8255b2` and delivery inventory
identify **different packages**. The private site's three sibling links,
sizes and hashes cannot be reused as release links. We compared their
site inventories. Only index.html, BUILD.txt and NOTICE.txt differed
among the checksummed entries. Generate a separate reviewed Pages tree
from the final materials and regenerate its own inventory. Preserve the
offline layout and runtime pins.

## Which questions concern actual licence obligations?

These are unresolved assessments. An open question alone does not
establish a violation.

| Scope | What must be established before relying on the relevant permission |
|---|---|
| Previous distribution | The withdrawn images included static BusyBox and tini using glibc revisions absent from the original archives. Determine affected works, recipients, correction and continuing rights, including any necessary reinstatement. Check overlap with rc.3 by work and holder. Removing BusyBox does not settle earlier obligations. No download count is established. See the [correction record](historical-source.md) and [enforcement analysis](enforcement.md). |
| Base and C development | Check the elected GPL and LGPL versions for kmod tools, incorporated libkmod and helpers together with OpenSSL 3. Confirm file-level permissions, library modification, replacement, relinking and debugging rights. The relink probe passed. A host trial without OpenSSL lost module signature metadata, and changing the tool alone leaves the shared library linked. See [PR 19](https://github.com/snowch-labs/course-and-lab-shared/pull/19). |
| Shared system BIOS | The [later firmware investigation](https://github.com/snowch-labs/course-and-lab-shared/blob/8cdea9d18408e7f8826be6d6670100ebaa524d0b/platform/experiments/openbsd/firmware/README.md) applies to the same SeaBIOS digest beginning `bb35ab61` in both profiles. Resolve the ACPI table's file-level licence version, generation inputs and compatibility, and the exact IBM SHA-256 and SHA-512 notices. The linked routines and table were identified. Merely disabling a device leaves the bytes in the download. A successful OpenBSD boot without ROMs does not validate that change for Linux. |
| Toolchain and attribution | Verify GCC exception eligibility for the actual combinations, distinct soft-fp grants, LLVM scope, headers and documentation. Retain applicable notices and acknowledgements for actual uses and public wording. Preserve Berkeley DB source directions for Python and SASL on the C layer. Check the [obligations](../../platform/distribution/rc3/obligations.json) and [proposed notice](../../platform/binary-release/NOTICE.md). |
| Each delivery channel | Supply the applicable licence texts, notices, exact corresponding source, modifications, build and installation scripts and required relinking materials. Assess equivalent access for each work and keep it available. Check the [network delivery provisions](source-distribution.md) including LGPL 2.1. |

## What the project requires in addition

- The [decision file](../../platform/binary-release/decision.json) holds
  both stages. Four resolutions are pending. The maintainer, controls
  digest, six evidence references and both owner authorisations are unset.
  The binary stage also needs the approved source revision and anonymous
  access evidence. Changing a status alone fails the [publisher checks](../../platform/binary-release/release.py).
- Independent technical review, qualified escalation for uncertain rights,
  pinned evidence, reproducible builds, full CI, security review, protected
  approvals and separate source and binary releases are project controls.
  The licences do not prescribe this workflow. Resolving actual rights
  and delivering applicable source and notices still matter.
- The project couples historical review to rc.3 approval. There is no
  general requirement to publish a particular historical correction tag
  before a distinct release. An unresolved loss of permission affecting
  shared code can independently prevent distribution.
- The [current policy](../licence-compliance-and-remediation.md#source-and-binary-delivery)
  replaces the earlier staffing and storage requirements. Weekly source
  checks continue. The closed [PR 19](https://github.com/snowch-labs/course-and-lab-shared/pull/19)
  reports successful local restores and a simulated three-origin test.
  Its [CI run](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49875657415)
  and independent review covered held preparation. They do not establish
  offsite custody, live availability or clearance of later findings.

## Shortest path under the existing controls

1. In parallel, resolve the component and historical questions above,
   complete security disposition and independent retrieval, and build
   a private Pages preview. Retain local notices, package lists, licence
   texts, build instructions and applicable acknowledgements.
2. Put **Licences, build instructions and corresponding source** and a
   direct download beside every start control, accessible before boot.
   Use stable URLs under the proposed `v0.1.0-rc.3-sources` release.
   Offer base for base and complete for C. Label the C supplement as
   requiring base. Verify the [delivery criteria](source-distribution.md#acceptance-criteria-for-any-future-host).
3. Run full CI and independent review on the exact revisions and
   destinations. Follow the [protected stages](../../platform/binary-release/README.md).
   Verify approved source downloads anonymously before binary access.
   Obtain distinct owner approvals for publishing assets and deploying
   Pages. A browser fetch of an executable chunk is binary delivery.
   Check every live route, disable delivery if source access fails and
   retain the sibling layout for recovery.
