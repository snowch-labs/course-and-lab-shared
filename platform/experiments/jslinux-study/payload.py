"""Private size and cost control for the verified v64 Linux input only."""
# SPDX-License-Identifier: MIT
from hashlib import sha256
import lzma
from pathlib import Path
import struct
import sys
from time import perf_counter

import measure

IMAGE = '43da7e5579303db485796e71477ea81f2e31534445fbfdbb82b27f38f6ca72c2'
UNPACKED = '231e7d425f308c82799d76c183f3fb763e483990f16e4d3dc86834d27d2d9ac0'
SIZE = 65907520


def inspect(image):
    start = perf_counter()
    if len(image) != 8267712 or sha256(image).hexdigest() != IMAGE:
        raise ValueError('Unexpected kernel')
    base = (image[0x1f1] + 1) * 512
    offset, length = struct.unpack_from('<II', image, 0x248)
    if (base, offset, length) != (0x5000, 0x2cc, 0x7c3aa0):
        raise ValueError('Unexpected layout')
    payload = image[base+offset:base+offset+length]
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=64*1024*1024)
    raw = decoder.decompress(payload, max_length=SIZE+1)
    if (len(raw) != SIZE or not decoder.eof or decoder.unused_data != struct.pack('<I', SIZE)
            or not raw.startswith(b'\x7fELF') or sha256(raw).hexdigest() != UNPACKED):
        raise ValueError('Unexpected decoded bytes')
    return round(1000*(perf_counter()-start))


if __name__ == '__main__':
    site = Path(sys.argv[1]).resolve()
    measure.bench.stage.verify(site)
    data = (site/'linux.bin').read_bytes()
    print('Host memory-only check and decode, ms', [inspect(data) for _ in range(3)])
