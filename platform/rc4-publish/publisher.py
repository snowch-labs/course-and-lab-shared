# SPDX-License-Identifier: MIT
"""Publish the two reviewed files in one transition on the original rc.4 draft."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time
import urllib.request

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM/'source-release'))
import publish as delivery
from publish import gate
from gate import require

RELEASE = 'releases/487841526'
TAG = 'v0.1.0-rc.4'
TARGET = 'd7f8e9147ba1e0fd3b0661d0f6e1e55f413ea311'
PIN = 'db97f682979c05415454897623077f005ce0f6e852b2d2cc93de86f138fb4411'
BODY = '7c02917e7c93a39db5df45db9604dfb3d92f9774fcc3d7fdf06959a4c7cac972'
SOURCE = 'complete-corresponding-source.tar'
BUNDLE = 'complete-offline-release.tar'
FILES = {
    SOURCE: (816824320, '9979ae93bf509671d94be769a554af8a1d70cc9c28f0adfc15f3e3780a6a7e08'),
    BUNDLE: (1106135040, '0423afb6242fbd0dab8db1ab16158f88d0217785a92cb5745a1cb0ad234e3dca'),
}
BASE = f'https://github.com/{gate.REPO}/releases/download/{TAG}/'


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def local(root):
    sums = root/'SHA256SUMS'
    require(not sums.is_symlink() and hashlib.sha256(sums.read_bytes()).hexdigest() == PIN,
            'Unreviewed inventory')
    for name, (size, pin) in FILES.items():
        path = root/name
        require(not path.is_symlink() and path.is_file() and path.stat().st_size == size
                and f'{pin}  {name}' in sums.read_text().splitlines(), 'Wrong archive or inventory')
        with path.open('rb') as stream:
            require(digest(stream) == pin, 'Wrong archive digest')
    with tarfile.open(root/BUNDLE, 'r:') as archive:
        entry = archive.getmember('sources/'+SOURCE)
        require(entry.isfile() and entry.size == FILES[SOURCE][0]
                and digest(archive.extractfile(entry)) == FILES[SOURCE][1], 'Wrong bundled source')


def validate(row, draft=True):
    require(row['id'] == 487841526 and row['target_commitish'] == TARGET
            and row['tag_name'] == TAG and row['draft'] is draft and row['prerelease'] is True
            and row['name'] == 'Browser Linux v64 0.1.0-rc.4'
            and hashlib.sha256(row['body'].replace('\r\n', '\n').encode()).hexdigest() == BODY,
            'Release metadata changed')
    seen = set()
    for a in row['assets']:
        name = a['name']
        require(name in FILES and name not in seen and a['state'] == 'uploaded'
                and a['size'] == FILES[name][0] and a['digest'] == 'sha256:'+FILES[name][1]
                and (draft or a['browser_download_url'] == BASE+name), 'Unexpected release asset')
        seen.add(name)
    require(draft or seen == set(FILES), 'Incomplete public release')
    return seen


def authorize():
    env = os.environ
    sha = env['GITHUB_SHA']
    require(env['GITHUB_REF_PROTECTED'] == 'true' and env['GITHUB_ACTOR_ID'] == str(gate.OWNER)
            and env['REVIEWED_REVISION'] == sha and env['REVIEWED_INVENTORY'] == PIN
            and env['GITHUB_WORKFLOW_REF'] ==
            f'{gate.REPO}/.github/workflows/rc4-publish.yml@refs/heads/main', 'Wrong dispatch')
    gate.verify(env)
    runs = gate.api('actions/workflows/release-checks.yml/runs?branch=main&event=push&head_sha='+sha)
    require(runs['workflow_runs'] and runs['workflow_runs'][0]['conclusion'] == 'success',
            'Main verification missing')
    refs = gate.api('git/matching-refs/tags/'+TAG)
    require(all(r['ref'] != 'refs/tags/'+TAG or r['object']['sha'] == TARGET for r in refs),
            'Tag moved')
    return validate(gate.api(RELEASE))


def anonymous():
    opener = urllib.request.build_opener(delivery.TrustedRedirect)
    for name, (size, pin) in FILES.items():
        for attempt in range(4):
            try:
                with opener.open(BASE+name, timeout=120) as response:
                    require(response.status == 200 and int(response.headers['Content-Length']) == size
                            and digest(response) == pin, 'Public bytes differ')
                print('Verified anonymous download', name, pin, flush=True)
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt+1))


def publish(root):
    local(root)
    for name, (size, _) in FILES.items():
        if name not in authorize():
            delivery.upload_asset(487841526, root/name, size)
    require(authorize() == set(FILES), 'Incomplete draft')
    delivery.write('PATCH', RELEASE, dict(draft=False, prerelease=True, make_latest='false'))
    try:
        validate(gate.api(RELEASE), draft=False)
        require(gate.api('git/ref/tags/'+TAG)['object']['sha'] == TARGET, 'Wrong public tag')
        anonymous()
    except BaseException:
        # Suspend binary delivery while retaining the standalone source.
        row = gate.api(RELEASE)
        for asset in row['assets']:
            if asset['name'] == BUNDLE and asset['digest'] == 'sha256:'+FILES[BUNDLE][1]:
                subprocess.run(['gh', 'api', '-X', 'DELETE',
                                f"repos/{gate.REPO}/releases/assets/{asset['id']}"], check=True)
        raise


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        authorize()
    elif sys.argv[1:] == ['publish']:
        publish(Path(os.environ['RUNNER_TEMP'])/'rc4-assets')
    else:
        sys.exit('Expected check or publish')
