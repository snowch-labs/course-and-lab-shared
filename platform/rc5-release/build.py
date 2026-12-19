# SPDX-License-Identifier: MIT
"""Repackage the authenticated RC.4 guest with the conventional RC.5 host API."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = 'complete-corresponding-source.tar'
BUNDLE = 'complete-offline-release.tar'
PINS = {SOURCE: '9979ae93bf509671d94be769a554af8a1d70cc9c28f0adfc15f3e3780a6a7e08',
        BUNDLE: '0423afb6242fbd0dab8db1ab16158f88d0217785a92cb5745a1cb0ad234e3dca'}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(root):
    sums = root/'SHA256SUMS'
    names = sorted(p.relative_to(root).as_posix() for p in root.rglob('*')
                   if p.is_file() and p != sums)
    sums.write_text(''.join(f'{digest(root/name)}  {name}\n' for name in names))
    return sorted(names + ['SHA256SUMS'])


def pack(root, target):
    names = inventory(root)
    subprocess.run(['tar', '--format=gnu', '--sort=name', '--mtime=@0', '--owner=0',
                    '--group=0', '--numeric-owner', '--mode=0644', '--hard-dereference',
                    '-cf', target, '--null', '-T', '-'], cwd=root,
                   input=('\0'.join(names)+'\0').encode(), check=True)


def verify(root, sums='SHA256SUMS'):
    subprocess.run(['sha256sum', '--quiet', '-c', sums], cwd=root, check=True)


def recipe():
    for name in ('loader.mjs', 'build.py', 'README.md', 'smoke.cjs'):
        yield name, HERE/name
    for name, path in [('compiler-channel.mjs', '../experiments/rc5-profile/compiler-channel.mjs'),
                       ('overlay.py', '../experiments/rc5-profile/overlay.py'),
                       ('guest.mjs', '../../templates/browser-linux/site/guest.mjs'),
                       ('LICENSE', '../../LICENSE')]:
        yield name, HERE/name if (HERE/name).exists() else HERE/path


def extend(site, source, code):
    # The pinned parent embeds the two JSON constants. Parse data only.
    values = {}
    for line in (site/'profiles.mjs').read_text().splitlines():
        for key in ('inventory', 'packs'):
            prefix = 'const '+key+' = '
            if line.startswith(prefix):
                values[key] = json.loads(line[len(prefix):].removesuffix(';'))
    for name, spec in values['inventory'].items():
        path = site/name.lstrip('/')
        require(path.stat().st_size == spec['bytes'] and digest(path) == spec['sha256'], name)
    (site/'profile-data.mjs').write_text(''.join(
        f'export const {key} = {json.dumps(values[key], sort_keys=True)};\n'
        for key in ('inventory', 'packs')))
    for name in ('loader.mjs', 'compiler-channel.mjs', 'guest.mjs', 'README.md'):
        shutil.copyfile(code/name, site/name)
    index = site/'index.html'
    html = index.read_text()
    heading = 'Browser Linux 0.1.0-rc.4'
    require(html.count(heading) == 2 and html.count(PINS[SOURCE]) == 1 and
            html.count('816824320 bytes') == 1, 'Parent index changed')
    html = html.replace(heading, 'Browser Linux 0.1.0-rc.5').replace(
        '</h1>', '</h1><p><a href="README.md">RC.5 API and rebuild instructions</a>'
        ' · The following guest notices and build steps apply to the unchanged RC.4 machine.</p>')
    index.write_text(html.replace(PINS[SOURCE], digest(source)).replace(
        '816824320 bytes', f'{source.stat().st_size} bytes'))
    inventory(site)


def build(parent, output):
    for name, pin in PINS.items():
        require(digest(parent/name) == pin, 'Wrong RC.4 input '+name)
    output.mkdir()
    with tempfile.TemporaryDirectory(dir=output) as temp:
        root = Path(temp)
        full, src = root/'offline', root/'source'
        full.mkdir()
        subprocess.run(['tar', '--no-same-owner', '-xf', parent/BUNDLE, '-C', full], check=True)
        verify(full)
        verify(full/'site')
        verify(full/'site', 'terms.sha256')
        embedded = full/'sources'/SOURCE
        require(digest(embedded) == PINS[SOURCE], 'Embedded source mismatch')
        (src/'rc4').mkdir(parents=True)
        embedded.rename(src/'rc4'/SOURCE)
        code = src/'rc5'
        code.mkdir()
        for name, path in recipe():
            shutil.copyfile(path, code/name)
        shutil.copyfile(code/'README.md', src/'README.md')
        pack(src, output/SOURCE)
        shutil.copyfile(output/SOURCE, embedded)
        extend(full/'site', embedded, code)
        pack(full, output/BUNDLE)
    inventory(output)
    print((output/'SHA256SUMS').read_text(), end='')


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
