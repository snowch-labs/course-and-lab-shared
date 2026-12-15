# Local v64 distribution candidate — publication on hold

Open `index.html` offline after verifying and unpacking this archive.
This archive is for internal review. It includes the emulator, firmware and
Debian guest only. It excludes the lab application, CUDA runtime, retired
GPU component and saved states. Recheck the exact final release before
any deployment. The checksums verify bytes and inventory only.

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

From the unpacked directory run `sha256sum -c SHA256SUMS`. Compare against
the independently reviewed inventory using the repository's verifier before
trusting the archive. Plain hashes do not authenticate the sender.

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

Publication remains on hold. The review applies to this complete offline
archive. A hosted application, added assets or a different delivery route
require their own licence and access checks.
