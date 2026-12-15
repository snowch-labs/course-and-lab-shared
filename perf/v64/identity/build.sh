#!/bin/bash
# Linux x86-64, private scratch, compile twice before any guest receives it.
set -eu
umask 077
work=$(realpath -e "${1:?private directory required}")
case "$work/" in "$PWD/"*) exit 2 ;; esac
test -d "$work/sites/course/linux"
test ! -e "$work/seed"
tmp=$(mktemp -d "$work/build.XXXXXXXX")
for i in 1 2; do
  gcc -Wall -Wextra -Werror -Os -nostdlib -static -ffreestanding \
    -fno-stack-protector -Wl,--build-id=none -s perf/v64/identity/seed.c -o "$tmp/$i"
done
cmp "$tmp/1" "$tmp/2"
digest=$(sha256sum "$tmp/1" | cut -d' ' -f1)
echo "$digest"
ln "$tmp/1" "$work/seed"
