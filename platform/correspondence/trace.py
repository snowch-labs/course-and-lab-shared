"""Independent static-link evidence from a signed Packages index and binary changelog."""
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from history import DATES, paragraphs, signed, verify

work, cache = map(Path,sys.argv[1:])
official = json.loads(Path('historic.json').read_text())
if signed(work,'u14',DATES['u14'])!=official['releases']['u14']:
    raise ValueError('Unexpected snapshot')
packages = {r['package']:r for r in json.loads(Path('packages.json').read_text())}
wanted = {'tini','runc','busybox-static'}
index = {r['Package']:r for r in paragraphs((work/'u14.Packages.xz').read_bytes())
         if r.get('Package') in wanted}
for name in sorted(wanted):
    target = packages[name]
    if (index[name]['SHA256'],index[name]['Version'])!=(target['sha256'],target['version']):
        raise ValueError(name)
    deb = cache/target['sha256']
    verify(deb.read_bytes(),target['sha256'])
    if name=='tini':
        stream = subprocess.check_output(['dpkg-deb','--fsys-tarfile',deb])
        with tarfile.open(fileobj=io.BytesIO(stream)) as tar:
            raw = tar.extractfile('./usr/share/doc/tini/changelog.Debian.amd64.gz').read()
        revision = '2.36-9+deb12u12'
        if 'Rebuild against glibc '+revision not in gzip.decompress(raw).decode().split('\n -- ')[0]:
            raise ValueError('Missing authenticated rebuild statement')
        if target['static'] is not True:
            raise ValueError('Unexpected linkage')
        build = (work/'tini.buildinfo').read_bytes()
        verify(build,official['buildinfo']['sha256'])
        if target['sha256'] not in build.decode() or f'libc6-dev (= {revision})' not in build.decode():
            raise ValueError('Inconsistent build information')
    elif index[name]['Built-Using']!=target['incorporated']['Built-Using']:
        raise ValueError('Incorporation metadata changed')
    print(name,'authenticated Debian binary record matched')
