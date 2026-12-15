"""Reconstruct the reviewed files from upstream on a clean hosted runner."""
import concurrent.futures
import gzip
import hashlib
import json
import lzma
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.cwd() / 'platform/c-dev'))
from layer import BASE, LOCK, LOCK_SHA, build, bundle, checked, require, check_descriptor, validate
from resolve import parse_packages
import audit_indices
import release


def check_base_indices(index, packages, sources):
    # audit_indices has already authenticated these same six files with sqv.
    for suite in ('bookworm', 'bookworm-security'):
        binaries = {p['path']: p for p in packages if p['suite'] == suite}
        records = {(name, p['path']): p for name, group in sources.items()
                   for p in group if p['suite'] == suite}
        def paragraphs(file):
            return parse_packages(lzma.decompress((index / f'{suite}.{file}.xz').read_bytes()).decode(), suite)
        for item in paragraphs('Packages'):
            p = binaries.pop(item.get('Filename'), None)
            if not p:
                continue
            src, _, version = item.get('Source', item['Package']).partition(' ')
            require((item['Package'], item['Version'], src, version.strip('()') or item['Version'],
                     int(item['Size']), item['SHA256']) ==
                    tuple(p[k] for k in ('name','version','source','source_version','size','sha256')), p['path'])
        for item in paragraphs('Sources'):
            key = item['Package'] + ' ' + item['Version']
            if key not in sources or sources[key][0]['suite'] != suite:
                continue
            for line in item['Checksums-Sha256'].splitlines():
                if line:
                    sha, size, name = line.split()
                    p = records.pop((key, item['Directory'] + '/' + name))
                    require((sha, int(size)) == (p['sha256'], p['size']), name)
        require(not binaries and not records, 'Unmatched Debian inputs ' + suite)


def prepare(work):
    pins = bundle.pins()
    lock = json.loads(checked(LOCK, LOCK_SHA).read_bytes())
    validate(lock)
    sources = json.loads(checked(HERE / 'sources.json', pins['licences/sources.json']).read_bytes())
    review, index = work/'review', work/'index'
    review.mkdir()
    index.mkdir()
    fetch = build.Fetcher(work/'cache', False)

    def put(name, data):
        require(hashlib.sha256(data).hexdigest() == pins['licences/' + name], name)
        path = review/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    for suite, files in lock['indices'].items():
        for name, sha in files.items():
            path = {'Packages.xz':'main/binary-amd64/Packages.xz',
                    'Sources.xz':'main/source/Sources.xz','InRelease':'InRelease'}[name]
            urls = [BASE[k][suite] + '/dists/' + suite + '/' + path for k in ('snapshots','mirrors')]
            shutil.copyfile(fetch.get(urls, sha), index/f'{suite}.{name}')
    audit_indices.audit(index, '/usr/share/keyrings/debian-archive-keyring.pgp')
    packages = {p['name']: p for group in BASE['layers'] for p in group['packages']}
    packages[BASE['kernel']['name']] = BASE['kernel']
    check_base_indices(index, packages.values(), sources)
    parts = [p for group in sources.values() for p in group]
    all_files = list(packages.values()) + parts + lock['packages'] + lock['sources']

    def download(p):
        path = fetch.get(build.package_urls(BASE, p), p['sha256'])
        require(path.stat().st_size == p['size'], p['path'])
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(download, {p['sha256']: p for p in all_files}.values()))

    (work/"guest").mkdir()
    for p in packages.values():
        digest = p["sha256"]
        (work/"guest"/digest).hardlink_to(work/"cache"/digest)

    for name in ('sources.json', 'package-inventory.csv'):
        put(name, (HERE/name).read_bytes())
    for name, src in [('reviewed-lock.json','packages.amd64.lock.json'), ('dns-pins.json','dns-sources.json')]:
        put(name, (bundle.HERE/'build/platform/guest'/src).read_bytes())
    (review/'sources').mkdir()
    for p in parts:
        name = Path(p['path']).name
        (review/'sources'/name).hardlink_to(checked(work/'cache'/p['sha256'], pins['licences/sources/' + name]))
    for key, group in sources.items():
        check_descriptor(review/'sources', key.split(), group)
    for name, p in packages.items():
        sha = pins['licences/notices/' + name]
        for path, kind, _, data in build.read_deb(work/'cache'/p['sha256']):
            if kind == 'f' and path.endswith('/copyright') and hashlib.sha256(data).hexdigest() == sha:
                put('notices/' + name, data)
                break
    with tarfile.open(next((review/'sources').glob('python3.11_*.debian.tar.xz'))) as tar:
        put('notices/libpython3.11', tar.extractfile('debian/copyright').read())
    # Several doc directories link to a sibling in the same source package.
    for name, p in packages.items():
        if not (review/'notices'/name).exists():
            sha = pins['licences/notices/' + name]
            sibling = next(n for n, q in packages.items() if (review/'notices'/n).exists()
                           and pins['licences/notices/' + n] == sha and q['source'] == p['source']
                           and q['source_version'] == p['source_version'])
            put('notices/' + name, (review/'notices'/sibling).read_bytes())
    base = fetch.get(build.package_urls(BASE, dict(suite='bookworm',
        path='pool/main/b/base-files/base-files_12.4+deb12u15_amd64.deb')),
        '3eb1ea6d85488f488cc2a163b98ad640ef88cee4c79287cf14e361aaf6206f47')
    texts = {hashlib.sha256(data).hexdigest(): data for path, kind, _, data in build.read_deb(base)
             if kind == 'f' and path.startswith('usr/share/common-licenses/')}
    for path, sha in pins.items():
        if path.startswith('licences/common-licenses/'):
            put(path[9:], texts[sha])
    emulator(work, put, pins, fetch)
    release.audit(review, BASE, pins)


def emulator(work, put, pins, fetch):
    tree = work/'upstream'
    manifest = json.loads((bundle.HERE/'build/platform/machine/v64/manifest.json').read_bytes())
    subprocess.run(['git','init','-q',tree], check=True)
    upstream = manifest['upstream']
    subprocess.run(['git','-C',tree,'fetch','--depth=1',upstream['repository'],upstream['commit']], check=True)
    def upstream_file(name):
        return subprocess.check_output(['git','-C',tree,'show',upstream['commit']+':'+name])
    for name in ('LICENSE','LICENSE.MIT'):
        put('emulator/'+name, upstream_file(name))
    put('emulator/Zstandard-LICENSE', upstream_file('lib/zstd/LICENSE'))
    blocks = re.findall(rb'/\*.*?\*/', upstream_file('lib/softfloat/softfloat.c'), re.S)
    put('emulator/SoftFloat-NOTICES.txt', b'\n\n'.join(dict.fromkeys(b for b in blocks if b'Copyright' in b))+b'\n')
    for name in ('fetch-and-build-seabios.sh','seabios.config','seabios-debug.config'):
        put('emulator/seabios/'+name, upstream_file('bios/'+name))
    source = fetch.get(['https://codeload.github.com/coreboot/seabios/tar.gz/refs/tags/rel-1.16.2'],
                       'fcb12b790971dd9918b1c631b34677f996bd283f0f8ee5c57aa98ab90645f5c0')
    # git archive sets the Unix OS byte. Python 3.13 defaults to 255.
    archive = bytearray(gzip.compress(gzip.decompress(source.read_bytes()), compresslevel=6, mtime=0))
    archive[9] = 3
    put('emulator/seabios/seabios-rel-1.16.2.tar.gz', archive)
    with tarfile.open(source) as tar:
        for name in ('COPYING','COPYING.LESSER'):
            put('emulator/seabios/'+name, tar.extractfile('seabios-rel-1.16.2/'+name).read())
    docs = Path(subprocess.check_output(['rustc','--print','sysroot'], text=True).strip())/'share/doc/rust'
    for path, sha in pins.items():
        if path.startswith('licences/emulator/rust/'):
            name = path.removeprefix('licences/emulator/rust/')
            src = fetch.get(['https://raw.githubusercontent.com/rust-lang/rust/1.97.0/LICENSE-MIT'],
                            sha) if name == 'LICENSE-MIT' else docs/name
            put(path[9:], src.read_bytes())


if __name__ == '__main__':
    prepare(Path(sys.argv[1]))
