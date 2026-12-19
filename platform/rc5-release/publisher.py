# SPDX-License-Identifier: MIT
"""Publish one complete pair from the protected environment."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from build import BUNDLE, SOURCE, digest, verify

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'source-release'))
import publish as delivery
from publish import gate
from gate import require

PIN = '917c0ee64553bd4c022c7778777b78c5b8e5a77126f3d5bbba357968fd64a5a5'
TAG = 'v0.1.0-rc.5'
TITLE = 'Browser Linux v64 0.1.0-rc.5'
BASE = f'https://github.com/{gate.REPO}/releases/download/{TAG}/'
BODY = (HERE/'RELEASE.md').read_text().strip()
SIZES = {SOURCE: 816875520, BUNDLE: 1108613120}
SUMS = HERE/'archives.sha256'
require(digest(SUMS) == PIN, 'Unreviewed inventory')
PINS = {line[66:]: line[:64] for line in SUMS.read_text().splitlines()}


def authorize():
    env = os.environ
    sha = env['GITHUB_SHA']
    require(env['GITHUB_REF_PROTECTED'] == 'true' and env['GITHUB_ACTOR_ID'] == str(gate.OWNER)
            and env['REVIEWED_REVISION'] == sha and env['REVIEWED_INVENTORY'] == PIN
            and env['GITHUB_WORKFLOW_REF'] ==
            f'{gate.REPO}/.github/workflows/rc5.yml@refs/heads/main', 'Wrong dispatch')
    gate.verify(env)
    runs = gate.api('actions/workflows/release-checks.yml/runs?branch=main&event=push&head_sha='+sha)
    require(runs['workflow_runs'] and runs['workflow_runs'][0]['conclusion'] == 'success',
            'Main verification missing')
    require(not any(r['ref'] == 'refs/tags/'+TAG for r in gate.api('git/matching-refs/tags/'+TAG)),
            'Release tag already exists')
    return sha


def validate(row, sha, draft):
    require(row['target_commitish'] == sha and row['tag_name'] == TAG and
            row['name'] == TITLE and row['body'].replace('\r\n','\n').strip() == BODY and
            row['draft'] is draft and row['prerelease'] is True, 'Unexpected release metadata')
    ids = {}
    for item in row['assets']:
        name = item['name']
        require(name in SIZES and name not in ids and item['size'] == SIZES[name]
                and item['digest'] == 'sha256:'+PINS[name] and item['state'] == 'uploaded'
                and (draft or item['browser_download_url'] == BASE+name), 'Wrong release asset')
        ids[name] = item['id']
    require(set(ids) == set(SIZES), 'Require both archives')
    return ids


def anonymous():
    with tempfile.TemporaryDirectory() as temp:
        for name, size in SIZES.items():
            path = Path(temp)/name
            subprocess.run(['curl', '-qfsSL', '--proto', '=https', '--proto-redir', '=https',
                            '--max-time', '600', '--retry', '3', '--retry-all-errors',
                            '--max-filesize', str(size), '-o', path, BASE+name], check=True)
            require(path.stat().st_size == size and digest(path) == PINS[name], 'Public bytes differ')
            print('Verified public download', name, PINS[name])


def publish(root):
    require((root/'SHA256SUMS').read_bytes() == SUMS.read_bytes(), 'Wrong inventory')
    verify(root)
    sha = authorize()
    row = delivery.write('POST', 'releases', dict(tag_name=TAG, target_commitish=sha,
                         name=TITLE, body=BODY, draft=True, prerelease=True, make_latest='false'))
    rid = row['id']
    path = f'releases/{rid}'
    for name, size in SIZES.items():
        delivery.upload_asset(rid, root/name, size)
    ids = validate(gate.api(path), sha, True)
    authorize()
    try:
        delivery.write('PATCH', path, dict(draft=False, prerelease=True, make_latest='false'))
        require(validate(gate.api(path), sha, False) == ids, 'Assets changed')
        require(gate.api('git/ref/tags/'+TAG)['object']['sha'] == sha, 'Wrong tag')
        anonymous()
    except BaseException:
        # Limit withdrawal to this run's exact binary asset. Preserve all source.
        current = gate.api(path)
        if not current['draft'] and any(a['id'] == ids[BUNDLE] for a in current['assets']):
            subprocess.run(['gh','api','-X','DELETE',
                            f'repos/{gate.REPO}/releases/assets/{ids[BUNDLE]}'], check=True)
            require([a['id'] for a in gate.api(path)['assets']] == [ids[SOURCE]],
                    'Owner must confirm suspension and restore source')
        raise


if __name__ == '__main__':
    if sys.argv[1:] == ['publish']:
        publish(Path(os.environ['RUNNER_TEMP'])/'rc5/candidate')
    elif sys.argv[1:] == ['verify']:
        anonymous()
    else:
        sys.exit('Specify publish or verify')
