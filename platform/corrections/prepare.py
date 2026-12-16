"""Verify and assemble one historical source-only correction. No upload path."""
from pathlib import Path
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.cwd() / 'platform/distribution/rc3'))
from assemble import SOURCE, digest, encode, pack, require, sums
import recipe

NAME = 'v64-0.1.0-rc.2-sources.1.tar'
RC1 = '40fe76f87d94506999a87a8f0d0e582fa6764f91bb2c2e29b957001e3483fc4f'
RC2 = 'd4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a'
LEDGERS = ('7406ec719e310aef08cab1ceb77fca25fc38f23c9570b3a1c16f1d9763ce2105',
           'bc1983bc5f12e5193830db07f0377e16b76c280b97e1553eb407cc00d040ade6')
SHARED = ('runtime/guest/boot.cpio', 'runtime/guest/base.sqfs', 'runtime/guest/gpu-infra.sqfs')


def ledger(raw, pin):
    require(digest(raw) == pin, 'Historical inventory mismatch')
    entries = {}
    for line in raw.decode().splitlines():
        sha, name = line.split('  ', 1)
        require(re.fullmatch('[0-9a-f]{64}', sha) and name not in entries, name)
        entries[name] = sha
    return entries


def source_path(name):
    path = Path(name)
    require(not path.is_absolute() and '..' not in path.parts and path.as_posix() == name
            and (name.startswith(('licences/', 'build/', 'review/')) or name == 'NOTICE.md')
            and path.suffix.lower() not in {'.bin','.deb','.wasm','.rom','.sqfs','.cpio','.elf','.exe'},
            'Unexpected source path '+name)


def shared(old, new):
    for name in SHARED:
        require(old[name] == new[name], 'Different affected image '+name)


def overlay(old, entries, directory):
    # Preserve the seven different rc.1 source/metadata files. Everything
    # else in the original source inventory must match at the original path.
    lock = (directory/'debian.lock.json').read_bytes()
    csv = b''.join(line for line in entries['licences/c-dev/packages.csv'].splitlines(True)
                   if not line.startswith((b'pkgconf,', b'pkgconf-bin,', b'libpkgconf3,')))
    prefix = 'licences/c-dev/'
    checks = {k[len(prefix):]:v for k,v in old.items() if k.startswith(prefix)
              and k != prefix+'SHA256SUMS'}
    checks['c-dev.sqfs'] = old['runtime/guest/c-dev.sqfs']
    changed = {
        'NOTICE.md': (directory/'NOTICE.md').read_bytes(),
        'build/assemble.py': (directory/'assemble.py').read_bytes(),
        'build/platform/c-dev/layer.py': (directory/'layer.py').read_bytes(),
        'build/platform/c-dev/debian.lock.json': lock,
        prefix+'debian.lock.json': lock, prefix+'packages.csv': csv,
        prefix+'SHA256SUMS': ''.join(f'{v}  {k}\n' for k,v in sorted(checks.items())).encode(),
    }
    for name,data in changed.items():
        require(digest(data) == old[name], 'Wrong rc.1 overlay '+name)
    return changed


def match(entries, pins):
    for name,sha in pins.items():
        if name.startswith('runtime/') or name == 'index.html':
            continue
        source_path(name)
        require(name in entries and digest(entries[name]) == sha, 'Missing original '+name)


def assemble(history, historical, original, dest):
    source = history/'assets/complete-corresponding-source.tar'
    rust = history/'rust-src-1.97.0.tar.xz'
    require(digest(original) == RC2 and digest(source) == SOURCE, 'Unexpected source or runtime input')
    require(digest(rust) == 'f2530acd6b4da25a21151e3560d908b31f082edd6968f96d2682c8c2c15c66b7',
            'Wrong Rust source')
    first = (HERE/'rc1.sha256').read_bytes()
    with tarfile.open(original, 'r:') as archive:
        second = archive.extractfile('SHA256SUMS').read()
    old, new = ledger(first, LEDGERS[0]), ledger(second, LEDGERS[1])
    shared(old, new)
    entries = {}
    with tarfile.open(source, 'r:') as archive:
        for item in archive:
            if item.name == 'SHA256SUMS':
                continue
            source_path(item.name)
            require(item.name not in entries and (item.isfile() or item.islnk()), item.name)
            entries[item.name] = archive.extractfile(item).read()
        require(sums(entries) == archive.extractfile('SHA256SUMS').read(), 'Source inventory mismatch')
    match(entries, new)
    delta = overlay(old, entries, historical)
    match(entries | delta, old)
    entries.update({'rc1/'+name:data for name,data in delta.items()})
    entries.update({'original/rc1.sha256':first, 'original/rc2.sha256':second,
                    'original/archives.json':encode({'rc.1':RC1, 'rc.2':RC2}),
                    'sources/rust-src-1.97.0.tar.xz':rust, 'READ-ME.txt':HERE/'READ-ME.txt'})
    # Include the verified reconstruction scripts, never the withdrawn guest.
    for name,path in {**recipe.inputs(), recipe.PIN:recipe.ROOT/recipe.PIN}.items():
        entries['recipe/'+name] = path
    for name in ('prepare.py','verify.sh','test_prepare.py','rc1.sha256','READ-ME.txt'):
        entries['recipe/platform/corrections/'+name] = HERE/name
    pack(dest, entries)


def check(root):
    require({p.name for p in root.iterdir()} == {NAME,'SHA256SUMS'}, 'Unexpected correction asset')
    for path in root.iterdir():
        require(path.is_file() and not path.is_symlink(), 'Unsafe correction asset')
    expected = (HERE/'expected.sha256').read_bytes()
    require(expected == (root/'SHA256SUMS').read_bytes() == sums({NAME:root/NAME}),
            'Unreviewed correction')


def verify(history, historical, original, root):
    root.mkdir(mode=0o700)
    for n in (1, 2):
        path = root/NAME
        assemble(history, historical, original, path)
        (root/'SHA256SUMS').write_bytes(sums({NAME:path}))
        check(root)
        if n == 1:
            path.unlink()
    print('Verified two source-only correction assemblies. Publication disabled.')


if __name__ == '__main__':
    verify(*map(Path, sys.argv[1:]))
