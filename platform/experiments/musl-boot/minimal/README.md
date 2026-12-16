# Private musl init for v64

This experiment replaces the early shell script and static BusyBox in the
**boot archive**. The running Debian system still uses its original
dynamically linked BusyBox for /init, console and agent supervision.
Use the private harness below. No release builder, release pin, hosted site
or deployment is changed. These files do not authorise redistribution.

## Behaviour and limits

The loader supplies v64_profile=base or v64_profile=c-dev through the Linux
command line, based on the verified manifest. An unrecognised or absent
profile stops boot. Keep this loader change paired with the initramfs.
The kernel passes the named value to PID 1 in the environment.

The program mounts proc, sysfs and devtmpfs, loads the 14 uncompressed
kernel modules in dependency order and waits for the requested disks.
It recognises only the two profile markers and orders layers independently
of AHCI discovery order. It mounts read-only SquashFS images under a
writable tmpfs-backed overlay, records the mounted layers under /run/lab,
releases module files and hands PID 1 to Debian. The guest can inspect
the original mounts under /run/lab. A boot failure prints a serial
diagnostic and waits for reset. There is no rescue shell.

Only use this with the verified profile disks. It does not support arbitrary
removable media, other module inventories or optional networking and GPU
layers. A future builder must emit these module and device records directly
from reviewed kernel inputs. This experiment uses the exact retained rc.2
cpio as a checked input, removes bin and bin/busybox, replaces init, and
compares all other records byte for byte. The [shared probe](../probe.py)
also omits the hash-checked tini-static from a private repack of the base
disk and leaves the C disk unchanged.

## Reproduce on x86-64 Debian

Use the [parent experiment's toolchain](../README.md), squashfs-tools 4.6.1
and Chromium 156.0.8078.79. Use a private directory outside Git on an
executable filesystem with an absolute path without spaces. Set WORK to
that directory and ARCHIVE to an authorised retained rc.2 tar. Both public
releases were withdrawn. The required archive SHA-256 is
`d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a`.
The only extra source input is the pinned musl tar. No BusyBox compilation
or external BusyBox program is used.

```sh
set -eu
h=platform/experiments/musl-boot/minimal
mkdir -m700 "$WORK/inputs"
curl -fsSL --proto '=https' --proto-redir '=https' \
  https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.3.orig.tar.gz \
  -o "$WORK/inputs/musl_1.2.3.orig.tar.gz"
python3 -B platform/profiles/stage.py "$ARCHIVE" "$WORK/site"
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
export CHROMIUM=/usr/bin/chromium
bash "$h/verify.sh" "$WORK/inputs" "$WORK/site" "$WORK/builds"
```

The suite runs local, temporary HTTP servers on loopback with no request
interception. Do not publish their contents. The negative checks intentionally
trigger sha256sum failures on private copies. The harness must exit zero.
Keep the two build directories private as evidence, including compiler
versions, logs, dependency list, linker map, ELF details, notices and hashes.
The [recipe](recipe.sha256), [source](inputs.sha256) and [output](outputs.sha256)
pins are reviewed separately. Investigate differences before changing pins.

## Results

| Boot archive | Bytes |
|---|---:|
| Withdrawn rc.2 | 4,467,124 |
| Earlier minimal BusyBox and musl | 2,675,148 |
| Custom init and musl | 2,544,556 |

The 62,368-byte static program has SHA-256
`47377d98911feb0e50e402b0a1b5d0130d464459041045b985c303f73d0da464`.
The resulting cpio has SHA-256
`67dd4b820b7dc39e94a44bc7f934576b3910136f726cb93c90354458e2a2d9b5`.
Separate clean builds on one host matched byte for byte. This measures
size and reproducibility. No startup speed improvement is claimed.

- Chromium booted base and C development. Base reached the Debian root
  and dynamic tini 0.19.0 ran as PID 1 in a new PID and mount namespace.
  C development ran pkg-config, compiled a C program and executed it.
- Reversed disk attachments preserved C-over-base precedence, both
  inspection mounts, writable storage and pkg-config. Two copies of base
  were rejected with an explicit diagnostic.
- The profile test rejected a deliberately wrong disk hash. Private tests
  rejected changed init binaries, archive records, module names, link
  evidence, library and startup files, notices and missing licence content.
  The suite uses no public download or deployment.

## Source and licence evidence

The repository MIT licence covers the original experiment code. The musl
1.2.3 input was checked against the [signed Debian index](../README.md)
with sqv and the Debian archive keyring. No patches are applied to musl.
The build uses GCC 14.2.0-19 for compilation with only musl headers for
init.c. GNU ld 2.44-3 links the project object directly with musl crt1.o,
crti.o, libc.a and crtn.o. No glibc, libgcc or GCC crtbegin/crtend appear
in the pinned map. The map lists 129 distinct musl archive member names.
The musl build warned about a possible local address return in getcwd.c.
That object does not appear in the init map.

The generated INIT-NOTICES.txt preserves the repository licence, complete
musl COPYRIGHT (Rich Felker and contributors), Valentin Ochs's MIT-style
qsort licence and Nicholas J. Kain's x86-64 thread setup credit. Both
specific files appear in the linked member review. Keep the exact musl
tarball, full copyright materials, project sources and build scripts with
any future corresponding-source set. Review the historical musl version
for security updates and obtain independent attribution review first.

Linux kernel modules and all later guest components retain their existing
obligations. Neither the first-stage link evidence nor successful execution
clears the withdrawn releases, previous recipients, or the complete guest
for distribution. Integrating a successor requires updated package and
source inventories, full distribution audits, independent review and a
separate publication decision.
