# Distribution assessment for the rc.2 correction

**Hold all new distribution.** This technical review started from 9779fea.
The original release has not changed. No independent human sign-off is
recorded. The review covers the correction, the offline archive and the
proposed base and C website. It gives no permissions to downstream labs.

In obligations.json, assessed means a disposition for the stated evidence
and scope. Open means an unresolved component issue. Neither grants
clearance. Several rows refer to the same review question. Retain the full
terms even when no additional advertising statement is proposed.

## A. Library replacement and exception scope

- Installed tini-static matched every byte with u12. Debian package digests,
  the authenticated changelog, the link map and the exact rebuild establish
  technical provenance without relying on the historical buildinfo signature.
  We have not authenticated that separate signature. It remains a supply-chain
  limitation. Keep the original static and dynamic files unchanged.
- The baseline u14 BusyBox comparison omitted diagnostic fields. The
  historical rebuild matches every byte including those fields and the
  separate Debian debug file. The ordinary u15 libc does not cover the
  two historical builds. Keep all three source revisions and build scripts.
  BusyBox's package notice specifies GPLv2. Review the static combination
  under GPLv2 and LGPL 2.1, including the possible section 3 conversion
  route for eligible files, exceptions and section 6 relinking obligations.
  No licence election is made here. Keep this decision distinct from the
  kernel, which loads separate programs. The modified BusyBox also booted
  to a shell as the interpreter of /init in a private initramfs.
- Both static link maps use libgcc and libgcc_eh. See rebuild.json and the
  GCC source descriptor. The Debian GCC notice lists libgcc, libatomic,
  libgomp, libitm, libssp, libstdc++ and libobjc among runtime families.
  Check the actual files and eligible compilation process for GCC Runtime
  Library Exception 3.1. The exception is unnecessary for distributing
  standalone compiler tools under their own terms. Preserve GCC and binutils
  source and GPL texts. Do not apply the exception to all 34 archives.
  Check libbacktrace, the LLVM-derived sanitizers and LGPL libquadmath
  separately. The archive index lists all 4,843 member entries.
- Clang and LLVM are distributed tools. Retain Debian copyright, Apache 2.0,
  LLVM exceptions and file-specific terms and source. The object-output
  exception does not justify omitting compiler notices. Reassess any learner
  program included in a future distribution.
- dependencies.json maps the original file paths to Debian packages by
  digest. Join by package and disk to packages.json. Each SONAME needed
  by a scanned file has a provider on base or its own layer. This cannot
  prove ABI compatibility, paths chosen by the loader, dlopen use or
  replacement rights. Preserve local rebuild, modification and debugging
  rights. Test replacements separately for applicable LGPL versions.
  Do not treat the read-only public disk or its production checksum as
  the only way to use a modified version.

### Replacement results and GCC source terms

replacement.py adds a constructor to a copy of libc-start.o in each
historical libc.a, relinks the rebuilt application objects, checks the
link maps and exercises both outputs on the host. In private Chromium,
replacement.cjs supplied the files over virtio-9p. The verified base guest
printed both markers, ran BusyBox echo and reported the tini version.
The original dynamic BusyBox diagnostic changed only for the invocation
using the modified u15 libc.so.6 through LD_LIBRARY_PATH. Controls before
and after used the original diagnostic. A separate boot test repacked both verified SquashFS
images. In a guest without path overrides, Python loaded the changed
base GMP library via ctypes and a changed C-layer _lzma extension via
import. The observed version and diagnostic both changed. Compression
and decompression passed on original and modified disks. The test
replaced files at their original paths, with fresh private pins. It did
not exercise privileged execution, every ABI, DNS or GPU infrastructure.
Keep library sources, terms and scripts available, including for libraries
loaded at runtime. No restriction on debugging modifications is intended.

### Original compiler evidence

builder-evidence.json records the two buildinfo digests and the results
of matching their output hashes against the known packages. The buildinfo
signatures remain unauthenticated. Independently signed Debian archive
indexes identify both historical Linux header packages, the debug tool
and BusyBox debug package. Its build ID, debug filename and CRC agree with
the installed executable. All 456 DWARF producer entries report GNU C99
12.2.0. The clean historical route uses GCC and GNU binutils with no
third-party compiler plugin. historical-summary.json records exact output
hashes. Both link member lists matched the original comparison.
This supports a GCC-only route. It cannot attest to all intermediate
processing by Debian or grant an exception for unexamined material.

object-terms.json maps the eight distinct static libgcc and libgcc_eh
member names to candidate source files in the pinned GCC 12 tar. addtf3,
letf2, multf3 and unordtf2 have LGPL 2.1-or-later terms with express
permission for linked combinations. Keep the remaining conditions for
standalone redistribution or modification. sfp-exceptions and three unwind
sources refer to GCC Runtime Library Exception 3.1. No matching patch
target appeared in the scanned Debian patch headers. Source names and
local link maps cannot establish which headers, preprocessed code or
compiler plugins the original builders used.

### Startup files and compiler headers

The eight archive members above are only part of the link. link-scope.json
records five separate startup objects per program, their actual hashes
and upstream source candidates. GCC's libgcc/Makefile.in builds crtbeginT.o
and crtend.o from crtstuff.c, which explicitly cites Exception 3.1.
Both programs used stdarg.h, stdbool.h and stddef.h from GCC. BusyBox
also used limits.h and the forwarding headers stdint.h and syslimits.h.
The four substantive headers cite the exception. Retain the full GCC
source and terms. Dependency listings show inclusion, not what survived
optimization. They do not cover every internal header used to build GCC.

The glibc csu/Makefile rule for crt1.o names start, abi-note, init and
static-reloc. The x86 ABI note includes the generic source. Startup
assembly, ABI notes and the crti/crtn candidates carry specific linking
permissions. csu/init.c and csu/static-reloc.c cite LGPL 2.1 or later
without that additional paragraph. Applying a linking permission to all
of glibc or treating all of crt1.o as exempt would be unsupported.

### Two decisions for the independent reviewer

1. For the static BusyBox combination, evaluate LGPL 2.1 sections 5 and 6
   with GPLv2 sections 2, 3 and 6. The proposed route retains original
   terms, states modification and debugging rights, and supplies library
   and application sources with relinking scripts under section 6(a).
   For network delivery also examine equivalent access under section 6(d)
   and GPLv2 section 3. Confirm the notice placement and whether any
   component imposes contradictory restrictions. No section 3 conversion
   or written offer has been made. Review the separate MIT tini combination
   and dynamic library replacement rights independently.
2. For GCC Runtime Library Exception 3.1, decide whether the application
   and library modules meet the Independent Module definition and whether
   all relevant Target Code was produced by Eligible Compilation Processes.
   The byte-identical builds and compiler metadata support a GCC route.
   The exception concerns combining target code. It does not license tools
   or standalone runtime archives generally. Retain the individual terms
   for the four soft-fp sources. If the original process cannot be
   established to the reviewer's satisfaction, consider a successor
   built exclusively from audited inputs with recorded compiler invocations.
   That decision cannot resolve earlier distribution retroactively.

## B. Generated and embedded code

Node and Closure are host build tools for the emulator. The guest toolchain
is distributed separately. Six patches, five local output comparisons and
two rebuilt SeaBIOS ROMs document provenance. Retain both v64 licences,
SoftFloat and Zstandard notices. With Closure v20210601,
disabling library injection and polyfill rewriting reproduced all four
shipped JS hashes. See closure-evidence.json. This comparison addresses
the two compiler features only. Retain all input licences.

Wasm contains compiler-builtins, libm and core_arch path markers for
the recorded compiler revision. dlmalloc and hashbrown markers match
the existing Rust inventory. The additional compiler-builtins and libm
texts include the LLVM exception and individual math attributions.
Retain both core_arch licences. rust_terms.py also collects marked
comment blocks from 72 files in the two builtins source trees and
the wasm32 core_arch scan. This deliberately includes more than a
function-level link analysis would identify. It cannot establish a
complete object graph. Keep the original Rust copyright inventory.
The Rust source package digest comes from the local rustup toolchain
manifest. This check does not independently authenticate that manifest.

For the optional infrastructure disk, retain all 21 runc Built-Using source
sets, including go-md2man, blackfriday and netns. The other 18 have matching
name prefixes. Missing symbols do not establish absence. A filename scan
of 44 original and packaging tarballs found two separate NOTICE documents.
Keep both verbatim beside the incorporated copyright records. Preserve the
Debian packaging and patch terms separately from the upstream Apache grant.
The dedicated scan does not classify every vendored file by filename.

## C. Attribution and documentation

- Both shipped SASL libraries lack direct libcrypto and libssl dependencies.
  Debian-patched plugin rules reference CRYPTO_COMPAT_OBJS for NTLM,
  PASSDSS and SRP, none installed. The implementation is guarded below
  OpenSSL 1.1.0. Synthetic version checks at 1.1.0 and 3.0 produced no
  code. These probes do not attest to the original build flags. Preserve
  the complete historical OpenSSL and SSLeay terms in the source records.
  Review Eric Young, Tim Hudson and OpenSSL clauses before advertising
  those source components or adding plugins.
- The installed core exports the three functions from the implementation
  derived from the RSA Data Security, Inc. MD5 Message-Digest Algorithm.
  Debian build rules include that file and the KTH-derived generator for
  its type header. The local generator emitted typedefs and macros.
  Keep RSA identification and KTH credit for the bundled source and
  generator. This does not imply that the generator itself is installed.
  Keep CMU, NetBSD and Bill Paul acknowledgements.
- The libbsd Provos manual is absent. libwrap imports strcasecmp from glibc.
  Selected USC notices occur in ksu, which is absent. Kerberos DB2 is
  separate from the installed Berkeley DB library. Preserve original
  terms in the source sets. Review Berkeley, USC and Provos statements
  if communications describe the relevant source or features.
- All 179 regular files found under the four images' standard share/doc,
  share/man, share/info and share/gtk-doc paths were copyright records
  matching supplied notice digests. This finding excludes symlinks, other
  paths, help embedded in programs and manuals inside source tarballs.
  Check original manual titles, applicable GFDL invariant sections, history
  and Creative Commons attribution before adapting or separately serving them.
- Berkeley DB 5.3 has two direct consumers here, Python _dbm and libsasldb.
  The complete C source set includes all three source packages and their
  packaging. Provide source access information with all copies, including
  plugin users. Review applications using them indirectly. The base-only
  profile does not mount this disk.

### Documentation scope

document-evidence.json indexes 50 package notices across 17 source families.
It records source descriptors and parts plus 264 candidate members in
original tarballs, including the nested GCC tar. Detection covers selected
document paths, extensions and named assets, with licence terms as signals.
It does not decide applicability from keywords. The unchanged outer packages
retain copyright notices, title pages, images, history and source formats
where supplied. Preserve both GFDL texts. Do not infer that a missing phrase
means a manual has no invariant sections.

- GMP's package notice explains the cover-text omission. GCC cpp.texi is
  a placeholder and gcc.texi points readers to separately distributed
  manuals. The GDB packaging identifies stripped documentation. These
  findings do not extend to all Texinfo files. Keep the original binutils,
  elfutils, GnuTLS, libtasn1, libunistring, MPFR, nano and readline packages
  with their individual grants and any dual-licensing terms.
- Retain original CC attribution, licence URLs and share-alike conditions
  for Kerberos documentation, the GLib menu-model image, MaxMind test
  material and nftables doc/nft.txt. libuv's README has a CC BY grant.
  The GLib notice leaves the creator unspecified. Preserve its metadata
  and obtain a separate review before reusing that image. The libgcrypt
  notice references Creative Commons in a definition of eligible licences.
  This alone establishes no specific CC work.
- No adaptation, standalone export or new manual is proposed. Review
  volume, cover, history, attribution and transparent-copy requirements
  again before publishing separate manuals or adapting upstream material.
  The supplemental correction depends on the pinned original distribution.

## Owner and independent review

Review the three evidence sections above against the exact locked artifacts and
actual communications. Record the reviewer, evidence, scope, outcome and
remaining limits. Decide separately how to correct prior distribution and
whether anonymous Pages plus Releases delivery gives equivalent access.
Follow RETENTION.md. The linked release assets are proposals. Test anonymous
access and recovery before enabling binary hosting. Never overwrite rc.2.
