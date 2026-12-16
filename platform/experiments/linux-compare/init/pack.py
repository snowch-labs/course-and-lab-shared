# SPDX-License-Identifier: MIT
"""Replace only /init in the security-refreshed rc.3 boot archive."""
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'musl-boot/minimal'))
from image import records, verify

# Same pair as platform/distribution/rc3/refresh.py.
KERNEL = '43da7e5579303db485796e71477ea81f2e31534445fbfdbb82b27f38f6ca72c2'
BOOT = '6b8110131063c65159ef048f40b28d1babdacff96c662a6d0a41105c438b7738'


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected input {path}')
    return data


def pack(site, binary):
    checked(site / 'linux.bin', KERNEL)
    source = checked(site / 'boot.cpio', BOOT)
    output = bytearray()
    for name, header, data in records(source):
        if name == 'init':
            data = binary
            header = header[:54] + f'{len(data):08x}'.encode() + header[62:]
        output.extend(header + data + bytes(-len(data) % 4))
    verify(output, source, binary)
    return output


if __name__ == '__main__':
    result = pack(Path(sys.argv[1]), Path('init').read_bytes())
    with open('boot.cpio', 'xb') as dest:
        dest.write(result)
