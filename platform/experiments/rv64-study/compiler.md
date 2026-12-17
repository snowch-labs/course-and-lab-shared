# Compiler and timer investigation

## Debian startup fault

The initial Debian Bash crash carried instruction word `0xc0102e73`. Decoding it gives CSR 0xc01 (time), CSRRS, source zero, destination x28. The TinyEMU counter enable mask allowed cycle and instruction counters but discarded the time bit. BBL already emulates this counter using mtime and checks the supervisor delegation bit. In a separate private build the writable mask included that bit. No privilege check was removed. The firmware still implements the counter.

Two fresh builds of the changed bridge matched SHA-256 `c5945f6342139350ec0f0961e49b6fbaa4c26d0e668a0faa18fd17e1aa940370`. With the original BBL, the same Debian disk and identical small kernel, this change alone turned the panic into a working shell and two successful GCC Hello compilations. The source-built BBL also passed the original lesson. Use host wall time for all comparisons. Timer accuracy, permission semantics across privilege levels, rollover and suspended tab behaviour still need dedicated tests.

## Native TinyCC

The package search led to a local cross-build at [TinyCC revision 6b8bc7f](https://github.com/TinyCC/tinycc/tree/6b8bc7fc03fc49d4bbf85bf675b17a3eba4ff634). Clang and LLD targeted RV64GC LP64D against the pinned Alpine musl inputs. Linking included libgcc and a cache flush object from GCC. Both private builds matched on the stripped compiler, support archive and separate runmain object.

| Output | SHA-256 |
| --- | --- |
| Native compiler | 684d0846f86af513e6936af4aac8430a8ed8a89be40f1288642da5d9470b9666 |
| Runtime archive | cd30a286659d1c3fc68473b588212175549310f8623fa537270a3fd342fc1a67 |
| In-memory launcher object | 97dd89dc8ef238232afa8081fa87780a593477c33df6e293843b81e6d2adf667 |

The first trial could not find CRT objects. Exposing musl's startup objects at the configured triplet path let a standalone executable print the expected message twice. The in-memory route also needed the separate runmain object. With both fixes the compiler ran Hello and rejected a syntactically invalid source. The unmodified assessment under its compiler option rejected the staged library export set. A fast Hello does not qualify a toolchain for this course.

The project's COPYING contains LGPL 2.1. Before any possible distribution, map actual compiler, runtime, included headers and startup objects to their respective terms and sources. Check relinking, notices and the GCC exception conditions for this mixed build. The choice of a compiler has consequences for both correctness and redistribution. No new compiler is proposed for release.

## Small programs versus library work

Three fresh browsers on the same 288 MiB TinyCC test disk produced median times of 0.173 s to compile and execute a standalone Hello, 0.092 s to repeat, and 0.078 s to run in memory after those two compilations. Navigation to the first result was 1.881 s with 13.40 MiB of response bodies. The first timing follows a compiler version probe. The same disk with GCC in a separate fresh browser reached Hello in 6.180 s and used 64.40 MiB. Its two compilation commands took 4.636 and 2.078 s. This is a small diagnostic sample.

All three standalone TinyCC runs failed the actual library export contract. In another fresh guest a shell wrapper routed commands with the compile-only option to TinyCC and all others to GCC, retaining GNU linking. The unmodified assessment passed once in 12.334 s from navigation, downloading 90.65 MiB. This test went directly to Chapter 38. It cannot establish equivalent diagnostics, optimisation, debug information, C17 conformance or ABI support. Keep GCC as the reference compiler. Treat alternative compilers as private experiments until those differences and licensing are resolved.

The test disk with the CRT links and launcher reproduced with SHA-256 `a64255b25153eaf1f5a09de187fe5c4da6ae3b5e6f626219e0e225f16281075f`.
