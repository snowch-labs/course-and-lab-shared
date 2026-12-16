# OpenBSD 8.0 amd64 direct CD userland review

**Hold distribution.** This is a private input and linkage check. It does
not grant redistribution rights. It covers files in [guest.list](../guest.list).
See the [parent assessment](../REVIEW.md) for kernel and firmware scope.

Use the [private setup](../README.md#private-reproduction), GNU tar and
GNU ar. Set TMPDIR outside Git to private scratch storage. The checker
uses the builder's signed manifests and pins, reads the verified 256 KiB
layout, and briefly unpacks selected sources and a static archive.
It runs the pinned etc/ttys.pty generator under host sh. It executes no
guest binaries. Do not upload these private inputs or extracts.

```sh
python3 -B platform/experiments/openbsd/userland/audit.py "$OPENBSD_INPUTS" "$DIRECT_SITE"
```

[Sector offsets and lengths](sectors.txt) came from the reviewed Rock
Ridge directory listing. The checker binds them to the exact ISO hash.
[The inventory](inventory.txt) records path, signed file digest or link
target, ELF type or file category, then direct DT_NEEDED names. The
archive row gives member count and the digest of the ordered names
joined with line feeds. Review changed bytes before changing these pins.

## Findings

* All 47 regular paths matched signed base80.tgz, nested var/sysmerge/etc.tgz
  or comp80.tgz bytes. The machine link resolves to amd64. All 15 installed
  headers match the signed source trees exactly. Preserve original notices.
  Group and login.conf matched directly. The amd64 ttys prefix and generated
  pseudoterminal lines reproduce ttys. The passwd file matches the nested
  set. Its original generation was not reproduced.
* Ten /bin and /sbin paths have no DT_NEEDED entries. sh and ksh share
  bytes, as do mount_mfs and newfs. ELF type DYN alone cannot establish
  dynamic linkage. Obtain static link maps, including libc, startup
  objects and support libraries. Check individual edits to ksh beyond
  its historical public-domain statement.
* uname needs libc. Clang and LLD each need libc++, libc++abi, libpthread,
  libm and libc. libc++ also needs libc++abi. The latter lists no needed
  libraries but gnu/lib/libcxxabi/Makefile selects libunwind.cpp. Account
  for that code. lib/librthread/Makefile builds pthread. The runtime
  loader's makefile also takes string routines from libc.
* The 192-byte xxHash table from gnu/llvm/llvm/lib/Support/xxhash.cpp
  matches the signed cc at byte 37,832,528 and ld at byte 5,009,920.
  Carry the full Yann Collet (2012–2023) two-condition BSD copyright,
  conditions and disclaimer in the binary documentation or accompanying
  materials. The byte match is strong evidence for inclusion and does
  not identify which routines are reachable.
* The six startup objects are relocatable. lib/csu/Makefile compiles
  crt0.c for crt0.o and rcrt0.o with different flags. Review the separate
  begin and end variants and their included amd64 definitions.
* [Compiler runtime source candidates](builtins.sha256) follow all 172
  archive members in order. Resolve object stems against the signed
  compiler-rt builtins tree, preferring x86_64 assembler then C before
  generic and cpu_model sources as indicated by the build rules.
  The check verifies ordered stems and source bytes. It cannot prove
  object equivalence. trunctfhf2.c and extendhftf2.c explicitly reference
  legacy MIT and University of Illinois dual terms. Preserve the applicable
  text and copyright records. Do not treat every file as Apache-2.0.
  The LLVM compilation exception does not exempt the distributed tools.

## Notice decisions still required

[Selected evidence](evidence.sha256) pins 67 source records including
build rules and the seven LLVM licence files. The following clause 3
advertising leads remain on the direct path. Check contribution and
communication scope before applying them. Reproduce applicable binary
copyright notices, terms and disclaimers separately. Respect restrictions
on endorsement.

| Signed source | Evidence and acknowledgement subject |
|---|---|
| lib/csu/crt0.c | Both startup variants, Christopher G. Demetriou for the NetBSD Project |
| lib/csu/crtbegin.c and crtbeginS.c | Both begin variants, Paul Kranenburg |
| lib/csu/amd64/md_init.h | Included from startup sources, NetBSD Foundation and contributors |
| libexec/ld.so/amd64/rtld_machine.c | Selected runtime loader implementation, NetBSD Foundation and contributors |
| usr.bin/uname/uname.c | Shipped utility, Winning Strategies, Inc. |

Before shipping, obtain exact object provenance and linked component
lists, inspect generated and included code, finish full copyright,
attribution and source obligations, and independently review the actual
bundle and communications. The maintainer owns these checks. Escalate
uncertain rights to the owner. This evidence is not a public notice.

## Private notice draft

Run `python3 -B platform/experiments/openbsd/userland/draft.py "$OPENBSD_INPUTS" "$SCRATCH/user-notices"`
with an unused output directory. The generator verifies the signed inputs
and all 239 source pins and keeps the seven complete LLVM licence files,
ksh LEGAL and candidate comment blocks in a private review file. Its
SHA-256 was `88ea38f42bbbbaa428dc983024a49cee542e0cd0954c1308727794cb7bef6ec5`.
It flags 25 records without hits. Manually reconcile all entries, including
those hits, against the actual linked objects. The scan can miss unusual
comment styles or include unrelated material. Never ship this draft.
