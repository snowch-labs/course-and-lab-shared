"""Repack one verified private disk into a fresh private directory."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'linux-compare'))
import stage
sys.path.pop(0)

BASE = 'fe8dbf42385f2b83bde4762b6ecd8180ed7121fa9f4ef7fbed76870aca80a249'
SYSINIT = '2829ecb8255e97d4670d028c7847adb1aafee731a9b7d9f53c8d424962d67ab8'
UNPACK = '1ecc68e64fbc975c0b1959cbf21cefb4c2376b0bcc5cec695f757b60165aae1e'


DISKS = {
    'direct':'b2e8513799c586005551119e16620b44313364124dbe5c766173b0e7a85d8886',
    'native-xz':'4ab3caa37d6e6c85dd8480df04f09f56d5d0ae6203b0438f0949271a92aa302c',
    'native':'8bfc9902a1714001140fe57d31004d6d29c0f12b47c87432944abfcbccc5277c',
    'lz4':'ae781729cad5c451d91ca4e213cfe367edcb403296cd7db6a2fd4f79efa44e00',
    'steps':'1de1f631a0c5f2290bfadd040e8a441694ca224a2e63966b63eb3aa653b37f39',
}


def contents(tree):
    files = {}
    for path in tree.rglob('*'):
        if path.is_symlink():
            data = ('link', os.readlink(path))
        elif path.is_file():
            data = ('file', stage.sha(path.read_bytes()))
        elif path.is_dir():
            data = ('dir', None)
        else:
            raise ValueError('Unexpected file type')
        files[str(path.relative_to(tree))] = (path.lstat().st_mode, *data)
    return files


def pack(site, work, kind):
    if kind not in DISKS:
        raise ValueError('Unknown trial image')
    if work.resolve().is_relative_to(HERE.parents[2]) or work.stat().st_mode & 0o077:
        raise ValueError('Private scratch required')
    stage.verify(site)
    tool = Path(shutil.which('mksquashfs')).resolve()
    unpack = Path(shutil.which('unsquashfs')).resolve()
    stage.check(tool, stage.TOOL)
    stage.check(unpack, UNPACK)
    spec = json.loads((site/'base.json').read_bytes())['base']
    with tempfile.TemporaryDirectory(dir=work) as folder:
        tmp = Path(folder)
        disk = tmp/'base'
        tree = tmp/'root'
        out = tmp/'experiment'
        with disk.open('xb') as f:
            for i, pin in enumerate(spec['parts']):
                path = site/'base'/f'{i}.bin'
                stage.check(path, pin)
                f.write(path.read_bytes())
        stage.check(disk, BASE)
        subprocess.run([unpack,'-no-xattrs','-no-progress','-processors','1','-d',tree,disk],
                       check=True,umask=0o022,stdout=subprocess.DEVNULL)
        script = tree/'etc/lab/rc.sysinit'
        stage.check(script, SYSINIT)
        if kind == 'steps':
            text = script.read_text()
            for start, label in [('mkdir -p /dev','setup'), ('# Let the kernel','mounts'),
                                 ('if grep','bridge'), ('  modprobe -q virtio','modules'),
                                 ('  mkdir -p /mnt','ninep'), ('hostname lab','network'),
                                 ('echo ready','complete')]:
                text = stage.once(text, start, 'echo step '+label+' >&2\n'+start)
            script.write_text(text)
        elif kind in ('native','native-xz','direct'):
            direct = kind.startswith('direct')
            build = Path(os.environ['DIRECT_BUILD' if direct else 'SETUP_BUILD'])
            pin = HERE/('direct.sha256' if direct else 'link.sha256')
            subprocess.run(['sha256sum','--strict','-c',pin],cwd=build,check=True)
            script.write_bytes((build/'setup').read_bytes())
        elif kind != 'lz4':
            raise ValueError(kind)
        compression = ['xz','-Xbcj','x86'] if kind.endswith('-xz') else ['lz4']
        subprocess.run([tool,tree,out,'-comp',*compression,'-noappend','-no-xattrs','-no-exports',
                        '-always-use-fragments','-all-root','-mkfs-time','0','-all-time','0',
                        '-processors','1','-no-progress','-quiet'],check=True)
        def listing(path):
            return subprocess.check_output([unpack,'-ll',path]).splitlines()
        before, after = listing(disk), listing(out)
        if len(before) != len(after):
            raise ValueError('Changed file inventory')
        for a,b in zip(before,after):
            if a != b and not (kind != 'lz4' and a.endswith(b'/etc/lab/rc.sysinit') and
                               b.endswith(b'/etc/lab/rc.sysinit') and a[:20] == b[:20]):
                raise ValueError((a,b))
        stage.check(out, DISKS[kind])
        expected = contents(tree)
        shutil.rmtree(tree)
        subprocess.run([unpack,'-no-xattrs','-no-progress','-processors','1','-d',tree,out],
                       check=True,umask=0o022,stdout=subprocess.DEVNULL)
        if contents(tree) != expected:
            raise ValueError('Repacked contents changed')
        target = work/(kind+'.sqfs')
        os.link(out, target)
        print(kind, target.stat().st_size, stage.sha(target.read_bytes()))


if __name__ == '__main__':
    os.umask(0o077)
    pack(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
