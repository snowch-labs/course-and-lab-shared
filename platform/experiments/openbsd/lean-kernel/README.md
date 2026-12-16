# OpenBSD 8.0 amd64 kernel configurations for v64

Private experiment, 16 December 2026. **Hold distribution.** We ran the
release's config(8) against signed source and reproduced these plans three
times. These counts describe generated build inputs. A successful config
run proves neither that a kernel links and boots nor that its terms have
been cleared.

| Plan | Makefile OBJS | Omitted | GENERIC settings match | CFILES | Earlier leads | Advertising leads |
|---|---:|---:|---|---:|---:|---:|
| GENERIC | 2,472 | 0 | yes | 2,432 | 1,035 | 122 |
| TRIM | 2,453 | 19 | yes | 2,413 | 1,020 | 121 |
| NOAMD | 1,556 | 916 | yes | 1,516 | 998 | 121 |
| CORE | 1,257 | 1,215 | yes | 1,217 | 753 | 82 |
| NODRM | 1,160 | 1,312 | no | 1,120 | 913 | 115 |
| SERIAL | 354 | 2,118 | no | 315 | 241 | 37 |

- **TRIM** removes ahc, ahd, aic, adw, qlw, qla, qle and rge. This
  targets the [20 embedded hardware arrays](../kernel/README.md) totalling
  838,994 bytes in the signed kernel. AHCI stays. The 86,016 bytes of
  sampled Spleen fonts remain in scope for plans retaining wsfont.
- **NOAMD** additionally drops amdgpu, radeondrm and their children.
- **CORE** adds the 196 names in core-drop.txt. We tried removing leaf
  drivers incrementally and kept a combination preserving the generated
  headers, options, IDENT and PARAM. This conservative search can miss
  combinations. The plan retains ACPI, ISA serial, PCI, AHCI, PCIIDE,
  ATAPI, SCSI CD, VGA, Intel DRM, USB and networking support. Matching
  settings support a relink experiment. They do not prove ABI compatibility.
- **NODRM** branches from NOAMD and also drops Intel DRM, I915 and
  associated attachments. VGA remains. Recompile the kernel from source.
- **SERIAL** starts with a small allowlist for the serial console, ACPI,
  PCI, CD storage, FFS, MFS, CD9660 and pseudo-devices. It retains
  DIAGNOSTIC and POOL_DEBUG and avoids SMALL_KERNEL and NO_PROPOLICE.
  It requires a full source build. Verify assembly, device tables,
  generated code and link dependencies before testing the console,
  storage, shell and compiler. This design excludes physical NICs.

## Reproduce privately

Use a fresh private scratch directory outside the checkout. Follow the
[parent experiment](../README.md) to stage all signed OpenBSD direct
inputs. Set OPENBSD_INPUTS and SCRATCH to absolute directories. Use
Debian amd64 with GCC (tested 14.2.0-19), libc development files,
libbsd.so.0, GNU tar, dpkg-deb and the parent verification tools.
Run from this directory.

```sh
set -eu
umask 077
mkdir "$SCRATCH/packages"
while read -r digest path; do
    target="$SCRATCH/packages/${path##*/}"
    curl -fsS "https://deb.debian.org/debian/$path" -o "$target"
    printf '%s  %s\n' "$digest" "$target" | sha256sum -c -
done < host.sha256
python3 -B -m unittest -v
python3 -B bootstrap.py "$OPENBSD_INPUTS" "$SCRATCH/packages" "$SCRATCH/host"
python3 -B configure.py "$OPENBSD_INPUTS" "$SCRATCH/plan" "$SCRATCH/host/config"
```

The host pins came from Debian bookworm main/binary-amd64/Packages.xz
(SHA-256 9e0b5aabb2465b3d2e7a7fe27f9913846277833f7a2826e7767acccff5b588c5)
checked against authenticated Debian metadata. Retain host licences with
the unpacked tools in scratch. No host tools ship in the guest. This
Linux bootstrap uses MAKE_BOOTSTRAP to omit the kernel editor and kvm.
Linux lacks pledge, so the host generator uses a no-op for that call.
Use only trusted inputs. Guest hardening is unchanged by this adaptation.
Confirm output with native OpenBSD tools before relying on a build.

profiles.sha256 pins each configuration, ioconf.c and ordered OBJS list
(one LF per object). Invoking config with the configuration basename
keeps scratch paths out of generated comments. The Makefile itself uses
absolute paths. Compare the lower-case plan directories' objects.txt,
omitted.txt and ioconf.c. The extracted tree is deliberately partial.

To reproduce the last two columns with the pinned private review from
the [kernel study](../kernel/README.md), run
`python3 -B compare.py "$REVIEW_DIR/review.json" "$SCRATCH/plan"`.
The counts intersect CFILES paths with the earlier candidate list.
They omit headers, assembly, included sources, generated data and other
unmatched code. A smaller count cannot establish which obligations apply.
Recheck the final link map, binary bytes, copyright records, source and
notice coverage, including fonts, ROMs, emulator and userland. Keep all
upstream material, generated files and binaries outside Git.
