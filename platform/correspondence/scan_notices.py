"""Check whether runc source distributions supply separate NOTICE documents."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parent


def inspect(body, pin):
    if hashlib.sha256(body).hexdigest()!=pin:
        raise ValueError('Source digest mismatch')
    result = {}
    with tarfile.open(fileobj=io.BytesIO(body)) as tree:
        for item in tree:
            if re.fullmatch(r'notice(?:s)?(?:\.txt|\.md)?',Path(item.name).name,re.I):
                if not item.isfile() or 'cuda' in item.name.lower():
                    raise ValueError('Check notice path independently')
                result[item.name] = hashlib.file_digest(tree.extractfile(item),'sha256').hexdigest()
    return result


def scan(work, archive):
    files = {}
    for package,parts in json.loads((ROOT/'extra.json').read_text()).items():
        for part in parts:
            name = Path(part['path']).name
            if name.endswith(('.tar.xz','.tar.gz','.tar.bz2')):
                files[name] = inspect((work/name).read_bytes(),part['sha256'])
    with tarfile.open(archive) as tar:
        sums = tar.extractfile('SHA256SUMS').read()
        if hashlib.sha256(sums).hexdigest()!=(ROOT/'archive-inventory.sha256').read_text().strip():
            raise ValueError('Wrong inventory')
        for line in sums.decode().splitlines():
            pin,name = line.split('  ',1)
            if name.startswith('licences/sources/runc_') and name.endswith(('.tar.xz','.tar.gz','.tar.bz2')):
                files[Path(name).name] = inspect(tar.extractfile(name).read(),pin)
    return files


if __name__=='__main__':
    print(json.dumps(scan(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
