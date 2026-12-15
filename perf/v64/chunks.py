"""Replay measured chunk IDs against aligned larger blocks, without fetching them."""
import hashlib
import json
from pathlib import Path
import sys

raw = (Path(sys.argv[1]) / 'v64-0.1.0-rc.2/manifest.json').read_bytes()
if hashlib.sha256(raw).hexdigest() != '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a':
    raise ValueError('Unexpected manifest')
manifest = json.loads(raw)
runs = list(map(json.loads, Path(sys.argv[2]).read_text().splitlines()))
for milestone in ('agent', 'shell', 'first'):
    def ids(run):
        for name, _, end, *_ in run['files']:
            if end > run['marks'][milestone]['t'] or not name.startswith(('base/', 'c-dev/')):
                continue
            disk, chunk = name.split('/')
            yield disk, int(chunk.split('.')[0])

    sets = [set(ids(run)) for run in runs if milestone in run['marks']]
    print(milestone, 'intersection', len(set.intersection(*sets)), 'union', len(set.union(*sets)))
    for scale in (1, 2, 4):
        groups = {(disk, n // scale) for disk, n in sets[0]}
        block = manifest['chunk'] * scale
        total = sum(min(block, manifest[disk]['size'] - i * block) for disk, i in groups)
        print(block // 1024, 'KiB', len(groups), 'GETs', round(total / 1048576, 2), 'MiB')
