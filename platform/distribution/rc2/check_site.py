"""Read back every exported file via HTTP using a trusted local export."""
import argparse
import hashlib
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin
from urllib.request import urlopen

CDEV = Path(__file__).resolve().parents[2] / 'c-dev'
sys.path.insert(0, str(CDEV))
from site_export import VERSION


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.add(dict(attrs)['href'])


def check(folder, origin):
    root = folder / ('v64-' + VERSION)
    index = Links()
    index.feed((root / 'index.html').read_text())
    linked = {urljoin(origin + root.name + '/', href) for href in index.links}
    visited = set()
    for file in folder.rglob('*'):
        if not file.is_file() or file.name == '.nojekyll':
            continue
        url = origin + quote(file.relative_to(folder).as_posix())
        with urlopen(url, timeout=60) as response, file.open('rb') as trusted:
            if (response.status != 200 or response.url != url or
                    hashlib.file_digest(response, 'sha256').digest() !=
                    hashlib.file_digest(trusted, 'sha256').digest()):
                raise ValueError('Unexpected response for ' + url)
        if ('licences' in file.parts or 'build' in file.parts or file.name == 'NOTICE.md') and url not in linked:
            raise ValueError('Missing source or notice link for ' + url)
        visited.add(url)
    if linked - visited:
        raise ValueError(f'Unverified links: {linked - visited}')
    print(len(visited), 'HTTP objects verified,', len(linked), 'index links checked')


class QuietHandler(SimpleHTTPRequestHandler):
    def log_request(self, code='-', size='-'):
        if code != 200:
            super().log_request(code, size)


def local(folder, lesson):
    handler = partial(QuietHandler, directory=str(folder))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f'http://127.0.0.1:{server.server_port}/'
            check(folder, origin)
            pin = '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a'
            subprocess.run(['node', CDEV / 'static-smoke.cjs', origin + 'v64-' + VERSION + '/',
                            pin, *([lesson] if lesson else [])], check=True, timeout=2100)
        finally:
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sites', type=Path)
    parser.add_argument('--local', nargs='?', const='', metavar='LESSON_TAR')
    parser.add_argument('origin', nargs='?', help='Base HTTP(S) URL ending in /')
    args = parser.parse_args()
    if args.local is not None and not args.origin:
        local(args.sites, args.local)
    elif not args.origin or args.local is not None or not args.origin.endswith('/') or not args.origin.startswith(('http://', 'https://')):
        parser.error('Expected a trailing slash and HTTP(S) origin')
    else:
        check(args.sites, args.origin)
