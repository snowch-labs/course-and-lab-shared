# RISC-V comparison log

17 December 2026 · Research only · Based on shared revision 80bdb338afdbc926dd127513c114ceb28a56a0b2

Can we reduce time to an independently compiled program and keep the prepared edit cycle fast? Measure navigation through the verified result separately from warm commands. Retain failed attempts. This log contains original observations only. No guest, emulator implementation, lab files, service, CI change or release approval. The shared lab runtime remains v64.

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

## Work queue

1. Kernel and firmware. Recheck the 4.15 baseline, compile a small maintained Linux kernel, test firmware compatibility, compare kernel features and measure boot with the same disk.
2. Storage. Compare full inflation, verified demand reads, smaller chunks, working-set prefetch and verified reuse on a fresh guest.
3. Userspace. Check the Alpine image, a reduced musl environment, Buildroot and a Debian RV64 alternative.
4. Other kernels. Check FreeBSD, OpenBSD and NetBSD boot requirements against actual devices and firmware.
5. Compiler. Measure first and repeat GCC work, Python setup and alternative compiler support. Keep the original assessment mandatory for any compatibility claim.

## Licence boundary

The earlier private trial reproduced its TinyEMU Wasm and compressed Alpine disk assembly. It verified 41 APKs and tested source patch correspondence. The old boot binaries still lack complete rebuild evidence. No authority to ship them follows from private testing. New inputs require their own source, notice, reproducibility and security review. The owner retains the platform decision. No change to the distribution inventory.

## Storage checkpoint

Built the TinyEMU browser bridge twice from fresh emulator source extractions. The two modules matched (SHA-256 2b9e73aafbf6ea45b37e47bd062e7e7100c11349af6571fed97d813e4dff4718). Read-only HTTP blocks are checked against the index of the pinned uncompressed image. Writes stay in a new in-memory sector overlay. A fresh clock and entropy record is supplied after the relevant block passes validation. No reusable VM state.

The first 256 KiB demand-loaded trace reached the shell reply in 1.82 s with 8.68 MiB transferred. Both assessments and both prepared client commands passed. Peak summed renderer RSS was about 686 MiB. This was a training run concurrent with a kernel build. Do not use it as a controlled performance comparison. The 352 MiB disk and all lesson inputs remained unchanged.

Next measure cold repeatability, chunk size, training-set reuse, persistent cache corruption and interrupted speculative fetches. The kernel build uses the same verified Linux 6.1.195 source archive as the existing Fast study. Firmware and BSD boot interfaces are under investigation.

See the [kernel and firmware log](kernel.md) for the first modern Linux boot and the OpenSBI failure.

See [guest and compiler options](options.md) for the Buildroot configuration and native toolchain gap.

Read the [same-disk kernel comparison and storage results](performance.md). The next checks cover prefetch, persistence and other guests.

See [read-ahead, integrity fallback and returning browser results](storage.md).
