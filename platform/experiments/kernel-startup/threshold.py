# SPDX-License-Identifier: MIT
"""Modify only the verified scratch copy created by build.sh."""
from hashlib import sha256
from pathlib import Path
import sys

PAGES = 'b6cf0414b77d0bfae70c0357e07989ed5c7e3dea908de528cd176fa7f0121c4f'
SWITCHES = '811ee4c7a95c3628174f7af71f62313da78290884b8b6570e5d793364c119f50'


def insert(path, pin, needle, replacement):
    data = path.read_bytes()
    if path.is_symlink() or sha256(data).hexdigest() != pin or data.count(needle.encode()) != 1:
        raise ValueError('Unexpected source '+path.name)
    path.write_bytes(data.replace(needle.encode(), replacement.encode()))


def apply(root):
    pages = root/'src/rust/x64/pages.rs'
    registry = root/'src/rust/jit_switches.rs'
    insert(pages, PAGES, 'const HOT: u32 = 2000;', '''
// Experimental per-instance instruction threshold, configured before boot.
use core::sync::atomic::{AtomicU32, Ordering};
pub static FIRST_HEAT: AtomicU32 = AtomicU32::new(2000);
''')
    text = pages.read_text()
    if text.count('                HOT\n') != 1:
        raise ValueError('Missing heat site')
    pages.write_text(text.replace('                HOT\n',
                                  '                FIRST_HEAT.load(Ordering::Relaxed)\n'))
    start = 'pub const SWITCHES: &[Switch] = &['
    insert(registry, SWITCHES, start, start+'''
    Switch {
        name: "x64_first_heat",
        default: 2000,
        set: |value| {
            if !(500..=64000).contains(&value) { return false; }
            pages::FIRST_HEAT.store(value, core::sync::atomic::Ordering::Relaxed);
            true
        },
        get: |_| Some(pages::FIRST_HEAT.load(core::sync::atomic::Ordering::Relaxed)),
    },''')


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
