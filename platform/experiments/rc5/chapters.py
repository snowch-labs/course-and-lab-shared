# SPDX-License-Identifier: MIT
"""Build private, deterministic chapter archives from the reviewed exchange."""
from pathlib import Path
import gzip
import io
import json
import os
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'harden-linux'))
import course

CHAPTERS = ('first-program', 'building-libraries')


def selected(name, chapter):
    if chapter not in CHAPTERS:
        raise ValueError('Unreviewed chapter')
    if not name.startswith('c-foundry/native/'):
        return True
    local = name[len('c-foundry/native/'):]
    return (local.startswith(('examples/' + chapter + '-', 'chapters/' + chapter + '/',
                              'libraries/')) or
            local in ('course.json', 'examples/tests.json') or
            (local.startswith('examples/') and '/' not in local[9:]
             and not local.endswith('.c')))


def subset(data, chapter):
    # Only called on the hash-checked archive. Never unpack it on the host.
    raw = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as src, \
            tarfile.open(fileobj=raw, mode='w') as dst:
        seen = set()
        for entry in src:
            name = entry.name
            if (not entry.isfile() or not name.startswith('c-foundry/') or
                    set(name.split('/')) & {'', '.', '..'} or name in seen):
                raise ValueError('Unexpected course archive layout')
            seen.add(name)
            if selected(name, chapter):
                dst.addfile(entry, src.extractfile(entry))
        if 'c-foundry/native/chapters/' + chapter + '/README.md' not in seen:
            raise ValueError('Missing chapter')
    return gzip.compress(raw.getvalue(), compresslevel=6, mtime=0)


def build(root, out):
    if out.is_relative_to(HERE.parents[2]) or out.is_relative_to(root):
        raise ValueError('Use new private scratch outside both repositories')
    assets = course.exchange(root)
    for chapter in CHAPTERS:
        assets[chapter + '.tgz'] = subset(assets['course.tgz'], chapter)
    out.mkdir(mode=0o700)
    for name, data in assets.items():
        (out/name).write_bytes(data)
    print(json.dumps({name: len(data) for name, data in assets.items()}))


if __name__ == '__main__':
    os.umask(0o077)
    build(*[Path(arg).resolve() for arg in sys.argv[1:]])
