"""Index dynamic dependencies on the final disks without executing guest files."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


def inspect(root):
    clients = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open('rb') as stream:
            if stream.read(4) != b'\x7fELF':
                continue
        result = subprocess.check_output(['readelf', '-dW', path], text=True,
                                         env={**os.environ, 'LC_ALL': 'C'})
        needed = sorted(re.findall(r'\(NEEDED\).*?\[(.*?)\]', result))
        if needed:
            clients['/'+path.relative_to(root).as_posix()] = needed
    return clients


def records(site):
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        for profile in ('base', 'c-dev'):
            disk = Path(tmp)/(profile+'.sqfs')
            root = Path(tmp)/profile
            manifest = json.loads((site/(profile+'.json')).read_bytes())[profile]
            with disk.open('xb') as out:
                for i in range(len(manifest['parts'])):
                    out.write((site/profile/f'{i}.bin').read_bytes())
            subprocess.run(['unsquashfs', '-no-xattrs', '-no-progress', '-d', root, disk],
                           check=True, stdout=subprocess.DEVNULL)
            result[profile] = inspect(root)
    if set(result['base']['/bin/kmod']) != {'libcrypto.so.3','libc.so.6','liblzma.so.5','libzstd.so.1'}:
        raise ValueError('Review changed kmod linkage')
    return result
