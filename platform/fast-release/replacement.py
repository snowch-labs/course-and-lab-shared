# SPDX-License-Identifier: MIT
"""Exercise local library replacement using only a disposable verified copy."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import candidate as c


def replace_disk(web, image):
    local = {k:v for k,v in web.items() if not k.startswith(('base/','packs/'))}
    loader = web['profiles.mjs'].decode()
    c.require(image and len(image)%4096==0, 'Invalid disk size')
    for key in ('base.json','c-dev.json'):
        profile = json.loads(web[key])
        size = profile['chunk']
        parts = []
        for i,offset in enumerate(range(0,len(image),size)):
            block = image[offset:offset+size]
            local[f'base/{i}.bin'] = block
            parts.append(c.sha(block))
        profile['base'].update(size=len(image),parts=parts)
        local[key] = c.encode(profile)
        loader = c.replace(loader,json.dumps(c.record(web[key]),sort_keys=True),
                           json.dumps(c.record(local[key]),sort_keys=True))
    local['profiles.mjs'] = loader.encode()
    # Serve only test runtime inputs to the private loopback fixture.
    local['index.html'] = b'<!doctype html><title>Private library replacement test</title>'
    local.pop('SHA256SUMS',None)
    local['SHA256SUMS'] = c.sums(local)
    return local


def modified(web):
    c.verify_runtime(web)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        disk = root/'original'
        count = len(json.loads(web['base.json'])['base']['parts'])
        disk.write_bytes(b''.join(web[f'base/{i}.bin'] for i in range(count)))
        tool = Path(shutil.which('mksquashfs')).resolve()
        unpack = Path(shutil.which('unsquashfs')).resolve()
        c.require(c.sha(tool)=='ea9ac9b6697186082d68b88cb20a747bc981bfbb6cf383233eb22532bf53d0ec'
                  and c.sha(unpack)=='1ecc68e64fbc975c0b1959cbf21cefb4c2376b0bcc5cec695f757b60165aae1e',
                  'Unexpected squashfs tools')
        tree = root/'tree'
        subprocess.run([unpack,'-no-xattrs','-no-progress','-processors','1','-d',tree,disk],
                       check=True,umask=0o022,stdout=subprocess.DEVNULL)
        lib = tree/'lib/x86_64-linux-gnu/libc.so.6'
        c.require(lib.resolve()==lib and lib.is_file(), 'Unexpected libc path')
        before = lib.read_bytes()
        c.require(before.count(b'GNU C Library (Debian GLIBC')==1, 'Unexpected banner')
        lib.write_bytes(before.replace(b'GNU C Library (Debian GLIBC',b'LAB C Library (Debian GLIBC'))
        out = root/'modified'
        subprocess.run([tool,tree,out,'-comp','lz4','-noappend','-no-xattrs','-no-exports',
                        '-always-use-fragments','-all-root','-mkfs-time','0','-all-time','0',
                        '-processors','1','-no-progress','-quiet'],check=True)
        return replace_disk(web,out.read_bytes())
