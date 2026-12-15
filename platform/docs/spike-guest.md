# Spike: one v86 guest hosting several namespace "hosts"

Date: 2026-12-13. Phase 0 guest spike (design brief sections 2, 4.1, 4.2, 7, 9).
Code: `platform/guest/` (build, harness, tests). Build outputs and measurement
files: `/home/user/platform-build/guest/` (`out/`, `measurements/*.json`,
`test-run-1.log`).

Evidence tags:

- **[R]**: verified by running it. A test or measurement in `platform/guest/` does it, and the numbers come from those runs.
- **[I]**: inferred. Reasoned from [R] facts, source code or documentation, but not run.

**All timings are Node 22 on a shared 4-core x86-64 server (Xeon @ 2.3 GHz), v86 0.5.494 JIT.**
Other agents were using the same machine. The 1-minute load average when each
measurement was saved is stored in its JSON file (`host.loadavg1At`). It was
1.0 to 4.5 for the numbers in section 4, and 6 to 11 during earlier debugging
runs. **These are not browser timings and not phone timings.** A phone is
likely to be several times slower [I]. Nothing here was run in a browser.

## 1. Verdict

**Yes.** One v86 guest (32-bit x86, Debian 12's own unmodified 686 kernel)
hosts four or more lab hosts as Linux namespaces with real networking, at a
size and speed we can teach with [R].

- **The compiler's three examples run unchanged** inside the guest [R]:
  `routed-lan`, `ssh-jump` and `dns-delegation` from `platform/scenario`. The
  test brings each one up with `up.sh`, passes every check, applies and
  reverts every fault (netem delay included), and tears it down with
  `down.sh`.
- **So does a four-host, two-subnet fixture** [R]. It shows ping across a
  router, a route fault, netem delay in ping times, nftables blocking one port,
  sshd with key login, tcpdump capture and per-host hostnames.
- **Snapshots work** [R]. A snapshot taken with the four hosts up restores
  into a fresh emulator in about 0.3 s, and everything still works afterwards.
- **Test results** [R]: 39 of 39 tests in the full run, plus 7 of 7 in the
  requirements test.

There are three costs to plan for:

1. **SSH host-key generation.** The catalogue's `ssh-keygen -A` makes an RSA
   key, and RSA key generation takes 30 to 200 s in the emulator. That makes
   SSH scenarios slow to come up (section 7).
2. **Memory.** NSD as Debian configures it needs 160 MB or more of guest
   memory for two name servers. Everything else fits in 96 to 128 MB.
3. **OpenSSH's default key exchange** cost about 5 s per connection. This is
   fixed in the image (section 6).

## 2. What was built

| Piece | What | Status |
|---|---|---|
| `build.py` (one command) | Debian 12 i386 packages and kernel, pinned in `packages.lock.json` (version, archive path, SHA-256, snapshot.debian.org fallback). `.deb` files are read into memory; nothing is unpacked on the host. Writes `linux.bin`, `boot.cpio` (3 MB boot initramfs), and squashfs layers `base.sqfs` and `dns.sqfs`, plus `packages.txt` (licence and source URL for every package) and `manifest.json` (per-package byte costs) | [R] Byte-for-byte reproducible: two builds into different directories gave identical SHA-256 for every output file |
| Boot design | `boot.cpio` loads `ata_piix`, `sd_mod`, `squashfs` and `overlay`, mounts each IDE disk (hda = base, hdb = dns) read-only, puts a tmpfs overlay on top, and `switch_root`s. BusyBox init runs `/etc/lab/rc.sysinit`, the agent on ttyS1 and a shell on ttyS0 | [R] |
| Disks | v86 `hda`/`hdb` with `async: true`: only the blocks the guest reads are fetched (in Node through ranged file reads; in a browser HTTP range requests [I]) | [R] in Node: boot reads 5.0 MB of the 36 MB of layers |
| Harness `harness/machine.mjs` | Boots or restores, waits for the agent, `exec(script, {stdin, timeout})` → `{stdout, stderr, status, timedOut, ms}`, `save()` | [R] |
| Agent `rootfs/usr/local/sbin/lab-agent` | Runs on the second UART (`/dev/ttyS1`, nothing else uses it). One line per message, payloads in base64, so output cannot be confused with framing. Runs each script in its own session, with a timeout that kills the process group | [R] Tested: separate stdout/stderr/status, quoting, 5,000-byte stdin, 200 KB output, a timeout kill |
| Harness `harness/scenario.mjs` | Compiles a scenario with `node scenario/bin/scenario.js build`, copies the output in as a tar over the agent, and runs `up.sh`/checks/faults/`down.sh`. Commands run inside a host through the manifest's `enter.command` (nsenter) | [R] |
| Tests | `requirements.test.mjs` (7), `topology.test.mjs` (12), `scenarios.test.mjs` (3 suites × 7), `snapshot.test.mjs` (6) | [R] all pass |

Rebuild and test:

```
python3 platform/guest/build.py               # -> ../platform-build/guest/out, and npm v86 into ../platform-build/guest/npm
cd platform/guest
node --test --test-concurrency=1 --test-timeout=2400000 test/*.test.mjs    # about 9 min
node test/measure.mjs boot|commands|memory|snapshot|transfer|variant ...    # -> ../platform-build/guest/measurements/
```

Image contents (brief item 1), all Debian bookworm i386 binaries:

- BusyBox 1.35 as the shell, with 216 applets linked only where no Debian
  program exists.
- iproute2 6.1 (`ip`, `tc`, `bridge`, `ss`), nftables 1.0.6, iputils ping,
  tcpdump 4.99.
- OpenSSH 9.2p1 client and server, ldns `drill` (base layer).
- BIND 9.18 `dig`, NSD 4.6, Unbound 1.17, openssl (dns layer).
- util-linux 2.38.1, tini 0.19, kmod, PAM.

## 3. What was demonstrated

All [R], as automated assertions that passed in the full run
(`/home/user/platform-build/guest/test-run-1.log`) unless noted.

| Brief requirement | Test | Result |
|---|---|---|
| ≥4 namespace hosts, two subnets, veth + bridge | `topology`: fixture `test/fixtures/four-hosts` (client 10.0.1.10, router, server-a 10.0.2.10, server-b 10.0.2.20), compiled by `platform/scenario` | Pass |
| Ping across the router | `ping` from client to server-a, `ttl=63` | Pass |
| Route fault breaks and restores the path | Fault `server-a-no-route` | Pass |
| tc netem changes ping time | rtt avg 1.19 ms → 301.6 ms (300 ms netem) → 1.31 ms | Pass |
| Firewall rule blocks a port | nft rule on the router drops TCP 22 only (ping still works, counter increments) | Pass |
| sshd in one namespace, ssh from another with key auth | alice@server-a with her ed25519 key; login without the key is refused | Pass |
| tcpdump in a namespace | Capture inside server-a, pcap copied out through the agent, magic `a1b2c3d4` and ICMP packets checked | Pass |
| Separate hostnames (UTS) | Each host's `hostname`, tini as PID 1, own `/proc` and links | Pass |
| **Compiler examples** (coordinator) | `scenarios.test.mjs`: `routed-lan`, `ssh-jump` and `dns-delegation`, each with `up.sh`, all checks, every fault applied/observed/reverted, `down.sh` | 21/21 pass |
| **Compiler guest requirements** (coordinator) | `requirements.test.mjs` | 7/7 pass (section 5) |
| Snapshot: networking still works after restore | `snapshot.test.mjs`: hostnames, ping, ssh, dig, all scenario checks, netem apply/revert, sshd and nsd still running from before the save | 6/6 pass (run twice) |

## 4. Measurements

Unless stated otherwise:

- The guest has the base and dns layers at 256 MB.
- Times are `performance.now()` in the Node driver, and include the agent
  round trip (about 0.12 s).
- "Median" is the median of the runs after the first.

### 4.1 Image size [R]

| File | Bytes | gzip -9 | Notes |
|---|---|---|---|
| `linux.bin` | 5,740,480 | 5,713,853 | Debian `linux-image-6.1.0-58-686` 6.1.194-1, unchanged (already xz) |
| `boot.cpio` | 3,171,840 | 1,477,823 | Uncompressed cpio; serve it compressed |
| `base.sqfs` (xz) | 16,388,096 | (no gain) | 52,456,079 bytes in files, 1,280 entries; 380 kernel modules = 7.6 MB of that |
| `dns.sqfs` (xz) | 19,578,880 | (no gain) | 64,060,950 bytes in files |
| `seabios.bin` + `vgabios.bin` | 167,424 | | from v86 commit 3d290f2 |
| v86 `libv86.mjs` + `v86.wasm` | 360,167 + 1,994,187 | | npm v86 0.5.494 |

- **Total to download:**
  - Uncompressed, base layer only: 25.3 MB; with the dns layer: 44.9 MB.
  - With lazy disks, a learner downloads only what the guest reads: about
    8.9 MB (kernel and `boot.cpio`) plus 2.4 MB of emulator plus 5.0 MB of disk to boot, and 13.7 MB of disk after the four
    hosts are up and every command in 4.3 has been used [R in Node; that
    browser range requests give the same is I].
- **Squashfs compression variants** (`--compression`): zstd gives base
  18.8 MB + dns 22.9 MB; lz4 gives 24.6 MB + 31.0 MB. Neither made boot or
  first-use times measurably better within the noise (4.6), so xz is the
  default.

**What the large components cost**, as uncompressed bytes in files
(`manifest.json`):

- **base layer:**

  | Package | Bytes |
  |---|---|
  | libssl3 | 5.5 MB |
  | openssh-client | 5.3 MB |
  | util-linux | 4.4 MB |
  | libc6 | 4.0 MB |
  | iproute2 | 2.4 MB |
  | openssh-server | 1.8 MB |
  | libunistring | 1.8 MB |
  | tcpdump | 1.2 MB |
  | libgcrypt | 1.1 MB |
  | libkrb5 | 1.1 MB |

- **dns layer:**

  | Package | Bytes | Why it is there |
  |---|---|---|
  | **libicu72** | **37.3 MB** | BIND's libraries link libxml2, which links ICU |
  | libpython3.11 | 7.2 MB | Unbound links it |
  | unbound | 5.2 MB | |
  | bind9-libs | 4.0 MB | |
  | nsd | 2.3 MB | |
  | libstdc++ | 2.2 MB | |

  `dig` alone therefore costs about 47 MB uncompressed. `drill` (in base)
  answers the same questions for about 1 MB. If a course only needs `dig`'s
  output format, a smaller dig (or using drill) would remove most of the dns
  layer [I].

**Dropped from the image:**

- Man pages, locales and docs. `usr/share/doc/*/copyright` is kept.
- systemd units and init scripts.
- `arpd` and `q_atm.so`, which need libdb and libatm.
- Debian packaging-only dependencies (dpkg, debconf, perl-base, …; list in
  `packages.in.json`).

`build.py` fails the build if any ELF file in the image is missing a shared
library.

### 4.2 Cold boot in Node [R]

`node test/measure.mjs boot 3 <MB> <layers>`. Timed from `new V86()` until the
agent on ttyS1 printed `AGENT-READY` and answered a ping. Three runs each.

| Config | Runs (ms) | Median | Disk bytes read |
|---|---|---|---|
| base+dns, 256 MB | 16,084 / 16,576 / 15,581 | **16.1 s** | 4,992,000 |
| base+dns, 128 MB | 17,266 / 15,961 / 13,991 | 16.0 s | 4,992,000 |
| base only, 256 MB | 12,781 / 12,294 / 15,422 | 12.8 s | 3,013,120 |

Under heavier host load (load average 6 to 11) the same boot took 44 to 97 s.
In the measuring process, Node used about 3 s of CPU per second of wall time
during boots (`host.processCpuMs` 140 s for 48 s wall over three boots). The
cause was not investigated; a phone with fewer free cores would feel it [I].

### 4.3 Command timings [R]

`node test/measure.mjs commands 256`: four-hosts up, n = 10 (ssh n = 6), as
root inside host `client` unless noted. Load average 1.7.

| Command | First | Median | In-guest `time` |
|---|---|---|---|
| agent round trip, `true` in the root namespace | 174 ms | 117 ms | |
| `ip addr` | 171 ms | 177 ms | 0.02 s |
| `ping -c1` server-a (across the router) | 302 ms | 185 ms | |
| `ssh alice@server-a true` (as alice, key auth) | 2,651 ms | **1,273 ms** | 1.15 s |
| `dig +short www.example.test` (via nsd on server-b) | 1,901 ms | 317 ms | 0.30 s |
| `drill @10.0.2.20 www.example.test` | 280 ms | 177 ms | |
| scenario check `ssh-server-a` (enter + su + ssh) | 1,954 ms | 1,512 ms | |

Before the ssh client default in section 6, the same ssh took:

- 4.5 to 8.0 s warm, and 12.6 to 13.6 s for the first connection [R], with
  sshd and ssh in the guest's root namespace;
- the cause was OpenSSH 9.2's default key exchange,
  `sntrup761x25519-sha512`.

Per connection, by key exchange [R]:

| Key exchange | Time per connection |
|---|---|
| sntrup761x25519 (the default) | 6.6 to 8.0 s |
| curve25519-sha256 | 1.7 to 3.1 s |
| ecdh-sha2-nistp256 | 2.1 s |

### 4.4 up.sh, checks and memory per scenario [R]

From `scenarios.test.mjs` (one guest at 256 MB, boot 18.4 s, load about 2):

| Scenario | Hosts | `up.sh` | Checks (each) | `down.sh` | MemAvailable after up (of 227 MB) | Shmem |
|---|---|---|---|---|---|---|
| routed-lan | 3 | 6.5 s | 0.3 to 0.7 s | 1.3 s | 207 MB | 0.2 MB |
| ssh-jump | 3 | **94 s** | 0.2 / 3.8 / 5.6 s | 2.3 s | 204 MB | 1.5 MB |
| dns-delegation | 4 | 13.2 s | 0.4 to 2.4 s | 1.9 s | 135 MB | **55 MB** |
| four-hosts (fixture) | 4 | **48 to 214 s** (seven runs) | 0.4 to 3 s | 2.1 s | 173 MB | 28 MB |

`up.sh` time for the SSH scenarios is almost all `ssh-keygen -A` making an RSA
3072 host key per sshd host. Measured alone in the guest:

| Key type | Time |
|---|---|
| RSA 3072 | about 85 s |
| ed25519 | 3.5 s cold |
| ecdsa | 0.7 s |

RSA prime search is random, hence the 48 to 214 s spread.

Observed netem effect inside the compiled faults [R]:

- `routed-lan slow-link`: minimum rtt 201 ms.
- `dns-delegation slow-link`: dig query time 404 ms.
- four-hosts `slow-core`: 300 ms delay gave rtt 301 to 302 ms.

### 4.5 Minimum guest memory [R]

`node test/measure.mjs memory <MB> <scenario>`. Each run boots, runs `up.sh`,
and runs every check once (with one retry allowed). MemTotal is what the
kernel reports.

| Guest memory (MemTotal) | routed-lan | ssh-jump | four-hosts | dns-delegation |
|---|---|---|---|---|
| 64 MB | **cannot boot**: v86 places the initrd at a fixed 64 MiB (`kernel.js`), so the emulator throws `RangeError: offset is out of bounds` | | | |
| 96 MB (65 MB) | pass, 49 MB available | pass, 41 MB available | pass, but only 16 MB available; dig 11.6 s, ssh check 7.3 s | |
| 112 MB (81 MB) | | | pass, 31 MB available | |
| 128 MB (98 MB) | | pass, 78 MB available | pass, 46 MB available | **fail**: 11 MB available; checks take 17 to 22 s and fail |
| 160 MB (130 MB) | | | pass, 79 MB available | pass, 41 MB available |
| 192 MB (162 MB) | | | | pass, 74 MB available |
| 256 MB (227 MB) | pass | pass | pass | pass (test default) |

Minimum that works:

- **four-hosts**: 96 MB (it works but is slow), so 128 MB is the practical
  minimum.
- **dns-delegation**: 160 MB.

Each NSD process holds about 27 MB of shared memory (RssShmem): Debian builds
NSD with rate limiting, and the default `rrl-size` is 1,000,000. Two NSD
instances use 55 MB. Setting `rrl-size` small in the scenario's `nsd.conf`
should bring DNS scenarios down to the 128 MB class [I]. The harness default
is 256 MB.

### 4.6 Compression variants (four-hosts) [R]

`PLATFORM_GUEST_OUT=… node test/measure.mjs variant <label>`

| Variant | Layers (MB) | Boot | `up.sh` | First / second dig | First / second ssh | Disk read |
|---|---|---|---|---|---|---|
| xz | 36.0 | 15.9 s | 53 s | 2.08 / 0.41 s | 2.5 / 1.6 s | 13.4 MB |
| zstd | 41.7 | 14.3 s | 65 s | 1.71 / 0.63 s | 2.2 / 1.7 s | 15.3 MB |
| lz4 | 55.6 | 13.4 s | 70 s | 1.47 / 0.76 s | 3.2 / 1.5 s | 19.9 MB |

The `up.sh` differences are RSA key generation noise. Faster decompression
saves 1 to 2 s of boot at the cost of 6 to 20 MB more download.

### 4.7 Snapshot save and restore [R]

`node test/measure.mjs snapshot 256 3`, and `snapshot.test.mjs` (twice).

Method:

1. Boot, `up.sh` four-hosts, and run all checks once (warm).
2. Save with `save_state()`, then destroy the emulator.
3. Restore into a new `V86` with only `initial_state` plus the same disk
   files: no kernel, no initramfs.

| | Value |
|---|---|
| Save | 124 to 156 ms |
| State size, raw | 87.4 to 87.8 MB (256 MB guest) |
| gzip -6 / brotli -5 / zstd -3 | 34.8 / **31.5** / 34.7 MB |
| Restore to agent answering (same process, state in memory) | **277 / 336 / 453 ms** |
| Restore from the state file in a fresh process, about 3.5 h later | file read 1.8 s + restore 0.5 s; ping between namespaces works |
| First check after restore: ping / ssh | 0.44 to 0.56 s / 2.7 to 4.2 s |
| Disk bytes read after restore through those checks | 0 (page cache is in the state) |

Checked after restore, all passing:

- hostnames, ping across the router, ssh with key, dig, and all scenario
  checks;
- netem applied (rtt ≥ 300 ms) and reverted;
- the sshd PID file and nsd log from before the save are still there.

The state holds the guest RAM, including the tmpfs upper layer of the root
overlay. It does not hold the read-only disks (async disks only save written
blocks, and nothing writes to them). A snapshot is therefore only valid with
the same `base.sqfs`/`dns.sqfs` bytes. Pin them by SHA-256 next to the
snapshot [I].

**Clock:** after restore, the guest clock continues from the moment of the
save. The fresh-process restore was **12,526 s behind** the host. The harness
fixes it with `date -s @<host epoch>` [R].

**RNG:** two fresh restores of the same state, read immediately, gave
different `/dev/urandom` output (`cce9b1cf…` vs `51669524…`) [R]. Probably
v86's timer and interrupt timing follows the host clock and feeds the kernel
entropy pool [I]. Two samples do not prove enough divergence for keys:
reseed after restore anyway (section 8).

### 4.8 Moving bytes in and out [R]

`node test/measure.mjs transfer 1024|8192` (base layer, 9p enabled).

| Path | 1 MiB | 8 MiB |
|---|---|---|
| Agent, guest → host (stdout, base64 on ttyS1) | 623 KiB/s | 883 KiB/s |
| Agent, host → guest (stdin, 1,024-char base64 chunks, each acknowledged) | 39 KiB/s | 41 KiB/s |
| virtio 9p, host → guest (`create_file`, then `md5sum` in the guest, checksum verified) | 4.3 MB/s | 9.5 MB/s |
| virtio 9p, guest → host (`read_file` after the guest wrote it) | immediate; the guest's write time was not measured separately | |

A compiled example scenario is a 50 to 72 KB tar. At the measured
host → guest rate, copying it in over the agent takes about 1.5 s [I, from the
rate; not timed separately].

## 5. Kernel and what mattered

No custom kernel was built [R]. Debian's `linux-image-6.1.0-58-686` has
everything, partly as modules:

- **Built in:**
  - `CONFIG_NAMESPACES`, `UTS_NS`, `IPC_NS`, `PID_NS`, `NET_NS`, `USER_NS`
  - `TMPFS`, `DEVTMPFS`, `PACKET` (tcpdump), `NET_CLS_ACT`
  - `IP_ADVANCED_ROUTER`, `IP_MULTIPLE_TABLES`
  - `SERIAL_8250` with 4 runtime UARTs (the agent uses ttyS1)
  - `BLK_DEV_INITRD`, `CGROUPS`
- **Modules shipped in the image:**
  - `VETH`, `BRIDGE`, `NET_SCH_NETEM`, `NET_SCH_TBF/HTB`
  - `NF_TABLES` with conntrack and NAT
  - `OVERLAY_FS`, `SQUASHFS` (XZ/ZSTD/LZ4)
  - `ATA_PIIX`, `BLK_DEV_SD`
  - `NET_9P`/`9P_FS`/`NET_9P_VIRTIO`, `VIRTIO_PCI`, `NE2K_PCI`
  - dummy, tun, macvlan, ipvlan, vxlan, 8021q, gre/ipip/sit, and the `*_diag`
    modules for `ss`
  - In total 380 of the kernel's modules, 7.6 MB, selected by directory and
    name in `packages.in.json`. The Debian module tree is 183 MB.
- **`CONFIG_MODULE_COMPRESS_NONE`**: modules load without an xz module
  loader. `/proc/sys/kernel/modprobe` is set to kmod's `modprobe`, so `ip`,
  `tc` and `nft` autoload what they need.
- **Soft dependencies are not followed automatically.** `nft` failed with
  "Operation not supported" until `crc32c_generic` was added: `libcrc32c`
  needs it through a softdep. Others seen in `modinfo`:
  - `crc-t10dif` needs `crct10dif`;
  - `xt_LOG` needs `nf_log_syslog`;
  - `act_mpls` needs `mpls_gso`.
- **`CONFIG_HZ=250`, `HIGHMEM4G`, `KERNEL_XZ`.** The 686 flavour (not PAE)
  runs on v86. `CONFIG_RANDOM_TRUST_CPU=y` does not help because v86 has no
  RDRAND [I]. Even so, the crng was initialised 0.33 s into boot [R], so there
  was no entropy stall: `ssh-keygen` never blocked.
- **Netem works in the guest** [R]. This is the first place it could be
  verified (the coordinator's note): `sch_netem` loads, and 300 ms shows as
  301 to 302 ms rtt.

### Requirements from `platform/scenario/README.md`

All [R], by `requirements.test.mjs` and the scenario runs:

| Requirement | Present |
|---|---|
| full iproute2 | `ip`, `tc`, `bridge`, `ss` are iproute2 6.1.0, not BusyBox. The first design used `busybox-static`, whose shell runs its own applets ahead of `PATH`; the root now uses Debian's dynamic `busybox`, and `busybox-static` is only in the boot initramfs |
| util-linux ≥ 2.38 | 2.38.1: `unshare` (with `--kill-child`), `nsenter`, `setsid`, `mount`, `umount`, `su` |
| `su` with working PAM | `su -s /bin/sh -c 'id -un' nobody` works. `/etc/pam.d/common-*` are Debian's defaults, in `rootfs/` because `libpam-runtime`'s postinst normally writes them |
| tini, openssh, nft, nsd, unbound, dig | tini 0.19, OpenSSH 9.2p1, nft 1.0.6, NSD 4.6, Unbound 1.17, DiG 9.18 |
| fractional sleep | BusyBox `sleep 0.1` |
| kernel features | net/UTS/IPC/PID/mount namespaces with tini as PID 1 and its own `/proc`; veth, bridge, tmpfs, sysfs, nftables, netem |
| Debian service paths | NSD needs its remote-control keys, which Debian's postinst creates with `nsd-control-setup` (RSA 3072, too slow here). `rc.sysinit` makes P-256 keys and certificates at first boot instead (under 1 s) |

## 6. Limits hit

- **Initramfs as root does not fit in a small guest.** The first design put
  the whole root in the initramfs (45 MB cpio, 12 MB as xz).
  - At 128 MB it failed with "Initramfs unpacking failed: write error".
  - At 256 MB it booted in 18 to 28 s, mostly gzip unpacking.
  - Squashfs on IDE disks under a tmpfs overlay replaced it: boot at 96 MB,
    5 MB of disk read to boot, and lazy fetching [R].
- **v86 constraints:**
  - The initrd sits at a fixed 64 MiB, so the guest needs more than about
    68 MB.
  - There are two IDE disks (`hda`, `hdb`; `cdrom` is a third possible
    device), so a lab can mount at most two or three layers that way. More
    layers would need 9p or a merged disk [I].
  - At 256 MB, v86 leaves 227 MB to the kernel.
- **CPU speed for crypto:**
  - RSA 3072 key generation takes about 85 s (30 to 200 s).
  - OpenSSH's default post-quantum key exchange costs about 5 s per
    connection.
  - Fix in the image (`rootfs/etc/ssh/ssh_config.d/10-lab-kex.conf`):
    `KexAlgorithms ^curve25519-sha256,curve25519-sha256@libssh.org`. It
    prefers curve25519 and keeps every other algorithm available. With it,
    every compiled ssh check passes inside its 10 s budget [R].
  - Without it, `ssh-jump`'s checks failed:
    - `jump-login` was killed by `timeout 10` (exit 143);
    - `server-via-jump` failed with "Connection timed out during banner
      exchange", because the inner connection's `ConnectTimeout=5` expired
      while the outer `ProxyCommand` ssh was still exchanging keys.
- **Clock:** a restored guest's clock is the snapshot time (4.7). It must be
  set from the host on every restore. There is no NTP.
- **Entropy:** not a problem at boot (crng ready at 0.33 s). Identical
  snapshots handed to many learners all start from the same pool state, so
  reseed (section 8).
- **First use is slower than repeat use:**
  - The first `dig` after boot takes about 1.9 s against 0.3 s warm.
  - The first ssh takes about 2.6 s against 1.3 s warm.
  - The cause is page cache plus lazy disk reads. Taking the lesson snapshot
    after a warm-up removes it (disk reads after restore: 0) [R].
- **Memory pressure** looks like slowness, not like an OOM error. At 128 MB
  with two NSDs, dig took 21 to 25 s, mostly system time (reclaim), before the
  checks timed out.
- **A flaky first check after a fault revert.** Once in the full run, the
  first `reaches-pc-b` check after reverting `routed-lan`'s `cable-pulled`
  failed and passed on the immediate retry [R]. The cause was not
  investigated; it is likely link or neighbour settling after the veth comes
  back [I].

## 7. Findings for the scenario compiler and service catalogue

I did not edit `platform/scenario/`.

1. **`ssh-keygen -A` in the sshd service start command** makes an RSA 3072
   key: 30 to 200 s per SSH host in v86. Generate only ed25519
   (`ssh-keygen -q -t ed25519 -N '' -f /etc/ssh/ssh_host_ed25519_key`, about
   3.5 s) and list it with `HostKey` in the scenario's `sshd_config`. Or let
   the machine layer pre-generate keys per host before the lesson snapshot.
   This is the largest item in `up.sh` time.
2. **Check timeouts are absolute** (`timeout 10`, `ConnectTimeout=5`). They
   pass now, with ssh checks at 2 to 5.6 s, but leave about 2× margin on this
   server, and a phone is slower [I]. Suggest a scale factor the machine
   layer can set, or 30 s budgets for network-crypto checks.
3. **NSD memory.** Debian's NSD uses about 27 MB of shared memory per
   instance for rate limiting. Put `rrl-size: 1000` (or `ratelimit` off) in
   generated `nsd.conf`, and/or `control-enable: no` so NSD needs no
   remote-control keys.
4. **Settle after revert:** see the `cable-pulled` observation in section 6.
5. No other compiler problems were hit. The compiled scripts ran unmodified
   under BusyBox `sh` with Debian's util-linux.

## 8. Recommendations for the machine layer

**Command execution: a dedicated second serial port with a line protocol, as
built here.**

- Use v86 `uart1` and a guest agent on `/dev/ttyS1` that only the harness
  uses.
- Each request and reply is one line with base64 payloads. The reply carries
  stdout, stderr, exit status and a timed-out flag separately.
- The agent puts each command in its own session and kills the process group
  on timeout.

This was reliable in every run [R]. Round trip about 0.12 s; guest-to-host
throughput 0.6 to 0.9 MB/s.

- **Do not scrape the learner's console (ttyS0).** Its output mixes with
  kernel messages and with what the learner types, and prompts and echo make
  framing fragile.
- **9p is the wrong place for commands.** It needs a polling loop in the
  guest, it is slower to start, and it is not needed for small payloads [I].
- **Speed up host → guest on the agent channel.** It is slow (40 KiB/s)
  because every 1,024-character chunk waits for an acknowledgement, and the
  UART receives one byte at a time. Larger chunks or a windowed protocol
  would help [I]. Even so, keep it for small inputs only.

**Files in and out:**

- **Small** (scenario bundles up to a few hundred KB, check outputs, pcaps up
  to about 1 MB): tar or base64 over the agent [R].
- **Large** (learner uploads, bulk captures, course material): virtio 9p
  (`filesystem: {}`), mounted at `/mnt/host` by `rc.sysinit` when the device
  exists. Measured 4 to 10 MB/s host → guest, and guest files are directly
  readable with `read_file` [R].
- **Base software**: read-only squashfs on IDE disks with `async: true`, so
  only the blocks the guest reads are fetched. Serve them with HTTP range
  support [I for the browser].

**Lesson start: snapshots.**

- Ship a per-lesson state taken after `up.sh` and a warm-up run of the
  checks. That is 31.5 MB with brotli, restores in under 0.5 s in Node [R],
  and saves the 16 s boot plus the 6 to 214 s `up.sh`.
- Pin the disk images' SHA-256 with the snapshot.
- After every restore:
  1. **set the clock** from the host (`date -s @…`);
  2. **reseed the RNG**: write host-generated random bytes to
     `/dev/urandom`, which mixes them in without crediting entropy. A small
     helper calling `RNDADDENTROPY` would also credit them [I].

  Do the second step before anything makes keys.

**Memory:**

- 128 MB for routing and SSH labs.
- 192 MB for DNS labs until NSD's `rrl-size` is reduced, after which 128 MB
  is probably enough [I].
- More memory makes the raw snapshot bigger but compresses well (87 MB raw
  → 31.5 MB at 256 MB).

## 9. Verified vs not verified

**Verified by running [R]:**

- The reproducible build: identical SHA-256 across two builds.
- Every test listed in sections 3 and 5 (39 + 7 passing).
- Every number in section 4, in Node on this server.
- Netem in the guest.
- Restoring from a state file in a fresh process after a 3.5 h gap.
- The KEX cost and fix.
- The 64 MB failure.

**Inferred or not tested [I]:**

- **Any browser or phone behaviour.** Timings, memory, whether HTTP range
  requests to GitHub Pages work for the lazy disks, and download sizes with
  real HTTP compression.
- **Whether two snapshot restores diverge enough to give learners distinct
  keys.** Two samples differed, and that is all that is known.
- **That `rrl-size` fixes NSD memory.** Not tried, because it is a scenario
  file.
- **Two things were not measured:** 9p guest → host write throughput, and
  9p and the agent under memory pressure.
- **Longer-running stability.** Hours of uptime and many fault cycles were
  not tested.
- **The cause of Node's roughly 3× CPU-to-wall ratio** during boot.

## 10. What an amd64 target needs

The coordinator has decided on v64 for 64-bit labs (`spike-v64.md`). The
build is now parameterised by architecture [R for i386; amd64 not built]:

- `packages.in.json` has `architecture`, `distribution` and the firmware
  `assets`.
- `resolve.py --input/--output` writes a separate lock file.
- `build.py --lock` reads it and takes the multiarch triplet, dynamic loader
  and ELF class from a table (`ARCHES`: i386 and amd64).
- ELF parsing handles 64-bit files.
- `DROP` patterns are no longer i386-specific.

The i386 output is byte-identical after this change [R].

What would change for amd64:

1. **A new `packages.amd64.in.json`**:
   - `architecture: amd64`;
   - kernel `linux-image-6.1.0-*-amd64`, or Ubuntu 24.04's 6.8 if we follow
     `spike-v64.md`;
   - the GPU-lab tools (numactl, hwloc-nox, pciutils with pci.ids) in a
     layer of their own.

   Ubuntu would need its own source entries and a different snapshot service
   (snapshot.ubuntu.com) [I].
2. **Boot modules:**
   - Q35 needs `ahci` + `libahci`: `CONFIG_SATA_AHCI=m` in both Debian and
     Ubuntu kernels.
   - i440FX keeps `ata_piix`.
   - Check `squashfs` and `overlay` in the new kernel's module list, and
     whether the kernel has `CONFIG_NUMA` / `ACPI_NUMA` (Debian amd64 does)
     [I].
3. **Firmware assets**: v64's own `seabios.bin`/`vgabios.bin` from the pinned
   v64 commit, instead of v86's.
4. **The kernel is larger:**
   - Ubuntu's bzImage is 15 MB; Debian amd64's is about 8 MB [I].
   - v64 as shipped puts the initrd at a fixed 64 MiB, which the kernel
     overwrites while decompressing. Our 3 MB `boot.cpio` hits that bug
     unless v64 carries patch 0001 (`spike-v64.md` §2).
5. **The userland and the memory floor grow** (64-bit libraries, roughly
   10 to 20% more [I]). Measure again; the 96/128/160 MB results do not
   carry over.
6. **The harness** (`harness/machine.mjs`) loads npm `v86`. It needs a v64
   build path, a `cpu_count`/topology config, and a check that v64 keeps
   `uart1`, `async` IDE disks, 9p and `save_state` with the same API [I:
   `spike-v64.md` says v64 keeps v86's names; uart1 and 9p were not exercised
   there].
7. **Build host**: running the amd64 guest's busybox and depmod needs nothing
   beyond the x86-64 host itself (the loader is `ld-linux-x86-64.so.2`).
   `sqfstar` and the rest are unchanged.
8. **Unchanged**: `boot/init`, `rootfs/` (agent, `rc.sysinit`, PAM, ssh
   defaults), the scenario harness and the tests. Only the layer names and
   memory sizes would change.

## 11. Environment changes made for this spike

- **Network.** deb.debian.org and snapshot.debian.org were refused by the
  session proxy. With the user's approval I created a personal cloud
  environment, "course-and-lab-shared (guest build)", and moved the session's
  network to it. It allows:
  - Debian: deb.debian.org, snapshot.debian.org;
  - GitHub: github.com, raw.githubusercontent.com, the GitHub LFS and
    objects hosts;
  - cdn.jsdelivr.net;
  - package registries.
- **Host packages.** `squashfs-tools` 4.6.1 was installed on the build host
  with apt.
- **Files.** Nothing outside `platform/guest/` and this file was changed in
  the repository. Build trees and downloads are in
  `/home/user/platform-build/guest/`.
