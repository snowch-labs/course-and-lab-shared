"""Run the full serial and course tests on the actual versioned website."""
import sys
import hashlib
from urllib.request import urlopen
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import subprocess
from threading import Thread
from pathlib import Path

from assemble import HERE, GUEST, require, digest


def download(response, url, size, expected):
    require(response.status == 200 and response.geturl() == url, 'Unexpected local delivery route')
    require(int(response.headers['Content-Length']) == size, 'Source size mismatch')
    require(hashlib.file_digest(response, 'sha256').hexdigest() == expected, 'Source digest mismatch')


def exercise(root):
    handler = partial(SimpleHTTPRequestHandler,directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/site/'
            inventory = (root/'SHA256SUMS').read_bytes()
            require(digest(inventory) == (HERE/'output.sha256').read_text().strip(), 'Unreviewed site')
            pins = {line[66:]:line[:64] for line in inventory.decode().splitlines()}
            for profile in ('base','c-dev','complete'):
                name = 'sources/'+profile+'-corresponding-source.tar'
                link = f'http://127.0.0.1:{server.server_port}/'+name
                with urlopen(link, timeout=90) as response:
                    download(response, link, (root/name).stat().st_size, pins[name])
                print('Verified anonymous loopback GET', name, flush=True)
            for script in (HERE/'links.cjs',GUEST/'browser.cjs'):
                subprocess.run(['node',script,url],check=True)
        finally:
            server.shutdown()


if __name__=='__main__':
    exercise(Path(sys.argv[1]))
