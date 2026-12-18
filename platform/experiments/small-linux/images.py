# SPDX-License-Identifier: MIT
"""Prepare only the direct base disk and early archive for built-in drivers."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from helpers import MIN, stage, DEV

sys.path[:0] = [str(DEV),str(MIN)]
import disk
import image

PINS = {
    'init': ('3d1672b8caee0c7f67f1b2890c5dcb36d73c8e3b2d15e7782910fef04c0a4840',
             '3f441778f472a065473d392fb954268b645eac3dedb35d0219b013ab393934fd',
             'e351729f41461473d7c69b2b1397fcd8abf8f01e24d173b30fb9120398996fff'),
    'setup': ('6f64a5f6aab6ca7ddd469b4fcd7c9a14080bb55949ede629dad7622ea11b8a60',
              'ed85a0b2db41787854177f4768017677b7212347f595b5fce6f4b8387cbdfef4',
              '6a01b4a0ea2f24bd5f016c6868abbdc431bbabe6e5edd8b73e3a4d543f791f60')
}


def archive(data, binary):
    if stage.sha(data) != '6b8110131063c65159ef048f40b28d1babdacff96c662a6d0a41105c438b7738':
        raise ValueError('Wrong boot image')
    if stage.sha(binary) != PINS['init'][0]:
        raise ValueError('Wrong init')
    result = bytearray()
    for name, header, content in image.records(data):
        if name == 'modules' or name.startswith('modules/'):
            continue
        if name == 'init':
            content = binary
            header = header[:54] + f'{len(content):08x}'.encode() + header[62:]
        result.extend(header + content + bytes(-len(content)%4))
    records = list(image.records(result))
    if [n for n,_,_ in records] != ['dev','dev/console','dev/null','init','layers','newroot','proc','rw','sys','TRAILER!!!']:
        raise ValueError('Wrong initramfs inventory')
    return result


def make(site, helpers, work):
    if work.resolve().is_relative_to(DEV.parents[2]) or work.stat().st_mode & 0o077:
        raise ValueError('Use private scratch')
    stage.verify(site)
    for kind, pins in PINS.items():
        for name, pin in zip(['helper','members.txt','NOTICE'],pins,strict=True):
            stage.check(helpers/kind/name,pin)
    boot = archive((site/'boot.cpio').read_bytes(), (helpers/'init/helper').read_bytes())
    direct = work/'direct.sqfs'
    stage.check(direct,disk.DISKS['direct'])
    unpack, pack = [Path(shutil.which(t)).resolve() for t in ['unsquashfs','mksquashfs']]
    stage.check(unpack,disk.UNPACK)
    stage.check(pack,stage.TOOL)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        tree = Path(tmp)/'tree'
        out = Path(tmp)/'built.sqfs'
        def extract(src):
            subprocess.run([unpack,'-no-xattrs','-no-progress','-processors','1','-d',tree,src],
                           check=True,umask=0o022,stdout=subprocess.DEVNULL)
        extract(direct)
        script = tree/'etc/lab/rc.sysinit'
        stage.check(script,'7daf9b2d54c30297801fb736f49ffaff4403722f77c90dbb2817e55c304a16ea')
        script.write_bytes((helpers/'setup/helper').read_bytes())
        shutil.rmtree(tree/'lib/modules/6.1.0-59-amd64')
        expected = disk.contents(tree)
        subprocess.run([pack,tree,out,'-comp','lz4','-noappend','-no-xattrs','-no-exports',
                        '-always-use-fragments','-all-root','-mkfs-time','0','-all-time','0',
                        '-processors','1','-no-progress','-quiet'],check=True)
        shutil.rmtree(tree)
        extract(out)
        if disk.contents(tree) != expected:
            raise ValueError('Changed inventory or modes')
        os.link(out, work/'built.sqfs')
    with (work/'built.cpio').open('xb') as stream:
        stream.write(boot)
    for path in ['built.cpio','built.sqfs']:
        data = (work/path).read_bytes()
        print(path,len(data),stage.sha(data))


if __name__ == '__main__':
    make(*[Path(arg).resolve() for arg in sys.argv[1:]])
