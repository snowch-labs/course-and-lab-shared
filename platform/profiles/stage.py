"""Prepare a local review tree for Pages. Never upload it automatically."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import sys
import tarfile
import tempfile
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'c-dev'))
import site_export

VERSION = '0.1.0-rc.2'
PIN, ARCHIVE = (HERE.parent / 'distribution/rc2/SHA256SUMS').read_text().split()
SOURCE = f'https://github.com/snowch-labs/course-and-lab-shared/releases/download/v{VERSION}/{ARCHIVE}'
EXTERNAL = ('licences/sources/', 'licences/c-dev/sources/')
LAYERS = {'base': ('base',), 'c-dev': ('base', 'c-dev')}


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def inventory(root):
    paths = sorted(root.rglob('*'))
    if any(p.is_symlink() for p in paths):
        raise ValueError('Unexpected symlink')
    return ''.join(f'{digest(p)}  {p.relative_to(root)}\n' for p in paths
                   if p.is_file() and p != root / 'SHA256SUMS')


def profiles(root, loader):
    # Adapt the pinned MIT loader at build time. Keep the release inputs immutable.
    if site_export.digest(loader) != '12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63':
        raise ValueError('Unexpected rc.2 loader')
    original = b"      hdb: disk(url, 'c-dev', manifest['c-dev'], manifest.chunk, fail),"
    if loader.count(original) != 1:
        raise ValueError('Unexpected disk configuration')
    loader = loader.replace(original, b"      ...(manifest['c-dev'] ? {" + original.strip() + b"} : {}),")
    manifest = root / 'manifest.json'
    if digest(manifest) != '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a':
        raise ValueError('Unexpected rc.2 component hashes')
    data = json.loads(manifest.read_bytes())
    pins = {}
    for name, layers in LAYERS.items():
        profile = {k: data[k] for k in ('version', 'chunk', 'files', *layers)}
        path = root / (name + '.json')
        path.write_text(json.dumps(profile, sort_keys=True, separators=(',', ':')) + '\n')
        pins[name] = digest(path)
    manifest.unlink()
    # The caller imports a reviewed local copy. A remote document cannot select its own pin.
    wrapper = """
const pins = Object.freeze(%s);
export function bootProfile(name, root, onError) {
  if (typeof name !== 'string' || !Object.hasOwn(pins, name)) throw Error('Unknown profile');
  const directory = new URL(root, document.baseURI);
  if (!directory.pathname.endsWith('/')) throw Error('Expected runtime directory');
  return boot(new URL(name + '.json', directory), pins[name], onError);
}
""" % json.dumps(pins, sort_keys=True)
    (root / 'profiles.mjs').write_bytes(loader.replace(b'export async function boot(', b'async function boot(')
                                        + wrapper.encode())
    return pins


def build(archive, root):
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != PIN:
            raise ValueError('Wrong rc.2 archive')
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode='r:') as tar:
            def read(name):
                return tar.extractfile(name).read()
            checks = read('SHA256SUMS')
            files = {name: sha for sha, name in (line.split('  ', 1)
                     for line in checks.decode().splitlines())}
            if (len(files) != len(checks.splitlines()) or len(tar.getnames()) != len(files) + 1
                    or set(tar.getnames()) != set(files) | {'SHA256SUMS'}):
                raise ValueError('Incomplete release')
            site_export.runtime(read, root)
            links = []
            for name, sha in sorted(files.items()):
                member = tar.getmember(name)
                if not member.isfile() or name.startswith('/') or '..' in Path(name).parts:
                    raise ValueError(name)
                with tar.extractfile(member) as src:
                    if hashlib.file_digest(src, 'sha256').hexdigest() != sha:
                        raise ValueError('Release inventory mismatch ' + name)
                if name.startswith(('runtime/', *EXTERNAL)) or name == 'index.html':
                    continue
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(read(name))
                links.append(f'<li><a href="{quote(name)}">{html.escape(name)}</a></li>')
            pins = profiles(root, read('build/platform/c-dev/runtime.mjs'))
    (root / 'archive-SHA256SUMS').write_bytes(checks)
    (root / 'index.html').write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Browser Linux licences and source</title>
<h1>Browser Linux {VERSION} · base and C development</h1>
<p>Review only. The original NOTICE describes the separate rc.2 export.</p>
<p>This product includes software developed by the NetBSD Foundation, Inc. and its contributors.</p>
<p><a href="{SOURCE}">Original rc.2 archive with binaries and partial source
(1.41 GB tar, free without login)</a>. Historical static dependencies are missing. Do not redistribute. Open index.html after extraction.
Verify SHA-256 <code>{PIN}</code>.</p>
<p><a href="archive-SHA256SUMS">Archive inventory</a> · <a href="SHA256SUMS">Site checksums</a></p>
<p>The MIT loader was adapted for optional disk selection. See build/LICENSE.</p>
<h2>Notices and build materials</h2><ul>
""" + '\n'.join(links) + '\n</ul></html>\n')
    (root / 'SHA256SUMS').write_text(inventory(root))
    return dict(archive=PIN, manifests=pins, loader=digest(root / 'profiles.mjs'),
                inventory=digest(root / 'SHA256SUMS'))


def verify(root):
    lock = json.loads((HERE / 'rc2.lock.json').read_text())
    if (lock['archive'] != PIN or digest(root / 'SHA256SUMS') != lock['inventory']
            or inventory(root) != (root / 'SHA256SUMS').read_text()
            or digest(root / 'profiles.mjs') != lock['loader']
            or {k: digest(root / (k + '.json')) for k in LAYERS} != lock['manifests']):
        raise ValueError('Profile inventory mismatch')
    size = sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
    if size >= 1_000_000_000:
        raise ValueError('Runtime exceeds Pages budget')
    print(size, 'bytes', lock['inventory'])


def stage(archive, destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError('Choose a new directory')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        root = Path(tmp) / VERSION
        build(archive, root)
        verify(root)
        root.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    stage(args.archive, args.destination)
