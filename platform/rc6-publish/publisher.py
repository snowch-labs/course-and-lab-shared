# SPDX-License-Identifier: MIT
"""Publish the two reviewed files in one transition on the original rc.6 draft."""
import hashlib
import os
import shutil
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

RELEASE = 'releases/489187822'
TAG = 'v0.1.0-rc.6'
TARGET = 'eddf6355cf85fdab4117fc96e790a96669b52a41'
PIN = '276e843dd874c572adc05724fdd22516ab1a744f5ab3a894520e3e51017df8a9'
BODY = 'c54f734530887790bb422157bb2f0995ba59bc19e542551dbfb014eba98cbb8b'
SOURCE = 'c-foundry-source.tar'
BUNDLE = 'c-foundry-offline.tar'
FILES = {
    SOURCE: (792360960, '136db836e44d3725e116380ac67da343e31785755ff3428015a96a10e7d8d54f'),
    BUNDLE: (1096796160, '8f81afd21f98acd9362fb1757c295f6ba5ca00f5aa047a59e8f8d2976f559eb6'),
}
BASE = f'https://github.com/{gate.REPO}/releases/download/{TAG}/'


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def local(root):
    path = root/BUNDLE
    require(not path.is_symlink() and path.is_file() and path.stat().st_size == FILES[BUNDLE][0],
            'Wrong bundle size or type')
    with path.open('rb') as stream:
        require(digest(stream) == FILES[BUNDLE][1], 'Wrong bundle digest')
    with tarfile.open(path, 'r:') as archive:
        for name, pin in [('SHA256SUMS', PIN), ('source.tar', FILES[SOURCE][1])]:
            entry = archive.getmember(name)
            require(entry.isfile() and digest(archive.extractfile(entry)) == pin, 'Wrong '+name)
        source = root/SOURCE
        if not source.exists():
            with source.open('xb') as out:
                shutil.copyfileobj(archive.extractfile('source.tar'), out)
        require(not source.is_symlink() and source.is_file() and source.stat().st_size == FILES[SOURCE][0],
                'Wrong source size or type')
        with source.open('rb') as stream:
            require(digest(stream) == FILES[SOURCE][1], 'Wrong source digest')


REVIEW = 'releases/489215664'
RUN = 50506544803
NOTES = Path(__file__).with_name('RELEASE.md').read_text().strip()


def review_assets():
    run = gate.api(f'actions/runs/{RUN}')
    require(run['conclusion'] == 'success' and run['event'] == 'workflow_dispatch'
            and run['run_attempt'] == 1 and run['actor']['id'] == gate.OWNER
            and run['head_sha'] == 'dd7df4dbd6650982b901dea9a7b82c0524bba018', 'Unverified capture run')
    row = gate.api(REVIEW)
    require(row['id'] == 489215664 and row['draft'] is True and row['prerelease'] is True
            and row['tag_name'] == f'rc6-review-{RUN}' and row['target_commitish'] == TARGET
            and row['body'] == 'Do not publish. Inventory SHA-256 ' + PIN, 'Wrong review draft')
    files = {a['name']: a for a in row['assets']}
    require(len(row['assets']) == len(FILES) and files.keys() == FILES.keys(), 'Incomplete review pair')
    for name, asset in files.items():
        size, pin = FILES[name]
        require(type(asset['id']) is int and asset['id'] > 0 and asset['state'] == 'uploaded'
                and asset['size'] == size and asset['digest'] == 'sha256:'+pin, 'Review asset changed')
    return files


def stage(root):
    authorize()
    root.mkdir(mode=0o700)
    for name, asset in review_assets().items():
        with (root/name).open('xb') as out:
            subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream',
                            f"repos/{gate.REPO}/releases/assets/{asset['id']}"], stdout=out, check=True)
    local(root)


def validate(row, draft=True, suspended=False):
    body = row['body'].strip().replace('\r\n', '\n')
    require(row['id'] == 489187822 and row['target_commitish'] == TARGET
            and row['tag_name'] == TAG and row['draft'] is draft and row['prerelease'] is True
            and row['name'] == 'Browser Linux v0.1.0-rc.6 · C Foundry first program'
            and (hashlib.sha256(body.encode()).hexdigest() == BODY if draft else body == NOTES),
            'Release metadata changed')
    seen = set()
    for a in row['assets']:
        name = a['name']
        require(name in FILES and name not in seen and a['state'] == 'uploaded'
                and a['size'] == FILES[name][0] and a['digest'] == 'sha256:'+FILES[name][1]
                and (draft or a['browser_download_url'] == BASE+name), 'Unexpected release asset')
        seen.add(name)
    require(draft or suspended or seen == set(FILES), 'Incomplete public release')
    return seen


def authorize():
    env = os.environ
    sha = env['GITHUB_SHA']
    require(env['GITHUB_REF_PROTECTED'] == 'true' and env['GITHUB_ACTOR_ID'] == str(gate.OWNER)
            and env['REVIEWED_REVISION'] == sha and env['REVIEWED_INVENTORY'] == PIN
            and env['GITHUB_WORKFLOW_REF'] ==
            f'{gate.REPO}/.github/workflows/rc6-publish.yml@refs/heads/main', 'Wrong dispatch')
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


def state():
    for attempt in range(4):
        try:
            return gate.api(RELEASE)
        except (OSError, subprocess.CalledProcessError, ValueError):
            if attempt == 3:
                raise
            time.sleep(5)


def suspend(bundle_id):
    row = state()
    if row['draft']:
        return
    if any(a['id'] == bundle_id for a in row['assets']):
        subprocess.run(['gh', 'api', '-X', 'DELETE',
                        f'repos/{gate.REPO}/releases/assets/{bundle_id}'], check=True)
    row = state()
    require(not row['draft'] and validate(row, draft=False, suspended=True) == {SOURCE},
            'Could not confirm binary suspension and source retention')
    print('Binary suspended. Complete source retained.', flush=True)


def transition():
    row = state()
    require(validate(row) == set(FILES), 'Incomplete draft')
    bundle_id = next(a['id'] for a in row['assets'] if a['name'] == BUNDLE)
    require(type(bundle_id) is int and bundle_id > 0, 'Missing bundle ID')
    try:
        try:
            delivery.write('PATCH', RELEASE, dict(draft=False, prerelease=True, body=NOTES, make_latest='false'))
        except (OSError, subprocess.CalledProcessError, ValueError):
            # A lost response can mean GitHub already published. Never repeat the mutation.
            if state()['draft']:
                raise
        public = state()
        validate(public, draft=False)
        require(any(a['id'] == bundle_id and a['name'] == BUNDLE for a in public['assets']),
                'Bundle ID changed')
        require(gate.api('git/ref/tags/'+TAG)['object']['sha'] == TARGET, 'Wrong public tag')
        anonymous()
    except BaseException:
        try:
            suspend(bundle_id)
        except BaseException:
            print('::error::Owner intervention required now. Check binary suspension and source access.')
            raise
        raise


def publish(root):
    local(root)
    for name, (size, _) in FILES.items():
        if name not in authorize():
            delivery.upload_asset(489187822, root/name, size)
    require(authorize() == set(FILES), 'Incomplete draft')
    transition()


if __name__ == '__main__':
    if sys.argv[1:] == ['check']:
        authorize()
    elif sys.argv[1:] == ['stage']:
        stage(Path(os.environ['RUNNER_TEMP'])/'rc6-assets')
    elif sys.argv[1:] == ['publish']:
        publish(Path(os.environ['RUNNER_TEMP'])/'rc6-assets')
    else:
        sys.exit('Expected check, stage or publish')
