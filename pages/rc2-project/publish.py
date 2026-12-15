"""Verify a release export and require matching public sources before deployment."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import shutil
import sys
import time
from urllib.parse import quote
from urllib.request import urlopen

RUNTIME = 'v64-0.1.0-rc.2'
PINS = {
    'v64-base-sources-0.1.0-rc.2': '9039c6ec6abcc76e507cf2f20b8740f42922d1580f67521469784aa9c7a1e1b8',
    'v64-c-sources-0.1.0-rc.2': 'b449c104ca54c87172cce5e3f0e49d12ef3f702aef3606a93bc86c553a7c8051',
    RUNTIME: 'acf3f291d64d04fbec2318419c4705a58c9c51abd79b66fe64ccf428acfd1815',
}
ORIGIN = 'https://snowch-labs.github.io/'


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def check_public(item):
    url, expected = item
    for attempt in range(4):
        try:
            with urlopen(url, timeout=90) as stream:
                if stream.url != url or stream.status != 200 or file_digest(stream, 'sha256').hexdigest() != expected:
                    raise ValueError(f'Invalid response for {url}')
            return
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def verify_public(folder):
    items = [(ORIGIN + folder.name + '/SHA256SUMS', PINS[folder.name])]
    for line in (folder / 'SHA256SUMS').read_text().splitlines():
        expected, name = line.split('  ', 1)
        if name != '.nojekyll':
            items.append((ORIGIN + folder.name + '/' + quote(name), expected))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(check_public, items))
    print('Verified public files', folder.name, len(items))


def stage(project, sites=Path('sites')):
    if project not in PINS:
        raise ValueError(project)
    for name, expected in PINS.items():
        if digest(sites / name / 'SHA256SUMS') != expected:
            raise ValueError('Unexpected export inventory for ' + name)
    if project != RUNTIME:
        return
    for name in PINS:
        if name != RUNTIME:
            verify_public(sites / name)
    lesson = shutil.copytree(sites / 'terminal', sites / RUNTIME / 'terminal')
    # The lesson now lives immediately below the versioned runtime.
    for name in ('index.html', 'lesson.mjs'):
        path = lesson / name
        before = path.read_text()
        if before.count('../' + RUNTIME + '/') != 1:
            raise ValueError('Unexpected relative URL in ' + name)
        path.write_text(before.replace('../' + RUNTIME + '/', '../'))
    files = sorted(lesson.iterdir())
    inventory = ''.join(f'{digest(path)}  {path.name}\n' for path in files)
    if inventory != Path(__file__).with_name('terminal.sha256').read_text():
        raise ValueError('Unexpected terminal output')
    (lesson / 'SHA256SUMS').write_text(inventory)


if __name__ == '__main__':
    stage(sys.argv[1])
