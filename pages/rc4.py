"""Build the Pages runtime only from the two reviewed GitHub release files."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

BASE = 'https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.4/'
SOURCE = 'complete-corresponding-source.tar'
BUNDLE = 'complete-offline-release.tar'
FILES = {
    SOURCE: (816824320, '9979ae93bf509671d94be769a554af8a1d70cc9c28f0adfc15f3e3780a6a7e08'),
    BUNDLE: (1106135040, '0423afb6242fbd0dab8db1ab16158f88d0217785a92cb5745a1cb0ad234e3dca'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1024*1024), b''):
        h.update(block)
    return h.hexdigest()


def fetch(root, name):
    archive = root/name
    size, pin = FILES[name]
    if not archive.exists():
        subprocess.run(['curl', '--proto', '=https', '-fsSL', '--retry', '3',
                        '--max-filesize', str(size), '-o', archive, BASE+name], check=True)
    with archive.open('rb') as stream:
        require(archive.stat().st_size == size and digest(stream) == pin, 'Wrong rc.4 archive '+name)
    return archive


def install(site, cache):
    source = fetch(cache, SOURCE)
    bundle = fetch(cache, BUNDLE)
    linux = site/'linux'
    runtime = linux/'site'
    subprocess.run(['tar', '-xf', bundle, '-C', linux, 'site'], check=True)
    subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS'], cwd=runtime, check=True)
    subprocess.run(['sha256sum', '--quiet', '-c', 'terms.sha256'], cwd=runtime, check=True)
    with subprocess.Popen(['tar', '-xOf', bundle, 'sources/'+SOURCE], stdout=subprocess.PIPE) as proc:
        require(digest(proc.stdout) == FILES[SOURCE][1] and proc.wait() == 0, 'Wrong embedded source')
    mirror = linux/(SOURCE+'.gz')
    with mirror.open('xb') as out:
        subprocess.run(['gzip', '-n', '-1', '-c', source], stdout=out, check=True)
    with gzip.open(mirror) as stream:
        require(digest(stream) == FILES[SOURCE][1], 'Wrong Pages source')
    # Only C development is launched. Its loader checks packs and each decompressed block.
    loader = (runtime/'profiles.mjs').read_text()
    packs = json.loads(re.search(r'^const packs = (.*);$', loader, re.M)[1])
    for spec in packs['boot'] + packs['gcc']:
        with gzip.open(runtime/spec['path']) as pack:
            for key in spec['keys']:
                block = runtime/(key+'.bin')
                require(pack.read(block.stat().st_size) == block.read_bytes(), 'Wrong packed block')
                block.unlink()
            require(not pack.read(1), 'Unexpected trailing data')
    index = runtime/'index.html'
    html = index.read_text().replace('../sources/'+SOURCE, '../'+mirror.name)
    require('../'+mirror.name in html, 'Source link missing')
    index.write_text(html.replace('Complete (both profiles) source', 'Complete source (gzip, both profiles)')
                     .replace('816824320 bytes', 'after decompression 816824320 bytes'))
    with (runtime/'SHA256SUMS').open('w') as sums:
        for p in sorted(runtime.rglob('*')):
            if p.is_file() and p != runtime/'SHA256SUMS':
                sums.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(runtime).as_posix()+'\n')
    total = sum(p.stat().st_size for p in site.rglob('*') if p.is_file())
    require(total < 1024**3, 'Site exceeds the Pages limit')
    print('Verified rc.4 site including compressed source', total, flush=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        install(Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else tmp))
