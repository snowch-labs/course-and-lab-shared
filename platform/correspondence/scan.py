"""Scan regular files without executing guest binaries or following symlinks."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
inventory = []
for layer in ['base','gpu-infra','c-dev','dns']:
    image = root/((layer if layer in ('base','gpu-infra') else 'runtime/guest/'+layer)+'.sqfs')
    with tempfile.TemporaryDirectory() as folder:
        fs = Path(folder)/'fs'
        subprocess.run(['unsquashfs','-no-progress','-no-xattrs','-processors','1','-d',fs,image],
                       check=True,stdout=subprocess.DEVNULL)
        for path in sorted(fs.rglob('*')):
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(fs).as_posix()
            if any(token in rel.lower() for token in ('libcuda','/cuda','cuda-interface')):
                raise ValueError('Excluded file in runtime')
            with path.open('rb') as stream:
                header = stream.read(20)
            if header.startswith(b'!<arch>'):
                kind = 'archive'
            elif header.startswith(b'\x7fELF'):
                info = subprocess.check_output(['readelf','-ldW',path],text=True,stderr=subprocess.DEVNULL)
                if 'INTERP' in info or 'NEEDED' in info:
                    kind = 'dynamic'
                elif int.from_bytes(header[16:18],'little')==2 or path.stat().st_mode & 0o111:
                    kind = 'inspect-static'
                else:
                    kind = 'object'
            else:
                continue
            inventory.append(dict(layer=layer,path=rel,kind=kind,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
(root/'elf.json').write_text(json.dumps(inventory,sort_keys=True,indent=2)+'\n')
