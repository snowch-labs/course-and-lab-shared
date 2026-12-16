"""Assemble an experimental initramfs from verified rc.2 module records."""
import hashlib
from pathlib import Path
import re
import sys

BOOT = '132818fa9d9cbd768f3b0dc905032275d2601dbe1e258c6dcd004d3414bb5b76'
INIT = '47377d98911feb0e50e402b0a1b5d0130d464459041045b985c303f73d0da464'


def records(data):
    pos = 0
    while data[pos:pos+6] == b'070701':
        size = int(data[pos+54:pos+62],16)
        length = int(data[pos+94:pos+102],16)
        name = data[pos+110:pos+109+length].decode()
        start = (pos+110+length+3) & ~3
        end = (start+size+3) & ~3
        if end > len(data):
            raise ValueError('Truncated cpio')
        yield name, data[pos:start], data[start:start+size]
        pos = end
        if name == 'TRAILER!!!' and pos == len(data):
            return
    raise ValueError('Invalid cpio trailer')


def repack(data, binary):
    if hashlib.sha256(data).hexdigest() != BOOT:
        raise ValueError('Wrong original initramfs')
    if hashlib.sha256(binary).hexdigest() != INIT:
        raise ValueError('Unreviewed init')
    result = bytearray()
    for name, header, value in records(data):
        if name in ('bin','bin/busybox'):
            continue
        if name == 'init':
            value = binary
            header = header[:54] + f'{len(value):08x}'.encode() + header[62:]
        result.extend(header + value + bytes(-len(value)%4))
    verify(result, data, binary)
    return bytes(result)


def verify(result, original, binary):
    entries = list(records(result))
    expected = [(n,h,v) for n,h,v in records(original) if n not in ('bin','bin/busybox','init')]
    modules = [n for n,_,_ in expected if re.fullmatch(r'modules/[0-9]{2}-[\w-]+\.ko', n)]
    if len(modules) != 14 or [(n,h,v) for n,h,v in entries if n != 'init'] != expected:
        raise ValueError('Changed module or archive inventory')
    init = [(int(h[14:22],16),v) for n,h,v in entries if n == 'init']
    if init != [(0o100755,binary)] or b'busybox' in result.lower():
        raise ValueError('Invalid init or residual BusyBox')


if __name__ == '__main__':
    source, program, dest = map(Path,sys.argv[1:])
    with dest.open('xb') as stream:
        stream.write(repack(source.read_bytes(), program.read_bytes()))
