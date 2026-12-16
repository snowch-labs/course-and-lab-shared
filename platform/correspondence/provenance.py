"""Verify final outputs, selected upstream sources and replacement ROM reproduction."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from assets import digest, fingerprint, PIN, REV, source_tree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'distribution'))
import firmware


def check(archive,checkout):
    if fingerprint(archive)!=PIN:
        raise ValueError('Archive mismatch')
    source = source_tree(checkout)
    if digest(source)!='598bba2e87ab53733704e8b672c33e20f8554c6f38c69767f4359f73cc756a83':
        raise ValueError('Upstream source drift')
    with tarfile.open(archive,'r:') as tar, tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        def read(name):
            return tar.extractfile(name).read()
        manifest = json.loads(read('licences/emulator/manifest.json'))
        if manifest['upstream']['commit']!=REV or len(manifest['patches'])!=6:
            raise ValueError('Wrong emulator revision')
        with tarfile.open(fileobj=io.BytesIO(source)) as tree:
            tree.extractall(root,filter='data')
        for name,pin in sorted(manifest['patches'].items()):
            patch = read('build/platform/machine/v64/patches/'+name)
            if digest(patch)!=pin:
                raise ValueError(name)
            subprocess.run(['git','apply','-'],input=patch,cwd=root,check=True)
        for name,info in manifest['outputs'].items():
            binary = read('runtime/v64/'+name)
            if digest(binary)!=info['sha256'] or len(binary)!=info['bytes']:
                raise ValueError(name)
            if name not in firmware.ROMS and (checkout/'build'/name).read_bytes()!=binary:
                raise ValueError('Build output differs '+name)
        for name in (firmware.ARCHIVE,'seabios.config'):
            (root/name).write_bytes(read('licences/emulator/seabios/'+name))
        for name,data in firmware.build(root).items():
            if data!=read('runtime/v64/'+name):
                raise ValueError(name)
    print('Verified patch application, seven outputs and two rebuilt ROMs')


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
