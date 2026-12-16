# Smaller OpenBSD 8.0 guest for portable C

**Private investigation, 16 December 2026. Distribution stays on hold.**
Based on `103496746deaa3770c1e519ba88552b7529b5d1b`. Prioritise CORE
for a native kernel build. Keep the [X86-only toolchain](../lean-llvm/README.md)
as an independent trial. Every guest measured here used the **unchanged**
OpenBSD 8.0 Clang 22.1.6, LLD and C development CD.

## What changed

The [configuration study](../lean-kernel/README.md) used config(8) on
authenticated sources. Three runs agreed on the six build plans and
sorted CFILES lists. For compatible plans we reused the GENERIC objects
from usr/share/relink/kernel.tgz in the signed base80.tgz. We rebuilt the
attachment table from generated ioconf.c, rejected any nonempty executable
section in it and used the original linker script. The resulting private
kernels are locally modified and unsigned. They inherit the original
GENERIC version banner. Identify them by [hash and layout](pins.json).

| Kernel | Listed objects | ELF bytes | gzip bytes | Matched hardware arrays | Matched font arrays |
|---|---:|---:|---:|---:|---:|
| Signed GENERIC | 2,472 in plan | 33,274,491 | 14,120,753 | 20 | 4 |
| Relinked GENERIC | 2,472 | 31,240,016 | 11,526,556 | 20 | 4 |
| NOAMD | 1,556 | 17,817,720 | 6,910,860 | 0 | 4 |
| CORE | 1,257 | 12,150,320 | 4,812,105 | 0 | 4 |

Use the relinked GENERIC as the control. The 58.3% reduction for CORE
compares identical link and compression methods. The 65.9% reduction
relative to the signed kernel also includes metadata and layout changes.
All three relinks add locore0, gap, param, ioconf, vers and swapgeneric to
the listed objects. We preserved symbol and string tables and per-boot
random data. We omitted debug and CTF metadata and used deterministic
link order with the existing gap object. This experiment cannot establish
security parity with OpenBSD's native randomised relinking. Reassess
entropy, the guest clock and the [existing safety gaps](../READINESS.md).

The [kernel review](../kernel/README.md) identified 838,994 bytes of
hardware data. We verified each sample against the signed kernel and
searched the entire relinked ELF for every byte sequence. Removing the
relevant drivers eliminated all 20 exact matches in NOAMD and CORE.
This narrows the sequencer, MCU and firmware review. The 86,016 sampled
font bytes remain. The intersection of CFILES with previous advertising
leads fell from 122 to 82 for CORE. These counts cannot establish the
scope of a final attribution list. Check other embedded data, assembly,
headers, generated code, fonts, notices and communications against the
final link map. The [userland](../userland/README.md) and emulator
reviews remain open.

## Browser observations

The first CORE run overlapped other work. The next five runs were
serial in the order below. Individual seconds start inside the browser
before runtime fetch and verification. Shell includes workspace setup.
Build and repeat are command durations for compile, link and execution.
Total ends at the first correct result. Peak is sampled renderer RSS in
MiB and can double count shared pages.

| Trial | Browser launch ms | Kernel banner | Shell | Build | Total | Repeat | Peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| CORE busy | 429 | 4.67 | 24.753 | 54.246 | 79.207 | 13.18 | 1368 |
| Signed A | 156 | 2.631 | 16.341 | 41.878 | 58.304 | 9.248 | 1468 |
| Relinked GENERIC | 168 | 1.98 | 13.962 | 39.666 | 53.72 | 8.402 | 1753 |
| NOAMD | 135 | 1.894 | 13.119 | 38.054 | 51.343 | 8.06 | 1419 |
| CORE | 129 | 0.896 | 13.44 | 35.48 | 49.057 | 9.545 | 1413 |
| Signed B | 127 | 2.619 | 16.693 | 39.131 | 55.961 | 8.43 | 1491 |

The serial CORE guest reached the shell 0.52 s ahead of the relinked
control. The busy run was slower than both signed runs. There is too
little evidence to predict a speedup or a memory saving. All six first
builds executed 1.157–1.163 billion guest instructions. Kernel trimming
alone leaves [the dominant compiler work](../CPU.md) in place.

| Kernel | Encoded response bodies at shell, bytes | At first successful program, bytes |
|---|---:|---:|
| Signed | 20,259,740 | 81,281,243 |
| Relinked GENERIC | 17,665,543 | 78,687,046 |
| NOAMD | 13,049,847 | 74,071,350 |
| CORE | 10,951,092 | 71,972,595 |

Each fetched 10 CD chunks through shell readiness and another 542 for
the first build. The repeat fetched none. Counts exclude HTTP headers.
The early NOAMD handoff used the wrong ELF field for load offsets, gave
no serial result and was stopped after about 30 seconds. The corrected
bridge verifies the exact offsets, entropy location, symbol area and
digests. A more aggressive NODRM relink left unresolved references from
conf.o and kern_pledge.o. We rejected it. SERIAL has 354 listed objects
and requires a full source build. We have no boot result for either.

## Omitting both external ROMs

The private harness can omit SeaBIOS and VGA BIOS from both the VM
configuration and the files served on loopback. It treats a ROM request
as a failure. The original offline kit still contains both ROMs and we
verify it before creating the trial. A new product would need a new
inventory, manifest and builder excluding them throughout. The
[DSDT and IBM questions](../firmware/README.md) still affect other
bundles containing the ROMs.

In initial independent probes, omitting VGA alone worked. Simply
omitting both left the guest at the root device prompt. Interrupt
setup alone exposed AHCI revision zero. For this pinned v64 Q35 machine
the private bridge programs PCI interrupt routing, the AHCI register
window and memory and bus mastering before kernel entry. This is limited
to this serial, single-core CD guest. The multiboot path can start
without a BIOS. Do not infer general ACPI, graphics or peripheral support.
Independent static review caught a possible return-address overlap in
the first prototype. The new code starts at offset 512, beyond boot
arguments, and checks bounds before transferring control.

The corrected CORE guest with no external ROMs reached a writable
shell at 13.272 s after 10,783,668 bytes. Browser launch was 697 ms
separately. First success took 56.447 s in total and 71,805,171 bytes,
then 8.700 s to repeat. Peak renderer RSS was 1,545 MiB. The guest
returned 21 from a two-source build, 42 from incremental and full
rebuilds, the expected undeclared-identifier diagnostic and exit 1,
then 63 after repair. Check work overlapped parts of this lesson.
The 167,424-byte ROM saving is exact. A speed benefit is unproven.
In separate Chromium trials, a corrupted compressed CORE kernel and
a mismatched expected raw digest both stopped the boot.

Two independent local relinks of each configuration produced identical
compressed bytes using the same tools and different verified plan
directories. The private launcher checks the unmodified harness hashes
before adapting it in scratch. It also checks each pinned ELF layout.
The first comparison used a scratch prototype with the same kernel
hashes. The corrected no-ROM lesson used the checked-in launcher.
Reproduce from source on a native host before a release assessment.

## Private reproduction

Follow the [private setup](../README.md#private-reproduction), the
[config bootstrap](../lean-kernel/README.md#reproduce-privately) and
[kernel evidence](../kernel/README.md) instructions. Keep new outputs
in private scratch outside Git. Set the absolute paths OPENBSD_INPUTS,
DIRECT_SITE, PRIVATE_KERNEL_REVIEW, SCRATCH, CHROMIUM and NODE_PATH.
Use a clean shell and a fresh output directory for each run. Use
BUILD_TRACE from [compile-trials.sh](../compile-trials.sh) or regenerate
it as in [initialisation-trials.sh](../initialisation-trials.sh).
The measurement trace SHA-256 was
`df86f84ac28bd8357e8e074457e8fb6cada87a83a32af86e73e4e56fed35d84e`.
Record any trace variation. Keep browser JSON, source material and
logs private.

We used Debian amd64 GCC 14.2.0-19, GNU objcopy 2.44, CPython 3.12.14,
zlib 1.3.2 and Rust 1.97.0's rust-lld (LLD 22.1.6 from LLVM revision
`08c84e69a84d95936296dfcab0e38b34100725d5`). Set LLD to that executable.
The script checks its SHA-256. These build tools stay on the host.
Keep their original licence records including LLVM's Apache 2.0 terms
with LLVM exceptions. Verify provenance, tool and output hashes before
relying on a build. gzip uses level 6 with mtime zero. Python or zlib
changes can change even the gzip header. Investigate any mismatch.

Run from the repository root with Node 22+ and the private environment.
Here PLAN is the output of configure.py. Run verify_trials.py first for
the complete offline kit and both CD layouts.

```sh
set -eu
umask 077
p=platform/experiments/openbsd
export TMPDIR="$SCRATCH"
python3 -B "$p/verify_trials.py" "$OPENBSD_INPUTS" "$OFFLINE" "$DIRECT_SITE" "$SMALL_SITE"
for suite in lean-kernel lean-llvm relink; do
    python3 -B -m unittest discover -s "$p/$suite"
done
python3 -B "$p/lean-kernel/compare.py" "$PRIVATE_KERNEL_REVIEW/review.json" "$PLAN"
for run in a b; do
    python3 -B "$p/relink/relink.py" "$OPENBSD_INPUTS" "$PLAN" \
        "$PRIVATE_KERNEL_REVIEW/review.json" "$LLD" "$SCRATCH/$run"
done
for name in generic noamd core; do
    cmp "$SCRATCH/a/$name.bin" "$SCRATCH/b/$name.bin"
done
export HTTP_GZIP=1 DEBUG_GUEST=1 SECTORS=1 CD_DELAY_MS=40 ON_COMPILE=1 PREFETCH="$BUILD_TRACE"
node "$p/boot.cjs" "$DIRECT_SITE" direct
for name in generic noamd core; do
    python3 -B "$p/relink/launch.py" "$OPENBSD_INPUTS" "$DIRECT_SITE" "$SCRATCH/a" "$name"
done
node "$p/boot.cjs" "$DIRECT_SITE" direct
TRIAL=lesson python3 -B "$p/relink/launch.py" "$OPENBSD_INPUTS" "$DIRECT_SITE" \
    "$SCRATCH/a" core --no-rom
```

Chromium 160.0.8195.19 ran with a new browser and one v64 x86-64 core,
768 MiB RAM, loopback HTTP, no-store, gzip CD responses, 40 ms extra
delay per CD request and sector caching. The compile trace starts
only when compilation begins. OS caches could remain warm. Signed
inputs, both runtime manifests, the entire CD, browser SHA-256 checks,
kernel layout and raw and compressed hashes remain required. Local
build and full-site audits run outside the browser timing interval.
For more timing evidence use interleaved pairs on an idle machine and
report all failures. Verify reset, isolation, timekeeping, diagnostics
and security features in a native build before considering deployment.
