"""Check the versioned rc.2 site layout over loopback without deploying."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import threading

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / 'rc2-project'))
import publish


if __name__ == '__main__':
    sites = Path(sys.argv[1]).resolve()
    handler = partial(SimpleHTTPRequestHandler, directory=str(sites))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            publish.ORIGIN = f'http://127.0.0.1:{server.server_port}/'
            for project in publish.PINS:
                publish.stage(project, sites)
            subprocess.run(['node', here.parent / 'templates/browser-linux/test.cjs',
                            publish.ORIGIN + publish.RUNTIME + '/terminal/'], check=True, timeout=1500)
        finally:
            server.shutdown()
