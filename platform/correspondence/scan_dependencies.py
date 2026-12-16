"""Trace the installed ELF and documentation inventory without executing guest code."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent
LAYERS = ('base', 'c-dev', 'dns', 'gpu-infra')


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def screened(name):
    if any(token in name.lower() for token in ('libcuda','/cuda','cuda-interface')):
        raise ValueError('Excluded path')
    return name


def packages(caches, wanted):
    owners = defaultdict(set)
    for row in json.loads((ROOT/'packages.json').read_text()):
        if row['disk'] in ('kernel','boot'):
            continue
        deb = next(d/row['sha256'] for d in caches if (d/row['sha256']).is_file())
        with deb.open('rb') as stream:
            if digest(stream)!=row['sha256']:
                raise ValueError(row['package'])
        with subprocess.Popen(['dpkg-deb','--fsys-tarfile',deb],stdout=subprocess.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout, mode='r|') as archive:
                for entry in archive:
                    name = entry.name.removeprefix('./')
                    if entry.isfile() and name in wanted:
                        screened(entry.name)
                        owners[digest(archive.extractfile(entry))].add(row['package'])
            proc.stdout.read()
            if proc.wait():
                raise ValueError(row['package'])
    return owners


def scan(site, caches):
    index = (site/'SHA256SUMS').read_bytes()
    if hashlib.sha256(index).hexdigest()!=(ROOT/'archive-inventory.sha256').read_text().strip():
        raise ValueError('Wrong release')
    pins = {name:h for h,name in (line.split('  ',1) for line in index.decode().splitlines())}
    rows = json.loads((ROOT/'elf.json').read_text())
    dynamic = {(r['layer'],r['path']):r['sha256'] for r in rows if r['kind']=='dynamic' or '.so.' in r['path']}
    owners = packages(caches,{name for _,name in dynamic})
    files = {}
    docs = {}
    for layer in LAYERS:
        path = 'runtime/guest/'+layer+'.sqfs'
        with (site/path).open('rb') as stream:
            if digest(stream)!=pins[path]:
                raise ValueError(path)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'fs'
            subprocess.run(['unsquashfs','-processors','1','-no-xattrs','-no-progress',
                            '-d',root,site/path],check=True,stdout=subprocess.DEVNULL)
            for file in sorted(root.rglob('*')):
                name = screened(file.relative_to(root).as_posix())
                if file.is_symlink() or not file.is_file():
                    continue
                key = layer+'/'+name
                if re.search(r'(^|/)share/(?:doc|man|info|gtk-doc)/',name):
                    with file.open('rb') as stream:
                        docs[key] = digest(stream)
                if (layer,name) not in dynamic:
                    continue
                with file.open('rb') as stream:
                    pin = digest(stream)
                if pin!=dynamic.pop((layer,name)):
                    raise ValueError(key)
                out = subprocess.check_output(['readelf','-Wd',file],text=True)
                files[key] = dict(owners=sorted(owners[pin]),
                                  needed=sorted(re.findall(r'\(NEEDED\).*?\[(.*?)\]',out)),
                                  soname=re.findall(r'\(SONAME\).*?\[(.*?)\]',out))
    if dynamic:
        raise ValueError('Missing installed files')
    return dict(files=files,documentation=docs)


if __name__=='__main__':
    print(json.dumps(scan(Path(sys.argv[1]),list(map(Path,sys.argv[2:]))),sort_keys=True,indent=2))
