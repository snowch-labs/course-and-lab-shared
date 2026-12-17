# Guest choices for introductory C

These are local compatibility checks. A kernel or package list alone does not show that a learner can use a lab.

## Buildroot experiment

Selected the 2025.02.19 LTS archive. Its SHA-256 e5e58bff1da91f022f60cefdfe280140c08023cd0aeec1e5f6f9da0ea866d69c matches the upstream signed checksum. The release key obtained from the maintainer URL verified with fingerprint 18C7DF2819C1733D822D599EA500D6EE9CB0E540. This validates the signature under the fetched key. There was no independent key ceremony.

The configuration targets RV64 LP64D with musl, reproducibility enabled, init supplied externally, Bash, coreutils, make, Python 3 and pkgconf. BusyBox was deselected. Unrelated vendor packages were excluded before extraction and their unneeded configuration references omitted. The configuration and target graph were generated. The target install step in package/gcc/gcc-final/gcc-final.mk copies runtime libraries. Compiler drivers and wrappers are installed on the host. The selected graph therefore cannot satisfy the native gcc, ar, nm and readelf lab contract on its own. A native toolchain overlay and its corresponding source would be needed. No Buildroot performance result is claimed.

## Compiler alternatives

The signed Alpine v3.23 riscv64 main and Debian trixie riscv64 main indexes had no tcc package. This only bounds those package sets. A cross compiler on the build host cannot substitute for a native tool tested in the browser. Keep the actual GCC-based assessment unchanged.

## Further tests

Measure a slimmer guest using the verified musl package inputs. Treat a shell-only boot separately from a successful Chapter 38 assessment. Revisit Debian riscv64 only with a verified guest layer. BSD compatibility also depends on the boot protocol, serial devices, disk and userland.
