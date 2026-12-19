# SPDX-License-Identifier: MIT
"""Build, publish and verify the release that manifest.json describes.

Merging a reviewed change to protected main is the approval. The release
workflow runs once the push checks for that commit pass. It needs no inputs
and no further approval. See README.md.
"""
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'source-release'))
import publish as delivery
from publish import gate

require = gate.require
REPO = gate.REPO
WORKFLOW = '.github/workflows/release.yml'
CHECKS = '.github/workflows/release-checks.yml'
MANIFEST = 'platform/release/manifest.json'
SEALED = Path('/dev/shm/release-sealed')
MARK = 'Do not publish. Release pipeline draft'
WARNING = 'Use trusted code only'
SECRETS = 'Keep secrets and sensitive work out of it.'
BOT = 'github-actions[bot]'
COMMIT = re.compile('[0-9a-f]{40}')
DIGEST = re.compile('[0-9a-f]{64}')
EXPECT = {'source_sha256', 'fixed_inventory_sha256', 'profile_sha256'}
ROW = re.compile('([0-9a-f]{64})  (.+)')
# As C Foundry's release.py: lesson files come from the course, the bundle adds only these.
RUNTIME = ('linux/', 'review/')
MIRROR = 'course-and-lab-shared/'
VARIES = ('prepared.gz', 'trial.mjs', 'profile-data.mjs')
NOTICES = ('OFFLINE.md', 'BUILD-LICENSE.txt')
LICENCES = ('GPL-2.txt', 'LGPL-2.txt', 'LGPL-2.1.txt')
ATTEMPTS = 8
WAIT = 15
READS = 7
READ_WAIT = 10


class Unsure(Exception):
    """GitHub gave no definite answer in time. Nothing is withdrawn on this."""


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def text(value):
    return isinstance(value, str)


def pins(m):
    return m.get('expect', {})


def load(path=None):
    """Return the next release, or None when manifest.json is null."""
    m = json.loads((path or HERE/'manifest.json').read_text())
    if m is None:
        return None
    require(isinstance(m, dict) and {'tag', 'title', 'notes', 'course', 'assets'} <= set(m)
            <= {'tag', 'title', 'notes', 'course', 'assets', 'expect'}, 'Unexpected manifest fields')
    require(text(m['tag']) and re.fullmatch(r'v\d+\.\d+\.\d+-rc\.\d+', m['tag']), 'Unexpected tag')
    require(text(m['title']) and m['title'] and m['title'].strip() == m['title']
            and '\n' not in m['title'], 'Unexpected title')
    require(text(m['notes']) and re.fullmatch(r'notes/[A-Za-z0-9_-][A-Za-z0-9._-]*\.md', m['notes'])
            and (HERE/m['notes']).is_file(), 'Unexpected notes path')
    course = m['course']
    require(isinstance(course, dict) and set(course) == {'repository', 'revision'}
            and text(course['repository'])
            and re.fullmatch(r'snowch-labs/[a-z0-9][a-z0-9-]*', course['repository'])
            and text(course['revision']) and COMMIT.fullmatch(course['revision']), 'Unexpected course')
    assets = m['assets']
    require(isinstance(assets, dict) and set(assets) == {'source', 'offline'}
            and all(text(v) and re.fullmatch(r'[a-z0-9][a-z0-9.-]*\.tar', v) for v in assets.values())
            and assets['source'] != assets['offline'], 'Unexpected asset names')
    expect = pins(m)
    require(isinstance(expect, dict) and set(expect) <= EXPECT
            and all(text(v) and DIGEST.fullmatch(v) for v in expect.values()), 'Unexpected pins')
    return m


def identity(env):
    """Accept only this workflow, on protected main of this repository."""
    expected = dict(GITHUB_ACTIONS='true', GITHUB_REPOSITORY=REPO, GITHUB_REPOSITORY_ID='1497718558',
                    GITHUB_REF='refs/heads/main', GITHUB_REF_PROTECTED='true',
                    GITHUB_WORKFLOW_REF=f'{REPO}/{WORKFLOW}@refs/heads/main')
    for key, value in expected.items():
        require(env.get(key) == value, 'Unexpected ' + key)
    require(env.get('GITHUB_EVENT_NAME') in ('workflow_run', 'workflow_dispatch'), 'Unexpected event')
    sha = env.get('GITHUB_SHA', '')
    require(COMMIT.fullmatch(sha), 'Unexpected commit')
    return sha


def checkout():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=HERE).decode().strip()


def checked(env, read):
    """Release only the current head of main, and only after its push checks passed."""
    sha = identity(env)
    require(checkout() == sha, 'The checkout is not the commit being released')
    require(read('commits/main')['sha'] == sha,
            'main has moved on. The run for the new head of main will release it.')
    rows = read(f'actions/workflows/release-checks.yml/runs?branch=main&event=push&head_sha={sha}')
    rows = rows['workflow_runs']
    expected = dict(head_sha=sha, head_branch='main', event='push', path=CHECKS,
                    status='completed', conclusion='success')
    require(rows and all(rows[0].get(k) == v for k, v in expected.items())
            and rows[0]['head_repository']['full_name'] == REPO,
            'The latest release-checks push run for this commit did not pass')
    return sha


def upstream(path):
    """Read another public repository, such as the course."""
    return json.loads(subprocess.check_output(['gh', 'api', path]))


def on_main(m):
    """The course revision must be on the course's main, where its review happened."""
    course = m['course']
    status = upstream(f"repos/{course['repository']}/compare/{course['revision']}...main")['status']
    # ahead: main has the revision and more. identical: the revision is main.
    require(status in ('ahead', 'identical'), f"Course revision is not on main of {course['repository']}")


def listing(data):
    """Read SHA256SUMS rows as C Foundry's release.py does."""
    rows = {}
    for line in data.splitlines():
        found = ROW.fullmatch(line)
        require(found and found[2] not in rows, 'Malformed inventory row')
        rows[found[2]] = found[1]
    require(rows, 'Empty inventory')
    return rows


def reviewed(m):
    """The course's own lesson pins, course.sha256 at the course revision."""
    course = m['course']
    blob = upstream(f"repos/{course['repository']}/contents/course.sha256?ref={course['revision']}")
    require(blob['encoding'] == 'base64', 'Unexpected course.sha256')
    return listing(base64.b64decode(blob['content']).decode())


def lessons(inventory, m, pins):
    """Refuse a bundle the course would refuse: lessons as reviewed, extra files only under RUNTIME."""
    prefix = m['course']['repository'].split('/')[1] + '/'
    rows = listing(inventory.decode())
    mirror = [name for name in rows if not name.startswith(prefix)]
    require(len(mirror) == 1 and mirror[0].startswith(MIRROR), 'Expected one shared source row')
    shipped = {name[len(prefix):]: pin for name, pin in rows.items() if name.startswith(prefix)}
    for name, pin in pins.items():
        require(shipped.get(name) == pin, 'Lesson differs from course.sha256: ' + name)
    for name in shipped:
        require(name in pins or name.startswith(RUNTIME), 'Unreviewed course file ' + name)
    require('release.json' not in shipped, 'The inventory uses the course marker path')


def releases(read, tag):
    """Every release for the tag that this token can see. Drafts need contents: write."""
    rows, page = [], 1
    while True:
        batch = read(f'releases?per_page=100&page={page}')
        rows += [r for r in batch if r['tag_name'] == tag]
        if len(batch) < 100:
            return rows
        page += 1


def tagged(read, tag):
    return [r for r in read('git/matching-refs/tags/'+tag) if r['ref'] == 'refs/tags/'+tag]


def harness(path):
    """The shared revision that the course build pins as REV in its build.py."""
    found = re.findall(r"^REV = '([0-9a-f]{40})'$", Path(path).read_text(), re.M)
    require(len(found) == 1, 'Expected one REV line with a full commit in the course build.py')
    return found[0]


def site(m):
    return f"https://snowch-labs.github.io/{m['course']['repository'].split('/')[1]}/linux/site/"


def fingerprints(bundle, inventory, m):
    """Recompute build.sh's fixed inventory and profile digests from the bundle."""
    course = m['course']['repository'].split('/')[1]
    varying = tuple(f'  {course}/linux/site/{name}'.encode() for name in VARIES)
    lines = inventory.split(b'\n')
    if lines[-1] == b'':
        lines.pop()
    fixed = hashlib.sha256(b''.join(line+b'\n' for line in lines if not line.endswith(varying))).hexdigest()
    folder = f'web/{course}/linux/site/'
    trial = bundle.extractfile(folder+'trial.mjs').read().decode()
    head, tail = 'export const spec=', ',options={tiny:true,stdin:true};\n'
    require(trial.startswith(head) and trial.endswith(tail), 'Unexpected trial.mjs')
    # JSON.stringify([SITE_URL, spec]). The spec text in trial.mjs is JSON.stringify(spec).
    binding = '[' + json.dumps(site(m), ensure_ascii=False) + ',' + trial[len(head):-len(tail)] + ']'
    suffix = ('export const hosted=' + json.dumps(binding, ensure_ascii=False) + ';\n').encode()
    profile = bundle.extractfile(folder+'profile-data.mjs').read()
    require(profile.endswith(suffix), 'The profile does not end with its hosted binding')
    return fixed, hashlib.sha256(profile[:-len(suffix)]).hexdigest()


def inspect(root, m):
    """Check the pair agrees with itself and with any pins in the manifest."""
    for name in ('source.tar', 'offline.tar', 'SHA256SUMS'):
        require((root/name).is_file() and not (root/name).is_symlink(), 'Missing '+name)
    with (root/'source.tar').open('rb') as stream:
        source = digest(stream)
    with (root/'offline.tar').open('rb') as stream:
        offline = digest(stream)
    inventory = hashlib.sha256((root/'SHA256SUMS').read_bytes()).hexdigest()
    web = 'web/' + m['course']['repository'].split('/')[1] + '/'
    layout = ('source.tar', 'SHA256SUMS', web+'index.html', *(web+'linux/site/'+n for n in VARIES[1:]))
    notices = (*NOTICES, *(web+'review/'+n for n in LICENCES))
    with tarfile.open(root/'offline.tar', 'r:') as bundle:
        members = {e.name: e for e in bundle.getmembers()}
        require(all(n in members and members[n].isfile() for n in layout), 'The bundle layout changed')
        require(all(n in members and members[n].isfile() for n in notices),
                'The bundle must carry OFFLINE.md, BUILD-LICENSE.txt and the GPL and LGPL texts')
        require(digest(bundle.extractfile('source.tar')) == source, 'Embedded source differs')
        require(digest(bundle.extractfile('SHA256SUMS')) == inventory, 'Embedded inventory differs')
        fixed, profile = fingerprints(bundle, (root/'SHA256SUMS').read_bytes(), m)
    require(pins(m).get('source_sha256', source) == source, 'Source differs from the manifest pin')
    require(pins(m).get('fixed_inventory_sha256', fixed) == fixed,
            'Fixed inventory differs from the manifest pin')
    require(pins(m).get('profile_sha256', profile) == profile, 'Profile differs from the manifest pin')
    sizes = {kind: (root/(kind+'.tar')).stat().st_size for kind in ('source', 'offline')}
    return dict(inventory=inventory, files={m['assets']['source']: [sizes['source'], source],
                                            m['assets']['offline']: [sizes['offline'], offline]})


def candidate(value, m):
    """Read the build job's result and reject anything but the expected shape."""
    require(text(value) and value, 'No build result. Check the build job.')
    c = json.loads(value)
    require(isinstance(c, dict) and set(c) == {'inventory', 'files'}
            and text(c['inventory']) and DIGEST.fullmatch(c['inventory'])
            and isinstance(c['files'], dict) and set(c['files']) == set(m['assets'].values())
            and all(isinstance(v, list) and len(v) == 2 and type(v[0]) is int and v[0] > 0
                    and text(v[1]) and DIGEST.fullmatch(v[1]) for v in c['files'].values()),
            'Unexpected build result')
    return c


def base(m):
    return f"https://github.com/{REPO}/releases/download/{m['tag']}/"


def render(m, c, sha):
    """Fill the reviewed notes with the digests of the files that were built."""
    values = dict(tag=m['tag'], title=m['title'], revision=sha, inventory_sha256=c['inventory'],
                  course=m['course']['revision'], course_repository=m['course']['repository'])
    for kind, name in m['assets'].items():
        values.update({kind+'_name': name, kind+'_url': base(m)+name,
                       kind+'_size': str(c['files'][name][0]), kind+'_sha256': c['files'][name][1]})
    notes = (HERE/m['notes']).read_text().strip()
    for key, value in values.items():
        notes = notes.replace('{{'+key+'}}', value)
    require('{{' not in notes and '}}' not in notes, 'Unknown placeholder in the release notes')
    require(WARNING in notes and SECRETS in notes,
            'The release notes must keep the trusted-code and secrets warnings')
    require(all(c['files'][n][1] in notes for n in c['files']) and c['inventory'] in notes,
            'The release notes must state both file digests and the inventory')
    return notes


def placeholder(env, c):
    return f"{MARK}. Run {env['GITHUB_RUN_ID']}. Inventory SHA-256 {c['inventory']}"


def validate(row, m, c, sha, body, draft, suspended=False):
    """Check one release against the expected metadata and files. body None skips the notes."""
    require(row['tag_name'] == m['tag'] and row['target_commitish'] == sha and row['draft'] is draft
            and row['prerelease'] is True and row['name'] == m['title'] and row['author']['login'] == BOT
            and (body is None or row['body'].replace('\r\n', '\n').strip() == body),
            'Release metadata changed')
    seen = set()
    for a in row['assets']:
        name = a['name']
        require(name in c['files'] and name not in seen and a['state'] == 'uploaded'
                and a['size'] == c['files'][name][0] and a['digest'] == 'sha256:'+c['files'][name][1]
                and (draft or a['browser_download_url'] == base(m)+name), 'Unexpected release asset')
        seen.add(name)
    require(seen == ({m['assets']['source']} if suspended else set(c['files'])), 'Incomplete release')


def fetch(opener, url, size, pin):
    with opener.open(url, timeout=120) as response:
        require(response.status == 200, 'Unexpected download status')
        total, sha = 0, hashlib.sha256()
        while chunk := response.read(1024*1024):
            total += len(chunk)
            require(total <= size, 'Public file is too large: ' + url)
            sha.update(chunk)
    if total < size:
        raise OSError('Download ended early')
    require(sha.hexdigest() == pin, 'Public bytes differ: ' + url)


def anonymous(m, c):
    """Download both public files without credentials and compare every byte.

    Missing, slow and cut-off downloads are retried for several minutes.
    Complete but different bytes fail at once.
    """
    opener = urllib.request.build_opener(delivery.TrustedRedirect)
    for name, (size, pin) in c['files'].items():
        for attempt in range(1, ATTEMPTS+1):
            try:
                fetch(opener, base(m)+name, size, pin)
                break
            except (OSError, http.client.HTTPException) as error:
                print(f'Download {attempt} of {name} failed: {error!r}', flush=True)
                require(attempt < ATTEMPTS, f'Could not download {name} after {ATTEMPTS} attempts')
                time.sleep(WAIT * attempt)
        print('Verified anonymous download', name, pin, flush=True)


def state(read, rid):
    for attempt in range(4):
        try:
            return read(f'releases/{rid}')
        except (OSError, subprocess.CalledProcessError, ValueError):
            if attempt == 3:
                raise
            time.sleep(5)


def settled(look, what):
    """Retry a read until it answers. Read errors and lag are retried. A wrong answer fails at once."""
    for attempt in range(1, READS+1):
        try:
            found = look()
        except (OSError, subprocess.CalledProcessError, ValueError) as error:
            found = None
            print(f'Read {attempt} of {what} failed: {error!r}', flush=True)
        if found is not None:
            return found
        if attempt < READS:
            time.sleep(READ_WAIT)
    raise Unsure(f'GitHub did not show {what} after {READS} reads')


def remove(path):
    subprocess.run(['gh', 'api', '-X', 'DELETE', f'repos/{REPO}/{path}'], check=True)


def withdraw(read, m, rid):
    """Delete only the binary bundle. The complete source stays public."""
    row = state(read, rid)
    if row['draft']:
        return
    for a in row['assets']:
        if a['name'] == m['assets']['offline']:
            remove(f"releases/assets/{a['id']}")
    row = state(read, rid)
    require(not row['draft'] and [a['name'] for a in row['assets']] == [m['assets']['source']],
            'Could not confirm that the bundle is withdrawn and the source kept')
    print('::error::Bundle withdrawn. Complete source kept. The owner must decide what happens next.')


def guarded(read, m, rid, step):
    """Run a step on a public release. On a definite failure withdraw the bundle and fail."""
    try:
        step()
    except Unsure:
        # Withdrawing needs the same API that did not answer. A public bundle has its source beside it.
        print('::error::Publication not confirmed and nothing withdrawn. Re-run the workflow to verify it.')
        raise
    except BaseException:
        try:
            withdraw(read, m, rid)
        except BaseException:
            print('::error::Owner action needed now. Check the bundle is withdrawn and the source is public.')
            raise
        raise


def summary(env, m, c, sha, heading):
    rows = ''.join(f'| `{name}` | {size} | `{pin}` |\n' for name, (size, pin) in c['files'].items())
    inventory = f"`{c['inventory']}`" if c.get('inventory') else 'see the release notes'
    with open(env['GITHUB_STEP_SUMMARY'], 'a') as out:
        out.write(f"## {heading} {m['tag']}\n\n| File | Bytes | SHA-256 |\n|---|---|---|\n{rows}\n"
                  f"- Inventory SHA-256: {inventory}\n- Shared commit: `{sha}`\n"
                  f"- Course: `{m['course']['repository']}` at `{m['course']['revision']}`\n"
                  f"- Release author: `{BOT}`. Consumers may also require the tag's commit on shared `main`"
                  f" and a successful `{WORKFLOW}` run for it, with its `publish` job successful.\n")


def emit(env, values):
    with open(env['GITHUB_OUTPUT'], 'a') as out:
        for name, value in values.items():
            require('\n' not in value, 'Unexpected output')
            out.write(f'{name}={value}\n')


def plan(env, read):
    """Decide what this run does: nothing, build and publish, or verify a published release."""
    identity(env)
    m = load()
    if m is None:
        emit(env, dict(action='none'))
        print('manifest.json is null. Nothing to release.')
        return
    checked(env, read)
    on_main(m)
    if any(not r['draft'] for r in releases(read, m['tag'])):
        action = 'verify'
    else:
        require(not tagged(read, m['tag']), f"Tag {m['tag']} exists but has no published release")
        sample = dict(inventory='a'*64, files={n: [1, str(i)*64] for i, n in enumerate(m['assets'].values())})
        render(m, sample, '0'*40)
        action = 'build'
    emit(env, dict(action=action, repository=m['course']['repository'], revision=m['course']['revision'],
                   site=site(m),
                   fixed=pins(m).get('fixed_inventory_sha256', ''),
                   profile=pins(m).get('profile_sha256', ''),
                   source=pins(m).get('source_sha256', '')))
    print('Action', action, 'for', m['tag'])


def seal(env, root=SEALED):
    """Record what the build produced, for the publish job to compare against."""
    m = load()
    require(m is not None, 'Nothing to release')
    c = inspect(root, m)
    emit(env, dict(candidate=json.dumps(c, sort_keys=True)))
    print('Built', json.dumps(c, sort_keys=True))


def recheck(env, read, m, row):
    """Verify an earlier publication of this tag again. Never change its files."""
    files = {a['name']: [a['size'], a['digest'].removeprefix('sha256:')] for a in row['assets']
             if text(a.get('digest'))}
    require(set(files) == set(m['assets'].values()) and all(DIGEST.fullmatch(pin) for _, pin in files.values()),
            f"{m['tag']} is published but incomplete. The owner must decide what happens next.")
    c = dict(files=files)
    target = read('git/ref/tags/'+m['tag'])['object']
    require(target['type'] == 'commit', 'Unexpected tag object')
    validate(row, m, c, target['sha'], None, draft=False)
    require(all(pin in row['body'] for _, pin in files.values()), 'The notes do not state both digests')
    source = files[m['assets']['source']][1]
    require(pins(m).get('source_sha256', source) == source, 'Source differs from the manifest pin')
    blob = read(f"contents/{MANIFEST}?ref={target['sha']}")
    require(json.loads(base64.b64decode(blob['content'])) == m,
            'The tag does not point at a commit with this manifest')
    # A failed re-check only fails the run. It never withdraws a release that was verified when published.
    anonymous(m, c)
    summary(env, m, c, target['sha'], 'Verified')


def publish(env, read, root):
    """Publish the built pair, or verify an earlier publication of the same tag."""
    identity(env)
    m = load()
    require(m is not None, 'Nothing to release')
    sha = checked(env, read)
    rows = releases(read, m['tag'])
    public = [r for r in rows if not r['draft']]
    if public:
        require(len(public) == 1, 'More than one published release for ' + m['tag'])
        return recheck(env, read, m, public[0])
    require(not tagged(read, m['tag']), f"Tag {m['tag']} exists but has no published release")
    for row in rows:
        require(row['body'].startswith(MARK), f"Unexpected draft {row['id']} for {m['tag']}. Remove it by hand.")
        remove(f"releases/{row['id']}")
        print('Deleted draft', row['id'], 'from an earlier attempt', flush=True)
    c = candidate(env.get('CANDIDATE'), m)
    require(inspect(root, m) == c, 'The downloaded pair differs from what the build job produced')
    lessons((root/'SHA256SUMS').read_bytes(), m, reviewed(m))
    notes = render(m, c, sha)
    body = placeholder(env, c)
    rid = delivery.write('POST', 'releases', dict(tag_name=m['tag'], target_commitish=sha, draft=True,
                                                  prerelease=True, name=m['title'], body=body))['id']
    require(type(rid) is int and rid > 0, 'Unexpected draft')
    (root/'assets').mkdir()
    for kind in ('source', 'offline'):
        path = root/'assets'/m['assets'][kind]
        (root/(kind+'.tar')).rename(path)
        delivery.upload_asset(rid, path, c['files'][path.name][0])
    validate(state(read, rid), m, c, sha, body, draft=True)

    def public():
        row = read(f'releases/{rid}')
        if row['draft']:
            return None  # Not visible yet, or not published.
        validate(row, m, c, sha, notes, draft=False)
        return row

    def tag():
        found = read('git/ref/tags/'+m['tag'])['object']
        require(found['sha'] == sha, 'Wrong public tag')
        return found

    def release():
        try:
            delivery.write('PATCH', f'releases/{rid}',
                           dict(draft=False, prerelease=True, body=notes, make_latest='false'))
        except (OSError, subprocess.CalledProcessError, ValueError) as error:
            # A lost response can mean GitHub already published. Never repeat the change.
            print(f'Publishing returned {error!r}. Reading what GitHub did.', flush=True)
        settled(public, 'the published release')
        settled(tag, 'tag '+m['tag'])
        anonymous(m, c)

    guarded(read, m, rid, release)
    summary(env, m, c, sha, 'Published')


if __name__ == '__main__':
    command = sys.argv[1:]
    if command == ['plan']:
        plan(os.environ, gate.api)
    elif command == ['harness']:
        emit(os.environ, dict(harness=harness(Path('course/build.py'))))
    elif command == ['seal']:
        seal(os.environ)
    elif command == ['publish']:
        publish(os.environ, gate.api, Path(os.environ['PAIR']))
    else:
        sys.exit('Expected plan, harness, seal or publish')
