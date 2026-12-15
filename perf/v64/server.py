import http.server
import sys

class Static(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'public,max-age=86400,immutable')
        super().end_headers()

    def log_message(self, *args):
        pass

http.server.test(HandlerClass=Static, ServerClass=http.server.ThreadingHTTPServer,
                 bind='127.0.0.1', port=int(sys.argv[1]))
