"""Private immutable loopback server for one verified fixture per port."""
import sys
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial

class Local(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control','public, max-age=3600, immutable')
        super().end_headers()

ThreadingHTTPServer(('127.0.0.1',int(sys.argv[1])),partial(Local,directory=sys.argv[2])).serve_forever()
