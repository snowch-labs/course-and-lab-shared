# Offering corresponding source

**Hosting preference approved. Deployment remains on hold.** On
2026-12-16 the owner selected GitHub Pages plus GitHub Releases as the
preferred delivery model. Independent technical review and resolution
of outstanding rights and delivery questions are required. The private rc.3 exporter still places site/
and sources/ alongside each other. See the [decision record](decisions.md).

## What the licences say

- [GPLv2 §3](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html#section3)
  allows equivalent source access from the same designated place for
  object code offered for copying there. Include the preferred form for
  modification and the required build and installation scripts. The text
  does not define the place by DNS hostname. Whether a Pages index and
  separate Releases downloads satisfy that condition for Linux and other
  GPLv2 works remains open. Neither common ownership nor a shared domain
  alone establishes equivalent access.
- The [GNU GPLv2 FAQ on separate sites](https://www.gnu.org/licenses/old-licenses/gpl-2.0-faq.en.html#SourceAndBinaryOnDifferentSites)
  describes an arrangement to keep source available and links next to
  the binaries. Assess the actual arrangement, including outages and
  downstream copies. The FAQ is interpretive guidance.
- [LGPL 2.1 §§4 and 6](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.en.html#section6)
  require separate consideration of the library and the combined work.
  For internal libkmod assess §6(a) materials and §6(d) equivalent access
  from the same place for network delivery. A shared library replacement
  test alone cannot establish that route.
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
   corresponding source” beside every launch control. Provide local
   notices, acknowledgements, inventories and extraction instructions.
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
