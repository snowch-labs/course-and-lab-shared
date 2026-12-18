# SPDX-License-Identifier: MIT
"""Construct the course exchange in memory from a separate, authorised checkout."""
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent
LAB = 'integration/v64/'
HELPERS = 'tools/local-linux/'
BUNDLE = 'dist/assets/c-foundry-browser.tar.gz'
ORDER = [HELPERS + name for name in ('native_example_worker.py','native_companion.py',
                                     'terminal_resize.py','upload_worker.py')]
ORDER += ['tools/check_checkpoint_fixture.py',HELPERS+'export_file',LAB+'man',LAB+'setup.sh']
WARM = '19b71f11748be85b32752ef565187b8ef4d675461e4cf1ea1777a592bc367528'


def checked(path, pin):
    if not path.is_file() or path.is_symlink():
        raise ValueError('Missing regular input')
    data = path.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError('Input changed ' + path.name)
    return data


def exchange(root):
    if root.resolve().is_relative_to(HERE.parents[2]):
        raise ValueError('Keep private inputs outside the shared repository')
    pins = json.loads((HERE/'course.json').read_text())
    files = {name:checked(root/name,pins['files'][name])
             for name in ['LICENSE',BUNDLE,LAB+'start.sh',*ORDER]}
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw,mode='w') as tar:
        for name in ORDER + ['warm-library.sh']:
            data = files[name] if name in files else checked(HERE.parents[1]/'c-dev'/name,WARM)
            info = tarfile.TarInfo(Path(name).name)
            info.size = len(data)
            tar.addfile(info,io.BytesIO(data))
    assets = {'course.tgz':files[BUNDLE],'start.sh':files[LAB+'start.sh'],'support.tar':raw.getvalue()}
    if {n:sha256(b).hexdigest() for n,b in assets.items()} != pins['exchange']:
        raise ValueError('Course assembly mismatch')
    return assets
