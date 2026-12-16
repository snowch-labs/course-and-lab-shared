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
  Do not elect a different licence on behalf of recipients. Test a modified
  library in a locally rebuilt guest before relying on replacement rights.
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

## B. Generated and embedded code

Node and Closure are host build tools for the emulator. The guest toolchain
is distributed separately. Six patches, five local output comparisons and
two rebuilt SeaBIOS ROMs document provenance. Retain both v64 licences,
SoftFloat and Zstandard notices. Inspect helper code emitted by Closure and
the Wasm link for compiler-builtins, libm, stdarch and exception scope.
The dlmalloc and hashbrown version markers match the supplied Rust notices.
Code paths and an application lockfile alone cannot establish completeness.

For the optional infrastructure disk, retain all 21 runc Built-Using source
sets, including go-md2man, blackfriday and netns. The other 18 have matching
name prefixes. Missing symbols do not establish absence. A filename scan
of 44 original and packaging tarballs found two separate NOTICE documents.
Keep both verbatim beside the incorporated copyright records. Preserve the
Debian packaging and patch terms separately from the upstream Apache grant.
The dedicated scan does not classify every vendored file by filename.

## C. Attribution and documentation

- The C guest ships the SASL database plugin and core library. Neither
  declares a direct dependency on libcrypto or libssl. The build uses a
  KTH generator for md5global.h and conditionally links crypto-compat.
  Verify generated material, static inclusions and actual promotional text
  before selecting KTH, historical OpenSSL, Eric Young or Tim Hudson wording.
  Preserve CMU, NetBSD and Bill Paul acknowledgements as described in
  obligations.json. OpenSSL 3 alone does not resolve these older conditions.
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

Review the three questions above against the exact locked artifacts and
actual communications. Record the reviewer, evidence, scope, outcome and
remaining limits. Decide separately how to correct prior distribution and
whether anonymous Pages plus Releases delivery gives equivalent access.
Follow RETENTION.md. The linked release assets are proposals. Test anonymous
access and recovery before enabling binary hosting. Never overwrite rc.2.
