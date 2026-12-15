"""Private Debian amd64 C development disk for the reviewed v64 base."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIST = HERE.parent / 'distribution'
GUEST = DIST / 'build/platform/guest'
sys.path.insert(0, str(GUEST))
sys.path.insert(0, str(DIST))
import bundle
import build

BASE = json.loads((GUEST / 'packages.amd64.lock.json').read_text())


def keep(name):
    # Match accelerator tokens, without treating libicudata as a CUDA file.
    if re.search(r'(^|[^a-z])cuda|nvidia|nvptx', name, re.I):
        return False
    return (name.startswith(('usr/include/', 'usr/share/gdb/', 'usr/share/gcc/'))
            or build.keep(name))


def unpack(deb, image):
    # Stream package data without executing packaging scripts or writing
    # guest symlinks to the host. Skip accelerator headers by path.
    with subprocess.Popen(['dpkg-deb', '--fsys-tarfile', deb], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode='r|') as archive:
            for entry in archive:
                name = entry.name.removeprefix('./').rstrip('/')
                if not name or name == '.' or not keep(name):
                    continue
                if name.startswith('/') or '..' in name.split('/'):
                    raise ValueError(name)
                mode = entry.mode & 0o777
                if entry.isfile():
                    with archive.extractfile(entry) as stream:
                        item = ('f', mode, stream.read())
                elif entry.issym():
                    item = ('l', 0o777, entry.linkname)
                elif entry.islnk():
                    item = image[entry.linkname.removeprefix('./')]
                elif entry.isdir():
                    item = ('d', mode, b'')
                else:
                    raise ValueError(name)
                if name in image and image[name] != item and not entry.isdir():
                    raise ValueError(f'Package collision at {name}')
                image[name] = item
        proc.stdout.read()
        if proc.wait():
            raise ValueError(f'Extraction failed for {deb}')


def assemble(packages, cache):
    image = {}
    for pkg in packages:
        if pkg['name'] == 'libc6':
            # GDB needs iconv's UTF-32 module, omitted by the base's space policy.
            prefix = 'usr/lib/x86_64-linux-gnu/gconv/'
            wanted = {prefix + 'UTF-32.so', prefix + 'gconv-modules'}
            for path, kind, mode, content in build.read_deb(cache / pkg['sha256']):
                if path in wanted:
                    image[path] = (kind, mode, content)
            require(wanted <= image.keys(), 'Missing GDB character conversion files')
        else:
            unpack(cache / pkg['sha256'], image)
    for name, target in [('usr/bin/cc', 'gcc'), ('usr/bin/clang', 'clang-14')]:
        image[name] = ('l', 0o777, target)
    image['etc/lab/layer.d/01-c-dev'] = ('f', 0o644, b'c-dev\n')
    for path in list(image):
        build.add_parents(image, path)
    return image


INVENTORY_SHA = '80a6b105f9cce26ba2a31f67804b99ccbdabab75da1a39bb231aa1286120f6c5'
LOCK = HERE / 'debian.lock.json'
LOCK_SHA = 'f8efc15da9250ef29185e33e1bbc7928bcd32cada5c3c33bb67f3983288a7ed9'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(data):
    packages, sources = data['packages'], data['sources']
    base = {p['name']: p for layer in BASE['layers'] if layer['name'] == 'base'
            for p in layer['packages']}
    names = set()
    wanted = set()
    for p in packages:
        name = p['name']
        require(re.fullmatch('[a-z0-9.+-]+', name) and name not in names, name)
        if name in base:
            require(name == 'libc6' and p['sha256'] == base[name]['sha256'], 'Base overlap: ' + name)
        require(re.fullmatch('[0-9a-f]{64}', p['copyright']), name)
        names.add(name)
        wanted.add((p['source'], p['source_version']))
    require({'libc6', 'gcc', 'clang-14', 'gdb', 'make', 'libc6-dev', 'binutils',
             'pkgconf', 'pkgconf-bin', 'libpkgconf3'} <= names,
            'Missing C toolchain packages')
    for p in packages + sources:
        path = p['path']
        require(p['suite'] in data['indices'] and path.startswith('pool/')
                and '..' not in path.split('/') and p['size'] > 0
                and re.fullmatch('[0-9a-f]{64}', p['sha256']), path)
    files = [Path(p['path']).name for p in sources]
    require(len(set(files)) == len(files), 'Duplicate source part')
    groups = {}
    for part in sources:
        groups.setdefault((part['source'], part['version']), []).append(part)
    require(groups.keys() == wanted, 'Source coverage mismatch')
    for key, parts in groups.items():
        require(len(parts) > 1 and sum(p['path'].endswith('.dsc') for p in parts) == 1,
                f'Missing source descriptor or archive for {key}')
    return groups


def check_descriptor(folder, key, parts):
    files = {Path(p['path']).name: (p['sha256'], str(p['size'])) for p in parts}
    descriptor = next(name for name in files if name.endswith('.dsc'))
    del files[descriptor]
    text = (folder / descriptor).read_text()
    for field, value in zip(('Source', 'Version'), key):
        require(f'{field}: {value}' in text.splitlines(), f'{descriptor}: {field}')
    rows = re.findall(r'^ ([a-f0-9]{64}) +(\d+) +(\S+)$', text, re.M)
    require({name: (sha, size) for sha, size, name in rows} == files, descriptor)
    return descriptor


def checked(path, expected):
    require(path.is_file() and not path.is_symlink() and build.sha256(path) == expected,
            f'Unverified input {path}')
    return path


def prepare(data, runtime, cache, offline, output):
    groups = validate(data)
    pins = bundle.pins()
    for name in ('base.sqfs', 'linux.bin', 'boot.cpio'):
        path = 'runtime/guest/' + name
        checked(runtime / path, pins[path])
    fetch = build.Fetcher(cache, offline)
    for pkg in data['packages'] + data['sources']:
        file = fetch.get(build.package_urls(BASE, pkg), pkg['sha256'])
        require(file.stat().st_size == pkg['size'] and not file.is_symlink(), pkg['path'])

    sources = output / 'sources'
    notices = output / 'notices'
    sources.mkdir()
    notices.mkdir()
    for part in data['sources']:
        shutil.copyfile(cache / part['sha256'], sources / Path(part['path']).name)
    descriptors = {key: check_descriptor(sources, key, parts) for key, parts in groups.items()}
    for path, expected in pins.items():
        if path.startswith('licences/common-licenses/'):
            dest = output / path.removeprefix('licences/')
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(checked(runtime / path, expected), dest)

    image = assemble(data['packages'], cache)
    with (output / 'packages.csv').open('w', newline='') as stream:
        rows = csv.writer(stream)
        rows.writerow(['Package', 'Version', 'Binary SHA256', 'Notice', 'Notice SHA256', 'Source descriptor'])
        for p in data['packages']:
            name = p['name']
            doc = f'usr/share/doc/{name}'
            if name == 'libc6':
                src = 'licences/notices/libc6'
                payload = checked(runtime / src, pins[src]).read_bytes()
            elif image.get(doc, (None,))[0] == 'l' and image[doc][2] == 'gcc-12-base':
                # These GCC packages share the copyright file on the base disk.
                src = 'licences/notices/gcc-12-base'
                payload = checked(runtime / src, pins[src]).read_bytes()
            else:
                entry = build.resolve([image], doc + '/copyright')
                require(entry and entry[0] == 'f', f'Missing notice for {name}')
                payload = entry[2]
            require(payload and hashlib.sha256(payload).hexdigest() == p['copyright'],
                    f'Notice changed for {name}')
            (notices / name).write_bytes(payload)
            descriptor = descriptors[p['source'], p['source_version']]
            rows.writerow([name, p['version'], p['sha256'], 'notices/' + name, p['copyright'],
                           'sources/' + descriptor])
    for name in ('gcc', 'cc', 'clang', 'gdb', 'make', 'as', 'ld', 'ar', 'nano', 'python3', 'pkg-config', 'pkgconf'):
        require(any(build.resolve([image], d + name) for d in ('usr/bin/', 'bin/')), f'Missing {name}')
    for name in ('stdio.h', 'pthread.h', 'sys/socket.h'):
        require(build.resolve([image], 'usr/include/' + name) or
                build.resolve([image], 'usr/include/x86_64-linux-gnu/' + name), name)
    build.write_squashfs(image, output / 'c-dev.sqfs', 'lz4')
    shutil.copyfile(LOCK, output / LOCK.name)
    files = {str(p.relative_to(output)): build.sha256(p) for p in output.rglob('*') if p.is_file()}
    (output / 'SHA256SUMS').write_bytes(bundle.checksums(files))
    verify(output)


def verify(directory):
    manifest = checked(directory / 'SHA256SUMS', INVENTORY_SHA)
    expected = {name: digest for digest, name in
                (line.split('  ', 1) for line in manifest.read_text().splitlines())}
    actual = {str(p.relative_to(directory)) for p in directory.rglob('*')
              if p.is_symlink() or not p.is_dir()}
    require(actual == set(expected) | {'SHA256SUMS'}, 'Unexpected layer inventory')
    for name, digest in expected.items():
        checked(directory / name, digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path, required=True, help='verified, extracted offline v64 bundle')
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    out = args.output.resolve()
    cache = args.cache.resolve()
    if (out.exists() or args.output.is_symlink() or cache.is_relative_to(out)
            or any(p.is_relative_to(bundle.REPO) for p in (cache, out))):
        parser.error('Use a new output and keep the cache and output outside the repository')
    data = json.loads(checked(LOCK, LOCK_SHA).read_bytes())
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp) / 'c-dev'
        folder.mkdir()
        prepare(data, args.runtime.resolve(), cache, args.offline, folder)
        folder.rename(out)
    print(f'Private disk {out} SHA256 {build.sha256(out / "c-dev.sqfs")}')


if __name__ == '__main__':
    main()
