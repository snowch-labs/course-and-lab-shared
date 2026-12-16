# OpenBSD in v64 for portable C

Private experiment, 16 December 2026. Branch `perf/openbsd-v64-feasibility`
starts at main `b105df23c5eda446be0f3e5837f1f2cfe15b170f`.

**Continue the experiment for portable C.** OpenBSD 8.0 amd64 boots in
Chromium with the existing v64 runtime. Its native Clang 22.1.6 and LLD
build the example below. The shell and compiler choices remove several
Debian dependencies. The [licence review](REVIEW.md) found advertising,
documentation, attribution and firmware obligations that still need work.
Distribution stays on hold. Keep Linux for exercises that require Linux
kernel behaviour such as eBPF and nftables.

**Start with the [direct boot investigation](OPTIMISATION.md).**
Bypassing the emulated CD bootloader brought a writable shell from
217 seconds into the teens with the same signed kernel and all its symbols.
First use of the C toolchain now dominates. These are private, individual
trials. Reliability, licence review and a learner-ready guest remain open.

The [smaller kernel study](relink/README.md) reduced kernel transfer and
ran a complete C exercise without either external BIOS. The [LLVM study](lean-llvm/README.md)
isolated AMDGPU registrations for a future native X86-only build.

See the [release decision and private shell](READINESS.md) and
[CPU, fault and loader measurements](CPU.md).

See the [compile-time investigation](COMPILATION.md) for first-build costs,
read-ahead, repeated compilation, diagnostics and private reproduction.
The [Clang and linker investigation](INITIALISATION.md) separates tool
launch costs and tests ways to shorten the edit and run cycle.

## What the learner could do

An unmodified GENERIC kernel mounts a read-only CD. The serial test
accepts single-user sh, mounts a 64 MiB memory filesystem at /tmp and
writes this program there.

```c
#include <stdio.h>
int main(void){puts("Hello, C!");}
```

The test runs `cc hello.c -o first && ./first`, checks the exact output
line and exit status zero, then rebuilds under a different name. In the
exploratory guest, `cc -M` identified the stdio header dependencies and
`cc -###` showed crt0, crtbegin, compiler-rt, libc, crtend and the
/usr/libexec/ld.so interpreter. The 48 selected payload paths are
[listed here](guest.list). No guest network or external compiler.

This root shell is a test fixture. The boot log reported a missing
random seed, a clock warning and unavailable virtual machine integration.
Do not use it with secrets, depend on the guest clock or expose it to
learners. A production guest needs a supported patched system, reliable
entropy and time, an unprivileged workspace, tested isolation, normal
shutdown and reset, a complete SDK, make, pkg-config, file transfer and
course-level validation. There was no C Foundry change.

## Original CD boot measurements

One automated cold run with the uncompressed kernel, plus 311 ms for
the browser launch. Both executions printed `Hello, C!` and returned zero.

| Milestone | Elapsed seconds | MiB fetched | CD chunks |
|---|---:|---:|---:|
| VM created | 0.400 | 4.71 | 0 |
| OpenBSD banner | 206.005 | 36.96 | 129 |
| Single-user shell selection | 215.181 | 37.21 | 130 |
| Writable shell | 217.349 | 38.71 | 136 |
| First successful program | 268.279 | 173.71 | 676 |
| Second successful program | 275.586 | 173.71 | 676 |

About 95% of the time to a usable shell preceded the kernel banner.
The first compile and run took 50.827 s after source creation. The
repeat took 7.307 s without another disk fetch. For context, the
[earlier two pairs](https://github.com/snowch-labs/course-and-lab-shared/tree/ce3f4c17dd11ffeedf6d46eac313ef6b5dead610/platform/experiments/freebsd)
reached the shell in 42–47 s on Debian rc.3 and 56–59 s on FreeBSD.
They reached the first result in 53–61 s and 95–102 s respectively.
Those runs used the same emulator and RAM configuration on different
runs of the shared host. Debian uses a different kernel boot path.

New Chrome for Testing 160.0.8195.19 processes, four shared host CPUs,
one emulated x86-64 CPU, q35, SeaBIOS, 768 MiB guest RAM. Loopback HTTP
without interception. Guest time starts before loading the pinned module.
Ready includes the shell round trip in writable /tmp. First result
includes writing the file, building, linking, executing and returning to
the prompt. Transfer covers fetch response bodies including firmware
and manifests, excluding headers and the blank page. Host files were
memory resident. Host work overlapped parts of the trials. These are
diagnostic runs with different degrees of tuning. They cannot establish
a performance ceiling for either BSD.

### Why investigate the loader

The initial CD layout truncated boot.conf. Using the release's ISO names
and paths fixed it. An uncompressed kernel-only probe printed its kernel
banner at 201.2 s and mounted cd0a at 207.0 s. It then stopped as expected
because the probe lacked init. In a second exploratory run with userspace,
gzip reduced the stored kernel to 14,120,753 bytes but the banner appeared
at 293.3 s. The prompt to select sh appeared at 304.5 s. Manual interaction
makes its later milestones unsuitable for the automated comparison.
The two compile-and-run commands in that guest took about 54 s and
12 s and both printed Hello, C! with exit status zero.

The gzip probe reached CD chunk 50 around 70 s, spent over a minute
without fetching a new chunk, then progressed again. The authenticated
sys/lib/libsa/loadfile_elf.c seeks among sections and symbol tables.
sys/lib/libsa/cread.c restarts inflation on backward seeks. This is a
plausible contributor. The test did not instrument each seek. A smaller
transfer alone did not speed up boot.

The [follow-up](OPTIMISATION.md) retained the stock kernel, moved
decompression out of emulation and measured compiler disk access.
Clang and LLD merit further profiling. Their executables occupy 127,014,176
and 84,085,080 bytes respectively before accounting for shared libraries.
Repeat matched cold and warm trials and measure renderer memory before
selecting an architecture. Recheck licensing for every new boot component.

## Private reproduction

Run from the repository root as a regular user on Linux with GNU tar
1.35, gzip 1.13, fakeroot 1.31, xorriso and libisofs 1.5.4, Python 3.11+
with cryptography (tested with 50.0.0), Node 22+ and Chromium. Use an
existing private SCRATCH outside Git with 4 GiB free. Supply the retained
private rc.3 complete-offline-release.tar as OFFLINE and an executable
path as CHROMIUM. The rc.3 kit and source materials must stay together.
Its pinned SHA-256 is
`51936617e84c383700e0bd1274ee07a43b099a1db44cbad07e6682bc591b65e7`.
Use the official HTTPS locations below or the same verified inputs
from a private copy. Stop on a signature, digest or provenance mismatch.

```bash
set -eu
umask 077
: "${OFFLINE:?}" "${CHROMIUM:?}" "${SCRATCH:?}"
export CHROMIUM
p=platform/experiments/openbsd
d=$(mktemp -d "$SCRATCH/openbsd.XXXXXXXX")
origin=https://cdn.openbsd.org/pub/OpenBSD/8.0
fetch_openbsd_input() {
  curl -fsSL --proto '=https' --proto-redir '=https' "$origin/$1" -o "$d/$2"
}
fetch_openbsd_input SHA256.sig x.sig
fetch_openbsd_input amd64/SHA256.sig amd64.sig
for name in src.tar.gz sys.tar.gz; do fetch_openbsd_input "$name" "$name"; done
for name in base80.tgz comp80.tgz bsd cdbr cdboot BUILDINFO; do
  fetch_openbsd_input "amd64/$name" "$name"
done
npm ci --prefix platform/distribution/ci --ignore-scripts --no-audit --no-fund
export NODE_PATH="$PWD/platform/distribution/ci/node_modules"
# Use direct alone for the faster path. Only raw and gzip need cdbr and cdboot.
for mode in direct small raw gzip; do
  python3 -B "$p/build.py" "$mode" "$d" "$OFFLINE" "$d/$mode"
  node "$p/boot.cjs" "$d/$mode/site" "$mode"
done
OPENBSD_KERNEL="$d/bsd" node --test "$p/multiboot.test.mjs" "$p/boot.test.cjs"
python3 -B "$p/reject.py" "$d" "$d/raw/site"
python3 -B "$p/reject.py" "$d" "$d/direct/site" direct
python3 -B "$p/reject.py" "$d" "$d/small/site" small
```

The builder checks both signed lists, the source and binary inputs,
selected source records, then the ISO and its chunk manifest (256 KiB, or 64 KiB for small).
It uses fakeroot to model guest device entries without creating real
host devices. A directory-only difference in the first scripted build
changed the ISO hash. Preserving the four empty directories from the
initial tree reproduced the original image without relaxing the pin.

| Image | Bytes | SHA-256 |
|---|---:|---|
| Direct or small, data CD | 229,509,120 | `ac379d9ae5516075bc1b987e9fa084b66ec92e568d7c0ecd7a0b72e3fd4662ab` |
| Separate kernel for both | 14,120,753 | `e81fb97b5f9987c5abf2e91dd7b5a4422f29a01154d59d5f1e9e3363bc639d09` |
| Raw kernel | 262,897,664 | `07700207b7551ee06d228c72d361166d05c075b19ec1e52cff11daddfcd1dabc` |
| Gzip kernel | 243,742,720 | `4fed9a7c4a37502660c073fcd1d5f0903324bc4cde8ee238023f6e41c0ed861b` |

These are local assembly checks from authenticated sets. A source rebuild
of the upstream release remains unverified. The harness serves only a
private subset on loopback. It checks the shared C manifest for the
emulator and ROM hashes and reads no Debian disk. Never upload the
experiment's site directory. It lacks a complete distribution bundle.
