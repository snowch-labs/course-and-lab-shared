"""Compare the private static export to the independently pinned release."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
import tarfile

archive, sites = map(Path, sys.argv[1:])
expected = 'd4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a'


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


if digest(archive) != expected:
    raise ValueError('Unexpected archive')
runtime = sites/'v64-0.1.0-rc.2'
counts = {}
with tarfile.open(archive, 'r:') as bundle:
    inventory = bundle.extractfile('SHA256SUMS').read()
    if (runtime/'archive-SHA256SUMS').read_bytes() != inventory:
        raise ValueError('Inventory changed')
    for line in inventory.decode().splitlines():
        pin, name = line.split('  ', 1)
        if not bundle.getmember(name).isfile():
            raise ValueError(name)
        if name.startswith('runtime/'):
            base = Path(name).name
            group = 'exported runtime'
            if base in {'dns.sqfs','gpu-infra.sqfs','manifest.json','v86-bochs-vga.js',
                        'v86-e1000.js','v86-ne2k.js'}:
                value = file_digest(bundle.extractfile(name),'sha256').hexdigest()
                group = 'archive only runtime'
            elif name.endswith('.sqfs'):
                parts = list((runtime/Path(name).stem).glob('*.bin'))
                h = sha256()
                for part in sorted(parts, key=lambda p:int(p.stem)):
                    h.update(part.read_bytes())
                value = h.hexdigest()
            else:
                value = digest(runtime/base)
        elif name == 'index.html':
            # Site exporter rewrites navigation for three sibling sites.
            original = bundle.extractfile(name).read()
            value = sha256(original).hexdigest()
            if b'NetBSD Foundation' not in (runtime/name).read_bytes():
                raise ValueError('Missing acknowledgement')
            group = 'original index'
        else:
            group = 'notices and build'
            root = runtime
            for prefix, layer in [('licences/sources/', 'base'), ('licences/c-dev/sources/', 'c')]:
                if name.startswith(prefix):
                    root = sites/f'v64-{layer}-sources-0.1.0-rc.2'
                    group = layer+' source files'
            value = digest(root/name)
        if value != pin:
            raise ValueError(name)
        counts[group] = counts.get(group,0)+1
print(json.dumps(counts, sort_keys=True))
