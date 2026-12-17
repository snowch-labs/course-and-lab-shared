# Guest choices for introductory C

These are local compatibility checks. A kernel or package list alone does not show that a learner can use a lab.

## Buildroot experiment

Selected the 2025.02.19 LTS archive. Its SHA-256 e5e58bff1da91f022f60cefdfe280140c08023cd0aeec1e5f6f9da0ea866d69c matches the upstream signed checksum. The release key obtained from the maintainer URL verified with fingerprint 18C7DF2819C1733D822D599EA500D6EE9CB0E540. This validates the signature under the fetched key. There was no independent key ceremony.

The configuration targets RV64 LP64D with musl, reproducibility enabled, init supplied externally, Bash, coreutils, make, Python 3 and pkgconf. BusyBox was deselected. Unrelated vendor packages were excluded before extraction and their unneeded configuration references omitted. The configuration and target graph were generated. The target install step in package/gcc/gcc-final/gcc-final.mk copies runtime libraries. Compiler drivers and wrappers are installed on the host. The selected graph therefore cannot satisfy the native gcc, ar, nm and readelf lab contract on its own. A native toolchain overlay and its corresponding source would be needed. No Buildroot performance result is claimed.

## Compiler alternatives

The signed Alpine v3.23 riscv64 main and Debian trixie riscv64 main indexes had no tcc package. This only bounds those package sets. A cross compiler on the build host cannot substitute for a native tool tested in the browser. Keep the actual GCC-based assessment unchanged.

## Further tests

Measure a slimmer guest using the verified musl package inputs. Treat a shell-only boot separately from a successful Chapter 38 assessment. Revisit Debian riscv64 only with a verified guest layer. BSD compatibility also depends on the boot protocol, serial devices, disk and userland.

## Compatibility probes

The slimmer Alpine disk assembled identically twice from checked packages. It retains Bash, GCC, Python and pkg-config. It omits selected static archives, LTO tools and other files outside this test. The original Chapter 38 assessment passed. This single example cannot establish that the trimmed guest supports all lessons. The Debian trixie RV64 test used a separate pinned package set with a musl loader for the existing init. Both 288 MiB ext2 images reproduced. The first Debian boot failed at Bash with illegal instruction 0xc0102e73 (read the time CSR). Investigate the emulator counter mask before drawing any conclusion about glibc.

| Probe | What was checked | Result after 20 s |
| --- | --- | --- |
| OpenBSD 7.8 riscv64 bsd.rd | Signed SHA256 list using the fetched release key, installer instructions | No serial reply |
| FreeBSD 15.1-RELEASE riscv64 kernel | Kernel archive digest from the HTTPS release manifest | No serial reply |
| NetBSD riscv64 GENERIC64 daily 20261216195233Z | Compressed kernel digest against the HTTPS SHA512 list | Early kernel memory messages, no shell |

These were diagnostic raw kernel probes under BBL in the same browser machine. Flattening ELF files omits normal loader setup and may bypass the intended entry point. There was no installed BSD disk. Even a booting kernel could be silent on a different console. No BSD compiler comparison was possible. In particular the [OpenBSD install guide](https://cdn.openbsd.org/pub/OpenBSD/7.8/riscv64/INSTALL.riscv64) describes QEMU with OpenSBI and U-Boot. First implement a compatible firmware, loader, console and disk environment if pursuing these systems. Raw kernel failure provides no evidence about their speed or general RV64 support. Matching an HTTPS manifest is weaker than independently authenticating a release signature. These inputs remain excluded from distribution.

The first status summary missed the NetBSD console tail. Its kernel printed memory region and virtual address information before the timeout. It progressed further than the two silent probes. The Debian rerun with a rebuilt BBL and counter support reached Bash, compiled Hello twice, imported Python modules and passed the original assessment. Further isolate the emulator change from firmware and measure with the host build stopped.

An additional 45-second check used the rebuilt firmware and time-counter module. The FreeBSD diagnostic copy received a jump from the raw start to the ELF entry at offset 48. It remained silent. NetBSD again printed kernel memory information without reaching a shell. The loader gap remains open. The Buildroot host dependency check also passed after installing the pinned rsync tool privately. No Buildroot filesystem or native compiler was built.
