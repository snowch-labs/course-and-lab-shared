"""Cross-check the C lock against archived, signed Debian main indices."""
import argparse
import json
import lzma
from pathlib import Path
import subprocess
import tempfile

from layer import LOCK, LOCK_SHA, checked, require, validate
from resolve import parse_packages


def audit(directory, keyring):
    data = json.loads(checked(LOCK, LOCK_SHA).read_text())
    validate(data)
    for suite, hashes in data['indices'].items():
        files = {key: checked(directory / f'{suite}.{key}', digest) for key, digest in hashes.items()}
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'release'
            subprocess.run(['sqv', '--keyring', keyring, '--output', output,
                            '--cleartext', files['InRelease']], check=True)
            release = output.read_text()
        require(f'Codename: {suite}' in release.splitlines(), suite)
        for filename, subdir in [('Packages.xz', 'binary-amd64'), ('Sources.xz', 'source')]:
            record = [hashes[filename], str(files[filename].stat().st_size), f'main/{subdir}/{filename}']
            require(any(line.split() == record for line in release.splitlines()), filename)
        binaries = {item['path']: item for item in data['packages'] if item['suite'] == suite}
        sources = {item['path']: item for item in data['sources'] if item['suite'] == suite}
        for p in parse_packages(lzma.decompress(files['Packages.xz'].read_bytes()).decode(), suite):
            if p.get('Filename') not in binaries:
                continue
            item = binaries.pop(p['Filename'])
            src, _, v = p.get('Source', p['Package']).partition(' ')
            require((p['Package'], p['Version'], p['SHA256'], int(p['Size']), src,
                     v.strip('()') or p['Version']) ==
                    (item['name'], item['version'], item['sha256'], item['size'],
                     item['source'], item['source_version']), p['Filename'])
        require(not binaries, f'Unmatched packages in {suite}')
        for p in parse_packages(lzma.decompress(files['Sources.xz'].read_bytes()).decode(), suite):
            for row in p['Checksums-Sha256'].splitlines():
                if not row:
                    continue
                sha, size, name = row.split()
                path = p['Directory'] + '/' + name
                if path in sources and (p['Package'], p['Version']) == (
                        sources[path]['source'], sources[path]['version']):
                    item = sources.pop(path)
                    require((p['Package'], p['Version'], sha, int(size)) ==
                            (item['source'], item['version'], item['sha256'], item['size']), path)
        require(not sources, f'Unmatched sources in {suite}')
        print(suite, 'signed index checks passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--keyring', default='/usr/share/keyrings/debian-archive-keyring.pgp')
    args = parser.parse_args()
    audit(args.directory, args.keyring)
