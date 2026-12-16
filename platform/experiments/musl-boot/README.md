# Private v64 boot experiment

For the custom first-stage init without BusyBox, see the [minimal init experiment](minimal/README.md).

Based on dd941e9. No change to release recipes, release pins or hosted content.
Do not distribute the test server tree. It omits source and notice assets.
Both original releases were withdrawn. Use only an authorised retained copy.
The Git tags identify the code, not the contents of the offline tar files.
The profiles and terminal workflows that download rc.2 need a reviewed
replacement before they can run successfully again.

## What changed

Use a 14-applet musl-linked BusyBox in the initramfs and omit only the
hash-checked usr/bin/tini-static from the unpacked base. Keep dynamic tini
and Debian BusyBox on the disk. Preserve the C disk byte for byte.
The probe verifies the original staged inventory, builds private replacements
and binds the loader to the new manifests and chunk hashes.

The first run reached an emergency shell. The previous base smoke test accepted
that prompt because neither GCC nor a second disk was visible. The C test failed.
The new namespace test also failed because tini was unavailable. With musl,
option parsing stops at the first operand. Moving the overlay mount's -o
before its source fixed this without changing the script length. For a future
image make the change in the actual boot script and regenerate the cpio.

## Reproduce outside the checkout

Use x86-64 Debian with gcc-14 and libgcc-14-dev 14.2.0-19, binutils 2.44-3,
linux-libc-dev 6.12.117-1, make 4.4.1, dpkg-dev 1.22.22, squashfs-tools,
Python 3.12, Node 22+, Chromium and the locked minimal lab browser tests.
Keep a fresh private work directory on an executable filesystem. Run from
the repository root with WORK and ARCHIVE set to absolute paths. Supply the
four files in inputs.sha256 under WORK/inputs. The BusyBox files are in
the retained archive under licences/sources. The musl tarball is from
https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.3.orig.tar.gz.

All four pins were checked against main/source/Sources.xz from
https://snapshot.debian.org/archive/debian/20260615T000000Z/dists/bookworm/
using sqv and the Debian archive keyring on InRelease. The signed index
SHA-256 is 0c6d2ee5ebec81f15283130bc2560e46715a65e21ba69ca58e0617dd8293326c.
These are historical test inputs. Reassess security updates before adoption.

```sh
set -eu
h=platform/experiments/musl-boot
for n in 1 2; do
    bash "$h/build.sh" "$WORK/inputs" "$WORK/run$n"
done
cmp "$WORK/run1/SHA256SUMS" "$WORK/run2/SHA256SUMS"
python3 -B platform/profiles/stage.py "$ARCHIVE" "$WORK/site"
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
export CHROMIUM=/usr/bin/chromium
python3 -B "$h/probe.py" "$WORK/site" "$WORK/run1/bb/busybox"
```

Two independent build directories on the same host matched outputs.sha256.
Preserve toolchain.txt, both verbose build logs, bb/.config, bb/.*.cmd,
subdirectory object command files, bb/busybox_unstripped.map and elf.txt
privately. The compiler warned about a possible local address return in
modutils/modutils.c. Review before adoption.

| Object | Original bytes | Test bytes | Test SHA-256 |
|---|---:|---:|---|
| boot.cpio | 4,467,124 | 2,675,148 | c230ece2611b95c681b04a4032c53017a0d0c23186bd28c315c3a52e3594b096 |
| base.sqfs | 17,620,992 | 17,354,752 | 855c715440a95074a69eb75defbf0c29fb49a3016c55e0486b3fca741f7ea787 |

Repacking can change compression and metadata. Do not attribute the entire
disk delta to tini. Loopback Chromium verified static tini was absent and
dynamic tini 0.19.0 ran as PID 1 in a new PID and mount namespace.
Both profiles then passed the browser suite, including rejection of a bad
disk digest. Base requested 36 base parts and zero C parts. C development
requested 40 base and 99 C parts, ran pkg-config and compiled and executed
a C program. Counts include integrity probes. Separate negative tests
rejected changes to either BusyBox binary or the original overlay command.
Local repository preflight passed with the two archive and staged-site
checks skipped. This experiment does not build a distribution.

## Decisions before distribution

The experiment scripts are project-authored under the repository MIT terms.
No third-party implementation is added to Git. BusyBox 1.35.0-4+deb12u1
is GPL-2.0-only. Preserve LICENSE, Debian copyright, source package, patches,
configuration and build scripts. Include musl 1.2.3 source and full COPYRIGHT
(Rich Felker and contributors, MIT and file-specific terms). Review included
headers and attributions. The map selects musl libc.a and its startup objects.
GCC crtbeginS.o and crtendS.o remain. Verify GCC exception eligibility,
compiler and header provenance and retained helpers independently. The
Debian disk still contains glibc and dynamically linked BusyBox. Preserve
their source and replacement materials. No decision for earlier recipients
or other components follows from this test.

For a successor, integrate the build into guest assembly, regenerate all
inventories, test networking and optional layers, and repeat full source,
reproduction and browser checks. Preserve the publication hold.

Toybox (0BSD) could replace some utilities. Verify shell, module loading,
mount flags, switch_root, PID 1, respawn and recovery behaviour before
replacing either BusyBox. A small purpose-built musl init could instead
handle the boot mounts and root handoff. It would need device ordering,
failure handling and rescue tests. Neither option alone replaces Debian
BusyBox on the running system.
