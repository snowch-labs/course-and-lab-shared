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
