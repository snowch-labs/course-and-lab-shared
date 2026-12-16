"""Private boot test. Use a temporary copy of the locked, staged base profile."""
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'profiles' if (HERE/'profiles').is_dir() else HERE.parent/'profiles'))
import stage


def repack(data, replacement):
    """Replace just bin/busybox in a verified rc.2 newc image."""
    installed = json.loads((HERE/'rebuild.json').read_text())['busybox']['installed']
    pos = 0
    while data[pos:pos+6]==b'070701':
        size = int(data[pos+54:pos+62],16)
        namesize = int(data[pos+94:pos+102],16)
        name = data[pos+110:pos+109+namesize]
        start = (pos+110+namesize+3)&~3
        end = (start+size+3)&~3
        if name==b'bin/busybox':
            if sha256(data[start:start+size]).hexdigest()!=installed:
                raise ValueError('Wrong original BusyBox')
            if not replacement.startswith(b'\x7fELF') or b'private libc replacement' not in replacement:
                raise ValueError('Expected the private relink probe')
            return (data[:pos+54]+f'{len(replacement):08X}'.encode()+data[pos+62:start]
                    +replacement+b'\0'*(-len(replacement)%4)+data[end:])
        pos = end
    raise ValueError('Missing BusyBox')


def run(site,probe):
    stage.verify(site)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        manifest = json.loads((site/'base.json').read_text())
        shutil.copytree(site/'base',root/'base')
        for name,pin in manifest['files'].items():
            if stage.digest(site/name)!=pin:
                raise ValueError(name)
            if name=='boot.cpio':
                (root/name).write_bytes(repack((site/name).read_bytes(),probe.read_bytes()))
                manifest['files'][name] = stage.digest(root/name)
            else:
                shutil.copyfile(site/name,root/name)
        (root/'base.json').write_text(json.dumps(manifest,sort_keys=True))
        old = stage.digest(site/'base.json')
        loader = (site/'profiles.mjs').read_text()
        if loader.count(old)!=1:
            raise ValueError('Expected one base profile pin')
        (root/'profiles.mjs').write_text(loader.replace(old,stage.digest(root/'base.json')))
        (root/'index.html').write_text('<title>Private replacement test</title>')
        handler = partial(SimpleHTTPRequestHandler,directory=directory)
        with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
            thread = Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                subprocess.run(['node',HERE/'boot_replacement.cjs',str(server.server_port)],check=True)
            finally:
                server.shutdown()
                thread.join()


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
