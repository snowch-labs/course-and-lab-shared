"""Exercise the exact Pages layout twice without uploading or deploying files."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
from urllib.parse import unquote

from stage import HERE, PIN, SOURCE, VERSION, stage, verify


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(root):
    base = json.loads((root / 'base.json').read_text())
    dev = json.loads((root / 'c-dev.json').read_text())
    assert 'c-dev' not in base and 'c-dev' in dev
    assert base == {k: v for k, v in dev.items() if k != 'c-dev'}
    index = (root / 'index.html').read_text()
    assert PIN in index and 'NetBSD Foundation' in index
    links = re.findall(r'href="([^"]+)"', index)
    assert 'partial source' in index and 'Do not redistribute' in index
    subprocess.run([sys.executable,'-B',HERE.parent/'correspondence/reconcile.py',root],check=True)
    assert SOURCE in links
    for link in links:
        if link != SOURCE:
            assert (root / unquote(link)).is_file(), link
    for path in ('NOTICE.md', 'licences/package-inventory.csv', 'licences/c-dev/packages.csv',
                 'licences/sources.json', 'build/LICENSE', 'archive-SHA256SUMS'):
        assert path in links, path
    for name in ('NOTICE.md', 'base/0.bin', 'c-dev.json', 'licences/sources.json', 'index.html'):
        path = root / name
        original = path.read_bytes()
        path.unlink()
        try:
            verify(root)
        except (ValueError, FileNotFoundError):
            pass
        else:
            raise AssertionError('Accepted missing ' + name)
        finally:
            path.write_bytes(original)
    verify(root)


def main(archive):
    with tempfile.TemporaryDirectory() as tmp:
        web = Path(tmp) / 'web'
        root = web / 'course-and-lab-shared/runtime' / VERSION
        root.parent.mkdir(parents=True)
        wrong = Path(tmp) / 'wrong.tar'
        wrong.write_bytes(b'wrong')
        try:
            stage(wrong, root)
        except ValueError as exc:
            assert 'Wrong rc.2 archive' in str(exc)
        else:
            raise AssertionError('Unverified archive accepted')
        stage(archive, root)
        second = Path(tmp) / 'second'
        stage(archive, second)
        assert (root / 'SHA256SUMS').read_bytes() == (second / 'SHA256SUMS').read_bytes()
        check(root)
        handler = partial(Quiet, directory=str(web))
        with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = f'http://127.0.0.1:{server.server_port}/{root.relative_to(web)}/'
            try:
                subprocess.run(['node', HERE / 'browser.cjs', url], check=True, timeout=1300)
            finally:
                server.shutdown()
        verify(root)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
