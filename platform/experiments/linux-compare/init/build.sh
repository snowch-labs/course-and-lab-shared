#!/bin/bash
# SPDX-License-Identifier: MIT
# Private experiment. Supply the pinned musl input directory, rc.3 site and a new output directory.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
inputs=$(realpath "$1")
site=$(realpath "$2")
out=$(realpath -m "$3")
repo=$(realpath "$here/../../../..")
case "$out/" in "$repo/"*) echo 'Private output outside Git required' >&2; exit 1;; esac
umask 077
mkdir "$out"
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1700000000
cd "$inputs"
sha256sum -c "$here/../../musl-boot/minimal/inputs.sha256"
cd "$out"
test "$(gcc -dumpmachine)" = x86_64-linux-gnu
{
    gcc -v 2>&1
    ld --version
    sha256sum "$(command -v gcc)" "$(command -v ld)" "$(gcc -print-prog-name=cc1)" "$(command -v strip)"
    dpkg-query -W gcc-14 binutils linux-libc-dev libgcc-14-dev make
} > toolchain.txt
tar -xf "$inputs/musl_1.2.3.orig.tar.gz"
(
    cd musl-1.2.3
    ./configure --prefix="$out/m" --disable-shared CC=gcc
    make -j4 install
) > musl.log 2>&1
echo 'f9bc4423732350eb0b3f7ed7e91d530298476f8fec0c6c427a1c04ade22655af  musl-1.2.3/COPYRIGHT' | sha256sum -c
echo '8e089416cf940914135fead5ec1a104f6a9cf2371c2e664fad8ed5b861283a25  m/lib/libc.a' | sha256sum -c
bash "$here/link.sh" "$site"
sha256sum --strict -c "$here/outputs.sha256"
