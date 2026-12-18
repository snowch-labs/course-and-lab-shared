# SPDX-License-Identifier: MIT
"""Focused checks in addition to the repository-wide private candidate verifier."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

import runpy
from types import SimpleNamespace

run = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("run.py"))))

INVENTORY = '31c6751c702415a1650f5ced0ab8da4f3c8180e755e0316799c57a4f79fcf072'
ARCHIVE = '69132ba410db854f4237ced83b5ba0e3f8487fc088f7a28378bbe668409f878a'
PACKAGES = {'binutils','binutils-x86-64-linux-gnu','cpp-12','gcc','gcc-12',
            'libc6','libc6-dev','libgcc-12-dev','linux-libc-dev'}


def parts(name, text):
    rows = re.search(r'^Checksums-Sha256:\n((?: [^\n]+\n)+)',text,re.M)
    if not rows:
        raise ValueError('Missing source inventory')
    for line in rows[1].splitlines():
        pin, length, part = line.split()
        if Path(part).name != part or not re.fullmatch(r'[0-9a-f]{64}',pin):
            raise ValueError('Bad source record')
        yield str(Path(name).with_name(part)),int(length),pin


def check(site, archive, first, second):
    run.checked(run.HERE/'probe.c',run.SOURCE)
    run.checked(first,run.BINARY)
    run.checked(second,run.BINARY)
    if first.samefile(second) or first.read_bytes() != second.read_bytes():
        raise ValueError('Independent probe outputs required')
    dynamic = subprocess.check_output(['readelf','-d',first],text=True)
    if re.findall(r'NEEDED.*?\[([^]]+)\]',dynamic) != ['libc.so.6']:
        raise ValueError('Unexpected dynamic dependency')
    with archive.open('rb') as handle:
        if file_digest(handle,'sha256').hexdigest() != ARCHIVE:
            raise ValueError('Source archive drift')
    targets = {r['package']:r for r in json.loads(run.checked(site/'packages.json', INVENTORY))
               if r['package'] in PACKAGES and r['notice'].startswith('licences/c-dev/')}
    if set(targets) != PACKAGES:
        raise ValueError('Package inventory incomplete')
    with tarfile.open(archive,'r:') as tar:
        for name in sorted({r['descriptor'] for r in targets.values()}):
            desc = tar.extractfile(name).read().decode()
            for part,size,pin in parts(name,desc):
                entry = tar.getmember(part)
                if entry.size != size or file_digest(tar.extractfile(part),'sha256').hexdigest()!=pin:
                    raise ValueError('Source mismatch')
        for key,row in sorted(targets.items()):
            path = row['notice']
            body = (site/path).read_bytes()
            if not body or body != tar.extractfile(path).read():
                raise ValueError('Notice mismatch')
            print(key,row['version'],sha256(body).hexdigest())


if __name__ == '__main__':
    check(*map(Path,sys.argv[1:]))
