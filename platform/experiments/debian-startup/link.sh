#!/bin/bash
# SPDX-License-Identifier: MIT
set -eu
here=$(dirname "$(realpath "$0")")
inputs=$(realpath "$1")
out=$(realpath -m "$2")
case "$out/" in "$(realpath "$here/../../..")/"*) exit 1;; esac
umask 077
mkdir "$out"
cd "$out"
ln -s "$inputs/m" m
ln -s "$inputs/musl-1.2.3" musl-1.2.3
sha256sum --strict -c <<'PINS'
2921f47957bb3e8a77728ccdec62ecd34a21d7c2cbe4f298a094c94f8748c78a  m/lib/crt1.o
00741e79ec4076ba78d36f47ad34875a22d744bd587dcdf2dc40ecd898211826  m/lib/crti.o
8ed7acba3a8365b6a7290bf6d3e220185c538961dbb1118e170d7699789d832d  m/lib/crtn.o
8e089416cf940914135fead5ec1a104f6a9cf2371c2e664fad8ed5b861283a25  m/lib/libc.a
PINS
variant=${3:-link}
case "$variant" in
    link) flags=();;
    direct) flags=(-DDIRECT);;
    *) exit 1;;
esac
gcc "${flags[@]}" -std=c11 -Wall -Wextra -Werror -Os -fno-pie -nostdinc -I m/include -MD -MF init.d -c "$here/setup.c" -o init.o
ld -static -z noexecstack --build-id=none -Map=init.map -o init.full m/lib/crt1.o m/lib/crti.o init.o m/lib/libc.a m/lib/crtn.o
strip -s -R .comment -o setup init.full
readelf -lW setup >setup.elf
if grep -Eq 'INTERP|DYNAMIC' setup.elf;then exit 1;fi
python3 -B - "$here" <<'PY'
import sys
from pathlib import Path
import re, subprocess
here = Path(sys.argv[1])
sys.path.insert(0,str(here.parent/'musl-boot/minimal'))
from audit import OBJECTS, notice
link = Path('init.map').read_text()
if re.findall(r'^LOAD (.+)$',link,re.M) != OBJECTS or subprocess.check_output(['nm','-u','init.full']):
    raise ValueError('unexpected link')
heads = Path('init.d').read_text().replace('\\\n',' ').split()
if heads[:2]!=['init.o:',str(here/'setup.c')] or not heads[2:] or any(
        not re.fullmatch(r'm/include/[\w/.-]+\.h',h) or '..' in h for h in heads[2:]):
    raise ValueError('unexpected headers')
members = sorted(set(re.findall(r'm/lib/libc\.a\(([^()]+)\)',link)))
Path('members.txt').write_text('\n'.join(members)+'\n')
Path('SETUP-NOTICES.txt').write_text(notice(Path.cwd()).replace('v64 init and','v64 setup and'))
PY
sha256sum setup members.txt SETUP-NOTICES.txt
sha256sum --strict -c "$here/$variant.sha256"
