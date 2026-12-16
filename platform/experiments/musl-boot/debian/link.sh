#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
cd "$1"
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1700000000
gcc -std=c11 -Wall -Wextra -Werror -Os -fno-pie -nostdinc -I m/include -MD -MF supervisor.d -c "$here/supervisor.c" -o supervisor.o
ld -static -z noexecstack --build-id=none -Map=supervisor.map -o supervisor.full m/lib/crt1.o m/lib/crti.o supervisor.o m/lib/libc.a m/lib/crtn.o
strip -s -R .comment -o supervisor supervisor.full
readelf -lW supervisor > supervisor.elf
if grep -Eq 'INTERP|DYNAMIC' supervisor.elf; then exit 1; fi
grep '^LOAD ' supervisor.map
sha256sum supervisor
