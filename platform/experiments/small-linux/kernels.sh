#!/bin/bash
# SPDX-License-Identifier: MIT
# Use a fresh extracted, patched and verified Debian source tree.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
out=$(realpath "$2")
shift 2
export KBUILD_BUILD_USER=lab KBUILD_BUILD_HOST=builder KBUILD_BUILD_TIMESTAMP='@1765584000'
export KBUILD_BUILD_VERSION=1 SOURCE_DATE_EPOCH=1765584000
cd "$src"
for codec in "$@";do
    case "$codec" in
        gzip) make tinyconfig; bash "$here/configure.sh" ;;
        lzo|lz4|xz|bzip2|lzma|zstd)
            for option in GZIP LZO LZ4 XZ BZIP2 LZMA ZSTD; do
                scripts/config -d "KERNEL_$option"
            done
            scripts/config -e "KERNEL_${codec^^}"
            make olddefconfig
            ;;
        *) exit 2 ;;
    esac
    make -j4 bzImage
    python3 -B "$here/collect.py" "$src" "$out" "$codec" | tee "$out/$codec.json"
done
