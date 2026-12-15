"""Stage an isolated local lesson and the complete rc.2 distribution."""
import argparse
import hashlib
import http.server
from functools import partial
from pathlib import Path
import shutil
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[2]
LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'platform/distribution'))
from source_check import screen

PIN, ARCHIVE = (ROOT / 'platform/distribution/rc2/SHA256SUMS').read_text().split()
RUNTIME = 'v64-0.1.0-rc.2'


def verify(site):
    if site.is_symlink():
        raise ValueError('Unexpected site link')
    names = sorted(str(p.relative_to(site)) for p in site.rglob('*')
                   if p.is_symlink() or not p.is_dir())
    screen(site, names)
    inventory = ''
    for name in names:
        data = (site / name).read_bytes()
        data.decode('utf-8')
        inventory += f'{hashlib.sha256(data).hexdigest()}  {name}\n'
    if inventory != (LAB / 'SITE.sha256').read_text():
        raise ValueError('Review lesson files and licence inventory')
    if (site / 'LICENSE').read_bytes() != (ROOT / 'LICENSE').read_bytes():
        raise ValueError('Incorrect MIT notice')


def prepare(archive, sites):
    verify(LAB / 'site')
    subprocess.run([sys.executable, ROOT / 'platform/c-dev/site_export.py',
                    archive, PIN, sites], check=True)
    runtime = sites / RUNTIME
    for name, digest in {
        'runtime.mjs': '12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63',
        'manifest.json': '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a',
    }.items():
        if hashlib.sha256((runtime / name).read_bytes()).hexdigest() != digest:
            raise ValueError('Wrong ' + name)
    for tree in sites.iterdir():
        subprocess.run(['sha256sum', '--quiet', '--check', 'SHA256SUMS'], cwd=tree, check=True)
    lesson = shutil.copytree(LAB / 'site', sites / 'terminal')
    verify(lesson)
    shutil.copyfile(runtime / 'runtime.mjs', lesson / 'runtime.mjs')


def test(sites):
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(sites))
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run(['node', LAB / 'test.cjs',
                            f'http://127.0.0.1:{server.server_port}/terminal/'],
                           check=True, timeout=1500)
        finally:
            server.shutdown()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help=ARCHIVE)
    parser.add_argument('sites', type=Path, help='New output directory')
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()
    prepare(args.archive, args.sites)
    if args.test:
        test(args.sites)
