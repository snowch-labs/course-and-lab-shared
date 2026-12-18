# SPDX-License-Identifier: MIT
"""Save link evidence and notices for the private static executable."""
from pathlib import Path
import re
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / 'musl-boot/minimal'))
from audit import OBJECTS, notice

link = Path('init.map').read_text()
if re.findall(r'^LOAD (.+)$', link, re.M) != OBJECTS:
    raise ValueError('Unexpected link inputs')
headers = Path('init.d').read_text().replace('\\\n', ' ').split()
if (headers[:2] != ['init.o:', str(here / 'init.c')] or not headers[2:]
        or any(not re.fullmatch(r'm/include/[\w/.-]+\.h', h) or '..' in h for h in headers[2:])):
    raise ValueError('Unexpected headers')
if subprocess.check_output(['nm', '-u', 'init.full']).strip():
    raise ValueError('Unresolved symbols')
members = sorted(set(re.findall(r'm/lib/libc\.a\(([^()]+)\)', link)))
Path('members.txt').write_text('\n'.join(members) + '\n')
Path('INIT-NOTICES.txt').write_text(notice(Path.cwd()))
