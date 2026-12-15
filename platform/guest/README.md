# Lab guest image

**New and migrated labs must use [v64](../../docs/course-design-guide.md#use-v64-for-browser-guests)
with the amd64 guest.** The existing build still supports a historical i386
experiment. Its defaults and results below are for reproducing earlier work.
For the v64 guest image alone, run `python3 platform/guest/build.py --target amd64 --skip-npm`
from the repository root. The emulator is supplied separately.

## Historical build targets

| Target | Emulator | Guest | Used by | Report |
| --- | --- | --- | --- | --- |
| `i386` | v86 (npm, 32-bit x86, one CPU) | Debian 12 i386, Debian's 686 kernel unmodified; layers `base` + `dns` | Network labs: several lab "hosts" as Linux namespaces in one guest (see `../scenario/`) | [`../docs/spike-guest.md`](../docs/spike-guest.md) |
| `amd64` | patched v64 (x86-64, 8 vCPUs, NUMA, PCIe tree) | Debian 12 amd64, Debian's amd64 kernel unmodified; layers `base` + `gpu-infra` | GPU Infrastructure lab (topology tools, Slurm) | Guest report pending |

## Build (one command)

```
python3 platform/guest/build.py                 # both targets
python3 platform/guest/v64-import.py            # amd64 only: private copy of the built v64 emulator
```

`--target i386|amd64` builds one target. `--lock FILE --out DIR` builds from
any lock file (made by `resolve.py --input X.in.json --output X.lock.json`);
the architecture comes from the lock file.

`v64-import.py` copies a built v64 tree (default: the spike's patched
checkout, `/home/user/platform-build/v64/patched`) into
`$PLATFORM_GUEST_BUILD/v64` and records its git commit and every file's
SHA-256 in `v64/v64.json`. The harness reads the emulator from
`$PLATFORM_V64_DIR` (default that copy); once `../machine/v64` produces its own
build with the same layout (`build/libv86.mjs`, wasm, plug-ins, `bios/`),
point `PLATFORM_V64_DIR` at it instead.

Downloads the pinned packages (SHA-256 checked; deb.debian.org first,
snapshot.debian.org as the permanent fallback), assembles the image in memory,
and writes to `$PLATFORM_GUEST_BUILD/out` (i386) and `$PLATFORM_GUEST_BUILD/out-amd64`
(default: `../platform-build/guest/` next to this repository):

| File | What |
| --- | --- |
| `linux.bin` | Debian's signed kernel, unchanged: `linux-image-6.1.0-58-686` (i386) or `-amd64` |
| `boot.cpio` | 3 to 4.5 MB initramfs: static busybox, disk (IDE, AHCI)/squashfs/overlay modules, `boot/init` |
| `base.sqfs` | Root filesystem layer every lab mounts (hda) |
| `dns.sqfs` (i386) | DNS course layer: NSD, Unbound, BIND's `dig` (hdb) |
| `gpu-infra.sqfs` (amd64) | GPU Infrastructure layer: numactl, hwloc (`lstopo`), pciutils, procps, sysstat, Slurm + Munge, runc, minimal Python 3 (hdb) |
| `seabios.bin`, `vgabios.bin` (i386) | v86 firmware (v64's comes with the emulator copy) |
| `packages.txt` | Every package with version, licence and source location |
| `manifest.json` | Sizes, SHA-256 sums, per-package installed bytes, module list |

Each layer names itself in `/etc/lab/layer.d/NN-name`; `boot/init` stacks the
layers by that number, not by disk name (on v64's AHCI controller, hda is not
always `sda`).

It also installs the pinned `v86` npm package into `$PLATFORM_GUEST_BUILD/npm`.
The output is byte-for-byte reproducible. Options: `--offline` (cache only),
`--compression xz|zstd|lz4|gzip` (squashfs; default xz), `--out DIR`.

Host requirements: Python 3.9+, npm, `sqfstar` from squashfs-tools 4.6 or later
(`apt install squashfs-tools`), and an x86-64 Linux kernel that can run 32-bit
and 64-bit programs (the build runs each guest's own busybox and `depmod` once).
No root, no Docker, no package unpacking onto the host: `.deb` files are read
into memory and streamed as tar into `sqfstar`.

## Test

```
cd platform/guest
node --test --test-concurrency=1 --test-timeout=2400000 test/*.test.mjs
```

| Test | Proves |
| --- | --- |
| `test/requirements.test.mjs` | What the scenario compiler requires of the guest (`../scenario/README.md`): full iproute2 and util-linux (not BusyBox), `unshare --kill-child`, `su` via PAM, tini, OpenSSH, nft, nsd, unbound, dig, fractional `sleep`; kernel namespaces, veth, bridge, tmpfs, sysfs, nftables, netem |
| `test/topology.test.mjs` | Four namespace hosts on two subnets (scenario `test/fixtures/four-hosts`, compiled by `../scenario`): agent framing, per-host hostname/PID/network stack, ping across the router, route fault, `tc netem` delay in ping times, SSH key login, nftables port block, `tcpdump` capture read out of the guest, `dig`, `down.sh` |
| `test/scenarios.test.mjs` | The compiler's examples `routed-lan`, `ssh-jump`, `dns-delegation`: `up.sh`, every check, every fault applied, observed and reverted, `down.sh` |
| `test/snapshot.test.mjs` | Save the v86 state with the four hosts up, restore into a fresh emulator from the state alone, everything still works; clock and RNG behaviour after restore |
| `test/amd64.test.mjs` | amd64 on v64 as the GPU server (2 sockets x 4 cores, 2 NUMA nodes, PCIe switch, 3 GPUs): real `lscpu`, `numactl -H`, `lstopo`, `lspci -tv/-nn` parsed and asserted; agent, `readFile`/`writeFile`, virtio 9p both ways; single-node Slurm (munged, slurmctld, slurmd, a batch job completes); snapshot restored into a fresh emulator and a new job runs. Skipped if the amd64 image or v64 copy is missing |

The i386 tests need `../scenario` (its `node_modules` installed). They took about
9 minutes on a 4-core host, much of it RSA host-key generation by the
`sshd` service's `ssh-keygen -A` (see the report). The amd64 test takes about
3 minutes.

Measurements: `node test/measure.mjs boot|commands|memory|snapshot|transfer|variant`
(i386) and `amd64 <MiB>|amd64restore <MiB> <n>|downloads` (amd64); results in
`$PLATFORM_GUEST_BUILD/measurements/`.

## Layout

| Path | What |
| --- | --- |
| `packages.in.json`, `packages.amd64.in.json` | Inputs per target: Debian sources, kernel, layers and their root packages, links maintainer scripts would make, excluded packages, kernel modules |
| `packages.lock.json`, `packages.amd64.lock.json` | Resolved package sets with versions, paths and SHA-256 (generated by `resolve.py`) |
| `v64-import.py` | Private, checksummed copy of a built v64 emulator |
| `resolve.py` | Resolves `packages.in.json` against the Debian indices; run only to change or update packages |
| `build.py` | The build |
| `boot/init` | Boot initramfs script: mount squashfs layers from the IDE disks under a tmpfs overlay, `switch_root` |
| `rootfs/` | Files added to the base layer: `/init`, `/etc/inittab`, `/etc/lab/rc.sysinit`, the command agent, accounts, PAM and sshd defaults, and an ssh client default that prefers the curve25519 key exchange (OpenSSH's default post-quantum exchange costs about 5 s per connection in v86) |
| `harness/machine.mjs` | Node harness for both targets (`target: 'v86-i386'` default, or `'v64-amd64'`): `boot`, `restore`, `exec` over the agent channel, `readFile`/`writeFile`, `save` |
| `harness/machines.mjs` | v64 machine shapes: `gpuServer(memoryMB)` |
| `harness/scenario.mjs` | Compile a scenario, copy it in, run its scripts, run commands inside a host |
| `test/` | Tests, fixtures and `measure.mjs` |

## Updating packages

Edit `packages.in.json` (or just re-resolve for security updates), then:

```
python3 platform/guest/resolve.py     # rewrites packages.lock.json
python3 platform/guest/resolve.py --input packages.amd64.in.json --output packages.amd64.lock.json
python3 platform/guest/build.py
```

`resolve.py` takes the newest version across bookworm, bookworm-updates and
bookworm-security and records a snapshot.debian.org timestamp so the pinned
files stay downloadable after Debian moves on.

## How commands run

`/usr/local/sbin/lab-agent` reads requests on the second serial port
(`/dev/ttyS1`, the emulator's `uart1`; the same on v86 and v64), which carries nothing else. Requests and replies
are single lines with base64 payloads, so framing cannot collide with output;
stdout, stderr, exit status and a timeout flag come back separately. The first
serial port is the learner's console and kernel log. To run inside a lab host,
the harness prefixes the host's `enter.command` from the scenario manifest.
