# SPDX-License-Identifier: MIT
"""Stage a new private candidate only. Never edit a draft or create a tag."""
import hashlib
import os
from pathlib import Path
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source-release'))
import publish as delivery
from gate import api, require

TARGET = 'eddf6355cf85fdab4117fc96e790a96669b52a41'
SOURCE = '136db836e44d3725e116380ac67da343e31785755ff3428015a96a10e7d8d54f'


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def inspect(root):
    with (root/'source.tar').open('rb') as stream:
        require(digest(stream) == SOURCE, 'Source changed')
    with tarfile.open(root/'offline.tar', 'r:') as bundle:
        require(digest(bundle.extractfile('source.tar')) == SOURCE, 'Embedded source changed')
        inventory = digest(bundle.extractfile('SHA256SUMS'))
        require(inventory == hashlib.sha256((root/'SHA256SUMS').read_bytes()).hexdigest(),
                'Inventory changed')
    return inventory


def main():
    run = os.environ['GITHUB_RUN_ID']
    require(run.isdecimal() and os.environ['GITHUB_ACTOR_ID'] == '147713'
            and os.environ['GITHUB_REPOSITORY_ID'] == '1497718558'
            and os.environ['GITHUB_EVENT_NAME'] == 'workflow_dispatch'
            and os.environ['GITHUB_RUN_ATTEMPT'] == '1', 'Unexpected run')
    root = Path('/dev/shm/rc6-sealed')
    pin = inspect(root)
    tag = 'rc6-review-' + run
    fields = dict(tag_name=tag, target_commitish=TARGET, draft=True, prerelease=True,
                  name='Private RC.6 review ' + run, body='Do not publish. Inventory SHA-256 ' + pin)
    require(not api('git/matching-refs/tags/'+tag), 'Unexpected tag')
    draft = delivery.write('POST', 'releases', fields)
    rid = draft['id']
    expected = {}
    for asset in ['source.tar', 'offline.tar', None]:
        row = api(f'releases/{rid}')
        require(all(row[k] == v for k, v in fields.items()), 'Draft identity changed')
        actual = {a['name']: (a['size'], a['digest'], a['state']) for a in row['assets']}
        require(actual == expected and len(row['assets']) == len(expected), 'Unexpected draft assets')
        if asset:
            path = root/('c-foundry-' + asset)
            (root/asset).rename(path)
            with path.open('rb') as stream:
                expected[path.name] = (path.stat().st_size, 'sha256:'+digest(stream), 'uploaded')
            delivery.upload_asset(rid, path, path.stat().st_size)
    print('Verified private draft', rid, 'inventory', pin, expected)


if __name__ == '__main__':
    main()
