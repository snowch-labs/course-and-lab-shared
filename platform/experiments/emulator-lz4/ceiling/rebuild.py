# SPDX-License-Identifier: MIT
"""Independent in-memory pack assemblies from the verified parent inputs."""
import json
import os
from pathlib import Path
import sys
import zlib

import bundles
import runpy
from types import SimpleNamespace
probe = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("run.py"))))


def build(site):
    replacements = {}
    loader = probe.loader(site,'pack',replacements)
    packs = {k:v for k,v in replacements.items() if k.startswith('/packs/')}
    if len(packs)!=5:
        raise ValueError('Unexpected number of packs')
    for path, body in packs.items():
        if path!='/packs/'+bundles.digest(body)+'.gz':
            raise ValueError('Unexpected pack digest')
    spec = json.loads(loader.decode().split('const packs = ',1)[1].split(';',1)[0])
    summary = {'loader':bundles.digest(loader), 'zlib':zlib.ZLIB_RUNTIME_VERSION}
    for group in spec:
        summary[group]=[dict(sha256=x['sha256'],raw=x['raw'],compressed=x['bytes'],
                             blocks=len(x['keys'])) for x in spec[group]]
    return summary,packs


def main():
    site = Path(os.environ['SITE']).resolve()
    a, raw = build(site)
    b, repeat = build(site)
    if a!=b or raw!=repeat:
        raise ValueError('Unstable private build')
    if sys.argv[1:]==['--inspect']:
        print(json.dumps(a,indent=2))
    elif sys.argv[1:] or a!=json.loads((probe.HERE/'pins.json').read_text()):
        raise ValueError('Rebuild did not match reviewed digests')
    else:
        print('Both assemblies matched all five packs and loader')


if __name__ == '__main__':
    main()
