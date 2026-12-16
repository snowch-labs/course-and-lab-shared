"""Verify each installed C archive against its Debian container and index members."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def trace(cache):
    inputs = json.loads((ROOT/'packages.json').read_text())
    images = json.loads((ROOT/'elf.json').read_text())
    targets = {i['path']: i['sha256'] for i in images if i['kind']=='archive'}
    if len(targets)!=34 or any(i['layer']!='c-dev' for i in images if i['kind']=='archive'):
        raise ValueError('Review archive inventory')
    found = {}
    for pkg in inputs:
        if pkg['disk']!='c-dev' or not pkg['package'].endswith('-dev'):
            continue
        deb = cache/pkg['sha256']
        if sha(deb.read_bytes())!=pkg['sha256']:
            raise ValueError(pkg['package'])
        raw = subprocess.check_output(['dpkg-deb','--fsys-tarfile',deb])
        with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
            for member in tar:
                name = member.name.removeprefix('./')
                if name not in targets:
                    continue
                if name in found or not member.isfile():
                    raise ValueError(name)
                body = tar.extractfile(member).read()
                if sha(body)!=targets[name]:
                    raise ValueError(name)
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp)/'lib.a'
                    path.write_bytes(body)
                    names = subprocess.check_output(['ar','t',path],text=True).splitlines()
                found[name] = dict(package=pkg['package'], version=pkg['version'],
                                   source=pkg['descriptor'], notice=pkg['notice'],
                                   sha256=targets[name], members=names)
    if found.keys()!=targets.keys():
        raise ValueError(targets.keys()-found.keys())
    return found


if __name__=='__main__':
    print(json.dumps(trace(Path(sys.argv[1])),sort_keys=True,indent=2))
