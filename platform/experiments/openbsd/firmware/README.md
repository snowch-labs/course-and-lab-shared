# Shared emulator and firmware evidence for OpenBSD

Private review on 16 December 2026. **Hold distribution.** This checks
the host-side v64 and ROM inputs used by the direct OpenBSD guest. The
[kernel and guest review](../REVIEW.md) is separate. The findings also
matter to any other distribution using the same ROMs. They require
follow-up before reusing the previous distribution review.

## Reproduce privately

Run on x86-64 Debian with Python 3.12, GCC 14.2.0-19, GNU Binutils 2.44
and GNU Make 4.4.1 under /usr/bin. Use an executable scratch filesystem.
KIT contains the unmodified private rc.3 complete-offline-release.tar
and complete-corresponding-source.tar. SITE is the private direct-build
site from [the OpenBSD experiment](../README.md#private-reproduction).
The script checks both full tar hashes against fixed pins before reading
their contents or building any firmware. It runs no guest binary.

```sh
p=platform/experiments/openbsd/firmware
python3 -B -m unittest discover -s "$p" -v
TMPDIR="$SCRATCH" python3 -B "$p/check.py" "$KIT" "$SITE"
```

## What matches

The separate source archive matches the copy embedded in the offline
kit. The direct site's profiles.mjs, c-dev.json and four runtime files
match the kit. Both ROMs rebuilt byte for byte from the supplied
rel-1.16.2 source archive with the release configuration and version
suffix. The build emitted warnings including low-memory accesses in the
upstream BIOS. The check inspects the linked rom.o before disposing of
the temporary directory. The test suite rejects changes to the input
kit, loader and DSDT evidence. Passing is evidence of identity only.

| Shipped component | SHA-256 | Source and notices inside the private source tar |
|---|---|---|
| libv86.mjs | `05e3a803ee96a6d6f39cd8ec6eac45835947633d08c3145e3e6433b770a2685a` | [v64 revision](https://github.com/speedyHKjournalist/v64/tree/0937c5bde65f49e890de740040a76f2d5d80faea), review/v64-source.tar, six build/platform/machine/v64 patches, licences/emulator/LICENSE and LICENSE.MIT for BSD and QEMU-derived material |
| v86.wasm | `b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35` | Same export plus sources/zstd.patch, recipe/platform/distribution/rc3/wasm.sh, SoftFloat and Zstandard terms, sources/rust-src-1.97.0.tar.xz, Rust notices and licences/incorporated/rust-* |
| seabios.bin | `bb35ab61b9566b0d65328b0c7c3eea6adea52824a642f41b2792acc84982be15` | [SeaBIOS revision](https://github.com/coreboot/seabios/tree/ea1b7a0733906b8425d948ae94fba63c32b1d425), licences/emulator/seabios/ source, seabios.config, COPYING and COPYING.LESSER, build/firmware.py |
| vgabios.bin | `84f1f09a4e7ce66bb203f7f569af6f1068bfb1c6fe1ff4ea35713a3cd241f4df` | Same build with Bochs VGA enabled. Preserve VGA component notices including Kevin O'Connor and the LGPL VGABios developers Team in vgasrc/vgabios.c. |

The spot check includes the patched emulator manifest, Rust notice
digest, component licences and build instructions. The JS and Wasm
files were compared against the private kit and its recorded source
export. This check did not recompile those two outputs, establish all
incorporated terms or verify a modified-firmware replacement in a
running guest. See the [existing Wasm recipe](../../../distribution/rc3/SECURITY.md).

## Unresolved component findings

1. **ACPI table.** At zero-based ROM offset 90,935 the system BIOS
   contains all 4,405 bytes from src/fw/acpi-dsdt.hex, including the
   expected table length and a valid checksum. CONFIG_ACPI_DSDT is on.
   src/fw/acpi.c includes that file and can use it as a fallback table.
   The neighbouring ASL source src/fw/acpi-dsdt.dsl credits Fabrice
   Bellard (2006) and names GNU Lesser General Public License version 2.
   The firmware's top-level COPYING.LESSER is version 3. The kit also
   has several generic LGPL texts. The build uses the existing generated
   header. We did not regenerate the AML with iASL. Reproduce the table
   from the DSL, its includes and the generation scripts. Resolve the
   intended version, notices and compatibility or obtain a separately
   reviewed build without that table. Do not assume that the VGA ROM
   contains this table, or that firmware use at runtime is necessary
   for its bytes to be distributed.
2. **IBM notices.** src/sha256.c and src/sha512.c credit IBM
   Corporation (2015–2020 and 2021 respectively) and point to BSD
   terms. The final linked system ROM object contains sha256_block and
   sha512_block. Preserve the headers and resolve the exact terms
   and binary notice text. The website currently has no corresponding
   firmware notice bundle. The project's generic emulator terms or
   another copyright holder's BSD text cannot settle this mapping.
3. **Remaining review.** Audit the rest of the linked code and data
   including generated tables, fonts and incorporated headers. Preserve
   all applicable terms, copyright notices and build scripts. Check
   modification, replacement, relinking and debugging rights under the
   applicable licences. Document a working local replacement procedure
   with independent pins, leaving the public trust checks intact.
   Both ROMs are part of the runtime even in a serial-only lab.

Prepare a dedicated source offer and accessible notices for the exact
OpenBSD site, including the direct boot adapter and loader recipe.
The existing Linux BUILD.txt and NOTICE.txt describe a different
distribution. Never publish the private Linux kit as an OpenBSD fix.
Require a fresh candidate-specific independent review, verification of
the anonymous downloads and recovery copies, resolution of uncertain
rights by the owner with qualified advice and separate publication
approval. These findings alone do not establish an infringement.
