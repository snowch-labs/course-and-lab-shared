# A FreeBSD C guest in v64

Private feasibility test, 16 December 2026. Based on main at
`b105df23c5eda446be0f3e5837f1f2cfe15b170f`. No distribution approval.

**Keep Debian for Linux teaching and the shared C profile.** FreeBSD 14.5
amd64 can boot, compile, dynamically link and run a small C program in the
existing emulator. It merits a separate profile if the subject is FreeBSD.
It adds a second system to maintain and cannot teach Linux kernel interfaces
such as eBPF or nftables. The current image is too limited for a course.

## What ran

Both guests used the same private [rc.3 build](../../distribution/rc3/RESULTS.md),
v64 WebAssembly, SeaBIOS, q35, one emulated x86-64 CPU, 768 MiB guest RAM,
a serial console and no guest network. Debian uses the unmodified c-dev
loader with two read-only SquashFS disks. FreeBSD uses the same verified
256 KiB disk reader with one read-only El Torito CD. Its manifest and the
shared loader are pinned separately. It uses no Debian kernel or userspace.
The browser fetches the C manifest for the four shared runtime hashes.

The CD contains the [selected base files](base.list), the stock GENERIC
kernel, [serial boot commands](loader.rc) and an empty fstab. The simple
loader is installed as /boot/loader. Boot skips unused floppy, keyboard and
parallel-port probes. We accept the default single-user sh and mount a
fresh tmpfs on /tmp. No snapshot, guest agent, external compiler or backend.
Both shells create the following source from scratch and run
`cc hello.c -o first && ./first`, then rebuild under a different name.

```c
#include <stdio.h>
int main(void){puts("Hello, C!");}
```

The test requires an exact output line, status zero and another prompt.
FreeBSD used Clang 21.1.8 and LLD. Debian used GCC 12.2.0.
The eight headers were selected from the guest's `cc -M hello.c` output.
Only this example is covered. There is no full SDK, make, pkg-config,
Bash, workspace bridge or normal multi-user startup on this CD. No claims
about C Foundry compatibility, reset, long-running jobs or isolation.
The exploratory boot warned about early random seeding, timer calibration
and missing terminal capabilities. Do not give this root shell credentials
or use its clock to measure performance.

## Cold measurements

| Guest in run order | Launch ms | VM created s | Kernel banner s | Ready s | First result s | First compile + run s | Repeat s | MiB ready → first | Chunks ready → first |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Debian | 261 | 0.392 | — | 46.913 | 61.242 | 14.028 | 3.747 | 25.28 → 50.53 | 42 → 143 |
| FreeBSD | 132 | 0.13 | 40.716 | 56.365 | 101.507 | 44.973 | 8.273 | 35.16 → 133.16 | 122 → 514 |
| FreeBSD | 140 | 0.137 | 44.714 | 59.039 | 95.207 | 35.989 | 7.768 | 35.16 → 133.16 | 122 → 514 |
| Debian | 134 | 0.248 | — | 42.203 | 53.033 | 10.54 | 3.403 | 25.28 → 50.53 | 42 → 143 |

Each sample launched a new Chrome for Testing 160.0.8195.19 process on
Linux with a four-CPU quota, empty browser state, service workers blocked
and no-store loopback HTTP. No interception. Host files remained in memory.
Browser launch is separate. Guest time starts before fetching and checking
the loader. Ready requires a shell round trip in writable /tmp. First
includes writing source, compilation, linking, execution and return to
the prompt. Repeat is the additional time to rebuild and execute.
Transfer counts are cumulative Resource Timing fetch body sizes, excluding
HTTP headers and the blank page. Counted chunks include all disk reads.
Times reflect the whole configuration, including different boot paths and
toolchains. The first pair overlapped some host verification work. The
second reversed the order without concurrent builds. These samples estimate
feasibility, with no claim of statistical significance. Host memory was not measured. Guest RAM is a
configuration value.

The kernel banner is a useful boundary. It follows firmware, loader work
and kernel entry. CD startup already fetched the 29,224,000-byte kernel.
The two uncompressed private LLVM and Clang shared libraries occupy
141,261,800 bytes combined. Disk traffic during first compilation dominates
the transfer difference. The test does not attribute every read to a
particular file. The FreeBSD CD occupies 182,423,552 bytes vs 235,225,088
for Debian's two disks, excluding common files and Debian's separate boot
assets. A useful next experiment would measure a smaller kernel and a
compressed toolchain with a complete SDK, then exercise real lessons.
First review the additional build inputs and licensing.

## Can a Linux lesson fetch upstream binaries directly?

Yes if the origin allows browser reads, retains exact versioned bytes
and provides a format we can use. A download link alone does not let
JavaScript read a file. In Chromium, cross-origin GET with a single
`Range: bytes=0-15`, credentials omitted and redirects disallowed failed
from a loopback page for both of these objects.

- [Debian kernel package](https://deb.debian.org/debian-security/pool/updates/main/l/linux-signed-amd64/linux-image-6.1.0-59-amd64_6.1.195-1_amd64.deb)
- [Alpine netboot kernel](https://dl-cdn.alpinelinux.org/alpine/v3.23/releases/x86_64/netboot/vmlinuz-virt)

Both returned HTTP 206 outside Chromium with an Origin header for
https://snowch-labs.github.io but lacked Access-Control-Allow-Origin.
The browser reported that header missing. Debian's Bookworm InRelease
and the FreeBSD base set also failed browser reads here. Mirror behaviour
can vary. Repeat on the actual teaching origin before relying on a host.

```js
// Run on a local test page with the chosen upstream URL.
const response = await fetch(url, {
  credentials: 'omit', redirect: 'error', headers: {Range: 'bytes=0-15'}
})
if (response.status !== 206 || (await response.arrayBuffer()).byteLength !== 16)
  throw Error('Range read unavailable')
```

Ordinary GETs suffice for individually hosted chunks. Raw .deb packages
still need extraction, dependency resolution and a bootable filesystem.
A kernel alone lacks the init, modules, userspace and course tools.
The existing verified loader expects prebuilt disks and per-chunk hashes.
An optional import from a user-selected file could avoid cross-origin
reads, at the cost of a manual download and a new verified import path.
Do not execute opaque or unverified responses. A project proxy or mirror
would serve the bytes itself. Direct fetching also needs a rights review
of the arrangement and everything we still supply, including firmware.
Keep the current distribution hold.

## Private reproduction

Use unprivileged Linux, Python 3.11+, GNU tar with xz, GnuPG, isoinfo
(cdrkit 1.1.11), xorriso 1.5.4 with libisofs 1.5.4, Node 22+ and the
existing Playwright lock. Use a private scratch directory outside Git
with at least 3 GiB free. Set OFFLINE to the retained, verified private
rc.3 complete-offline-release.tar and CHROMIUM to the browser executable.
The archive SHA-256 is
`51936617e84c383700e0bd1274ee07a43b099a1db44cbad07e6682bc591b65e7`.
There is no public download. Keep the complete kit, including notices
and corresponding source, alongside these experimental inputs.

From the repository root, in Bash, use the original URLs or prepopulate
the same files from a private verified copy. Stop on an upstream change.

```bash
set -eu
umask 077
: "${OFFLINE:?}" "${CHROMIUM:?}" "${SCRATCH:?}"
export CHROMIUM
p=platform/experiments/freebsd
d=$(mktemp -d "$SCRATCH/freebsd.XXXXXXXX")
fetch_freebsd_input() { curl --proto '=https' --proto-redir '=https' -fsSL "$1" -o "$d/$2"; }
fetch_freebsd_input https://raw.githubusercontent.com/freebsd/freebsd-doc/main/documentation/static/pgpkeys/cperciva.key cperciva.key
fetch_freebsd_input https://www.freebsd.org/releases/14.5R/checksums/CHECKSUM.SHA256-FreeBSD-14.5-RELEASE-amd64.asc sums.asc
fetch_freebsd_input https://download.freebsd.org/releases/ISO-IMAGES/14.5/FreeBSD-14.5-RELEASE-amd64-bootonly.iso boot.iso
for setname in base.txz kernel.txz src.txz; do
  fetch_freebsd_input "https://download.freebsd.org/releases/amd64/amd64/14.5-RELEASE/$setname" "$setname"
done
npm ci --prefix platform/distribution/ci --ignore-scripts --no-audit --no-fund
export NODE_PATH="$PWD/platform/distribution/ci/node_modules"
python3 "$p/build.py" "$d" "$OFFLINE" "$d/one"
python3 "$p/build.py" "$d" "$OFFLINE" "$d/two"
diff -qr "$d/one" "$d/two"
node "$p/compare.cjs" "$d/one/site" debian freebsd
node "$p/compare.cjs" "$d/two/site" freebsd debian
python3 -B "$p/reject.py" "$d/one/site"
```

Use only the private loopback harness. The extracted site is incomplete
for redistribution. Never upload its files. See the [review record](REVIEW.md).
