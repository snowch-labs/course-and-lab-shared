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
- BusyBox in the boot archive differs from the u14 rebuild in diagnostic
  metadata. Never use the comparison hash in the loader. The ordinary u15
  libc does not cover those two historical builds. Review the combination
  under the applicable GPLv2 and LGPL provisions, including the possible
  LGPL 2.1 section 3 route for covered files and section 6 relinking options.
  Do not elect a different licence on behalf of recipients. The private guest test below demonstrates a
  local relink without changing the verified boot disk. It does not
  replace initramfs testing of a modified PID 1.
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
and after used the original diagnostic. This covers ordinary process-local
replacement, leaving other libraries, plugins, privileged execution and
boot image replacement for separate review.

object-terms.json maps the eight distinct static libgcc and libgcc_eh
member names to candidate source files in the pinned GCC 12 tar. addtf3,
letf2, multf3 and unordtf2 have LGPL 2.1-or-later terms with express
permission for linked combinations. Keep the remaining conditions for
standalone redistribution or modification. sfp-exceptions and three unwind
sources refer to GCC Runtime Library Exception 3.1. No matching patch
target appeared in the scanned Debian patch headers. Source names and
local link maps cannot establish which headers, preprocessed code or
compiler plugins the original builders used.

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

## Owner and independent review

Review the three evidence sections above against the exact locked artifacts and
actual communications. Record the reviewer, evidence, scope, outcome and
remaining limits. Decide separately how to correct prior distribution and
whether anonymous Pages plus Releases delivery gives equivalent access.
Follow RETENTION.md. The linked release assets are proposals. Test anonymous
access and recovery before enabling binary hosting. Never overwrite rc.2.
