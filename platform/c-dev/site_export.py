"""Export a reviewed v64 tar to static project sites. No VM or network required."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
from urllib.parse import quote

CHUNK = 256 * 1024
VERSION = '0.1.0-rc.2'
BOOT = ('v64/libv86.mjs', 'v64/v86.wasm', 'v64/seabios.bin', 'v64/vgabios.bin',
        'guest/linux.bin', 'guest/boot.cpio')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def runtime(read, dest):
    dest.mkdir()
    manifest = dict(version=VERSION, chunk=CHUNK, files={})
    for name in BOOT:
        data = read('runtime/' + name)
        key = Path(name).name
        manifest['files'][key] = digest(data)
        (dest / key).write_bytes(data)
    for name in ('base', 'c-dev'):
        data = read('runtime/guest/' + name + '.sqfs')
        parts = []
        (dest / name).mkdir()
        for i in range(0, len(data), CHUNK):
            part = data[i:i + CHUNK]
            (dest / name / f'{len(parts)}.bin').write_bytes(part)
            parts.append(digest(part))
        manifest[name] = dict(size=len(data), parts=parts)
    raw = (json.dumps(manifest, sort_keys=True, separators=(',', ':')) + '\n').encode()
    (dest / 'manifest.json').write_bytes(raw)
    return digest(raw)


def export(archive, expected, output):
    # Trust comes from the separately pinned tar digest, never from the site.
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
            raise ValueError('Unexpected release SHA-256')
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode='r:') as tar:
            def read(name):
                return tar.extractfile(name).read()
            checks = dict(line.split('  ', 1)[::-1] for line in
                          read('SHA256SUMS').decode().splitlines())
            for member in tar.getmembers():
                if not member.isfile() or member.name.startswith('/') or '..' in member.name.split('/'):
                    raise ValueError(member.name)
            names = tar.getnames()
            if len(names) != len(set(names)) or set(names) != set(checks) | {'SHA256SUMS'}:
                raise ValueError('Unexpected archive inventory')
            root = output / ('v64-' + VERSION)
            pin = runtime(read, root)
            (root / 'runtime.mjs').write_bytes(read('build/platform/c-dev/runtime.mjs'))
            page = read('index.html').decode().replace(
                'Use the files below offline', 'Download the files below')
            page = page.replace('</h1>', '</h1>'
                '<p>This product includes software developed by the NetBSD Foundation, Inc. '
                'and its contributors.</p><p><a href="SHA256SUMS">Site checksums</a> · '
                '<a href="archive-SHA256SUMS">Offline archive inventory</a></p>')
            for name in checks:
                if name.startswith('runtime/'):
                    continue
                prefix = ''
                for folder, project in [('licences/sources/', 'base'), ('licences/c-dev/sources/', 'c')]:
                    if name.startswith(folder):
                        prefix = f'../v64-{project}-sources-{VERSION}/'
                        href = quote(name)
                        page = page.replace(f'href="{href}"', f'href="{prefix}{href}"')
                        break
                path = root / prefix / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(name) as src, path.open('xb') as dst:
                    shutil.copyfileobj(src, dst)
            (root / 'index.html').write_text(page.replace('<title>', '<link rel="icon" href="data:,"><title>'))
            (root / 'archive-SHA256SUMS').write_bytes(read('SHA256SUMS'))
    for site in sorted(output.iterdir()):
        (site / '.nojekyll').touch()
        paths = sorted(p for p in site.rglob('*') if p.is_file())
        with (site / 'SHA256SUMS').open('w') as out:
            for path in paths:
                with path.open('rb') as stream:
                    sha = hashlib.file_digest(stream, 'sha256').hexdigest()
                print(sha, path.relative_to(site), sep='  ', file=out)
        size = sum(p.stat().st_size for p in site.rglob('*') if p.is_file())
        if size >= 1_000_000_000:
            raise ValueError('Project exceeds site limit')
        print(site.name, size, 'bytes')
    print('manifest SHA-256', pin)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    if args.destination.exists():
        parser.error('Use a new destination')
    with tempfile.TemporaryDirectory(dir=args.destination.parent) as work:
        stage = Path(work) / 'sites'
        stage.mkdir()
        export(args.archive, args.sha256, stage)
        stage.rename(args.destination)
