# Offering corresponding source

Follow the [decision record](decisions.md) and the
[joint delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery).
The earlier proposal for separate hosting concerned rc.3.

Runtime releases under the [runtime release contract](../design/runtime-release-contract.md)
use exact links to source files on the runtime's GitHub release instead
of a download on the same site. The links sit beside each binary, with
size and SHA-256, and on each course page as the contract's section 5
places them. See the
[decision of 2026-12-20](decisions.md#runtime-releases) and the
[placement decision](decisions.md#source-link-placement).

## Downstream rc.4 source access

For the unmodified Browser Linux v0.1.0-rc.4 C development guest,
offer the following from the public course page, accessible by keyboard
without booting or signing in. Place them as the
[runtime release contract](../design/runtime-release-contract.md#its-own-html)
places a runtime's links: once per page in a source block headed
"Source and licences", with a link to that block beside the control
that starts Linux, the main Run (or Build and run) button, and in one line, closed by default, in the
first-start introduction (decision 47, as amended). A course that still has
the link in its header keeps it there until the release that moves it. Once its licensing
recheck is done, the block is one line, closed by default, as the
contract describes (decision 47).

The owner decided this placement on 2026-12-20
([decisions](decisions.md#source-link-placement)). It replaces the
earlier rule of the links immediately beside each launch control.

A course page that lacks its block or its link is handled for that
course only, as for runtime releases. A block that the link beside Run
does not open, with scripts on, counts as a missing link. It is fixed, or that course's
launch is turned off, within 24 hours of the gap being found. At 24
hours an unfixed page has its course's launch turned off until it is
fixed. Other courses and the rc.4 source are not affected. The outage
rule below still applies when the source itself is missing, wrong or
unreachable (contract, section 9, decision 42).

- Link directly to the [complete source tar on the release](https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.4/complete-corresponding-source.tar)
  and the [versioned release with offline bundle](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4).
  Generated repository snapshots and the C supplement alone are incomplete.
- Also offer an equivalent same-site download at no charge. Use a local
  copy or, for courses on `https://snowch-labs.github.io/`, the
  [shared Pages gzip](https://snowch-labs.github.io/course-and-lab-shared/linux/complete-corresponding-source.tar.gz).
  Verify the actual origin after any redirects. Keep reporting, notices,
  component licences and build and relinking directions accessible locally.
  Check links in the runtime index as well as in the course.
- Preserve all notices and credits. Document any course-specific inputs
  and supply any additional source or replacement materials they require.
  This route covers no changes to the guest, toolchain or linking.

### Operator commitment and evidence

The owner accepting this route operates both project paths, maintains
the release and reporting mailbox, and keeps both sources accessible
for every dependent deployment and earlier recipient for the required
period. Record each path, version, digest, responsible operator and
recovery steps before distribution. The shared Pages path is unversioned.
Do not repoint it while any listed course depends on it. Before a move,
stage matching source at the replacement location, migrate every affected
course and retest access. Preserve the original versioned assets.

Note added on 2026-12-20. The owner amended "keeps both sources
accessible" above. The shared Pages copy may come down later, only by
the owner's recorded retirement decision, after no served binary depends
on it. The source file on the rc.4 release then stays as the source for
earlier recipients. It is never deleted. See the
[retirement decision](decisions.md#retiring-superseded-versions).

For example, a proposed course at `https://snowch-labs.github.io/c-foundry/`
can offer the shared gzip and release tar above under the same operator.
The fallback is to restore the pinned course-local mirror. The course owner
must approve the specific URLs and build separately before deployment.
Check the network route under GPLv2 section 3 and the component terms
below. A common domain alone cannot prove equivalent access. Escalate
unresolved rights or access questions for qualified advice.

For runtime releases the owner made this check on 2026-12-20, on the
FSF FAQ and the contract's conditions, without qualified advice. See the
[decision](decisions.md#runtime-releases).

On changes, before deployment, at publication, after moves and weekly
while served, test anonymous access from a clean client. Verify both
downloads against the source embedded in the reviewed offline bundle.
The tar after decompression must be 816,824,320 bytes with SHA-256
`9979ae93bf509671d94be769a554af8a1d70cc9c28f0adfc15f3e3780a6a7e08`.
Check the bundle against SHA-256
`0423afb6242fbd0dab8db1ab16158f88d0217785a92cb5745a1cb0ad234e3dca`.
Validate content, build scripts, licence files and navigation from the
actual serving path. Archive names, HTTP status and HEAD checks alone
cannot establish integrity. Preserve the CI and independent review record.

On an outage, mismatch or broken source link, stop affected distribution
immediately, including direct binary access. Keep lawful sources available,
notify the owner, preserve evidence and assess prior recipients under
the [incident policy](../licence-compliance-and-remediation.md).
Restore verified equivalent access, using the local fallback if needed.
Recheck the route and obtain approval before resuming. A launch guard
or a failed CI run alone cannot withdraw a deployed site.

## What the licences say

- [GPLv2 §3](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html#section3)
  allows equivalent source access from the same designated place for
  object code offered for copying there. Include the preferred form for
  modification and the required build and installation scripts. The text
  does not define the place by DNS hostname. Whether a Pages index and
  separate Releases downloads satisfy that condition for Linux and other
  GPLv2 works remains open. Neither common ownership nor a shared domain
  alone establishes equivalent access. On 2026-12-20 the owner accepted
  release downloads for runtime releases without a qualified opinion
  ([decision](decisions.md#runtime-releases)). That does not settle the
  legal question.
- The [GNU GPLv2 FAQ on separate sites](https://www.gnu.org/licenses/old-licenses/gpl-2.0-faq.en.html#SourceAndBinaryOnDifferentSites)
  describes an arrangement to keep source available and links next to
  the binaries. Assess the actual arrangement, including outages and
  downstream copies. The FAQ is interpretive guidance.
- [LGPL 2.1 §§4 and 6](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.en.html#section6)
  require separate consideration of the library and the combined work.
  Where this version applies, assess §6(a) materials and §6(d) access
  from the same place for network delivery. A shared library replacement
  test alone cannot establish that route. For [rc.4](rc4-offline.md),
  the combined kmod tools use GPLv3 and the internal library uses
  LGPLv3 with the relinking materials under §4(d)(0).
- [GPLv3 §6(d)](https://www.gnu.org/licenses/gpl-3.0.en.html#section6)
  requires equivalent access in the same way through the same place at
  no further charge. It expressly permits another server with equivalent
  copying facilities when clear directions appear next to the object
  code. The distributor remains responsible for continuing availability.
  This provision cannot be assumed for GPLv2-only works.
- Check the applicable LGPL version, modification and replacement
  rights, relinking materials, notices and other component-specific
  conditions separately. No blanket retention period follows from these
  two network delivery provisions.

## Distribution examples checked on 2026-12-16

These are observations from public downloads. BusyBox illustrates a
GPLv2 distribution question for the historical release. It is absent
from the rc.3 runtime.

**Arch Linux.** The [installation mirror](https://geo.mirror.pkgbuild.com/iso/2026.12.01/)
[package list](https://geo.mirror.pkgbuild.com/iso/2026.12.01/arch/pkglist.x86_64.txt)
lists `mkinitcpio-busybox 1.36.1-1`. The [Arch source archive](https://sources.archlinux.org/sources/packages/mkinitcpio-busybox-1.36.1-1.src.tar.gz)
contains PKGBUILD, .SRCINFO, config, the upstream tarball and signature.
The packaging version and release match the list. The upstream archive
hash matches the PKGBUILD entry.

**Ubuntu.** The [24.04.4 desktop manifest](https://releases.ubuntu.com/24.04/ubuntu-24.04.4-desktop-amd64.manifest)
lists both busybox-initramfs and busybox-static at `1:1.36.1-6ubuntu3.1`.
[Launchpad](https://launchpad.net/ubuntu/+source/busybox/1:1.36.1-6ubuntu3.1)
links the corresponding files. The [Ubuntu archive descriptor](https://archive.ubuntu.com/ubuntu/pool/main/b/busybox/busybox_1.36.1-6ubuntu3.1.dsc)
names both binaries and the same version. All three downloaded parts
matched its SHA-256 entries, including the upstream signature file
and Debian packaging.

| Evidence | SHA-256 of downloaded bytes |
|---|---|
| Arch package list | `3defcaea5674be627775d63fd1b84e0a60d4d4d6345f6c7ceaeb4bf29dca9d4e` |
| Arch source package | `26a38bc33af7c71a21b522f9aae98aa70a17b9d13b17c9f170a0a62d35d19697` |
| Ubuntu manifest | `6f32a10ff9e2d2c348f4f69171115287f3c28522d3553dfe907abe25115f5fc6` |
| Ubuntu descriptor | `ffbee3f0383ea5a3e77033c2bcc1978dc9ae00ff8c9d0a362ee32f6e84254be8` |
| Upstream BusyBox tarball in both examples | `b8cc24c9574d809e7279c3be349795c5d5ceb6fdf19ca709f80cde50e47de314` |

To repeat, download the linked files into private scratch storage. Use
`sha256sum`, list the Arch archive with `tar -tzf`, and read PKGBUILD
with `tar -xOf` without executing it. Compare the embedded archive hash
and all Ubuntu pool file hashes against the packaging records. Mirrors
rotate. Log unavailable evidence and date any replacement sample.

**Limits.** These checks demonstrate version-specific sources on
different hosts. They did not authenticate signatures, rebuild the ISOs,
establish transitive completeness, identify the only delivery route or
establish any court or rights holder approval. Our combined downloads
also differ from their individually accessible source packages.

## Browser examples

Checked on 16 December 2026. These observations concern how a learner
can find source. They cannot establish another project's rights, actual
compliance, enforcement history or the probability of a complaint.

- **JSLinux.** We found no corresponding-source offer for the current
  x86-64 Alpine guest on its [VM page](https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256),
  [VM list](https://bellard.org/jslinux/), [FAQ](https://bellard.org/jslinux/faq.html)
  or [news page](https://bellard.org/jslinux/news.html). The
  [technical notes](https://bellard.org/jslinux/tech.html) describe custom
  packages and direct readers to the RISC-V emulator source.
  [TinyEMU](https://bellard.org/tinyemu/) offers its MIT-licensed emulator
  source and older demo downloads. We could not match these to the
  served x86-64 guest kernel, configuration and package sources.
- The [VM configuration](https://bellard.org/jslinux/alpine-x86_64.cfg)
  points to a kernel binary on Bellard's site and a filesystem on VFsync.
  The guest reported Alpine 3.23.0, Linux 6.19.3 and GCC 15.2.0.
  Its welcome message and home README gave no matching source directions.
  The standard paths /usr/src, /usr/share/doc and /usr/share/licenses
  were absent. The configured Alpine package mirrors alone do not show
  which sources reproduce that kernel or any custom packages. We did
  not inspect every file or exclude other ways to obtain the sources.
- **BusyBox.** The [older live demo](https://busybox.net/live_bbox/live_bbox.html)
  links to an archive for GPL components and a BusyBox configuration
  beside the terminal. This is an example of visible directions. We
  did not verify the archive contents or source completeness.

**Implication for this project.** The stronger evidence for Pages plus
Releases is the [FSF interpretation of GPLv2](https://www.gnu.org/licenses/old-licenses/gpl-2.0-faq.en.html#SourceAndBinaryOnDifferentSites).
It supports prominent adjacent directions **and** an arrangement
that keeps matching source available. A link to an upstream mirror
that can rotate independently is inadequate evidence of that arrangement.
This guidance supports testing the chosen design. It cannot approve
our terms, individual components or delivery. Neither a particular
provider nor three separate repositories is prescribed by these
provisions. See the [rc.3 assessment](rc3-pages.md).

## Acceptance criteria for any future host

For rc.4 follow the [joint delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery).
Test the bundle and standalone source privately before publishing them
together. The following additional checks apply to a separately approved
hosted runtime.

1. Bind each profile, release and disk revision to reviewed source URLs,
   sizes and SHA-256 values. Offer base for base and complete for C. Label
   the C supplement as requiring base. Keep the complete offline option.
2. Place direct source downloads and “Licences, build instructions and
   corresponding source” where the
   [runtime release contract](../design/runtime-release-contract.md#its-own-html)
   places a runtime's source links. Provide local notices,
   acknowledgements, inventories and extraction instructions.
3. Before enabling binaries, test keyboard access and anonymous downloads
   from a clean client, without login or boot. Follow normal HTTPS source
   redirects from stable versioned links. Check the final bytes, archive
   contents and package coverage. Verify actual runtime origins, CORS,
   on-demand fetches and corruption rejection separately in Chromium.
4. The owner monitors all retained versions under the
   [current policy](../licence-compliance-and-remediation.md#source-and-binary-delivery).
   If access fails, suspend affected delivery, restore reviewed materials
   and follow the [incident policy](../licence-compliance-and-remediation.md).
   A mirror or downstream lab must verify its own distribution.
