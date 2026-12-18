# SPDX-License-Identifier: MIT
"""Launch the upstream UI or serve only the pinned experimental v64 guest."""
from pathlib import Path
from functools import partial
import sys
import subprocess
from threading import Thread
from http.server import ThreadingHTTPServer

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'debian-startup'))
import bench
sys.path.pop(0)


class CachedHandler(bench.Handler):
    # Disposable loopback origin with fixed content for both visits.
    def end_headers(self):
        if self.path in self.server.files or self.path == '/':
            self.send_header('Cache-Control', 'private, max-age=3600, immutable')
        super().end_headers()


def measure(site, kind, mode):
    if mode not in ('cold','pair','boot','trace','cpu','cachepair'):
        raise ValueError(mode)
    def launch(url):
        subprocess.run(['node',HERE/'measure.cjs',kind,url,mode],check=True,timeout=240)
    if kind=='public':
        if mode in ('trace','cachepair'):
            raise ValueError('Local diagnostic only')
        launch('-')
        return
    if kind not in ('v256','v768'):
        raise ValueError(kind)
    changes = {}
    loader = bench.loader(site,'lean+direct', changes).decode()
    if kind=='v256':
        loader = bench.stage.once(loader,'768 * 1024','256 * 1024')
    if mode=='trace':
        loader = bench.stage.once(loader,'loglevel=5','loglevel=7 debug earlyprintk=serial,ttyS0,115200')
    handler = partial(CachedHandler if mode=='cachepair' else bench.Handler,directory=str(site))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        server.replacements = changes
        server.loader = loader.encode()
        server.files = {'/'+str(f.relative_to(site)) for f in site.rglob('*') if f.is_file()}
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            launch(f'http://127.0.0.1:{server.server_port}/')
        finally:
            server.shutdown()


if __name__ == '__main__':
    measure(Path(sys.argv[1]).resolve(), *sys.argv[2:])
