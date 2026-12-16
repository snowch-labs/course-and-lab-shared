# Alpine inputs for private v64 trials

On 16 December 2026 we verified 20 packages (74,253,244 compressed bytes)
from [Alpine 3.23 main for x86-64](https://dl-cdn.alpinelinux.org/alpine/v3.23/main/x86_64/).
This is a package selection for one C exercise. It omits the Alpine base
installation, services and package manager. Both guest variants use musl.
Keep guest files, cached inputs and records outside Git and off public hosts.

## Reproduce

From the checkout root on Linux with Python 3.12, curl and OpenSSL, set
WORK to a fresh, private directory outside the repository. Run

```sh
python3 -B platform/experiments/linux-compare/alpine/fetch.py "$WORK"
```

The script caches the public key and APKs under WORK and extracts their
data into WORK/root. To repeat with a retained cache, put those inputs
into a fresh mode 0700 directory. Add `--index /path/to/APKINDEX.tar.gz`
to repeat the original signed index checks against the retained snapshot.
The live index changes and older packages may disappear. Never substitute
newer bytes for a pinned input.

The original index described `v3.23.8-187-g9c7795ec5c4`, SHA-256
`787e1740d1a8bd1a21628dd3d481eeab4979775f6f6a1a2c2a74beb96b8234c1`.
The [Alpine signing key](https://alpinelinux.org/keys/alpine-devel@lists.alpinelinux.org-6165ee59.rsa.pub)
matched copies from Alpine GitLab and the GitHub aports mirror, including
[3.23-stable](https://github.com/alpinelinux/aports/blob/3.23-stable/main/alpine-keys/alpine-devel@lists.alpinelinux.org-6165ee59.rsa.pub).
The original check verified the index signature and each compressed control
member against its index checksum. Every replay checks whole-file SHA-256,
the APK v2 RSA/SHA-1 signature on the compressed control member, signed
metadata and SHA-256 of the compressed payload. The legacy signature
algorithm requires OpenSSL support. The architecture in [pins.json](pins.json)
comes from each signed package. The x86-64 index lists the common
ncurses terminal descriptions whose package itself declares noarch.

No package scripts ran. We made the GCC BFD plugin's absolute symlink
relative inside the guest. Python's data extraction filter drops archive
ownership and applies host permission rules. The private build uses umask
0077 and runs its test shell as root. Two replays, with and without the
index, matched file contents and symlinks. The indexed replay also matched
file modes. Separate checks rejected a changed archive digest, an unexpected
index and a changed signed control member. All 17 distinct shared-library
names found by readelf in 138 regular ELF paths resolved in the full tree.

## What differs

[Staging](../stage.py) uses the full selection for Alpine with either
BusyBox ash or Bash as the interactive shell. Both link /bin/sh to
BusyBox. Applet links beyond the test shells are omitted.

The smaller guest links /bin/sh to Bash and omits all seven non-directory
BusyBox payload entries.

- `bin/busybox` and `etc/busybox-paths.d/busybox`
- `etc/logrotate.d/acpid`, `etc/network/if-up.d/dad` and `etc/securetty`
- `etc/udhcpc/udhcpc.conf` and `usr/share/udhcpc/default.script`

It also drops lto-dump, lto1, GCC plugin headers and five static sanitizer
archives matching `usr/lib/lib*san.a`. This restricts other GCC uses.
The selection is specific to the measured exercise.

Signed GCC 15.2.0-r2 reports a build time of 30 October 2025 at
18:44:13 UTC. Its driver identifies Alpine 15.2.0 in the ELF comment.
The [earlier live comparison](../../../../docs/linux-rc3-jslinux.md)
recorded that version in cc output. A separate private terminal check with
`ls -l /usr/bin/gcc` and `ls -l $(cc -print-prog-name=cc1)` showed the
same byte counts for
`/usr/bin/gcc` (2,188,112) and the cc1 executable (42,479,832). This
does not establish matching hashes, package revision or guest composition.
For example, the local musl and BusyBox builds date to 21 October and
16 December 2026 respectively.

## Licensing hold

The extraction tool and notes are project work under the repository MIT
terms. The inventory records upstream metadata, package revisions and
digests for private testing. We retained signed APKs and checked recipes
for all 14 origins at `main/<origin>/APKBUILD` in
[aports](https://github.com/alpinelinux/aports) at each pinned revision.
Declared licences alone cannot clear redistribution.

- BusyBox 1.37.0 LICENSE requires GPLv2 only. Musl 1.2.5 COPYRIGHT gives
  MIT terms for the whole library, Rich Felker and contributors, plus
  file-specific terms. Both upstream tarballs matched the recipe SHA-512s.
  Preserve full notices, source, patches, configuration and build scripts.
- The aggregate GCC and binutils metadata mentions GPL-2.0-or-later.
  The [GCC driver](https://github.com/gcc-mirror/gcc/blob/releases/gcc-15.2.0/gcc/gcc.cc)
  and [GNU assembler](https://github.com/RTEMS/sourceware-mirror-binutils-gdb/blob/binutils-2_45_1/gas/as.c)
  each specify GPLv3 or later. Check each file and any GCC runtime exception
  separately. Bash and Readline also declare GPLv3 or later.
- Both guests need a complete inventory of incorporated code, licence
  texts, copyrights, notices, sources and packaging. Check linked objects,
  library replacement and relinking obligations, compiler output and source
  access. Exact rebuilds, all patches and full corresponding source remain
  unverified. The project owner must resolve uncertain rights with qualified
  advice before distribution. Follow the [review procedure](../../../../docs/licence-compliance-and-remediation.md#independent-licensing-review).
