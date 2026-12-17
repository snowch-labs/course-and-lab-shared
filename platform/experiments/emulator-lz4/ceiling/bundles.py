# SPDX-License-Identifier: MIT
"""Generate private versioned working sets, retaining the original block hashes."""
from hashlib import sha256
import gzip
import io
import json
from pathlib import Path
import sys

MANIFEST = 'a5c6ff24238ec5a60c72de9bb5ba1f738e2e60fb6d3635603813f6215cfc5675'
PLAN = Path(__file__).with_name('working.json')


def digest(data):
    return sha256(data).hexdigest()


def reviewed():
    return json.loads(PLAN.with_name('pins.json').read_text())


def verify_pack_pins(spec):
    pins = reviewed()
    if set(spec) != {'boot', 'gcc'}:
        raise ValueError('Unexpected delivery groups')
    for group, items in spec.items():
        observed = [dict(sha256=item['sha256'], raw=item['raw'],
                         compressed=item['bytes'], blocks=len(item['keys']))
                    for item in items]
        if observed != pins[group]:
            raise ValueError('Delivery differs from reviewed pack pins')


def select(trial):
    if (trial.get('name') != 'ram' or trial.get('profile') != 'full'
            or trial.get('ok') is not True or trial['after'] or trial['marks']['misses']):
        raise ValueError('Expected a successful memory-only trial')
    events = trial['events']
    boot, gcc = [], []
    for key, at in trial['marks']['reads']:
        if at <= events['first']:
            (boot if at <= events['source'] else gcc).append(key)
    if not boot or not gcc or len(set(boot+gcc))!=len(boot+gcc):
        raise ValueError('Missing or repeated blocks')
    return dict(manifest=MANIFEST,boot=boot,gcc=gcc)


def compress(raw):
    out = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', compresslevel=6, mtime=0, fileobj=out) as stream:
        stream.write(raw)
    return out.getvalue()


def assemble(site, replacements, selection):
    manifest = replacements['/c-dev.json']
    if selection['manifest'] != MANIFEST or digest(manifest) != MANIFEST:
        raise ValueError('Unexpected guest')
    m = json.loads(manifest)
    seen = set()
    def block(key):
        name, number = key.split('/')
        if (name not in ('base','c-dev') or not number.isdecimal() or
                str(int(number))!=number or key in seen):
            raise ValueError('Unexpected block')
        seen.add(key)
        i = int(number)
        spec = m[name]
        if i >= len(spec['parts']):
            raise ValueError('Out of bounds')
        path = '/'+key+'.bin'
        data = replacements[path] if path in replacements else (site/path[1:]).read_bytes()
        if (len(data) != min(m['chunk'],spec['size']-i*m['chunk']) or
                digest(data)!=spec['parts'][i]):
            raise ValueError('Block drift')
        return data
    inventory = {}
    for phase, lanes in [('boot',1),('gcc',4)]:
        inventory[phase] = []
        for n in range(lanes):
            keys = selection[phase][n::lanes]
            if not keys:
                raise ValueError('Empty pack')
            raw = b''.join(block(key) for key in keys)
            body = compress(raw)
            pin = digest(body)
            path = 'packs/'+pin+'.gz'
            replacements['/'+path] = body
            inventory[phase].append(dict(path=path,keys=keys,sha256=pin,
                                         bytes=len(body),raw=len(raw)))
    return inventory


if __name__ == '__main__':
    print(json.dumps(select(json.loads(Path(sys.argv[1]).read_text())), indent=2))
