# Can we self-host the JSLinux x86-64 demo?

**Hold both the browser emulator and the supplied guest.** As of 16 December
2026, I found no grant in the publisher materials below covering redistribution
of the current x86-64 WebAssembly build and frontend. The public source
release lacks the x86 software CPU needed to rebuild it. I also could not
establish a complete inventory and matching sources for the exact guest.
These are independent gaps. This is a technical assessment for a private
comparison, with no finding of infringement or permission to publish.

## What the publisher offers

- The [VM list](https://bellard.org/jslinux/) advertises Alpine 3.23.2
  on x86-64 with a 256 MiB console launch. The [earlier comparison](../../../docs/linux-rc3-jslinux.md)
  labels its guest 3.23.0. Keep the advertised and measured identities
  separate. Neither pins all the files served during a run.
- The [technical notes](https://bellard.org/jslinux/tech.html) describe a
  TinyEMU-based Emscripten build with a software x86 CPU, VirtIO console,
  9P filesystem and block devices. The source section points to RISC-V.
  The [news](https://bellard.org/jslinux/news.html) dates browser x86-64
  support to 12 January 2026. The [TinyEMU downloads](https://bellard.org/tinyemu/)
  list a source release and a separate precompiled demo from December 2019.
  That demo predates the feature. I checked its listing and HTTP headers only.
- The [FAQ](https://bellard.org/jslinux/faq.html) describes using a VM
  configuration URL with standalone TinyEMU. This leaves remote content
  under upstream control and provides no evidence of mirroring rights.
  An empty `net_url` disables the guest VPN. Browser requests for the
  emulator and guest files can still occur. A link to the upstream demo
  cannot provide a pinned local comparison or an offline lab.

## Why recompiling TinyEMU does not solve this

I inspected the [2019-12-21 source archive](https://bellard.org/tinyemu/tinyemu-2019-12-21.tar.gz)
privately without building or running it. Its observed SHA-256 was
`be8351f2121819b3172fcedce5cb1826fa12c87da1b7ed98f269d3e802a05555`.
The digest identifies the bytes examined. I did not verify a publisher signature.

| Evidence inside that archive | Consequence |
| --- | --- |
| `Makefile.js` lines 33–53 | Browser targets compile RISC-V 32 and 64 only. The 64-bit target uses the RISC-V CPU. |
| `x86_machine.c` lines 1660–1685, 1884 and 1981–1993 | Native x86 opens the Linux KVM device and runs a virtual CPU through kernel calls. Browser WebAssembly has no such host device access. |
| `x86_cpu.c` lines 34–46 | The fallback exits at initialisation and has an empty interpreter. Disabling acceleration cannot supply the missing CPU. |
| `MIT-LICENSE.txt`, file headers and [README](https://bellard.org/tinyemu/readme.txt) §5 | Fabrice Bellard's MIT terms require retaining copyright and permission notices in copies or substantial portions. Check file-specific terms separately, including SLIRP's BSD terms. That licence evidence covers the released material only. |

## What could change the decision

1. **Emulator.** The owner would need documented terms for the exact
   x86-64 engine, loader, terminal and other assets, including the intended
   hosting, modification, caching and offline uses. Obtain versioned inputs,
   notices and build evidence or an authorised binary with adequate provenance.
   A reproducible source build still requires the missing CPU implementation.
2. **Guest.** Independently identify every kernel, boot file, filesystem
   object, package and custom addition. The technical notes describe custom
   software across the demos. [Alpine](https://alpinelinux.org/about/) uses
   musl and BusyBox and records [package licences](https://wiki.alpinelinux.org/wiki/APKBUILD_Reference#license).
   Verify the actual payload, including untracked files and linked libraries.
   For the [Linux kernel](https://docs.kernel.org/process/license-rules.html)
   and any [BusyBox](https://busybox.net/license.html) binaries, plan equivalent
   access to complete corresponding source at the same download location
   under [GPLv2 §3](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html#section3).
   Include applicable patches, configurations, build and install scripts.
   Check notices, licence texts, exceptions and relinking duties per component.
3. **Local experiment.** To isolate guest costs, build a separately reviewed
   amd64 image from pinned inputs for [v64](../../../docs/runtime-profiles.md).
   Verify boot drivers, console, mounts, compiler and a real build under the
   same memory and HTTP conditions. This tests a guest change. It cannot
   establish how the hosted JSLinux engine would perform locally.

No current VM assets were imported for this review, no reverse engineering
was performed and nobody was contacted. No local JSLinux build or mirrored
boot was tested. The [project standard](../../../docs/course-design-guide.md#use-v64-for-browser-guests)
requires v64 for labs. The [distribution hold](../../../docs/licensing/due-diligence.md)
remains. Escalate uncertain rights to the owner for qualified advice before
any import. A release would require fresh [independent review](../../../docs/licence-compliance-and-remediation.md#independent-licensing-review),
delivery checks and separate owner approval.
