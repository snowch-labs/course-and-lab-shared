# SPDX-License-Identifier: MIT
"""Check the cache against the exact regular Python source files on the C disk."""
from hashlib import sha256
from pathlib import Path
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile

import study
from cache import normalize

UNPACK = '1ecc68e64fbc975c0b1959cbf21cefb4c2376b0bcc5cec695f757b60165aae1e'


NOTICE = 'f1cbf908e1daa8789b389fdcf17811ed36b675d736b39a103591399861350382'
SOURCE = {
    '3.11.2-6+deb12u9.dsc': '49c0d6e1f0d3aeef542de2e908da11bcbcb9343654fb70b51fe4f80865c9dc92',
    '3.11.2-6+deb12u9.debian.tar.xz': 'c40df926f2856785028b4a40478e90382b84e2c7b2d22e3b8e49e79377586627',
    '3.11.2.orig.tar.gz': '2411c74bda5bbcfcddaf4531f66d1adc73f247f529aee981b029513aefdbf849',
}


def check_package(site, archive):
    prefix = 'licences/c-dev/'
    for package in ('python3.11-minimal','libpython3.11-minimal','libpython3.11-stdlib'):
        study.COURSE.checked(site/prefix/'notices'/package, NOTICE)
    expected = {prefix+'sources/python3.11_'+k: v for k,v in SOURCE.items()}
    with tarfile.open(archive, 'r:') as source:
        for item in source:
            if item.name.startswith(prefix+'sources/python3.11_'):
                if (not item.isfile() or item.name not in expected or
                        sha256(source.extractfile(item).read()).hexdigest() != expected.pop(item.name)):
                    raise ValueError('Wrong Python source part')
    if expected:
        raise ValueError('Missing Python source part')


def check_source(root, name, data):
    module = name.removesuffix('.cpython-311.pyc')+'.py'
    source = root/module
    if (not source.is_file() or source.is_symlink() or
            not source.resolve().is_relative_to(root.resolve())):
        raise ValueError('Missing Python source')
    info = source.stat()
    if data[:16] != struct.pack('<4sIII', b'\xa7\r\r\n', 0, int(info.st_mtime), info.st_size):
        raise ValueError('Unexpected bytecode version, flags or source metadata')
    return sha256(source.read_bytes()).hexdigest()


def audit(site, cache, scratch):
    stage = study.prior['stage']
    stage.verify(site)
    unpack = Path(shutil.which('unsquashfs')).resolve()
    stage.check(unpack, UNPACK)
    data = study.COURSE.checked(cache, study.CACHE_PIN)
    if normalize(data) != data:
        raise ValueError('Noncanonical cache')
    if scratch.resolve().is_relative_to(study.HERE.parents[3]):
        raise ValueError('Use private scratch outside Git')
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        image, tree = Path(tmp)/'disk', Path(tmp)/'tree'
        with image.open('xb') as out:
            parts = json.loads((site/'c-dev.json').read_text())['c-dev']['parts']
            for i, pin in enumerate(parts):
                out.write(study.COURSE.checked(site/'c-dev'/f'{i}.bin', pin))
        subprocess.run([unpack,'-no-xattrs','-no-progress','-processors','1','-d',tree,
                        image,'usr/lib/python3.11'], check=True, stdout=subprocess.DEVNULL)
        hashes = []
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            for item in tar:
                digest = check_source(tree, item.name, tar.extractfile(item).read())
                hashes.append(item.name+' '+digest)
        print('Disk source and cache counts', len(list(tree.rglob('*.py'))),
              len(list(tree.rglob('*.pyc'))))
        inventory = sha256('\n'.join(hashes).encode()).hexdigest()
        if inventory != 'e48c1efd50ab899e2f852717412c5687e723df94a271abbcff9b41201a3679b5':
            raise ValueError('Changed module source inventory')
        print('Verified sources', len(hashes), inventory)


if __name__ == '__main__':
    os.umask(0o077)
    check_package(Path(os.environ['SITE']), Path(sys.argv[2]))
    audit(Path(os.environ['SITE']), Path(os.environ['MODULES']), Path(sys.argv[1]))
