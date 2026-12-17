# SPDX-License-Identifier: MIT
"""Bind the unique ordered requests through the agent ping and first C program."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import experiment as study


def make(data, manifest):
    if data['name'] != 'train' or not data['ok'] or data['profile'] != 'full':
        raise ValueError('Missing clean training run')
    spec = json.loads(manifest)
    seen = set()
    boot, extra = [], []
    for key, start, duration in sorted(data['blocks'], key=lambda row:row[1]):
        name, index = key.split('/')
        if (name not in ('base','c-dev') or not index.isdecimal() or
                int(index) >= len(spec[name]['parts']) or key in seen or duration < 0):
            raise ValueError('Bad trace')
        seen.add(key)
        if start < data['events']['ping']:
            boot.append(key)
        elif start < data['events']['first']:
            extra.append(key)
    return dict(manifest=study.hard.stage.sha(manifest), startup=boot, compiler=extra)


if __name__ == '__main__':
    replacements = {}
    study.loader(Path(sys.argv[1]), 't10', replacements)
    item = make(json.loads(Path(sys.argv[2]).read_text()), replacements['/c-dev.json'])
    print(json.dumps(item, indent=2))
