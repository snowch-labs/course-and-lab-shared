# OpenBSD 8.0 licensing assessment, 16 December 2026

**Private evaluation only. Distribution remains on hold.** OpenBSD merits
another engineering round for portable C. In this guest, ksh, Clang, LLD,
compiler-rt and the OpenBSD libc replace the Debian Bash, GCC and glibc
stack. There is no Linux kernel, BusyBox, GCC executable or package manager
in the selected files. This reduces the number of separate GNU components
we would have to support. A system-wide permissive licence cannot be
inferred from those choices. A previous distribution still needs its own
resolution even if a successor changes OS.

## Reduced guest study

The [CORE experiment](relink/README.md) narrowed the firmware review
and tested direct boot without either external ROM. All four sampled
font arrays remain. The original kit still contains the ROMs.
[Configuration evidence](lean-kernel/README.md) counts review leads,
and the [LLVM probe](lean-llvm/README.md) measures registration
references. Neither justifies removing notices from existing bundles.
A native build, final component attribution and a new independent review
are pending. This changes no release decision.

## What was checked

The [reproduction steps](README.md#private-reproduction) give the release URLs.
The Ed25519 key on the [project release page](https://www.openbsd.org/80.html)
matched [the project source mirror](https://github.com/openbsd/src/blob/master/etc/signify/openbsd-80-base.pub).
The builder pins that key and both signed manifests. It verifies the signatures
over their exact bodies and checks all required inputs before extraction.
The amd64 and source manifests share the release key. The two HTTPS sources
do not constitute independent certification of the key.

[The file list](guest.list) selects files from base80.tgz, its nested
var/sysmerge/etc.tgz and comp80.tgz. All modes use the signed-set bsd kernel and
device entries from the amd64 MAKEDEV assignments. Only the raw and
gzip boot CDs add the signed-set cdbr and cdboot and our boot.conf. The hard link to c++ is used to
extract cc and clang. The image contains no separate c++ command. No
third-party code, firmware, executable, source archive or key file is
checked in. The project-authored experiment follows the repository licence
and adapts our [FreeBSD harness](https://github.com/snowch-labs/course-and-lab-shared/tree/ce3f4c17dd11ffeedf6d46eac313ef6b5dead610/platform/experiments/freebsd).
The public verification key in build.py identifies release data.

[evidence.sha256](evidence.sha256) pins 116 selected files in sys.tar.gz
and src.tar.gz. They include the 81 source names resolved from the amd64
CD loader makefile, key included files, userland examples, build rules
and LLVM licence texts. They are retained privately alongside each test.
This check screens changed evidence. It cannot identify every linked
object, generated input, header, copyright holder or licence condition.

| Evidence | Consequence for distribution |
|---|---|
| sys/arch/amd64/stand/cdbr/cdbr.S and cdboot/{conf.c,srt0.S} | John Baldwin, Tom Cosgrove and Michael Shalayeff notices include two-condition BSD terms. Preserve the complete applicable copyright, conditions and disclaimers. |
| cdboot/Makefile lists cd9660.c and conf.c wires its reader into the CD loader. sys/lib/libsa/cd9660.c credits Wolfgang Solfrank and TooLs GmbH. | This path applies to raw and gzip. Clause 3 requires the acknowledgement below in advertising mentioning features or use of this software. Clause 4 restricts endorsement. No general exemption was assumed. |
| sys/lib/libsa/getchar.c and putchar.c carry Regents advertising language. | Review the Berkeley 1999 rescission for those Regents works. It does not waive a separate holder's clause. Retain other required notices and non-endorsement terms. |
| libsa/ufs.c, ufs2.c, alloc.c, open.c, close.c, closeall.c, lseek.c, read.c and amd64 gateA20.c include Carnegie Mellon terms. UFS support is compiled into the loader even when booting from CD. | Retain copyright and permission notices in copies and supporting documentation. The request to return improvements is phrased as a request. Verify against a final link map. |
| sys/lib/libsa/cread.c, libz/zlib.h and the boot makefile | Account for the loader's decompression code even with an uncompressed kernel. Review zlib attribution, preservation of notices and any modified source. |
| sbin/init/init.c, sbin/newfs/newfs.c, selected utility and libc sources, bin/ksh/LEGAL | Regents and other BSD notices apply to selected files. The historic pdksh public-domain description does not clear later edits, libraries or other utilities. Audit the statically included code in /bin and /sbin. |
| gnu/usr.bin/clang makefiles, gnu/lib/libcompiler_rt/Makefile and seven gnu/llvm licence texts | LLVM uses Apache 2.0 with LLVM exceptions and component-specific terms. Preserve applicable licence and NOTICE material and mark changes. Review incorporated third parties. The compilation exception does not exempt distribution of the toolchain. |
| GENERIC kernel and runtime loader | Audit enabled drivers, embedded data, startup objects and libc dependencies per file. No optional firmware set was staged. Absence of an extra package does not rule out incorporated firmware. Check patch status before considering learner use. |
| Shared v64, SeaBIOS and VGA BIOS | The [existing kit](../../distribution/NOTICE.md) records BSD, MIT and embedded terms plus firmware sources, configuration and GPL/LGPL texts. The emulator manifest labels the SeaBIOS ROMs LGPL-3.0. Preserve the full reviewed materials and verify rebuild, replacement and debugging rights for this arrangement. |
| Build and testing | GNU tar, gzip, fakeroot, xorriso, Python cryptography, Node, Playwright and Chromium run on the host. None is packaged as a guest tool. Reassess if shipping a builder or browser. |

For applicable advertising, the exact text from sys/lib/libsa/cd9660.c is

> This product includes software developed by TooLs GmbH.

A notice page alone would not ensure that qualifying advertising carries
the acknowledgement. This is a review note, not a finished notice bundle.

## Direct boot scope

The [direct experiment](OPTIMISATION.md) uses the existing v64 Multiboot
interface. Our adapter interprets one authenticated ELF image and supplies
the boot arguments and entry point in memory. The code uses binary interface
values and instructions authored for this harness. The ABI references were
the signed sys tree, including arch/amd64/stand/libsa/exec_i386.c,
lib/libsa/loadfile_elf.c, arch/amd64/include/biosvar.h, stand/boot/bootarg.h,
sys/reboot.h and the amd64 machdep.c and autoconf.c files, and the v64
CPU implementation. Keep the input sources and their notices for review.
The evidence pins now include the five additional ABI records and the
kernel CD mount implementation. Check attribution and possible derivative
work questions before reusing the adapter in a distribution.

Inspection of the rebuilt ISO with isoinfo confirmed no El Torito boot
entry, cdbr, cdboot, boot.conf or kernel file. The separate kernel is
decompressed and verified before use. The libsa CD loader and its bundled
filesystem readers are absent from this variant. This narrows the specific
TooLs GmbH and Carnegie Mellon findings above. It does not clear those
holders across the rest of the image. In particular the kernel still
reads ISO files. sys/isofs/cd9660/cd9660_vfsops.c carries Regents terms
including binary notice reproduction and non-endorsement. Audit all linked
objects, the remaining drivers, firmware and toolchain before deciding
which acknowledgements and source materials apply. HTTP content coding and
read-ahead do not change the installed bytes or the need for those checks.

## Decision

Continue private engineering. Before distribution, the maintainer needs
a reproducible upstream build or equivalent object-level evidence, complete
attributions and licence texts, a review of source and relinking obligations,
and verification of the actual public offer and recovery plan. Review the
direct path and any smaller kernel independently before choosing them. Ask the owner to resolve
uncertain rights with qualified advice. Follow the [independent review
procedure](../../../docs/licence-compliance-and-remediation.md#independent-licensing-review)
on any candidate. Neither this assessment nor a passing test grants
permission to ship.

## Compile-time trials

The [compile investigation](COMPILATION.md) adds project-authored test
commands, measurement code, short C exercises, disk trace processing and
an optional cache. The cache uses copies returned by the existing pinned
disk reader. Each guest starts with an empty cache. The trace contains
indices and the disk identity, without guest data. The v64 switch changes
a runtime recompilation threshold using the same emulator file. Both CD
chunk sizes use the same ISO. No new third-party inputs were added.
The test invokes the original cc driver and default linker with the same
objects and libraries as before. The temporary files and binaries stay
in the private guest. Never distribute these sites, the kit, prepared
guest state or generated programs from this test. The direct boot review
and distribution hold above still apply.

## Tool initialisation

The [launch study](INITIALISATION.md) reuses the exact private direct
image and signed inputs above. The measurement code, analysis, fixtures
and small C examples are project-authored. Host isoinfo and readelf were
inspection tools only. The trace analysis records file locations, sizes
and hashes. It reads the initialisation tables privately. Neither tool,
guest executables, table bytes nor private logs belong in the repository.

One diagnostic checks a fixed command against the link line from the
guest's own cc driver. It uses the same startup objects, dynamic loader,
compiler runtime and libc. It only links the study's example inside the
guest. Loader tracing lists dependencies of the two verified tools.
The study neither substitutes libraries nor changes the normal build.
Any proposal to rebuild or re-link Clang or LLD, import a different
compiler, or ship prebuilt learner objects needs fresh component and
distribution review. The distribution hold and open items above apply.

## Release readiness and performance probes

The [decision and independent baseline assessment](READINESS.md) link
the new private kernel, userland and emulator checks. This evidence
supersedes any assumption that signed input sets or a working shell
alone suffice. It does not resolve the remaining rights questions.
The console, local HTTP test, sampler, reporting and original test
fixtures are project code. They reuse the existing private guest and
verified bytes. The JIT setting changes timing of generated code
installation in memory. No JIT output, instruction samples, guest data,
notice extracts or upstream source files are tracked. Host nm is used
only for private symbol analysis.
