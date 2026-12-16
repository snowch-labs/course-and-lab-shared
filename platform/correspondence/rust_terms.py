"""Extract licence files and file-level notices from the pinned Rust 1.97.0 sources."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

PIN = 'f2530acd6b4da25a21151e3560d908b31f082edd6968f96d2682c8c2c15c66b7'
ROOT = 'rust-src-1.97.0/rust-src/lib/rustlib/src/rust/library/'
PREFIX = 'licences/incorporated/rust-'
FILES = {
    'compiler-builtins/LICENSE.txt':'compiler-builtins',
    'compiler-builtins/libm/LICENSE.txt':'libm',
    'stdarch/crates/core_arch/LICENSE-MIT':'core-arch-MIT',
    'stdarch/crates/core_arch/LICENSE-APACHE':'core-arch-Apache',
}
SOURCES = ('compiler-builtins/compiler-builtins/src/', 'compiler-builtins/libm/src/',
           'stdarch/crates/core_arch/src/wasm32/')
COMMENT = re.compile(rb'/\*.*?\*/|(?:^[ \t]*//[^\n]*\n)+',re.M|re.S)
NOTICE = re.compile(rb'copyright|SPDX-License|permission (?:to|is)|licensed under',re.I)


def pins():
    return json.loads(Path(__file__).with_name('rust-terms.json').read_text())


def collect(archive):
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=PIN:
            raise ValueError('Wrong rust-src archive')
    result = {}
    notices = {}
    with tarfile.open(archive,'r:xz') as tar:
        for item in tar:
            if not item.name.startswith(ROOT):
                continue
            name = item.name[len(ROOT):]
            if name not in FILES and not (name.startswith(SOURCES) and name.endswith('.rs')):
                continue
            if not item.isfile() or 'cuda' in name.lower() or '..' in Path(name).parts:
                raise ValueError('Unexpected Rust path')
            data = tar.extractfile(item).read()
            if name in FILES:
                result[PREFIX+FILES[name]+'.txt'] = data
            elif NOTICE.search(data):
                blocks = [part for part in COMMENT.findall(data) if NOTICE.search(part)]
                if len(NOTICE.findall(data))!=len(NOTICE.findall(b'\n'.join(blocks))):
                    raise ValueError('Unmatched notice '+name)
                notices[name] = b'\n'.join(blocks)
    if len(result)!=len(FILES) or not notices:
        raise ValueError('Incomplete Rust terms')
    result[PREFIX+'file-credits.txt'] = b'\n'.join(
        key.encode()+b'\n'+notices[key]+b'\n' for key in sorted(notices))
    return result


if __name__=='__main__':
    print(json.dumps({name:hashlib.sha256(data).hexdigest()
                      for name,data in collect(Path(sys.argv[1])).items()},sort_keys=True,indent=2))
