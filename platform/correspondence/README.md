# Browser Linux source correction, private review

The original investigation used the modular staging proposal in PR #11.
This follow-up starts at 9779fea on main. See the [technical assessment and
remaining decisions](ASSESSMENT.md). No release or hosting change is approved.
Only evidence and tooling are tracked here.

Start with the [ranked review and archive digests](REVIEW.md). The checkpoints below are chronological.

## Current verification

The [historical rebuild](builder_evidence.py) matched all installed bytes
of BusyBox and tini-static and the separate BusyBox debug file. The older
diagnostic differences below refer to the baseline using newer headers.
See the [two outstanding decisions](REVIEW.md) before any distribution.

## First audit checkpoint

The anonymous HTTPS release download streamed to SHA-256
`d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a`.
The matching private archive passed 780 internal digest checks. All 210
binary package cache entries matched their recorded digests, version and
notice pins. [Package evidence](packages.json) covers 121 guest and 89
development inputs. Three installed files were compared byte-for-byte
against files inside the matching .deb. These checks cannot prove all
upstream terms or rule out additional static incorporations.

| Installed file | Evidence | Consequence |
| --- | --- | --- |
| boot.cpio bin/busybox | Static ELF. Package Built-Using specifies glibc 2.36-9+deb12u14 | Supply u14 and relinking materials |
| base usr/bin/tini-static | Static ELF. Build record matches binary package digest and names libc6-dev 2.36-9+deb12u12 | Supply u12. Verify builder signature independently. Evaluate removal in a new image only |
| gpu-infra usr/sbin/runc | Dynamic ELF with compiled Go code. 21 Built-Using entries. Module strings identify the program but no complete dependency list | Preserve all 21 source sets pending linkage review. Do not infer every tool is embedded |

The ordinary glibc u15 source cannot substitute for either historical
revision. Debian archive signature verification via sqv and pinned index
digests established both historical source packages and both development
archives. [Historical records](historic.json), [development packages](dev.json)
and [64 files for 21 runc inputs](extra.json) record the digests.
The historical snapshot dates intentionally precede current package
versions. This verifies archived signatures and hashes, not freshness
for installation today. The buildinfo came from the listed HTTPS archive.
Its digest and matching binary hash alone do not authenticate the builder.

The relink probe compiled tini 0.19.0 with host GCC and Linux headers,
using the authenticated u12 sysroot. The same object linked twice against
each selected libc.a with identical outputs per revision. All four reported
version 0.19.0. Output digests were
`7f925e6095e69ed6157f1f019159b766ace614bb03039e8e00ad756266c38a63`
and `ad12b7eb1f7ea8e749774b1a8cf1362d27fe5617218a57029a20dea80e8fde4e`.
This demonstrates replacement, without reproducing Debian's exact binary.

Remaining work includes other static inputs and exceptions, package-specific
notices, additional relinking verification, source-only bundles, local Pages
staging, retention and rejection tests. Keep all binary publication on hold.

## Second checkpoint

The [private candidate lock](review-lock.json) identifies the original runtime
and hypothetical review tag. No such assets were uploaded. File inventories
are in inventories/. Two local generations under different destination paths
produced identical SHA-256 lists. Full readback verified every hardlink target
and regular member digest. Both the public release digest and the historical
NOTICE remain unchanged. Review assets are separate and **not approved**.

| Asset | Tar bytes | Entries before checksums | Unique data members |
| --- | ---: | ---: | ---: |
| Base | 528,947,200 | 658 | 607 |
| C supplement | 684,666,880 | 376 | 326 |
| Complete sources | 856,862,720 | 923 | 753 |
| Offline | 1,138,032,640 | 938 | 768 |
| Corrective supplement | 81,295,360 | 384 | 333 |

Hardlinks preserve conventional descriptor-relative filenames for identical
bytes with matching modes. The original offline runtime members appear only
in the offline variant. The selected v64 source export includes generators,
vendored source and the upstream test file needed by the patches. All six
patches applied in order in an empty extraction. The initial omission of
tests/devices/acpi_tables.js was caught before generating these candidates.
Cargo.lock in the matching local build names just v86. This does not
enumerate Rust standard library inclusions. The latter remain a review gate.

The BusyBox build initially failed on removed networking declarations in
host kernel headers. With the pinned rc.2 linux-libc-dev package and the
u14 sysroot, Debian's static configuration built and ran a smoke command.
The link map selected u14 libc.a. The resulting binary hash was
`73590775db4af714190deb24435785b12d701a3a4ac4099e8aa937be74e8aaf4`.
This verifies a rebuild route, not equivalence with Debian's build.
Keep the original binaries. Test removal of tini-static on a separate
guest revision with boot, PID 1, signals, process reaping and package
inventory regression checks before any such change.

The [ELF inventory](elf.json) covers four SquashFS images, with 659
dynamic candidates, 441 other ELF objects, 34 archives and two static
candidates, the dynamic loader and tini-static. The earlier CPIO probe
separately covers BusyBox. The scan checks ELF dependencies, not every
incorporated object or every file in the CPIO.

The proposed [notice](NOTICE.txt) includes the CMU SASL acknowledgement
and the exact Bill Paul statement from the shipped C header crypt.x,
alongside the existing NetBSD statement. [Open issues](obligations.json)
distinguish clauses requiring more evidence. No copyright finding follows
just from a keyword in a package notice. The raw package notices and
licence texts stay available on the local review site.

The local modular preview is 259,658,309 bytes. Chromium keyboard access
to the notices and both direct download links passed before any boot.
All 25 local acceptance tests passed, including synthetic responses
and real archive readback. The links target unpublished assets. Anonymous
public source availability, independent reproducibility, static object
classification, delivery approval and retention remain unresolved.

## Reproduce privately

Use this review revision. Debian amd64, Python 3.12,
Debian archive keyring and sqv, curl, xz, dpkg-dev, make, GCC, binutils,
unsquashfs, zstd, Git, Node 22+ and Chromium were used. Install the existing
locked Playwright dependency from templates/minimal-lab/tests. The original
build caches are content-addressed by .deb SHA-256. The checkout argument
is the matching patched v64 checkout with the upstream commit available and
its five built JS and Wasm outputs. Use private scratch outside the repository.
From platform/correspondence with archive, guest_cache, c_cache and checkout
set, run the following. Keep all generated outputs private.

```bash
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
printf '%s  %s\n' d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a "$archive" | sha256sum -c -
python3 inventory.py "$archive" "$work" "$guest_cache" "$c_cache"
cmp packages.json "$work/packages.json"
python3 history.py "$work"
python3 dev.py "$work"
python3 ../c-dev/site_export.py "$archive" "$(cut -d' ' -f1 ../distribution/rc2/SHA256SUMS)" "$work/sites"
python3 extras.py "$work" "$work/sites/v64-0.1.0-rc.2" "$guest_cache"
for name in historic dev extra; do cmp "$name.json" "$work/$name.json"; done
python3 trace.py "$work" "$guest_cache"
python3 provenance.py "$archive" "$checkout"
tar -xf "$archive" -C "$work" runtime/guest/{dns,c-dev}.sqfs
python3 scan.py "$work"
cmp elf.json "$work/elf.json"
mkdir "$work/audit"
tar -xf "$archive" -C "$work/audit" --wildcards 'runtime/guest/*.sqfs' SHA256SUMS
python3 scan_dependencies.py "$work/audit" "$guest_cache" "$c_cache" > "$work/deps.json"
cmp dependencies.json "$work/deps.json"
python3 document_scan.py "$archive" > "$work/document-evidence.json"
cmp document-evidence.json "$work/document-evidence.json"
python3 scan_notices.py "$work" "$archive" > "$work/notices.json"
cmp upstream-notices.json "$work/notices.json"
src=$work/sites/v64-base-sources-0.1.0-rc.2/licences/sources
tar -xOf "$archive" SHA256SUMS > "$work/archive-SHA256SUMS"
# Use a combined content-addressed cache of the guest and C package inputs.
# Use a dedicated work directory for the exact rebuild and relink tests.
# Leave the baseline comparison in the original work directory.
python3 rebuild.py "$work" "$src" "$cache"
mkdir "$work/exact"
cp "$work"/{archive-SHA256SUMS,tini-static,busybox,libc6-dev_*.deb} "$work/exact/"
LC_ALL=C python3 builder_evidence.py "$work/exact" "$src" "$cache"
cmp builder-evidence.json "$work/exact/builder-evidence.json"
cmp historical-summary.json "$work/exact/historical-summary.json"
bash relink.sh "$work" "$src"
bash busybox.sh "$work" "$src" "$c_cache/74a9d4063a3f3a6d1851b0d7fb894b5612a5ec2f10cae48a7733ba9ab2e2dfe1"
# Pinned with the Rust 1.97.0 x86_64 Linux rustup component manifest.
rust="$work/rust-src-1.97.0.tar.xz"
curl --fail --location --proto '=https' --proto-redir '=https' -o "$rust" \
  https://static.rust-lang.org/dist/2026-07-09/rust-src-1.97.0.tar.xz
python3 rust_terms.py "$rust" > "$work/rust-terms.json"
cmp rust-terms.json "$work/rust-terms.json"
python3 object_terms.py "$src" > "$work/object-terms.json"
cmp object-terms.json "$work/object-terms.json"
tar -xf "$archive" -C "$work/audit" --wildcards 'licences/c-dev/sources/cyrus-sasl2_*'
python3 sasl_check.py "$work/audit" > "$work/sasl-evidence.json"
cmp sasl-evidence.json "$work/sasl-evidence.json"
for i in 1 2; do python3 assets.py "$archive" "$work" "$checkout" "$work/set$i"; done
cmp "$work/set1/SHA256SUMS" "$work/set2/SHA256SUMS"
ASSETS="$work/set1" python3 -m unittest -v
python3 delivery.py "$archive" "$work/set1" "$work/preview"
python3 guard.py "$work/preview"
# The trusted, patched checkout needs its pinned Closure jar and Java.
python3 closure_check.py "$checkout" "$work/preview" > "$work/closure-evidence.json"
cmp closure-evidence.json "$work/closure-evidence.json"
export NODE_PATH="$PWD/../../templates/minimal-lab/tests/node_modules"
export CHROMIUM=/usr/bin/chromium
python3 -m http.server 8432 --directory "$work/preview" --bind 127.0.0.1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
node browser.cjs
node ../profiles/browser.cjs http://127.0.0.1:8432/
# Fresh rebuild.py trees only. Use a scratch path without spaces.
tini_root=$(dirname "$work"/exact/compare-*/tini.o)
busy_root=$(dirname "$work"/exact/compare-*/source/b/static/busybox_unstripped.map)
python3 -B link_scope.py "$src" "$tini_root" "${busy_root%/source/b/static}" > "$work/link-scope.json"
cmp link-scope.json "$work/link-scope.json"
python3 replacement.py "$tini_root" "${busy_root%/source/b/static}" \
  "$work/audit/runtime/guest/base.sqfs" "$work/probes"
node replacement.cjs "$work/probes"
kill "$pid"
trap - EXIT
mkdir "$work/web"
python3 ../profiles/stage.py "$archive" "$work/web/site"
python3 boot_replacement.py "$work/web/site" "$work/probes/busybox"
python3 disk_replacement.py "$work/web/site" "$work/web/private"
python3 -m http.server 8432 --directory "$work/web" --bind 127.0.0.1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
node disk_replacement.cjs
```

The first verification of rc.2 also streamed the actual public URL through
curl -fsSL with --proto '=https' and --proto-redir '=https' into sha256sum.
The calculated digest matched the private copy exactly. Site staging uses
the original Pages proposal's inventory guard before adding the local review
index. Existing sibling exporter and original release notices are untouched.

The replacement checks use purpose-built, private binaries. The first
supplies files over virtio-9p and the second runs a separate loopback
server with a temporary initramfs and matching local pins. It verifies
the original profile first. Neither output belongs in a release or
public site. The review archives include the test scripts and the
[private disk example](disk_replacement.py), with no test binaries.
The latter needs mksquashfs with XZ and LZ4 support. Allow scratch
space for the expanded C disk. Avoid spaces in the build path.

## Additional evidence and blockers

- The signed Debian 12.14 index matches the three exact package hashes.
  Inside the authenticated tini package, changelog.Debian.amd64.gz
  independently states it was rebuilt against glibc 2.36-9+deb12u12.
  The separate buildinfo signature was not independently authenticated.
  This does not affect the signed binary changelog evidence.
- The scenario compiler runs exec tini by name.
  Its namespace tests expect PID 1 and signal behaviour. Retain dynamic
  tini even if static removal is eventually approved.
- All seven final output digests matched the emulator manifest, five matched
  the local built files, and both firmware ROMs rebuilt byte-for-byte from
  supplied SeaBIOS sources. Independently rebuilding the entire Wasm and
  Debian toolchain remains outside this evidence.
- Fast single-thread Zstandard level 1 compressed the 856,862,720-byte
  complete tar to 830,822,216 bytes. Retain plain tar for this draft.
- [Operating policy, correction plan and wording](RETENTION.md) requires
  owner and legal decisions. The guard rejects release while the record
  is unapproved or classifications remain open. The protected publisher invokes the guard
  after owner verification. Never treat them as publication approval.
  The retained-release verifier is pinned to this one proposed asset set.
  Validate each additional release against its own reviewed lock and URLs.
  Anonymous delivery of future files is simulated only. No weekly check
  has been scheduled.

## Installed static archive and Go review

The [archive member index](static-evidence.json) maps all 34 C development
archives byte-for-byte to seven Debian packages, including their original
source descriptors and notices. There are 4,843 member entries, counting
duplicates. Six glibc compatibility archives are empty. Treat the other
28 as distributed object code even before a learner links anything.
Check each source file and actual use before applying an exception.
The toolchain itself, an archive and a program built with that archive
can have different obligations.

The [runc evidence](go-evidence.json) matches names in the installed
.gopclntab to 18 of 21 Built-Using prefixes. The runtime.main prefix
is evidence of Go runtime code, not inclusion of the whole compiler.
No match was found for go-md2man, blackfriday or netns. The first two
are documentation tool candidates. Absence of a prefix cannot rule
out inlining, generated data or types. Keep all inputs. Package-level
licence labels and digests refer to authenticated Debian copyright
files and do not establish the terms of each linked file. Confirm
upstream NOTICE and attribution scope before distribution. These
evidence tables are now in the review drafts. Rebuild after further decisions.

After the inventory and extra source checks above, repeat locally.

```bash
python3 static_trace.py "$c_cache" > "$work/static-evidence.json"
cmp static-evidence.json "$work/static-evidence.json"
python3 go_trace.py "$work" > "$work/go-evidence.json"
cmp go-evidence.json "$work/go-evidence.json"
```

## Attribution follow-up

[Source paths and ELF dependencies](attribution.json) give leads for the
communications review. Reproduce with the sealed complete source tar,
the extracted images used for scan.py, readelf and unsquashfs.

```bash
python3 attribution.py "$work/set1/complete-corresponding-source.tar" "$work" > "$work/attribution.json"
cmp attribution.json "$work/attribution.json"
```

- USC wording in the selected Kerberos source files occurs in the ksu
  client. The four installed filesystem listings contain no ksu. The
  Berkeley DB2 plugin tree is also distinct from the installed Berkeley
  DB 5.3 library. libkrb5 imports strptime and mkstemp from glibc.
  These observations narrow the binary review. Keep the original terms
  with all distributed source and check other included files separately.
- The SASL include makefile identifies makemd5 as a noninstalled build
  program that generates md5global.h. Check generated output separately
  from the KTH tool. The shipped libsasl2 depends directly on libc.
  Its database plugin depends on libc and libdb-5.3. Neither declares
  libcrypto or libssl. The upstream plugins makefile uses crypto-compat
  for other plugins. This does not exclude static copies. Review Debian
  patches, selected objects and SSLeay terms on the source archive.
- The TCP wrappers library imports strcasecmp from glibc. The libbsd
  manual with the Provos clause is absent from installed paths. Keep its
  terms in the source set. Do not add a binary acknowledgement solely
  from a package-wide copyright file.

This targeted scan covers selected original source extensions and six
shipped libraries. It cannot substitute for upstream file-level review
of changes, implicit inclusions or actual advertising materials.

## Wasm and regression checks

[Wasm path evidence](wasm-evidence.json) ties the reviewed binary to
Rust revision 2d8144b7880597b6e6d3dfd63a9a9efae3f533d3 and matches
dlmalloc 0.2.13 and hashbrown 0.17.1 to the shipped Rust notice.
It also points to compiler-builtins, libm and stdarch code. Paths do
not identify every retained function. Review actual linked helpers
and applicable exceptions against those source revisions. Do not
describe this as a full dependency list.

The existing CI unittest discovery in platform/distribution/ci now runs
the offline rejection tests. Full archive and private website tests need
local files. The site check pins the reviewed inventory separately from
the replaceable site checksums. It rejects a rehashed site after changes
to a disk part, launcher, notices, source page or package inventory.

```bash
python3 wasm_trace.py "$work/preview" > "$work/wasm-evidence.json"
cmp wasm-evidence.json "$work/wasm-evidence.json"
ASSETS="$work/set1" PREVIEW="$work/preview" python3 -B -m unittest -v
```
