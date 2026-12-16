# Shared PID 1 for two private v64 trials

Run from the repository root on x86-64 Debian using the
[existing musl toolchain and source pin](../../musl-boot/minimal/README.md).
Supply the input directory containing `musl_1.2.3.orig.tar.gz`, the retained
[security-refreshed rc.3](../../../distribution/rc3/SECURITY.md) site and a
fresh private output path outside Git.

```sh
bash platform/experiments/linux-compare/init/build.sh "$INPUTS" "$SITE" "$OUTPUT"
```

Use the site's `linux.bin`, the output `boot.cpio` and one unpartitioned
SquashFS disk as hda. Supply `/dev`, `/sys`, `/proc` and `/tmp` directories
in both roots. Replace the rc.3 profile parameter in the kernel command line
with `lab_shell=/bin/ash` or `lab_shell=/bin/bash`. Both run as root on
ttyS0 in a writable temporary directory at the `LAB> ` prompt. The disk
stays read-only. Shell exit or startup failure requires a guest reset.
Use isolated, trusted test images only. PID 1 does no media authentication.

## Private checks

The packer checks both rc.3 pins and compares all retained archive records,
including 14 modules, against the original. Tests with an empty kernel or an
empty boot archive each failed before writing output. Separate builds with
GCC 14.2.0-19 and binutils 2.44-3 produced the same 66,672-byte executable
and 2,549,988-byte cpio. Compare [output digests](outputs.sha256) and
preserve build logs, linker maps, dependency files, member lists, terms
and toolchain versions privately. The musl build warned about returning a
local address in getcwd.c. The executable's map excludes getcwd.lo.

The MIT project code adapts the existing minimal init and Debian supervisor.
The static link uses only init.o and musl 1.2.3 startup and library objects.
The audit records 145 library member names, verifies header paths and
regenerates the project's init notices. Retain the full musl COPYRIGHT,
including Rich Felker and contributors and file-specific terms. Review
musl security currency, toolchain and header provenance, notices and
individual member obligations before adoption. Debian Linux 6.1.195-1
and its modules retain separate terms and corresponding source obligations.
The guest userlands need separate review. These private tests do not
authorise distribution or alter rc.3.
