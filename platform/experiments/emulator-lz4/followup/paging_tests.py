# SPDX-License-Identifier: MIT
"""Run upstream paging unit tests against both verified private source trees."""
from pathlib import Path
import hashlib
import subprocess
import sys
import tempfile

from expand import PIN

EXPANDED = '46d0c936272c059fde638e284aea08374af28d17b22eb0116086c99edaf9a5cf'
STATE = 'c7fd0b9e5ebc3eb0b742a8309250c10c3c5854055ae5d44123b2fbe3c09d5a5a'


def checked(root, name, pin):
    path = root/'src/rust/x64'/name
    data = path.read_bytes()
    if path.is_symlink() or hashlib.sha256(data).hexdigest() != pin:
        raise ValueError('Source drift')
    return data.decode()


for source, pin in zip(sys.argv[1:], (PIN, EXPANDED), strict=True):
    root = Path(source)
    text = checked(root, 'paging.rs', pin)
    state = checked(root, 'state.rs', STATE).splitlines()
    # Include just the address types and canonical predicate referenced by paging.
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        test = 'colliding[TLB_SNAPSHOT_DWORDS] += 256;'
        if text.count(test) != 1:
            raise ValueError('Check collision fixture')
        if pin == EXPANDED:
            text = text.replace(test, 'colliding[TLB_SNAPSHOT_DWORDS] += TLB_CAPACITY as u32;')
        (work/'paging.rs').write_text(text)
        (work/'main.rs').write_text('\n'.join(['mod state {', *state[7:11], *state[85:89],
                                               '}', 'mod paging;']))
        subprocess.run(['rustc', '--edition=2021', '--test', 'main.rs', '-o', 'check'],
                       cwd=work, check=True)
        subprocess.run([work/'check'], cwd=work, check=True)
