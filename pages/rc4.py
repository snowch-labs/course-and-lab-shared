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


def present_notices(runtime):
    # Only the Pages index and navigation change. Keep every terms.sha256 input intact.
    head = ('<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<link rel="stylesheet" href="../../style.css">')
    nav = '<body class="notices"><p><a href="../">← Browser Linux rc.4</a></p>'
    index = runtime/'index.html'
    html = index.read_text().replace('<title>', head+'<title>', 1)
    index.write_text(html.replace('<h1>', nav+'<h1>', 1).replace(
        ' · offline release candidate</h1>', ' · Source and notices</h1>', 1).replace(
        '<pre>', '<h2>Original offline release notes</h2><pre>', 1))

    rust = 'licences/emulator/rust/COPYRIGHT-library.html'
    readable = (runtime/rust).read_text().replace('<html>', '<html lang="en">', 1)
    (runtime/'rust.html').write_text(readable.replace('<head>', '<head>'+head, 1).replace(
        '<body>', '<body class="notices"><p><a href="terms.html">← Licence texts</a> · '
        f'<a href="{rust}">Original Rust document</a></p>'
        '<p>Reading view for rc.4. Only formatting and navigation have changed.</p>', 1))

    terms = runtime/'terms.html'
    html = terms.read_text().replace('<title>', head+'<title>', 1).replace('<h1>', nav+'<h1>', 1)
    groups = {
        'common-licenses': 'Common licences',
        'licences/c-dev': 'C development tools',
        'licences/common-licenses': 'Shared licence texts',
        'licences/emulator': 'Emulator and libraries',
        'licences/incorporated': 'Incorporated components',
        'licences/notices': 'Runtime packages',
        'notices': 'Guest notices',
    }
    before, entries = html.split('<ul>')
    intro = ('<p>Use Find in page to look up a package such as bash or gcc. '
             '<a href="rust.html">Read Rust standard library notices</a> '
             'or use the original file below.</p>')
    lists = {key: [] for key in groups}
    items, after = entries.split('</ul>')
    for entry in items.split('<li>')[1:]:
        path = entry.split('"')[1]
        key = next(k for k in groups if path.startswith(k+'/'))
        lists[key].append('<li>'+entry)
    require(sum(map(len, lists.values())) == 237, 'Unexpected licence list')
    terms.write_text(before+intro+''.join(
        f'<h2>{title}</h2><ul>{"".join(lists[key])}</ul>' for key, title in groups.items())+after)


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
    present_notices(runtime)
    subprocess.run(['sha256sum', '--quiet', '-c', 'terms.sha256'], cwd=runtime, check=True)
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
