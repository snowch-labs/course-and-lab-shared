"""Offline evidence check for the pinned private OpenBSD direct guest. No release mode."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

OFFLINE = '51936617e84c383700e0bd1274ee07a43b099a1db44cbad07e6682bc591b65e7'
SOURCE = '69132ba410db854f4237ced83b5ba0e3f8487fc088f7a28378bbe668409f878a'
V64 = '598bba2e87ab53733704e8b672c33e20f8554c6f38c69767f4359f73cc756a83'
SEA = 'bdb27047346c07451ee03fa172fd7fd8f5918af6e57620d54255d8203ab6b90b'
CONFIG = '28672dabbaa31367b75622efc0f7faae0965818d2aa70ed4bcd58dd1547feb17'
EM = 'licences/emulator/'
BIOS = EM + 'seabios/'
TREE = 'seabios-rel-1.16.2'
TAR = TREE + '.tar.gz'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def digest(archive, name):
    with archive.extractfile(name) as handle:
        return sha(handle)


def data(archive, name):
    with archive.extractfile(name) as handle:
        return handle.read()


def check_site(site, runtime, manifest):
    for name in ('profiles.mjs', 'c-dev.json', 'libv86.mjs', 'v86.wasm', 'seabios.bin', 'vgabios.bin'):
        with (site / name).open('rb') as handle:
            actual = sha(handle)
        require(actual == digest(runtime, 'site/' + name), name)
        if name in ('profiles.mjs', 'c-dev.json'):
            continue
        require(actual == manifest['outputs'][name]['sha256'], name)
        require(actual == json.loads(data(runtime, 'site/c-dev.json'))['files'][name], name)
        print(name, actual)


def inspect_source(source, runtime, manifest):
    for name in source.getnames():
        if ((name.startswith(EM) or name.startswith('licences/incorporated/rust-'))
                and name != BIOS + TAR):
            require(digest(source, name) == digest(runtime, 'site/' + name), name)
    for name, pin in manifest['patches'].items():
        folder = 'sources/' if name == 'zstd.patch' else 'build/platform/machine/v64/patches/'
        require(digest(source, folder + name) == pin, name)
    require(len(manifest['patches']) == 7, 'patch inventory')
    evidence = json.loads(data(source, 'review/wasm-evidence.json'))
    require(evidence['wasm'] == manifest['outputs']['v86.wasm']['sha256'], 'Wasm identity')
    require(evidence['notice'] == digest(source, EM + 'rust/COPYRIGHT-library.html'), 'Rust notice')
    require(digest(source, 'sources/rust-src-1.97.0.tar.xz') ==
            'f2530acd6b4da25a21151e3560d908b31f082edd6968f96d2682c8c2c15c66b7', 'Rust source')
    for name in ('BUILD.txt', 'build/firmware.py', 'recipe/platform/distribution/rc3/wasm.sh',
                 'build/platform/machine/v64/build.sh', EM + 'SoftFloat-NOTICES.txt',
                 EM + 'Zstandard-NOTICES.txt', 'NOTICE.txt'):
        require(source.getmember(name).size > 0, name)
    path = 'review/v64-source.tar'
    require(digest(source, path) == V64, path)
    with source.extractfile(path) as stream, tarfile.open(fileobj=stream, mode='r:') as v64:
        for name in ('src/cpu.js', 'src/rust/lib.rs', 'lib/softfloat/softfloat.c',
                     'lib/zstd/zstd.c', 'src/browser/starter.js', 'Makefile'):
            require(v64.getmember(name).size > 0, name)
        for original, notice in [('LICENSE', 'LICENSE'), ('LICENSE.MIT', 'LICENSE.MIT'),
                                 ('lib/zstd/LICENSE', 'Zstandard-LICENSE')]:
            require(digest(v64, original) == digest(source, EM + notice), original)


def verify_dsdt(rom, header):
    table = bytes(int(h, 16) for h in re.findall(rb'0x([0-9a-f]{2})', header))
    require(len(table) == 4405 and table.startswith(b'DSDT') and sum(table) % 256 == 0,
            'Unexpected DSDT')
    require(rom.find(table) == 90935, 'DSDT bytes absent or moved')


def rebuild(source, site):
    require(digest(source, BIOS + TAR) == SEA, TAR)
    require(digest(source, BIOS + 'seabios.config') == CONFIG, 'configuration')
    with tempfile.TemporaryDirectory() as tmp:
        with source.extractfile(BIOS + TAR) as stream, tarfile.open(fileobj=stream, mode='r:gz') as tar:
            tar.extractall(tmp, filter='data')
        root = Path(tmp) / TREE
        for name in ('COPYING', 'COPYING.LESSER'):
            require((root / name).read_bytes() == data(source, BIOS + name), name)
        (root / '.config').write_bytes(data(source, BIOS + 'seabios.config'))
        (root / '.version').write_text('rel-1.16.2-0-gea1b7a0\n')
        subprocess.run(['make', '-j2', f'PYTHON={sys.executable}', 'EXTRAVERSION=-snowch-labs'], cwd=root, check=True,
                       env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'TZ': 'UTC'})
        for name, output in [('seabios.bin', 'bios.bin'), ('vgabios.bin', 'vgabios.bin')]:
            require((root / 'out' / output).read_bytes() == (site / name).read_bytes(), name)
        verify_dsdt((site / 'seabios.bin').read_bytes(), (root / 'src/fw/acpi-dsdt.hex').read_bytes())
        symbols = subprocess.check_output(['nm', '-S', 'out/rom.o'], cwd=root, text=True)
        for name in ('sha256_block', 'sha512_block'):
            require(any(line.endswith(' t ' + name) for line in symbols.splitlines()), name)
        print('Both ROMs reproduced. Review DSDT and IBM SHA notices before distribution.')


def check(kit, site):
    original = kit / 'complete-offline-release.tar'
    source_path = kit / 'complete-corresponding-source.tar'
    with original.open('rb') as f, source_path.open('rb') as g:
        require(sha(f) == OFFLINE and sha(g) == SOURCE, 'Unexpected rc.3 kit')
        f.seek(0)
        g.seek(0)
        with tarfile.open(fileobj=f, mode='r:') as runtime, tarfile.open(fileobj=g, mode='r:') as source:
            require(digest(runtime, 'sources/' + source_path.name) == SOURCE, 'embedded source')
            manifest = json.loads(data(source, EM + 'manifest.json'))
            check_site(site, runtime, manifest)
            inspect_source(source, runtime, manifest)
            rebuild(source, site)
    print('Evidence only. Distribution remains on hold.')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
