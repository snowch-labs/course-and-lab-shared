# SPDX-License-Identifier: MIT
"""Start a private loopback benchmark using stock verification and fresh guests."""
from functools import partial
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import Thread

import build
import course
import measure
from measure import bench, stage


def loader(site, name, replacements):
    if name == 'control':
        return measure.loader(site,'lz4',replacements)
    if name not in ('gzip','lz4'):
        raise ValueError('Unknown trial')
    root = Path(os.environ['HARDENED'])
    build.verify(root)
    pins = json.loads((build.HERE/'pins.json').read_text())[name]
    # Reuse the validated base, helper archive and manifests of the prior study.
    text = measure.loader(site,name,replacements).decode()
    kernel = course.checked(root/(name+'.bin'),pins['kernel'])
    text = measure.bind(text,replacements,{'linux.bin':(kernel,pins['kernel'])})
    text = stage.once(text,'mitigations=off random.trust_cpu=on',
                      'mitigations=auto random.trust_cpu=off random.trust_bootloader=off')
    return text.encode()


def run(site, name, mode):
    if mode == 'accept':
        stage.verify(site)
        bench.loader = loader
        return bench.bench(site,name,'accept')
    if mode not in ('lesson','extended'):
        raise ValueError('Unknown workload')
    stage.verify(site)
    replacements = {}
    data = loader(site,name,replacements)
    inputs = course.exchange(Path(os.environ['COURSE']))
    token = secrets.token_hex(16)
    prefix = '/'+token+'/'
    replacements.update({prefix+n:b for n,b in inputs.items()})
    handler = partial(bench.Handler,directory=str(site))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        server.replacements = replacements
        server.loader = data
        server.files = {'/'+str(f.relative_to(site)) for f in site.rglob('*') if f.is_file()}
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/'
            subprocess.run(['node',build.HERE/'trial.cjs',url,name,mode],input=token,text=True,
                           timeout=720,check=True)
        finally:
            server.shutdown()


if __name__ == '__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]).resolve(),*sys.argv[2:])
