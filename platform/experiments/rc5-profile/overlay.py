# SPDX-License-Identifier: MIT
"""Add a verified file tree above the two read-only v64 C machine layers."""
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile


def checked(data, digest):
    if sha256(data).hexdigest() != digest:
        raise ValueError('Overlay input digest mismatch')
    return data


def helper(source, musl):
    code = checked(source, '07e047f2c2d029307c13e3ecec7b0d6947b561813781c5d6e34e5ee85a25cec8')
    lower = b'"/layers/01-c-dev:/layers/00-base"'
    if code.count(lower) != 1:
        raise ValueError('Unknown init layout')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/'m').symlink_to(musl.resolve())
        (root/'helper.c').write_bytes(code.replace(lower, b'"/overlay:/layers/01-c-dev:/layers/00-base"'))
        for command in [
            'gcc -std=c11 -Wall -Wextra -Werror -Os -fno-pie -nostdinc -I m/include -c helper.c -o init.o',
            'ld -static -z noexecstack --build-id=none -o init.full m/lib/crt1.o m/lib/crti.o init.o m/lib/libc.a m/lib/crtn.o',
            'strip -s -R .comment -o init init.full']:
            subprocess.run(command.split(), cwd=root, check=True)
        return (root/'init').read_bytes()


def record(ino, name, mode, data=b''):
    path = name.encode() + b'\0'
    fields = [ino, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(path), 0]
    header = b'070701' + ''.join(f'{n:08x}' for n in fields).encode() + path
    return header + bytes(-len(header) % 4) + data + bytes(-len(data) % 4)


def entries(blob):
    pos = 0
    seen = set()
    while pos < len(blob):
        start = pos
        h = blob[pos:pos+110]
        if len(h) != 110 or h[:6] != b'070701':
            raise ValueError('Invalid newc header')
        size, length = int(h[94:102], 16), int(h[54:62], 16)
        pos += 110
        path = blob[pos:pos+size]
        name = path[:-1].decode()
        pos = (pos+size+3) & ~3
        if not name or not path.endswith(b'\0') or name in seen or pos+length > len(blob):
            raise ValueError('Invalid newc member')
        seen.add(name)
        data = blob[pos:pos+length]
        pos = (pos+length+3) & ~3
        yield name, (int(h[14:22], 16), data), blob[start:pos]


def image(boot, init, files):
    checked(boot, '65c77f47168eef26a0f6d8d8da9d64c7d7f7c191f92123b11f5e51a9c34d84c3')
    layer = {'overlay': (0o40755, b'')}
    for path, (data, mode) in sorted(files.items()):
        parts = path.split('/')
        if set(parts) & {'', '.', '..'} or '\0' in path or mode not in (0o644, 0o755):
            raise ValueError('Unsafe overlay member '+path)
        parent = 'overlay'
        for part in parts[:-1]:
            parent += '/'+part
            directory = (0o40700 if parent == 'overlay/root' else 0o40755, b'')
            if layer.setdefault(parent, directory) != directory:
                raise ValueError('Conflicting overlay paths')
        layer['overlay/'+path] = (0o100000 | mode, data)
    expected = {}
    out = bytearray()
    for name, item, original in entries(boot):
        if name == 'init':
            item = (0o100755, init)
            original = record(6, name, *item)
        if name == 'TRAILER!!!':
            for ino, (path, member) in enumerate(layer.items(), 100):
                out.extend(record(ino, path, *member))
            expected.update(layer)
        expected[name] = item
        out.extend(original)
    if {k: v for k,v,_ in entries(bytes(out))} != expected:
        raise ValueError('Overlay readback failed')
    return bytes(out)
