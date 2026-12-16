"""Check installed bytes by reading back both guest disks, including link targets."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from guest import HERE, digest, OLD
import inputs

NANO = '25c6d762fa3c6ee3ffc2e18881198ac1f7823640ee8c8ad60c5f6a06efb1bc18'
C_DISK = 'fbaed0eda103c67090fe3643f0f864a5272cacb2b831f1d223847f76787157bf'


def scan(tree, layer):
    for path in tree.rglob('*'):
        name = str(path.relative_to(tree))
        link = os.readlink(path) if path.is_symlink() else ''
        if 'busybox' in (name+' '+link).lower():
            raise ValueError('Unexpected path or link '+name)
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if b'busybox' in data.lower() or hashlib.sha256(data).hexdigest()==OLD:
            # The original Nano syntax matcher recognises external script shebangs.
            if layer=='c-dev' and name=='usr/share/nano/sh.nanorc' and digest(path)==NANO:
                continue
            raise ValueError('Unexpected component '+name)


def check_payload(tree, packages, cache, work):
    if packages != json.loads((HERE/'files.json').read_text()):
        raise ValueError('Installed file list changed')
    metadata = json.loads((HERE/'inputs.json').read_text())
    inputs.descriptors(cache,metadata)
    for name,item in metadata['packages'].items():
        path = cache/Path(item['path']).name
        if digest(path)!=item['sha256']:
            raise ValueError('Wrong package '+name)
        source = work/name
        subprocess.run(['dpkg-deb','-x',path,source],check=True)
        for rel,owner in packages.items():
            if owner != name:
                continue
            target,expected = tree/rel,source/rel
            if expected.is_symlink():
                if not target.is_symlink() or target.readlink()!=expected.readlink():
                    raise ValueError('Changed link '+rel)
            elif target.is_symlink() or digest(target)!=digest(expected):
                raise ValueError('Changed file '+rel)
            elif target.read_bytes().startswith(b'\x7fELF'):
                dynamic = subprocess.check_output(['readelf','-dW',target],text=True)
                if rel=='bin/bash':
                    exports = subprocess.check_output(['readelf','-Ws',target],text=True)
                    defined = {row.split()[-1] for row in exports.splitlines()
                               if ' FUNC ' in row and ' UND ' not in row}
                    if not {'readline','using_history','rl_complete'} <= defined:
                        raise ValueError('Review Bash line editor')
                if '(NEEDED)' not in dynamic:
                    raise ValueError('Review static binary '+rel)
                for line in dynamic.splitlines():
                    if '(NEEDED)' in line:
                        soname = line.split('[')[1].split(']')[0]
                        if not any((tree/lib/soname).is_file() for lib in
                                   ('lib/x86_64-linux-gnu','usr/lib/x86_64-linux-gnu')):
                            raise ValueError('Missing library '+soname)
    for name in ('GPL-2','GPL-3','LGPL-2','LGPL-2.1','LGPL-3'):
        if not (tree/'usr/share/common-licenses'/name).is_file():
            raise ValueError('Missing licence '+name)


def assemble(web,layer,image):
    manifest = json.loads((web/'c-dev.json').read_text())
    if json.loads((web/'base.json').read_text()) != {k:v for k,v in manifest.items() if k!='c-dev'}:
        raise ValueError('Profile disagreement')
    with image.open('xb') as stream:
        for i,pin in enumerate(manifest[layer]['parts']):
            part = web/layer/f'{i}.bin'
            if digest(part)!=pin:
                raise ValueError('Changed disk chunk')
            stream.write(part.read_bytes())
    if image.stat().st_size!=manifest[layer]['size']:
        raise ValueError('Wrong image length')


def check(dest,cache,build):
    subprocess.run(['sha256sum','--strict','-c',HERE/'outputs.sha256'],cwd=dest,check=True)
    web = dest/'web'
    if digest(web/'INIT-NOTICES.txt')!=digest(build/'INIT-NOTICES.txt'):
        raise ValueError('Missing init terms')
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        for layer in ('base','c-dev'):
            image = work/(layer+'.sqfs')
            assemble(web,layer,image)
            if digest(image)!=(C_DISK if layer=='c-dev' else digest(dest/'modified')):
                raise ValueError('Disk pin mismatch')
            tree = work/layer
            subprocess.run(['unsquashfs','-no-xattrs','-no-progress','-processors','2',
                            '-d',tree,image],check=True,stdout=subprocess.DEVNULL)
            scan(tree,layer)
            if layer=='base':
                check_payload(tree,json.loads((dest/'packages.json').read_text()),cache,work)
                if (digest(tree/'init')!=digest(build/'supervisor') or
                        digest(tree/'usr/share/doc/guest-init.txt')!=digest(build/'INIT-NOTICES.txt')):
                    raise ValueError('Supervisor or terms changed')
            print('Readback passed',layer,digest(image),flush=True)


if __name__=='__main__':
    import sys
    import sources
    dest,cache,build,musl = (Path(p).resolve() for p in sys.argv[1:])
    check(dest,cache,build)
    sources.create(cache,build,dest,musl)
