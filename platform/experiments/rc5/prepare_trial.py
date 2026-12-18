# SPDX-License-Identifier: MIT
"""Prepare the private diagnostic runner from a verified RC.4 build."""
from pathlib import Path
import hashlib
import json
import os
import sys

import chapters

HERE = Path(__file__).resolve().parent


def components(web):
    # Only fixed filenames are written, never an arbitrary archive member.
    for target, name in [('linux/arch/x86/boot/bzImage', 'linux.bin'),
                         ('v64/build/libv86.mjs', 'libv86.mjs'), ('control.wasm', 'v86.wasm'),
                         ('boot.cpio', 'boot.cpio'), ('seabios.bin', 'seabios.bin'),
                         ('vgabios.bin', 'vgabios.bin')]:
        yield target, web[name]
    profile = json.loads(web['c-dev.json'])
    for disk, name in [('base', 'base.sqfs'), ('c-dev', 'lz44.sqfs')]:
        count = len(profile[disk]['parts'])
        yield name, b''.join(web[f'{disk}/{i}.bin'] for i in range(count))
    packs = json.loads((HERE.parent/'emulator-lz4/ceiling/pins.json').read_text())
    for phase in ['boot', 'gcc']:
        for i, item in enumerate(packs[phase]):
            yield f'{phase}{i}.gz', web['packs/'+item['sha256']+'.gz']


def stage(release, course, cache, output):
    if any(output.is_relative_to(root) for root in [HERE.parents[2], release, course]):
        raise ValueError('Use new private scratch outside source and release trees')
    sys.path.insert(0, str(HERE.parents[1]/'fast-release'))
    import verify
    pin = (verify.HERE/'output.sha256').read_text().strip()
    web, _ = verify.checked(release, pin)
    data = cache.read_bytes()
    if hashlib.sha256(data).hexdigest() != '231b3031fa9ee21ff74bb6932157b00aa1b3f87aeb29309523c9718f2397760c':
        raise ValueError('Wrong Python cache')
    output.mkdir(mode=0o700)
    chapters.build(course, output/'exchange')
    (output/'modules.tar').write_bytes(data)
    for name, value in components(web):
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)


if __name__ == '__main__':
    os.umask(0o077)
    stage(*[Path(arg).resolve() for arg in sys.argv[1:]])
