"""Recreate the combined offline release using the named source checkout."""
# Copyright 2026 Christopher Snow. Distributed under build/LICENSE (MIT).
import hashlib
from html import escape
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

ROOT = Path.cwd()
DIST = ROOT / 'platform/distribution'
CDEV = ROOT / 'platform/c-dev'
sys.path.insert(0, str(CDEV))
import layer
import bundle

REVISION = 'c078e4ed06b0e339dbe14540a4de90c58d652828'


def combine(base, c, notice, output):
    layer.require(subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
                  == REVISION, 'Use the release checkout')
    subprocess.run(['git', 'diff', '--exit-code', '--quiet', REVISION, '--', 'platform/distribution',
                    'platform/c-dev', 'LICENSE'], check=True)
    layer.verify(c)
    pins = bundle.pins()
    files = {name: layer.checked(base / name, sha) for name, sha in pins.items()
             if name not in ('NOTICE.md', 'index.html')}
    files['NOTICE.md'] = notice
    files['build/assemble.py'] = Path(__file__)
    for name in ['layer.py', 'audit_indices.py', 'debian.lock.json']:
        files['build/platform/c-dev/' + name] = CDEV / name
    # Preserve the relative import paths expected by the C layer builder.
    for name in ['bundle.py', 'firmware.py', 'review.sha256', 'build/platform/guest/build.py',
                 'build/platform/guest/resolve.py', 'build/platform/guest/packages.amd64.lock.json']:
        files['build/platform/distribution/' + name] = DIST / name
    for path in c.rglob('*'):
        if path.is_file():
            name = path.relative_to(c).as_posix()
            prefix = 'runtime/guest/' if name == 'c-dev.sqfs' else 'licences/c-dev/'
            files[prefix + name] = path
    # The base index already enumerates the build and base licence directories.
    page = bundle.index(files).decode().replace('Private review only. Publication is on hold.',
            'Browser Linux v64 with C development tools, v0.1.0-rc.1.')
    section = ['<h2>C development tools, copyright records and sources</h2><ul>']
    for name in sorted(files):
        if name.startswith('licences/c-dev/'):
            section.append(f'<li><a href="{quote(name)}">{escape(name[15:])}</a></li>')
    section.append('</ul>')
    files['index.html'] = page.replace('</html>', '\n'.join(section) + '</html>').encode()
    expected = {name: (hashlib.sha256(src).hexdigest() if isinstance(src, bytes)
                       else layer.build.sha256(src)) for name, src in files.items()}
    bundle.pack(files, expected, output)
    print(len(expected), 'verified entries', layer.build.sha256(output))


if __name__ == '__main__':
    root, component, out = map(Path, sys.argv[1:])
    combine(root, component, root / 'NOTICE.md', out)
