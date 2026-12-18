#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here=$(dirname "$(realpath "$0")")
gcc -std=c11 -Wall -Wextra -Werror -Os -fno-pie -nostdinc -I m/include -MD -MF init.d -c "$here/init.c" -o init.o
ld -static -z noexecstack --build-id=none -Map=init.map -o init.full m/lib/crt1.o m/lib/crti.o init.o m/lib/libc.a m/lib/crtn.o
strip -s -R .comment -o init init.full
readelf -lW init > init.elf
if grep -Eq 'INTERP|DYNAMIC' init.elf; then exit 1; fi
grep '^LOAD ' init.map
python3 -B "$here/inspect_link.py"
python3 -B "$here/pack.py" "$1"
sha256sum init boot.cpio | tee SHA256SUMS
