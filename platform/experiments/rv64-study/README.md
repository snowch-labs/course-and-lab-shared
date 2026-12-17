# RISC-V comparison log

17 December 2026 · Research only · Based on shared revision 80bdb338afdbc926dd127513c114ceb28a56a0b2

Can we reduce time to an independently compiled program and keep the prepared edit cycle fast? Measure navigation through the verified result separately from warm commands. Retain failed attempts. This log contains original observations only. No guest, emulator implementation, lab files, service, CI change or release approval. The shared lab runtime remains v64.

## What to do next

Retain v64 rc.4 as the reference and keep this work private at the binary level. Test standard library preparation before making an architecture change. The evidence points to at least two different delays.

- **Waiting for a shell.** With the same RV64 disk and 4.15 kernel, verified demand loading cut the median shell reply from 5.89 to 1.31 s. Switching to the small 6.1.195 kernel took 1.37 s. The newer kernel is a viable research baseline.
- **Waiting for a result.** In the RV64 Debian comparison, preparing Python's standard library saved 12.67 s on first imports while repeat imports were essentially unchanged. A compiler-only benchmark misses this work. GCC remains the correctness reference.
- **Returning to a lesson.** Verified persistent storage saved 87.50 MiB of downloads in one full cold-to-warm pair. It saved less than two seconds on loopback. Retain the prepared client path and live guest across lessons. Recheck cold and repeated workflows separately.

The prior v64 comparison and these RV64 studies have different disks, OS configurations, toolchains, course delivery and startup behaviour. Treat cross-platform times as end-to-end results. No estimate here is a tablet measurement. Changing the required emulator would need a separate owner decision, security assessment, feature tests and licensing review.

## Starting evidence

Three fresh desktop Chromium 156 processes per system, loopback HTTP, 256 MiB guests. Original assessment for the Chapter 38 library installation exercise, two real compilations of Hello beforehand. Seconds are browser wall-time medians. All checks passed.

| Measurement | TinyEMU RV64 with Alpine 3.23 | v64 Debian rc.4 |
| --- | ---: | ---: |
| Shell reply | 5.89 | 7.30 |
| Navigation through Hello | 8.20 | 16.93 |
| First full assessment after Hello | 12.39 | 37.93 |
| Repeat full assessment | 12.61 | 12.17 |
| Prepared client | 5.28 | 3.83 |
| Response bodies at shell, MiB | 107.66 | 14.00 |

A separate cold start straight into the assessment took 17.12 versus 53.66 seconds end to end, one observation each. The RV64 guest used an older kernel, an eagerly inflated image, different toolchain and bundled course files. Those numbers measure two systems. They cannot isolate emulator or kernel cost.

## Scope of the study

1. Kernel and firmware. Recheck the 4.15 baseline, compile a small maintained Linux kernel, test firmware compatibility, compare kernel features and measure boot with the same disk.
2. Storage. Compare full inflation, verified demand reads, smaller chunks, working-set prefetch and verified reuse on a fresh guest.
3. Userspace. Check the Alpine image, a reduced musl environment, Buildroot and a Debian RV64 alternative.
4. Other kernels. Check FreeBSD, OpenBSD and NetBSD boot requirements against actual devices and firmware.
5. Compiler. Measure first and repeat GCC work, Python setup and alternative compiler support. Keep the original assessment mandatory for any compatibility claim.

## Licence boundary

The earlier private trial reproduced its TinyEMU Wasm and compressed Alpine disk assembly. It verified 41 APKs and tested source patch correspondence. The old boot binaries still lack complete rebuild evidence. No authority to ship them follows from private testing. New inputs require their own source, notice, reproducibility and security review. The owner retains the platform decision. No change to the distribution inventory.

## First storage checkpoint

Built the TinyEMU browser bridge twice from fresh emulator source extractions. The two modules matched (SHA-256 2b9e73aafbf6ea45b37e47bd062e7e7100c11349af6571fed97d813e4dff4718). Read-only HTTP blocks are checked against the index of the pinned uncompressed image. Writes stay in a new in-memory sector overlay. A fresh clock and entropy record is supplied after the relevant block passes validation. No reusable VM state.

The first 256 KiB demand-loaded trace reached the shell reply in 1.82 s with 8.68 MiB transferred. Both assessments and both prepared client commands passed. Peak summed renderer RSS was about 686 MiB. This was a training run concurrent with a kernel build. Do not use it as a controlled performance comparison. The 352 MiB disk and all lesson inputs remained unchanged.

The same Linux 6.1.195 source archive as the existing Fast study supplied the test kernels. Read the detailed results below.

- [Kernel versions, firmware and hardening](kernel.md)
- [Controlled kernel comparison and disk block sizes](performance.md)
- [Read-ahead, cache integrity and fresh-guest reuse](storage.md)
- [Alpine, Buildroot, Debian and three BSD probes](options.md)
- [Time-counter diagnosis and alternative compiler trials](compiler.md)
- [Python startup and transfer to v64](python.md)
- [Measurement boundaries, integrity checks and trial key](method.md)
- [Individual RV64 observations](measurements.csv) and [v64 rc.4 paired observations](rc4.csv)

## Highest value follow-up for existing courses

A private 51-module standard library cache on **v64 rc.4** saved 5.33 seconds on median navigation to an actual passing Chapter 38 assessment (52.38 to 47.05 s). This includes transfer and installation. All four runs passed. See the [full setup and individual results](python.md). This improvement is smaller than the RV64 first-import change. Keep the cache experimental and profile the remaining 36 s of assessment work. Preserve the much faster prepared path for normal edits.

## Remaining work and decision boundaries

1. **Existing runtime first.** Repeat paired rc.4 trials on a tablet and a bandwidth-limited host, using both immediate assessment and the usual edit path. Check diagnostics, reset, cross-lesson reuse and import invalidation. Compare several more cold trials before making the cache part of a build.
2. **Separate RV64 research.** Start with the reproducible 6.1.195 build with additional hardening, rebuilt BBL and verified demand reads. Test Debian with deterministic bytecode and the original Alpine image against a wider lesson set, with identical workspace delivery. Check timekeeping, writable-state isolation, memory and quota handling. Validate both the shell and full workflows under real network delay.
3. **Defer alternatives that lack essential capabilities.** Buildroot still needs a native compiler overlay. BSD needs loader and device work. TinyCC has not met the full compiler contract. None of these findings authorises a platform switch.
4. **Licensing and release.** Keep these binaries private. Any candidate needs complete provenance, component-specific terms, notices, corresponding source and rebuild materials, independent review against actual release bytes and separate approval. No publication, site, course or release changes are part of this study.
