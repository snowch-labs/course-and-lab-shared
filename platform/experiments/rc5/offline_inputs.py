# SPDX-License-Identifier: MIT
"""Reconstruct private build inputs from a pinned public archive without extracting it."""
import hashlib
import os
from pathlib import Path
import sys
import tarfile

from prepare_trial import components, HERE
import chapters

sys.path.insert(0, str(HERE.parents[2] / 'pages'))
from rc4 import BUNDLE, FILES


def stage(bundle, course, output):
    if any(output.is_relative_to(root) for root in (HERE.parents[2], course)):
        raise ValueError('Use fresh private scratch outside both repositories')
    size, pin = FILES[BUNDLE]
    with bundle.open('rb') as source:
        if os.fstat(source.fileno()).st_size != size or hashlib.file_digest(source, 'sha256').hexdigest() != pin:
            raise ValueError('Unexpected offline archive')
        source.seek(0)
        with tarfile.open(fileobj=source, mode='r:') as tar:
            web = {entry.name[5:]: tar.extractfile(entry).read() for entry in tar
                   if (entry.isfile() or entry.islnk()) and entry.name.startswith('site/')}
    output.mkdir(mode=0o700)
    chapters.build(course, output / 'exchange')
    terms = web['terms.sha256'].decode().splitlines()
    for name in ['LICENSE', 'NOTICE.txt', 'INIT-NOTICES.txt', 'SETUP-NOTICES.txt',
                 'terms.sha256', *(line.split('  ', 1)[1] for line in terms)]:
        if '/' == name[0] or '..' in name.split('/'):
            raise ValueError('Unsafe notice path')
        path = output / 'terms' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(web[name])
    for name, data in components(web):
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


if __name__ == '__main__':
    os.umask(0o077)
    stage(*(Path(arg).resolve() for arg in sys.argv[1:]))
