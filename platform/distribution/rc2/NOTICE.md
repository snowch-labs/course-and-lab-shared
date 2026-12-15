# Browser Linux v64 with C development tools

Offline release candidate v0.1.0-rc.2 for snowch-labs/course-and-lab-shared
using the rc.1 base and the enclosed C layer build files. Use the complete archive.
Compare its SHA-256 with the published digest before unpacking. Open
index.html locally for the build files, package inventories, notices,
licence texts and corresponding source archives.

This is an offline runtime for lab developers. It contains the v64
emulator, firmware, Debian amd64 guest and optional disks. It excludes
lesson content, the CUDA runtime and saved machine states. The guest
is a teaching environment with a privileged shell. Keep it isolated
from untrusted networks, secrets and host files.

## Static C websites

This product includes software developed by the NetBSD Foundation, Inc. and its contributors.

The C disk adds Debian pkgconf, pkgconf-bin and libpkgconf3 1.8.1-1.
See licences/c-dev/notices/pkgconf for the ISC and file-specific BSD,
X11 and GPL terms. The original tar, Debian patches and source descriptor
are under licences/c-dev/sources. Preserve the NetBSD acknowledgement
in advertising mentioning the relevant features or use.

For time-limited library exercises, build/platform/c-dev/warm-library.sh
can be run inside a fresh guest. It compiles a temporary demonstration
library, checks development commands and removes the temporary files.
It does not change any exercise or its timing policy.

The included site_export.py generates a versioned runtime and two
matching source directories. Serve all three together at sibling paths.
Display a persistent link to the generated index beside the lab launch.
Provide the corresponding sources free of charge without authentication,
keep them available while serving the binaries, and preserve the notices,
build materials and checksums. Retain the full archive. Review any new
delivery arrangement separately before publication.

## C development disk

Use runtime/guest/base.sqfs as hda and runtime/guest/c-dev.sqfs as hdb.
Choose only one optional disk per boot. The C disk uses LZ4 compression.
The base, DNS and GPU infrastructure disk inventory in the guest manifest
refers to the original three disks. SHA256SUMS covers all four.

See licences/c-dev/packages.csv for the 89 binary inputs. Its notice
and source paths are relative to licences/c-dev/. The 49 Debian source
packages comprise 156 parts in sources/ including Debian patches and
build recipes. Keep the original source archives next to each .dsc.
Use dpkg-source -x FILE.dsc in a working copy to extract the source,
then consult debian/control, debian/rules and the package build notes.
The lock identifies the exact source versions, sizes and digests.

Original copyright records are in licences/c-dev/notices/. Resolve
references to /usr/share/common-licenses under the adjacent common-licenses/
directory. The component terms apply individually. In particular:

- GCC and Binutils include GPL-covered components. See notices/gcc-12
  for the GCC Runtime Library Exception and its conditions. It applies
  only to the covered runtime files. See notices/binutils for Binutils.
- See notices/gdb, notices/make and notices/nano for program and
  documentation terms. See notices/clang-14 and notices/libllvm14 for
  the Apache 2.0 licence with LLVM exceptions and other contributions.
- The C library is dynamically linked. See notices/libc6 and
  notices/libc6-dev for LGPL and file-specific grants. Retain the
  ability to replace the libraries and debug modified versions.
- The remaining packages have their own copyright records and terms.
  The project MIT licence covers original project scripts only. No
  blanket licence is granted over the collection or learner binaries.

The packaging scripts select files from unmodified Debian packages,
omit most documentation and accelerator headers, add compiler aliases
and identify the layer. The libc6 input supplies two conversion files
from the identical version used on the base. The scripts preserve
package notices separately, including shared GCC copyright records.
No compiler sources or runtime library code were patched for this disk.

## Rebuild the C disk

From this unpacked directory, choose a fresh private directory outside
the archive. Use Linux, Python 3.12, dpkg-deb and sqfstar 4.6.1.

```sh
work=$(mktemp -d)
python3 build/platform/c-dev/layer.py --runtime "$PWD" --cache "$work/cache" "$work/c"
cmp runtime/guest/c-dev.sqfs "$work/c/c-dev.sqfs"
cmp licences/c-dev/SHA256SUMS "$work/c/SHA256SUMS"
```

The builder downloads verified Debian binaries and sources. Add
--offline to reuse a complete cache. The C-layer SHA256SUMS describes
the original builder output with c-dev.sqfs next to packages.csv.
Use the top-level SHA256SUMS to verify the installed layout.

## Software, copyright and source

- Shared lab scripts and guest configuration are in `build/platform/guest`.
  See `build/LICENSE` for the project's MIT terms. Each upstream component
  retains its own terms. The exact build files are identified by SHA-256 in the
  archive inventory. The six local patches omit private session metadata.
- `licences/package-inventory.csv` maps guest packages to versions, disks,
  notices and Debian source descriptors. Resolve its notice paths relative
  to `licences/`. Full copyright records are in `licences/notices/` and
  standard texts in `licences/common-licenses/`. The 121 packages include
  the kernel, BusyBox, Slurm, Python and DNS tools.
- `licences/sources/` contains the Debian source packages, including original
  archives and Debian packaging. `licences/sources.json` lists each part,
  its size and SHA-256. Use the basename of each listed path. For the
  kernel use both linux 6.1.194-1 and linux-signed-amd64 6.1.194+1.
  To unpack an individual package, run `dpkg-source -x FILE.dsc` in that
  directory. Keep all associated archives next to the descriptor.
- `licences/slurm/` includes Slurm's own GPL terms, disclaimer, OpenSSL
  exception and README extracted from the pinned upstream source. See
  `review.md` and `paths.txt` there for the scope of the package grant
  and the assessment of Debian's file-level “None” entries.
- `licences/emulator/` contains the v64 BSD licence, QEMU-derived MIT notice,
  Berkeley SoftFloat notices, Zstandard BSD terms and embedded notices,
  and the Rust standard library's project and third-party notices in `rust/`.
  The v64 revision and six local changes are identified in
  `build/platform/machine/v64/manifest.json` and `patches/`.
- `licences/emulator/seabios/` contains the SeaBIOS source archive, GPL and
  LGPL texts, both configurations and the upstream build script for
  the BIOS and VGA BIOS. Source tag rel-1.16.2 points to
  `ea1b7a0733906b8425d948ae94fba63c32b1d425`. Both shipped ROMs come
  from the supplied source via `build/firmware.py`. The v64 checkout
  includes different prebuilt ROMs. They are excluded from this archive.
  `licences/emulator/manifest.json` records the final runtime hashes.
  The manifest under `build/` records the upstream v64 build inputs
  and intermediate outputs before firmware replacement.

## Reproduction and review

From the unpacked directory run `sha256sum -c SHA256SUMS`. For the original runtime compare against
the pinned inputs in platform/distribution/review.sha256 before
rebuilding. The original index and this notice changed for the combined archive. Plain hashes do not authenticate the sender.

On x86-64 Linux use Python 3.12 and squashfs-tools 4.6.1 with sqfstar.
Use fresh working directories. The guest builder downloads hash-pinned
Debian binaries and assembles the images. The emulator builder fetches
the pinned v64 source, applies the patches and checks tool versions.
It needs Git, curl, GNU Make, Node, Rust 1.97.0 with wasm32-unknown-unknown,
clang and lld 18.1.3, and Java 21. Keep wasm-opt off PATH.

```sh
python3 build/platform/guest/build.py --build-dir "$PWD/work/guest"
bash build/platform/machine/v64/build.sh "$PWD/work/v64"
node build/platform/machine/v64/scripts/check.mjs "$PWD/work/v64"
python3 build/firmware.py
```

The final command independently rebuilds both ROMs offline and checks
the resulting bytes against the pins and the two runtime files. Use
Debian GCC 14.2.0-19, GNU Binutils 2.44 and GNU Make 4.4.1. The script
uses the source archive, `seabios.config`, the rel-1.16.2 version and a
`-snowch-labs` build suffix. The upstream fetch script records provenance
only. Use the verified ROMs under `runtime/v64/` when testing this candidate.

## Recreate the combined archive

The verified archive contains the assembler and build inputs. From the
unpacked root, reuse the new C output from the preceding instructions.

```sh
python3 build/assemble.py "$PWD" "$work/c" "$work/rebuilt.tar"
sha256sum "$work/rebuilt.tar"
```

Compare the result with the separately supplied release digest.
