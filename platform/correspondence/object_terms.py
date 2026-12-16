"""Check source header terms for the observed GCC archive member names."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
SOFT = {'addtf3','letf2','multf3','unordtf2'}
UNWIND = {'unwind-c','unwind-dw2','unwind-dw2-fde-dip'}


def sources():
    result = {}
    for app,record in json.loads((HERE/'rebuild.json').read_text()).items():
        for lib in ('libgcc.a','libgcc_eh.a'):
            for member in record['archive_members'][lib]:
                stem = Path(member).stem
                if lib=='libgcc_eh.a' and stem in UNWIND:
                    path = stem+'.c'
                elif lib=='libgcc.a' and stem in SOFT:
                    path = 'soft-fp/'+stem+'.c'
                elif lib=='libgcc.a' and stem=='sfp-exceptions':
                    path = 'config/i386/sfp-exceptions.c'
                else:
                    raise ValueError('Unclassified archive member '+member)
                result.setdefault('libgcc/'+path,dict(archive=lib,member=member,programs=[]))['programs'].append(app)
    return result


def inspect(folder):
    records = sources()
    orig = folder/'gcc-12_12.2.0.orig.tar.gz'
    debian = folder/'gcc-12_12.2.0-14+deb12u1.debian.tar.xz'
    for path,pin in [(orig,'b8298be16aeeb96a889c6afed0a8e2241b47452e89cc81fe65ea849d5c740fcb'),
                     (debian,'59f7f7763a0c355e3f27ff9e7ac80d06382b29939361a87e7b139226bfe7402e')]:
        with path.open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=pin:
                raise ValueError(path.name)
    with tarfile.open(debian) as packaging:
        for item in packaging:
            if item.isfile() and item.name.startswith('debian/patches/'):
                for target in re.findall(rb'^(?:---|\+\+\+)\s+(\S+)',packaging.extractfile(item).read(),re.M):
                    if any(target.endswith(key.encode()) for key in records):
                        raise ValueError('Review patch '+item.name)
    with tarfile.open(orig) as bundle:
        data = bundle.extractfile('gcc-12-12.2.0/gcc-12.2.0-dfsg.tar.xz').read()
    with tarfile.open(fileobj=io.BytesIO(data),mode='r|xz') as src:
        for item in src:
            path = item.name.partition('/')[2]
            if path not in records:
                continue
            body = src.extractfile(item).read()
            header = body.split(b'*/',1)[0]
            if path.startswith('libgcc/soft-fp/'):
                terms = 'LGPL-2.1-or-later with file-specific linking permission'
                checks = (b'version 2.1',b'permission to link the compiled version',b'other respects')
            else:
                terms = 'GPL-3.0-or-later WITH GCC-exception-3.1'
                checks = (b'version 3',b'GCC Runtime Library Exception',b'3.1, as published')
            if not all(word in header for word in checks):
                raise ValueError(path)
            records[path].update(terms=terms,sha256=hashlib.sha256(body).hexdigest())
    if len(records)!=8 or any('terms' not in v for v in records.values()):
        raise ValueError('Incomplete object mapping')
    return records


if __name__=='__main__':
    print(json.dumps(inspect(Path(sys.argv[1])),sort_keys=True,indent=2))
