# SPDX-License-Identifier: MIT
"""Generate a private, disposable standard-library cache in the verified guest."""
from hashlib import sha256
from pathlib import Path
import io
import re
import tarfile
import os
import sys
import tempfile

from study import CACHE_PIN, HERE, prior, once, loader

COMMAND = """unset PYTHONDONTWRITEBYTECODE && PYTHONHASHSEED=0 PYTHONPYCACHEPREFIX=/tmp/cache python3 -S -c 'import argparse,base64,fcntl,hashlib,json,os,pathlib,re,selectors,shlex,shutil,signal,stat,struct,subprocess,sys,tempfile,time' && cd /tmp/cache && tar cf /mnt/host/modules.tar usr/lib/python3.11 && echo BUNDLE"""


def normalize(data):
    if len(data) > 6000000:
        raise ValueError('Oversized archive')
    entries = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as source:
        for item in source:
            if item.isdir():
                continue
            if (not item.isfile() or item.name in entries or
                    not re.fullmatch(r'usr/lib/python3\.11/(?:[a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+\.cpython-311\.pyc', item.name)):
                raise ValueError('Unexpected cache path or type')
            entries[item.name] = source.extractfile(item).read()
    if not entries:
        raise ValueError('Empty cache')
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode='w', format=tarfile.USTAR_FORMAT) as dest:
        for name, body in sorted(entries.items()):
            member = tarfile.TarInfo(name)
            member.size = len(body)
            dest.addfile(member, io.BytesIO(body))
    return out.getvalue()


def build(out):
    if out.exists() or out.resolve().is_relative_to(HERE.parents[3]):
        raise ValueError('Use a fresh private destination')
    bench = prior['bench']
    bench.loader = loader
    src = (HERE.parent/'followup/trial.cjs').read_text()
    src = once(src, "mark('ping');", r"""
        mark('ping');
        await command("COMMAND", /\nBUNDLE\r?\n/);
        const body = await vm.read_file('/modules.tar');
        if (!body.length || body.length > 6000000) throw Error('Invalid cache size');
        let text = '';
        for (let i=0;i<body.length;i+=8192)
          text += String.fromCharCode(...body.subarray(i, i+8192));
        return {events, stats, archive:btoa(text)};""".replace('COMMAND', COMMAND))
    src = once(src, 'result.ok = true;', """
    fs.writeFileSync(process.env.PRIVATE_FILE, Buffer.from(result.archive,'base64'),
                     {flag:'wx',mode:0o600});
    result.ok = true;""")
    src = once(src, 'console.log(JSON.stringify(result))', 'console.log(JSON.stringify(result.events))')
    with tempfile.TemporaryDirectory() as tmp:
        raw = out.with_name(out.name+'.raw')
        if raw.is_symlink():
            raise ValueError('Refuse alternate raw path')
        os.environ['PRIVATE_FILE'] = str(raw.resolve())
        bench.HERE = Path(tmp)
        (bench.HERE/'trial.cjs').write_text(src)
        bench.bench(Path(os.environ['SITE']).resolve(), 'generate', 'screen')
        data = normalize(raw.read_bytes())
        if sha256(data).hexdigest() != CACHE_PIN:
            raise ValueError('Generated cache differs from the reviewed build')
        with out.open('xb') as dest:
            dest.write(data)
        raw.unlink()


if __name__ == '__main__':
    os.umask(0o077)
    build(Path(sys.argv[1]))
