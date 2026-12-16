"""Run the full serial and course tests on the actual versioned website."""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import subprocess
from threading import Thread
from pathlib import Path

from assemble import HERE, GUEST


def exercise(root):
    handler = partial(SimpleHTTPRequestHandler,directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/site/'
            for script in (HERE/'links.cjs',GUEST/'browser.cjs'):
                subprocess.run(['node',script,url],check=True)
        finally:
            server.shutdown()


if __name__=='__main__':
    exercise(Path(sys.argv[1]))
