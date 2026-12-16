#!/bin/bash
# Debian amd64, run from this directory after history, dev and inventory checks.
set -eu
work=$(realpath "$1")
sources=$(realpath "$2")
python3 -B - "$work" <<'PY'
from history import *
root = Path(sys.argv[1])
for entry in json.loads(Path('dev.json').read_text()).values():
    verify((root/Path(entry['url']).name).read_bytes(),entry['sha256'])
PY
dir=$(mktemp -d "$work/relink.XXXXXX")
cd "$dir"
dpkg-source --no-check -x "$sources/tini_0.19.0-1.dsc" src
sed -e 's/@tini_VERSION_MAJOR@/0/' -e 's/@tini_VERSION_MINOR@/19/' \
    -e 's/@tini_VERSION_PATCH@/0/' -e 's/@tini_VERSION_GIT@//' \
    src/src/tiniConfig.h.in >tiniConfig.h
for n in 12 14; do
  dpkg-deb -x "$work/libc6-dev_2.36-9+deb12u${n}_amd64.deb" "sys$n"
done
# Build a reusable object once, then change the selected glibc at link time.
gcc --sysroot="$dir/sys12" -idirafter /usr/include/x86_64-linux-gnu -idirafter /usr/include -I. -O2 -D_FORTIFY_SOURCE=2 -fstack-protector-strong \
  -std=gnu99 -c src/src/tini.c -o tini.o
for n in 12 14; do
  for pass in a b; do
    lib="$dir/sys$n/usr/lib/x86_64-linux-gnu"
    gcc --sysroot="$dir/sys$n" -B"$lib/" -L"$lib" -Wl,-Map=map -static -s tini.o -o "$n$pass"
    grep -F "$lib/libc.a(" map >/dev/null
    "./$n$pass" --version
  done
  cmp "${n}a" "${n}b"
  sha256sum "${n}a"
done
if cmp -s 12a 14a; then echo 'Identical selected link output'; fi
