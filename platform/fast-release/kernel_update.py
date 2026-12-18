# SPDX-License-Identifier: MIT
"""Build the rc.4 kernel from the verified hardened intermediate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DRIVER = 'drivers/virtio/virtio_ring.c'
ORIGINAL = 'f0e578b5945e50a2e9a9fb486da202baf6a460b97c1afe1b78f9747d6206d543'
PATCH = 'd6a8bf747e5f4540431792b39788922b8a7a11a6f17b7b466b164885297345e1'
PATCHED = '0b3378b1bb325afaf86d47820be3bb600233400b296f16aeb0ce488ce434e166'
CONFIG = '8c420434c9bb83b7eaaceed20bc839e72752eb42129e47f3f7139757cb72f13f'
IMAGE = '34aa27c4febdf473b8d02198a6d9ed083e19af925c4144bc8d775e79ef29d01d'


def check(path, expected):
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('Unexpected kernel input or output '+str(path))


def apply_fix(src):
    patch = HERE/'virtio-split.patch'
    check(patch, PATCH)
    check(src/DRIVER, ORIGINAL)
    subprocess.run(['patch', '--batch', '--forward', '--fuzz=0', '-p1', '-i', patch],
                   cwd=src, check=True)
    check(src/DRIVER, PATCHED)


def check_config(data):
    lines = set(data.splitlines())
    if (b'# CONFIG_IO_URING is not set' not in lines or b'CONFIG_IO_WQ=y' in lines or
            b'CONFIG_LOCALVERSION="-lab-rc4"' not in lines or b'CONFIG_NET_9P_VIRTIO=y' not in lines):
        raise ValueError('Unexpected rc.4 kernel configuration')
    if hashlib.sha256(data).hexdigest() != CONFIG:
        raise ValueError('Kernel configuration drift')


def build(work):
    if work.is_relative_to(HERE.parents[1]) or work.stat().st_mode & 0o077:
        raise ValueError('Use private scratch')
    src = work/'linux'
    config = work/'check/lz4.config'
    pins = json.loads((HERE.parent/'experiments/harden-linux/pins.json').read_text())
    check(config, pins['lz4']['config'])
    check(src/'.config', pins['lz4']['config'])
    out = work/'updated'
    out.mkdir(mode=0o700)
    apply_fix(src)
    os.environ.update(KBUILD_BUILD_USER='lab', KBUILD_BUILD_HOST='builder',
                      KBUILD_BUILD_TIMESTAMP='@1765584000', KBUILD_BUILD_VERSION='1',
                      SOURCE_DATE_EPOCH='1765584000')
    def run(*args):
        subprocess.run(args, cwd=src, check=True)
    run('make', 'clean')
    run('scripts/config', '-d', 'IO_URING', '--set-str', 'LOCALVERSION', '-lab-rc4')
    run('make', 'olddefconfig')
    check_config((src/'.config').read_bytes())
    run('make', '-j4', 'bzImage')
    run(sys.executable, '-B', HERE.parent/'experiments/small-linux/collect.py', src, out, 'lz4')
    check(out/'lz4.bin', IMAGE)
    check_config((out/'lz4.config').read_bytes())
    print('Verified rc.4 Virtio backport and kernel without io_uring', flush=True)


if __name__ == '__main__':
    os.umask(0o077)
    build(Path(sys.argv[1]).resolve())
