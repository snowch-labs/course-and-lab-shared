# Private Fast release verification

The new build target is Browser Linux 0.1.0-rc.4 for base and C development.
It has no upload path. The production rc.3 verification remains the upstream
build. Its publication workflow and approval do not apply to these bytes.

## Rebuild from the source downloads

Start with the extracted complete source, or the base source plus the C
supplement for both profiles. Use a disposable Linux amd64 machine.
Follow parent/BUILD.txt to generate the rc.3 intermediate, including the
original parent pin and the assembly in delivery/package_rc3.py. Keep
the parent builder alive for the following steps. The parent recipe is
independent of the additional Fast source tree. The original materials
use an online build toolchain and the reviewed Debian package caches.
The inputs directory for the final kernel must contain the three Linux
6.1.195-1 source files from licences/sources. No withdrawn release or
existing lab checkout is required.

Before using the Fast overlay, verify the parent complete source SHA-256
against PARENT in candidate.py. Preserve the original parent build directory.
Copy the contents of fast/ over a fresh copy of recipe/ with no hard links
to the original tree. Supply the external platform/fast-release/output.sha256
from the reviewed commit along with the outer candidate inventory.
Use the original package pins for rebuilding. For modifications keep
your own source tree and development hashes separate.

From the overlaid source root, set these absolute paths in the same
disposable build environment used by the parent.

| Variable | Input |
| --- | --- |
| SITE | /work/production/result2/site with the original parent SHA256SUMS one level above |
| PARENT | The reproduced packaged rc.3 complete-corresponding-source.tar |
| CACHE | /work/new-inputs with the authenticated Linux source set |
| V64 | /work/production/v64-2 after the rc.3 patches and C object builds |
| BUILD | /work/production/check/build1 with m, musl-1.2.3 and members.txt |
| NODE_PATH and CHROMIUM | The existing parent Playwright and Chromium installations |

Use Rust 1.97.0. The supplied rust-src archive includes the standard
library lockfile and vendored sources under lib/rustlib/src/rust/library.
The root v64 Cargo.toml has no direct crate dependencies. Supply the additional
Kbuild tools in platform/experiments/small-linux/build-tools.sha256 as
described in that directory's REPRODUCE.md. Use the same GNU assembler,
compiler, compression and Python toolchain. Reserve at least 24 GiB of
additional scratch for each clean build. Use a new directory on every run.

```sh
set -eu
umask 077
bash platform/fast-release/rebuild.sh "$WORK/first"
bash platform/fast-release/rebuild.sh "$WORK/second"
diff -qr "$WORK/first/result" "$WORK/second/result"
python3 -B platform/fast-release/verify.py "$WORK/second/result"
bash platform/distribution/rc3/relink-kmod.sh "$WORK/second/result/base-corresponding-source.tar"
```

The first small kernel and threshold-only Wasm are checked intermediates
for generating the measured pack plan. The earlier hardened kernel also
remains a checked intermediate. The [kernel update](kernel_update.py)
applies [the 6.1 backport](virtio-split.patch) to the verified Debian
source tree. It rebuilds with io_uring disabled. Only this final LZ4
image and the indexed Wasm reach the two profiles. The assembly rejects changed
inputs, a different kernel configuration, unchecked helper objects,
modified working sets and unreviewed outputs. The private fault tests
in the shared repository cover the predecessor session loader. The final
browser check uses the shipped loader and site in the offline tar.

## Verification and availability

The verification job can also start from separately verified component
builds. Set the Fast build paths exported in rebuild.sh, including
RC4_KERNEL (kernel1/updated), PARENT and SITE.
Run bash platform/fast-release/verify.sh with a new private output path.
This repeats packaging, local downloads and browser checks. It cannot
replace a full upstream reproduction or authorise a release.

Keep the standalone source archives with their SHA256SUMS and output.sha256.
The offline bundle carries the complete source beside the browser files.
Keep the parent inputs and temporary server private. This verification
recipe cannot publish. Require independent review, security assessment,
resolution of any applicable rights questions and explicit owner approval.
Offer the offline bundle and identical standalone complete source together
on one versioned release page. Test anonymous source delivery at publication,
after moves and weekly while served. Suspend affected binary access on
failure. The owner handles maintenance and reports. Local archive restore
checks verify integrity. No deputy or separate storage backup is required.

## Keep the parent inputs available

In the final Docker example from parent/BUILD.txt, keep the same image,
mounts and disposal setting. Also mount the verified overlaid source
tree read-only at /fast-src. In the container command, source the reviewed
script with `. /ci/build.sh` so the child tooling paths stay in the shell.
Keep the original package_rc3.py invocation. Append the following steps
inside that same command before the container exits. Prepare the verified
additional Kbuild tools as described above before the Fast rebuild.

```sh
export SITE=/work/production/result2/site
export PARENT=/out/files/complete-corresponding-source.tar
export CACHE=/work/new-inputs V64=/work/production/v64-2
export BUILD=/work/production/check/build1 WORK=/work/fast
mkdir -m 700 "$WORK"
cd /fast-src
# Run the rebuild, compare, browser and relink commands above here.
```

The overlaid tree needs the detached Fast output pin. The unchanged parent
recipe keeps its original pin. The private /work directory disappears at
container exit. Never export historical binaries or attach credentials.
