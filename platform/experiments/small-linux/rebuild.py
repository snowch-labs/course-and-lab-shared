# SPDX-License-Identifier: MIT
"""Rebuild private boot kernels from the security-reviewed Debian source set."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from collect import CODECS, check_config

HERE = Path(__file__).resolve().parent
PROVENANCE = {
    'COPYING': 'fb5a425bd3b3cd6071a3a9aff9909a859e7c1158d54d32e07658398cd67eb6a0',
    'LICENSES/preferred/GPL-2.0': 'f6b78c087c3ebdf0f3c13415070dd480a3f35d8fc76f3d02180a407c1c812f79',
    'LICENSES/exceptions/Linux-syscall-note': '8e378ab93586eb55135d3bc119cce787f7324f48394777d00c34fa3d0be3303f',
    'debian/copyright': 'b747c37629e008bbb10bf2d44c5bb6e014ce2dde36b9ef1dc81e1425417c24bf',
    'debian/patches/series': 'e4bed83e71a7bb39efb9f1fe09ef42999508bfde08e763ea39a5cd9923554b00',
}


def verify(root, pins):
    for name, pin in pins.items():
        path = root/name
        if path.is_symlink() or not path.is_file() or sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError('Input mismatch ' + name)


def compare(out):
    pins = json.loads((HERE/'kernels.json').read_text())
    if set(pins) != set(CODECS):
        raise ValueError('Missing kernel')
    pins.pop('lzo')  # Rejected. This stream embeds wall time.
    common = set()
    for codec, info in pins.items():
        if json.loads((out/(codec+'.json')).read_text()) != {codec:info}:
            raise ValueError('Build differs from pinned record ' + codec)
        verify(out, {codec+'.config': info['config'], codec+'.bin': info['kernel']})
        conf = (out/(codec+'.config')).read_bytes()
        check_config(conf, codec)
        normalized = tuple(line for line in conf.splitlines() if b'CONFIG_KERNEL_' not in line)
        common.add((normalized, info['raw'], info['raw_bytes']))
    if len(common) != 1:
        raise ValueError('Inputs differ beyond codec selection')


def build(cache, work):
    if work.is_relative_to(HERE.parents[2]) or work.stat().st_mode & 0o077:
        raise ValueError('Use private scratch')
    security = json.loads((HERE.parents[1]/'distribution/rc3/security.json').read_text())
    names = ['linux_6.1.195'+s for s in ('-1.dsc','.orig.tar.xz','-1.debian.tar.xz')]
    verify(cache, {n:security['pool/updates/main/l/linux/'+n] for n in names})
    src, out = work/'linux', work/'check'
    if src.exists() or src.is_symlink():
        raise ValueError('Use a fresh build tree')
    out.mkdir(mode=0o700)
    # The signed archive metadata pins cover the descriptor AND both parts.
    subprocess.run(['dpkg-source','--no-check','-x',cache/names[0],src],cwd=work,check=True)
    verify(src, PROVENANCE)
    subprocess.run(["sha256sum","--strict","-c",HERE/"decoder.sha256"],cwd=src,check=True)
    subprocess.run(['bash',HERE/'kernels.sh',src,out,'gzip','xz','lz4','zstd','bzip2','lzma'],
                   check=True)
    compare(out)


if __name__ == '__main__':
    os.umask(0o077)
    build(*(Path(v).resolve() for v in sys.argv[1:]))
