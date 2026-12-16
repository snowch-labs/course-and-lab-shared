"""Prepare only the new source inputs for private review. No runtime binaries."""
from pathlib import Path
import hashlib
import io
import json
import tarfile

from guest import HERE, digest
import inputs


def material(cache, build, dest, musl):
    record = json.loads((HERE/'inputs.json').read_text())
    inputs.descriptors(cache,record)
    items = {}
    for parts in record['sources'].values():
        for part in parts:
            name = Path(part['path']).name
            items['sources/'+name] = cache/name
    for name in record['packages']:
        items['notices/'+name] = dest/'root/usr/share/doc'/name/'copyright'
    for path in (dest/'root/usr/share/common-licenses').iterdir():
        items['common-licenses/'+path.name] = path
    if digest(musl) != (HERE.parent/'minimal/inputs.sha256').read_text().split()[0]:
        raise ValueError('Historical musl source mismatch')
    items['sources/'+musl.name] = musl
    items['notices/INIT-NOTICES.txt'] = build/'INIT-NOTICES.txt'
    items['LICENSE'] = HERE.parents[3]/'LICENSE'
    items['platform/correspondence/history.py'] = HERE.parents[2]/'correspondence/history.py'
    for line in (HERE/'recipe.sha256').read_text().splitlines():
        pin,rel = line.split()
        path = (HERE/rel).resolve()
        if digest(path)!=pin:
            raise ValueError('Changed project input '+rel)
        items[str(path.relative_to(HERE.parents[3]))] = path
    items[str(HERE.relative_to(HERE.parents[3])/'recipe.sha256')] = HERE/'recipe.sha256'
    return items


def create(cache,build,dest,musl):
    parts = material(cache,build,dest,musl)
    sums = ''.join(f'{digest(path)}  {name}\n' for name,path in sorted(parts.items()))
    archive = dest/'new-sources.tar'
    with tarfile.open(archive,'x',format=tarfile.USTAR_FORMAT) as tar:
        for name in sorted([*parts,'SHA256SUMS']):
            data = sums.encode() if name=='SHA256SUMS' else parts[name].read_bytes()
            if name.endswith('.deb') or data.startswith(b'\x7fELF'):
                raise ValueError(name)
            item = tarfile.TarInfo(name)
            item.size = len(data)
            tar.addfile(item,io.BytesIO(data))
    with tarfile.open(archive) as tar:
        if tar.getnames()!=sorted([*parts,'SHA256SUMS']) or tar.extractfile('SHA256SUMS').read()!=sums.encode():
            raise ValueError('Wrong source inventory')
        for name,path in parts.items():
            if hashlib.file_digest(tar.extractfile(name),'sha256').hexdigest()!=digest(path):
                raise ValueError(name)
    print('Private supplementary inputs',len(parts),archive.stat().st_size,digest(archive),flush=True)
