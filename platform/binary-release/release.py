"""Protected rc.3 prereleases. No Pages deployment or caller-supplied asset paths."""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
import time
import urllib.error
import urllib.request

from candidate import HERE, RC3, VERSION, INPUT, PIN, SOURCES, BINARY, verify, require

ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'source-release'))
import publish as historical
from publish import gate

WORKFLOW = '.github/workflows/rc3-publish.yml'
TAGS = {'sources': 'v'+VERSION+'-sources', 'binary': 'v'+VERSION}
ASSETS = {'sources': SOURCES, 'binary': BINARY}
EVIDENCE = {'historical_rights_and_recipient_remediation', 'independent_technical_review',
            'licences_linkage_and_notices', 'delivery_terms', 'security_review',
            'separate_backup_restore'}


def fingerprint():
    # The existing fingerprint includes workflows, the full production recipe,
    # historical correction, source publisher, external pins and licence.
    base = historical.fingerprint()
    paths = subprocess.check_output(['git', 'ls-files', '-z', '--', 'platform/binary-release',
                                     'docs/licensing', 'docs/licence-compliance-and-remediation.md'],
                                    cwd=ROOT).decode().split('\0')[:-1]
    historical.screen(ROOT, paths)
    inputs = {name: historical.recovery.sha(ROOT/name) for name in paths
              if name != 'platform/binary-release/decision.json'}
    return hashlib.sha256((base + json.dumps(inputs, sort_keys=True)).encode()).hexdigest()


def dispatch(env):
    stage = env['RC3_STAGE']
    sha = env['GITHUB_SHA']
    expected = dict(GITHUB_ACTIONS='true', GITHUB_REPOSITORY=gate.REPO,
                    GITHUB_REPOSITORY_ID='1497718558', GITHUB_REF='refs/heads/main',
                    GITHUB_REF_PROTECTED='true', GITHUB_ACTOR_ID=str(gate.OWNER),
                    GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_RUN_ATTEMPT='1',
                    GITHUB_WORKFLOW_REF=f'{gate.REPO}/{WORKFLOW}@refs/heads/main',
                    REQUESTED_REVISION=sha, REQUESTED_DIGEST=PIN, RELEASE_REQUESTED='true')
    require(stage in TAGS and re.fullmatch('[a-f0-9]{40}', sha) and
            all(env.get(k) == v for k, v in expected.items()), 'Unexpected release request')
    return stage


def clearance(doc):
    # The private assembly must still be held. Require explicit, exhaustive
    # disposition of its original open issues for the different delivery digest.
    raw = (RC3/'obligations.json').read_bytes()
    record = json.loads(raw)
    require(hashlib.sha256(raw).hexdigest() == doc['assembly_obligations_sha256']
            == '083d1d6a9a3648936b6b7cc0179d90f7059e8d315aecb387cad763fca3013eaa'
            and record['approved'] is False and record['open'], 'Changed assembly obligations')
    require(doc['resolutions'] == {item:'resolved' for item in record['open']},
            'Outstanding licence hold')


def load_decision():
    return json.loads((HERE/'decision.json').read_bytes())


def decision(stage):
    doc = load_decision()
    require(doc['version'] == VERSION and doc['profiles'] == ['base', 'c-dev']
            and doc['inventory_sha256'] == PIN and doc['input_sha256'] == INPUT
            and (RC3/'output.sha256').read_text() == INPUT+'\n',
            'Wrong release identity')
    require(doc['sources']['status'] == doc[stage]['status'] == 'approved',
            'Publication on hold')
    clearance(doc)
    require(doc['reviewed_controls_sha256'] == fingerprint() and
            isinstance(doc['maintainer'], str) and doc['maintainer'].strip(), 'Unreviewed controls')
    evidence = doc['evidence_sha256']
    require(set(evidence) == EVIDENCE, 'Incomplete evidence')
    pins = [*evidence.values(), doc['sources']['owner_authorisation_sha256']]
    if stage == 'binary':
        pins.extend([doc['binary']['owner_authorisation_sha256'],
                     doc['binary']['anonymous_source_access_review_sha256']])
        require(re.fullmatch('[a-f0-9]{40}', doc['binary']['source_release_commit'] or ''),
                'Missing source revision')
    require(all(isinstance(v, str) and re.fullmatch('[a-f0-9]{64}', v) and int(v, 16)
                for v in pins) and len(set(pins)) == len(pins), 'Missing or reused evidence')
    return doc['binary']['source_release_commit']


def authorize(env, read):
    stage = dispatch(env)
    source_sha = decision(stage)
    runs = read('actions/workflows/release-checks.yml/runs?branch=main&event=push&head_sha='
                + env['GITHUB_SHA'])['workflow_runs']
    require(runs and runs[0]['head_sha'] == env['GITHUB_SHA'] and runs[0]['head_branch'] == 'main'
            and runs[0]['event'] == 'push' and runs[0]['conclusion'] == 'success',
            'Missing successful main verification')
    # Same live main, non-bypassable environment and unique owner approval as the correction.
    gate.verify(env, read)
    return source_sha


def url(stage, name):
    return f'https://github.com/{gate.REPO}/releases/download/{TAGS[stage]}/{name}'


def metadata(stage, revision):
    text = (HERE/'NOTICE.md').read_text()
    if stage == 'binary':
        text += """
## Offline binary with complete corresponding source

Download the offline tar, SHA256SUMS and output.sha256 together. Check the
outer inventory against the digest here. It also lists the three standalone
source archives. Use `sha256sum -c --ignore-missing SHA256SUMS` with the tar present
and confirm complete-offline-release.tar reports OK before extraction.
Keep the extracted site/ and sources/ together and serve only on loopback.
"""
    for group in (['sources'] if stage == 'sources' else ['sources', 'binary']):
        text += '\n### '+('Source downloads' if group == 'sources' else 'Offline downloads')+'\n\n'
        for name, (size, pin) in ASSETS[group].items():
            text += f'- [{name}]({url(group, name)}) — {size:,} bytes, SHA-256 `{pin}`\n'
    return dict(tag_name=TAGS[stage], target_commitish=revision, prerelease=True,
                name=f'Browser Linux {VERSION} ' + ('sources' if stage == 'sources' else 'offline'),
                body=text.strip())


def validate(stage, row, rid, revision, names, draft):
    require(type(rid) is int and rid > 0 and row['id'] == rid and row['draft'] is draft and
            row['prerelease'] is True, 'Unexpected release identity')
    for key, value in metadata(stage, revision).items():
        require(row[key].replace('\r\n', '\n').strip() == value if key == 'body'
                else row[key] == value, 'Changed release '+key)
    require(sorted(a['name'] for a in row['assets']) == sorted(names), 'Unexpected release files')
    for asset in row['assets']:
        size, pin = ASSETS[stage][asset['name']]
        require(asset['state'] == 'uploaded' and asset['size'] == size and
                asset['digest'] == 'sha256:'+pin and
                (draft or asset['browser_download_url'] == url(stage, asset['name'])),
                'Invalid or incomplete release asset')


def check_public(stage, revision, read, rid=None):
    ref = read('git/ref/tags/'+TAGS[stage])['object']
    require(ref['type'] == 'commit' and ref['sha'] == revision, 'Wrong public tag')
    row = read('releases/tags/'+TAGS[stage])
    validate(stage, row, row['id'] if rid is None else rid, revision, ASSETS[stage], False)


def unused(stage, read, draft=None):
    tag = TAGS[stage]
    # The source tag shares the binary prefix. Forbid an exact match only.
    refs = read('git/matching-refs/tags/'+tag)
    require(all(ref['ref'] != 'refs/tags/'+tag for ref in refs), 'Existing tag')
    page, ids = 1, []
    while True:
        rows = read(f'releases?per_page=100&page={page}')
        ids.extend(row['id'] for row in rows if row['tag_name'] == tag)
        if len(rows) < 100:
            break
        page += 1
    require(ids == ([] if draft is None else [draft]), 'Existing or conflicting release')


def monitor(stage):
    # No auth handler, cookies, signed URLs in logs, or unbounded buffering.
    opener = urllib.request.build_opener(historical.TrustedRedirect)
    for name, (size, pin) in ASSETS[stage].items():
        for attempt in range(4):
            try:
                with opener.open(url(stage, name), timeout=120) as response:
                    require(response.status == 200, 'Anonymous download failed')
                    total, digest = 0, hashlib.sha256()
                    while chunk := response.read(1024*1024):
                        total += len(chunk)
                        require(total <= size, 'Oversized asset')
                        digest.update(chunk)
                    require(total == size and digest.hexdigest() == pin, 'Damaged download '+name)
                break
            except urllib.error.HTTPError as error:
                if error.code != 404 or attempt == 3:
                    raise SystemExit(f'Anonymous {name} download failed: HTTP {error.code}') from None
                time.sleep(10)
    print('Verified anonymous downloads for', TAGS[stage])


def publish(env, root, read=gate.api, write=historical.write,
            upload=historical.upload_asset, download=monitor):
    stage = dispatch(env)
    revision = env['GITHUB_SHA']
    verify(root)

    def guard(rid=None):
        source_sha = authorize(env, read)
        if stage == 'binary':
            check_public('sources', source_sha, read)
        unused(stage, read, rid)

    guard()
    if stage == 'binary':
        download('sources')
        guard()
    draft = write('POST', 'releases', metadata(stage, revision) | {'draft': True})
    rid = draft['id']
    validate(stage, draft, rid, revision, [], True)
    endpoint = f'releases/{rid}'
    sent = []
    for name, (size, _) in ASSETS[stage].items():
        guard(rid)
        validate(stage, read(endpoint), rid, revision, sent, True)
        upload(rid, root/name, size)
        sent.append(name)
    if stage == 'binary':
        download('sources')
    guard(rid)
    validate(stage, read(endpoint), rid, revision, sent, True)
    row = write('PATCH', endpoint, dict(draft=False, prerelease=True, make_latest='false'))
    validate(stage, row, rid, revision, sent, False)
    check_public(stage, revision, read, rid)
    download(stage)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['fingerprint']:
        print(fingerprint())
    elif args == ['monitor']:
        for stage in TAGS:
            monitor(stage)
    elif args == ['monitor-sources']:
        monitor('sources')
    else:
        require(args in (['check'], ['publish']), 'Expected check, fingerprint, monitor or publish')
        require(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
                == os.environ['GITHUB_SHA'] and not subprocess.check_output(
                    ['git', 'status', '--porcelain'], cwd=ROOT), 'Wrong or dirty checkout')
        decision(dispatch(os.environ))
        if args == ['publish']:
            publish(os.environ, Path(os.environ['RUNNER_TEMP'])/'release-out/rc3')
