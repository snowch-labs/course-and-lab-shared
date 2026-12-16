#!/bin/bash
# Private x86-64 experiment. Keep sources and evidence outside the checkout.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
inputs=$(realpath "$1")
out=$(realpath -m "$2")
test "$(gcc -dumpmachine)" = x86_64-linux-gnu
mkdir -m700 "$out"
cd "$inputs"
sha256sum -c "$here/inputs.sha256"
cd "$out"
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1700000000 REALGCC=gcc
{
    gcc -v 2>&1
    ld --version
    sha256sum "$(command -v gcc)" "$(command -v ld)" "$(gcc -print-prog-name=cc1)"
    dpkg-query -W gcc-14 binutils linux-libc-dev libgcc-14-dev make dpkg-dev
} > toolchain.txt
tar -xf "$inputs/musl_1.2.3.orig.tar.gz"
(
    cd musl-1.2.3
    ./configure --prefix="$out/m" --disable-shared CC=gcc
    make -j4 install
) > musl.log 2>&1
# All three source parts are pinned against the signed Debian source index.
dpkg-source --no-check -x "$inputs/busybox_1.35.0-4+deb12u1.dsc" bb > unpack.log 2>&1
(cd bb && sh "$here/configure.sh" "$out/m") > busybox.log 2>&1
readelf -lW bb/busybox > elf.txt
if grep -Eq 'INTERP|DYNAMIC' elf.txt; then exit 1; fi
grep -F "LOAD $out/m/lib/libc.a" bb/busybox_unstripped.map
bb/busybox --list > applets
sha256sum bb/busybox bb/.config m/lib/libc.a > SHA256SUMS
cat SHA256SUMS
sha256sum -c "$here/outputs.sha256"
