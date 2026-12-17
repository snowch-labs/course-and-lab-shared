# SPDX-License-Identifier: MIT
"""Adjust only the translation cache capacity and its slot mask in private copies."""
from pathlib import Path
import hashlib
import sys

PIN = '83e13da650067853f6087a35f06ca68ac1b3e1c1522b8e291854a40b250d8c37'


def expand(path):
    data = path.read_bytes()
    if path.is_symlink() or hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('Unexpected paging source')
    for old, new in [(b'TLB_CAPACITY: usize = 256;', b'TLB_CAPACITY: usize = 1024;'),
                     (b'as usize & 255\n', b'as usize & (TLB_CAPACITY - 1)\n')]:
        if data.count(old) != 1:
            raise ValueError('Missing anchor')
        data = data.replace(old, new)
    path.write_bytes(data)


if __name__ == '__main__':
    expand(Path('src/rust/x64/paging.rs'))
