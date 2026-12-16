#!/bin/bash
# Run only against the verified base or complete source tar, in a disposable builder.
set -euo pipefail
umask 077
archive=$(realpath "$1")
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
cd "$work"
tar -xf "$archive" --wildcards 'licences/sources/kmod_*'
cd licences/sources
sha256sum -c - <<'PINS'
2676ba1c4d0526a47f9c678f1701e04bbb76297a6785c0ef6dc6973297cd99d8  kmod_30+20221128-1.debian.tar.xz
82be47e59807b9717641c1a9dd245618a23aa721709bcaf44409579f885f67a3  kmod_30+20221128-1.dsc
00bc9ae4f1f9e1bbc1266d838452865bc7c24271d0853939edbe3029ad22af4e  kmod_30+20221128.orig.tar.xz
PINS
dpkg-source --no-check -x kmod_30+20221128-1.dsc src
cd src
bash autogen.sh
./configure --prefix=/usr --sysconfdir=/etc --bindir=/bin --with-openssl \
    --with-xz --with-zstd --disable-test-modules --enable-debug --disable-manpages
make -j2 tools/kmod
tools/kmod --version >before 2>old.err
grep -q '^kmod version 30' before
test ! -s old.err
cp tools/kmod original
cat >>libkmod/libkmod.c <<'C'

#include <unistd.h>
__attribute__((constructor)) static void replacement_probe(void)
{
    static const char marker[] = "modified libkmod loaded\n";
    ssize_t bytes = write(2, marker, sizeof(marker) - 1);
    (void)bytes;
}
C
make -j2 tools/kmod
if cmp -s original tools/kmod; then exit 1; fi
tools/kmod --version >after 2>new.err
cmp before after
grep -qx 'modified libkmod loaded' new.err
readelf -d tools/kmod >dynamic
for lib in libcrypto.so liblzma.so libzstd.so; do grep -Fq "$lib" dynamic; done
if grep -Fq libkmod.so dynamic; then exit 1; fi
echo 'Verified relinking kmod with modified internal libkmod'
