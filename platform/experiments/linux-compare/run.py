"""Local benchmark on loopback or the public reference. Never upload a trial."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread

import stage

DEBIAN_256 = '359673673ecb0207b50d46a3c7940b42f2d6052263cf58513866a347711d1ce8'


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_head(self):
        if self.path == '/profiles.mjs' and self.server.loader is not None:
            data = self.server.loader
            self.send_response(200)
            self.send_header('Content-type', 'text/javascript')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            return io.BytesIO(data)
        if self.path != '/' and self.path not in self.server.files:
            return self.send_error(404)
        return super().send_head()


def validate(root, kind, ram):
    if kind == 'debian':
        stage.verify(root)
        if ram == '256':
            # Only this sensitivity probe changes the production RAM setting.
            text = (root/'profiles.mjs').read_text()
            loader = stage.once(text, '768 * 1024', '256 * 1024').encode()
            if stage.sha(loader) != DEBIAN_256:
                raise ValueError('Unexpected RAM probe loader')
            return loader
        if ram != '768':
            raise ValueError('Unexpected RAM')
    else:
        stage.verify_trial(root, kind, ram)
    return None


def run(root, kind, ram):
    script = stage.HERE/'trial.cjs'
    if kind == 'jslinux':
        if ram != '256':
            raise ValueError('Unexpected RAM')
        subprocess.run(['node', script, kind, '-', ram], check=True)
        return
    loader = validate(root, kind, ram)
    handler = partial(Handler, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        server.loader = loader
        server.files = {'/' + str(f.relative_to(root)) for f in root.rglob('*') if f.is_file()}
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/'
            subprocess.run(['node', script, kind, url, ram], check=True)
        finally:
            server.shutdown()


if __name__ == '__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3])
