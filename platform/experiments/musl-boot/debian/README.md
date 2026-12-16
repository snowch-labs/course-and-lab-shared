# Debian guest without BusyBox

Private experiment based on e1eddbe. The retained rc.2 archive is input only.
The release builder and its historical records are unchanged. Never publish
the scratch site or treat the supplementary archive as a full distribution.

## Runtime

The preceding [minimal init](../minimal/README.md) handles early boot. The
new MIT supervisor runs as PID 1 on the Debian overlay. It mounts proc and
sysfs, runs the existing guest setup, opens separate serial sessions, restarts
the console and command agent, and reaps exited children. The agent uses the
external /bin/kill for timed-out process groups because dash's builtin rejects
the prior option syntax. Bash is the learner login shell on ttyS0. The setup scripts,
command agent and /bin/sh still use dash. Login disables history files.
Readline keeps history within the current shell. The guest
keeps Debian's dynamic tini for PID namespaces. The static copy stays removed.

All 206 original applet links, the executable, initramfs hooks, inittab,
original init script and obsolete BusyBox notice are removed. The tested
disk pair provides 144 of those names on base and 145 on C development
(including binutils ar). See [missing names](unavailable.txt) and the
[Toybox subset](toybox.txt). A shared command name does not guarantee the
same option syntax. Shell scripts should use POSIX sh. Do not assume ash
extensions in scripts, vi, unzip, traceroute, udhcpc,
nslookup or legacy route and arp commands. iproute2 and drill remain.
Review actual course scripts before switching. Check shutdown, full course installation and additional network and GPU profiles
separately before adoption.

## Inputs and obligations

The [Debian input lock](inputs.json) binds binary and source versions and
all 40 file digests to the signed Bookworm amd64 and source indexes dated
20260615T000000Z. The verifier checks the archive keyring signatures,
InRelease digest, index hashes, package mappings, descriptors, upstream
archives, checksums of detached signature files where supplied, and Debian packaging. Individual
uploader signatures are not the trust anchor. New Built-Using fields
require review. Only the [selected package files](files.json) are installed.
Readback compares their bytes and symlinks with the authenticated packages,
checks direct ELF dependencies and rejects static additions from those packages.

| Added Debian inputs | Use and terms to preserve |
|---|---|
| bash | Interactive shell with bundled Readline, GPL-3+. Keep the Debian notices, parser exception, upstream sources and Debian build rules. |
| dash | Script shell, BSD-3-Clause and public-domain records. Preserve the generator's GPL-2+ terms in source. |
| toybox | Selected utilities, 0BSD. The source package also includes GPL-2 build configuration code. |
| mawk | awk, GPL-2. Keep the exact source and Debian packaging. No icon is shipped. |
| coreutils, gzip, diffutils | Command line programs, primarily GPL-3+. Retain file-specific exceptions and acknowledgements including Berkeley and ISC terms. |
| libacl1, libattr1 | Dynamically loaded libraries. Preserve LGPL terms, source, modification, debugging and replacement rights. |

The new shell is Debian bash 5.2.15-2+b13. Its binary imports libc.so.6
and libtinfo.so.6 and defines readline, using_history and rl_complete.
The Debian rules set with_installed_rl to no. The verifier requires the
matching upstream Readline and history sources, both GPL texts, the
generated parser, the grammar, the copyright record and packaging patches.
Debian's copyright file records the Bison exception and terms for
individual files. Preserve all of it without inferring that each file
is linked. The shell is an independent program. Keep the matching source
and build materials with any distribution. This experimental pin does
not establish current security support or independent legal clearance.

The project scripts and supervisor are MIT. musl 1.2.3 terms and inputs
are shared with the early init. The supervisor links directly with musl's
three startup objects and libc.a. Preserve the pinned map, complete source,
tool versions and generated notices. This does not reclassify other guest
components. No Debian package manager or maintainer scripts run inside the
image. Only the reviewed runtime files are extracted.

The new-sources.tar review supplement contains the 31 matching Debian source
parts, musl tar, project scripts, lock files, package copyrights, common
licences and init notices. The original system, kernel and toolchain still
need their own corresponding sources and notices. Keep previous-recipient
corrections, historical build eligibility, current security updates, full
distribution audits and independent legal review open. This is not release
clearance.

## Reproduction

Use the [minimal init prerequisites](../minimal/README.md), sqv with the
Debian archive keyring, dpkg-deb, curl and a private, executable filesystem
with at least 2 GiB free. Run from the repository root. WORK must be a
private absolute path without spaces outside Git. ARCHIVE must point to an
authorised retained rc.2 tar. The public downloads were withdrawn.

```sh
set -eu
h=platform/experiments/musl-boot/debian
mkdir -m700 "$WORK/musl"
curl -fsSL --proto '=https' --proto-redir '=https' \
  https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.3.orig.tar.gz \
  -o "$WORK/musl/musl_1.2.3.orig.tar.gz"
python3 -B platform/profiles/stage.py "$ARCHIVE" "$WORK/site"
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
export CHROMIUM=/usr/bin/chromium
bash "$h/verify.sh" "$WORK/site" "$WORK/debian" "$WORK/musl" "$WORK/check"
```

The command uses two clean build directories on the same host with shared
verified source inputs. It compares binaries, disk bytes, site trees and
source supplements. Run it privately with no upload. The HTTP server is
temporary and bound to loopback. No browser requests are intercepted.
Tests cover base isolation, on-demand disk integrity, shell and agent
restart, agent timeout recovery, namespaces, archive extraction, sed,
awk, diff, pkg-config, make, GCC execution and diagnostics. They also
exercise line editing, Ctrl+C, a 9p workspace and static and shared
libraries. See [console and startup evaluation](ux/README.md). A separate
tamper suite rejects substituted sources, incomplete packaging, changed
notices, unexpected links and bad chunks.

The sole case-insensitive BusyBox text match allowed on either disk is
the pinned Nano shell syntax matcher in usr/share/nano/sh.nanorc on the
unchanged C layer. That data file recognises shebangs in edited documents.
It neither ships nor invokes BusyBox.
