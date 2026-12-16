"""Expose exact packaging copyright records for historical and incorporated sources."""
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

HERE = Path(__file__).resolve().parent


def sources():
    extra = json.loads((HERE/'extra.json').read_text())
    historic = json.loads((HERE/'historic.json').read_text())['files']
    packages = {r['package']:r for r in json.loads((HERE/'packages.json').read_text())}
    runc = packages['runc']['incorporated']['Built-Using']
    expected = set()
    for item in runc.split(', '):
        name, version = re.fullmatch(r'([a-z0-9.+-]+) \(= ([^ )]+)\)', item).groups()
        expected.add(name+' '+version)
    if set(extra)!=expected or len(expected)!=21:
        raise ValueError('runc inputs differ')
    if set(historic)!={'glibc 2.36-9+deb12u12','glibc 2.36-9+deb12u14'}:
        raise ValueError('historical libc mismatch')
    for package,parts in sorted((extra|historic).items()):
        part, = [p for p in parts if '.debian.tar.' in p['path']]
        name = Path(part['path']).name.split('.debian.tar.')[0]
        yield package,part,'licences/incorporated/'+name+'.txt'


def collect(work):
    records = {}
    for package,part,path in sources():
        raw = (work/Path(part['path']).name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=part['sha256']:
            raise ValueError(package)
        with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
            entry, = [m for m in tar if m.name.removeprefix('./')=='debian/copyright']
            if not entry.isfile() or not entry.size:
                raise ValueError(package)
            data = tar.extractfile(entry).read()
            data.decode('utf8')
            records[path] = data
    return records


def validate(files):
    pins = json.loads((HERE/'copyright-lock.json').read_text())
    if set(pins)!={path for _,_,path in sources()}:
        raise ValueError('incomplete copyright register')
    for name,pin in pins.items():
        if files.get(name)!=pin:
            raise ValueError('Missing or changed copyright '+name)
