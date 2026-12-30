# SPDX-License-Identifier: MIT
"""Publish a course's source release from its inventory, on the merge to main.

The course's inventory pins every file by name, size and SHA-256. Review of
the inventory in the pull request is the human check. After the merge, the
reusable workflow .github/workflows/course-source-release.yml runs:

    python3 -B course.py plan               # read only: none, verify or publish (on a pull request: what the merge does)
    python3 -B course.py stage FETCHED OUT  # after the course's fetch: copy exactly the pinned files to OUT
    python3 -B course.py publish OUT        # draft, upload, check, publish, download without signing in

Environment: GITHUB_REPOSITORY (the course), GITHUB_SHA, GITHUB_REF, GITHUB_EVENT_NAME,
INVENTORY (path of the inventory in the course checkout), NOTES (path of the
release notes there), COURSE (the course checkout, default "."), GH_TOKEN.

Inventory (JSON):

    {"release": {"repository": "owner/name", "tag": "...", "title": "...", "target": "<40 hex>"},
     "assets": {"<name>": {"size": 123, "sha256": "<64 hex>"}, ...}}

An asset may give "name" when its file name differs from its key. Other
fields are the course's own and are ignored here.

A published release is never changed or deleted. See README.md, "Course
source releases".

The anonymous download is proved once per release. After every file of
a published release has downloaded without credentials with its size and
SHA-256, publish sets the commit status CONTEXT (prefix plus tag) on the
release's target commit, as github-actions[bot]. plan reads it: a release
that is published and matches, with that status, needs nothing (the cheap
check on each push). Without it, plan says verify, and the publish job
downloads every file and sets it. So no run passes before one run has
downloaded every file anonymously.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'release'))
import publish as delivery  # noqa: E402  (this folder: upload and the trusted redirects)
import pipeline  # noqa: E402  (platform/release: download with retries, settled reads)

COMMIT = re.compile('[0-9a-f]{40}')
DIGEST = re.compile('[0-9a-f]{64}')
TAG = re.compile('[A-Za-z0-9][A-Za-z0-9._-]{0,99}')
NAME = re.compile('[A-Za-z0-9][A-Za-z0-9._-]{0,254}')
REPO = re.compile('[A-Za-z0-9-]+/[A-Za-z0-9._-]+')
MAX_ASSET = 2 * 1024**3 - 1   # GitHub's limit for one release file
MAX_NOTES = 120_000           # GitHub allows 125,000 characters
PAGE = 100
CONTEXT = 'source-release/downloaded/'
BOT = 'github-actions[bot]'


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def sha256(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class Public(SystemExit):
    """A definite failure after the release became public. Nothing is deleted."""


def public_failure(repo, tag, what):
    return Public(
        f'::error::The release {tag} of {repo} is public, but {what}.\n'
        'Nothing was deleted, and nothing should be: published source files are never replaced or deleted.\n'
        f'What to do: open https://github.com/{repo}/releases/tag/{tag} and compare it with the inventory. '
        'Tell the course owner. If a file is wrong or missing, publish the source again under a new tag in a new '
        'pull request, and keep this release. If the release is right and only the check failed, re-run the job: '
        'the release has no download status yet, so the re-run downloads every file again and changes only that '
        'status.')


def load(env):
    """The inventory, as {repository, tag, title, target, notes, assets: {name: (size, sha256)}}."""
    course = Path(env.get('COURSE', '.'))
    data = json.loads((course / env['INVENTORY']).read_text())
    release = data.get('release', {})
    repo = env['GITHUB_REPOSITORY']
    require(REPO.fullmatch(repo or ''), 'GITHUB_REPOSITORY is not owner/name')
    require(release.get('repository', repo) == repo,
            f"The inventory is for {release.get('repository')}, but this runs in {repo}")
    tag, title, target = release.get('tag'), release.get('title'), release.get('target')
    require(isinstance(tag, str) and TAG.fullmatch(tag), f'Bad tag {tag!r} in the inventory')
    require(isinstance(title, str) and title.strip() and len(title) <= 200, 'The inventory needs a title')
    require(isinstance(target, str) and COMMIT.fullmatch(target), 'The inventory needs release.target, a full commit')
    rows = data.get('assets')
    require(isinstance(rows, dict) and rows, 'The inventory lists no assets')
    assets = {}
    for key, pin in rows.items():
        name = pin.get('name', key)
        require(isinstance(name, str) and NAME.fullmatch(name), f'{key}: bad file name {name!r}')
        require(name not in assets, f'{name}: listed twice')
        size, digest = pin.get('size'), pin.get('sha256')
        require(type(size) is int and 0 < size <= MAX_ASSET, f'{name}: bad size {size!r}')
        require(isinstance(digest, str) and DIGEST.fullmatch(digest), f'{name}: bad SHA-256 {digest!r}')
        assets[name] = (size, digest)
    require(len(assets) <= 1000, 'GitHub allows at most 1000 files on a release')
    notes = (course / env['NOTES']).read_text()
    require(notes.strip() and len(notes) <= MAX_NOTES, f"{env['NOTES']}: empty or longer than {MAX_NOTES} characters")
    return dict(repository=repo, tag=tag, title=title, target=target, notes=notes, assets=assets)


# ---------------------------------------------------------------- GitHub, through gh


class Hub:
    """REST reads and writes for one repository. Tests replace it."""

    def __init__(self, repo):
        self.repo = repo

    def get(self, path):
        """The JSON answer, or None for 404."""
        result = subprocess.run(['gh', 'api', f'repos/{self.repo}/{path}'], capture_output=True, text=True)
        if result.returncode:
            if 'HTTP 404' in result.stderr:
                return None
            raise OSError(f'gh api {path}: {result.stderr.strip()}')
        return json.loads(result.stdout)

    def write(self, method, path, fields):
        return delivery.write(method, path, fields, repo=self.repo)

    def delete(self, path):
        subprocess.run(['gh', 'api', '--method', 'DELETE', f'repos/{self.repo}/{path}'], check=True,
                       stdout=subprocess.DEVNULL)

    def upload(self, rid, path, size):
        delivery.upload_asset(rid, path, size, repo=self.repo)

    def download(self, url, size, pin):
        """Download without credentials. Raises pipeline.Unsure on an outage, SystemExit on wrong bytes."""
        opener = urllib.request.build_opener(pipeline.Redirect)
        for attempt in range(1, pipeline.ATTEMPTS + 1):
            try:
                return pipeline.fetch(opener, url, size, pin)
            except (OSError, pipeline.http.client.HTTPException) as error:
                print(f'Download {attempt} of {url} failed: {error!r}', flush=True)
                if attempt == pipeline.ATTEMPTS:
                    raise pipeline.Unsure(f'Could not download {url}') from error
                time.sleep(pipeline.WAIT * attempt)

    def wait(self, seconds):
        time.sleep(seconds)


def pages(hub, path):
    rows, page = [], 1
    while True:
        part = hub.get(f'{path}{"&" if "?" in path else "?"}per_page={PAGE}&page={page}')
        require(isinstance(part, list), f'{path}: not a list')
        rows += part
        if len(part) < PAGE:
            return rows
        page += 1


def listed(hub, rid):
    """The release's files from the paginated assets endpoint: {name: (size, digest, state)}."""
    found = {}
    for a in pages(hub, f'releases/{rid}/assets'):
        require(a['name'] not in found, f"{a['name']}: twice on the release")
        found[a['name']] = (a.get('size'), a.get('digest'), a.get('state'))
    return found


def differences(found, assets):
    """What differs between the release's files and the inventory, in words. Empty when they match exactly."""
    out = []
    for name, (size, digest) in sorted(assets.items()):
        got = found.get(name)
        if got is None:
            out.append(f'{name}: not on the release')
        elif got != (size, 'sha256:' + digest, 'uploaded'):
            out.append(f'{name}: on the release as size {got[0]}, {got[1]}, state {got[2]}; '
                       f'the inventory has size {size}, sha256:{digest}')
    out += [f'{name}: on the release but not in the inventory' for name in sorted(set(found) - set(assets))]
    return out


def tag_ref(hub, tag):
    """The commit the tag names, None if there is no tag. Refuses an annotated tag."""
    rows = hub.get(f'git/matching-refs/tags/{tag}') or []
    row = next((r for r in rows if r['ref'] == f'refs/tags/{tag}'), None)
    if row is None:
        return None
    require(row['object']['type'] == 'commit', f'The tag {tag} is not a plain tag of a commit')
    return row['object']['sha']


def drafts(hub, tag):
    return [r for r in pages(hub, 'releases') if r['tag_name'] == tag and r['draft']]


def published(hub, m):
    """The published release for the tag, or None. Fails if it, or the tag, does not match the inventory."""
    row = hub.get(f"releases/tags/{m['tag']}")
    if row is None or row.get('draft'):
        commit = tag_ref(hub, m['tag'])
        require(commit is None, f"The tag {m['tag']} exists without a published release. Find out where it came "
                f"from. Do not reuse it: publish under a new tag.")
        return None
    problems = differences(listed(hub, row['id']), m['assets'])
    commit = tag_ref(hub, m['tag'])
    if commit != m['target']:
        problems.append(f"the tag names {commit}, the inventory's target is {m['target']}")
    require(not problems, f"The published release {m['tag']} does not match the inventory. It is never changed. "
            f"Publish under a new tag in a new pull request.\n" + '\n'.join(problems))
    if row.get('name') != m['title'] or (row.get('body') or '').replace('\r\n', '\n').strip() != m['notes'].strip():
        print(f"::warning::The published release {m['tag']} has another title or notes than the inventory and "
              f"the notes file. Its files match; the title and notes are not checked further.")
    return row


def downloaded(hub, m):
    """True when a run of this workflow has downloaded every file of the published release without credentials."""
    context = CONTEXT + m['tag']
    for status in pages(hub, f"commits/{m['target']}/statuses"):   # newest first
        if status.get('context') == context:
            return status.get('state') == 'success' and (status.get('creator') or {}).get('login') == BOT
    return False


def on_main(hub, m, sha):
    """The target must be the commit being run or one before it."""
    row = hub.get(f"compare/{m['target']}...{sha}")
    require(row is not None and row['status'] in ('ahead', 'identical'),
            f"The target {m['target']} is not an ancestor of {sha}")


def gates(env, main=True):
    require(COMMIT.fullmatch(env.get('GITHUB_SHA', '')), 'GITHUB_SHA is not a commit')
    require(not main or (env.get('GITHUB_REF') == 'refs/heads/main' and env.get('GITHUB_EVENT_NAME') != 'pull_request'),
            'Source releases publish only from main')


def emit(env, **values):
    if env.get('GITHUB_OUTPUT'):
        with open(env['GITHUB_OUTPUT'], 'a') as out:
            out.writelines(f'{k}={v}\n' for k, v in values.items())


def plan(env, hub=None):
    """Read only. On a pull request too: there it says what the merge will do."""
    gates(env, main=False)
    m = load(env)
    hub = hub or Hub(m['repository'])
    if published(hub, m):
        if downloaded(hub, m):
            print(f"The release {m['tag']} is published and matches the inventory: {len(m['assets'])} files, "
                  f"each downloaded once without signing in (status {CONTEXT + m['tag']}). Nothing to do.")
            emit(env, action='none', tag=m['tag'])
            return 'none'
        print(f"::notice::The release {m['tag']} is published and matches the inventory, but no run has yet "
              f"downloaded every file without signing in. The publish job of a run on main does that.")
        emit(env, action='verify', tag=m['tag'])
        return 'verify'
    on_main(hub, m, env['GITHUB_SHA'])
    if env.get('GITHUB_REF') == 'refs/heads/main' and env.get('GITHUB_EVENT_NAME') != 'pull_request':
        print(f"The release {m['tag']} is not published: fetch and publish {len(m['assets'])} files.")
    else:
        print(f"::notice::The release {m['tag']} has no release and no tag yet. It will be published when this "
              f"merges: {len(m['assets'])} files.")
    emit(env, action='publish', tag=m['tag'])
    return 'publish'


def files(m, folder):
    """Each pinned file in FOLDER has its size and SHA-256. Names the files that differ."""
    problems = []
    for name, (size, digest) in sorted(m['assets'].items()):
        path = Path(folder) / name
        if path.is_symlink() or not path.is_file():
            problems.append(f'{name}: not fetched')
        elif path.stat().st_size != size:
            problems.append(f'{name}: fetched with size {path.stat().st_size}, the inventory has {size}')
        elif sha256(path) != digest:
            problems.append(f'{name}: fetched with another SHA-256 than the inventory')
    return problems


def stage(env, fetched, out):
    """Copy exactly the pinned files, checked, from the fetch's folder to OUT."""
    m = load(env)
    problems = files(m, fetched)
    require(not problems, 'The fetch did not give the pinned files. Nothing is published.\n' + '\n'.join(problems))
    out = Path(out)
    out.mkdir(parents=True)
    for name in m['assets']:
        shutil.copyfile(Path(fetched) / name, out / name)
    require(not files(m, out), 'The copies differ from the fetched files')
    print(f"{len(m['assets'])} files, {sum(s for s, _ in m['assets'].values())} bytes, as the inventory pins them")


def settled(look, what, hub):
    for attempt in range(1, pipeline.READS + 1):
        try:
            found = look()
        except (OSError, subprocess.CalledProcessError, ValueError) as error:
            found = None
            print(f'Read {attempt} of {what} failed: {error!r}', flush=True)
        if found is not None:
            return found
        if attempt < pipeline.READS:
            hub.wait(pipeline.READ_WAIT)
    raise pipeline.Unsure(f'GitHub did not show {what} after {pipeline.READS} reads')


def publish(env, folder, hub=None):
    gates(env)
    m = load(env)
    hub = hub or Hub(m['repository'])
    repo, tag = m['repository'], m['tag']
    if published(hub, m):
        if downloaded(hub, m):
            print(f'The release {tag} is published already, matches the inventory and was downloaded. Nothing changed.')
            return 'none'
        print(f'The release {tag} is published already and matches the inventory. Downloading every file.')
        anonymous(hub, m)
        return 'verified'
    on_main(hub, m, env['GITHUB_SHA'])
    problems = files(m, folder)
    require(not problems, 'The staged files are not the pinned ones. Nothing is published.\n' + '\n'.join(problems))
    for row in drafts(hub, tag):
        again = hub.get(f"releases/{row['id']}")
        if again is not None:
            require(again['draft'] is True and again['tag_name'] == tag, 'A draft became public while being removed')
            hub.delete(f"releases/{row['id']}")
            print(f"Deleted the leftover draft {row['id']} for {tag}")
    draft = hub.write('POST', 'releases', dict(tag_name=tag, target_commitish=m['target'], name=m['title'],
                                                body=m['notes'], draft=True, prerelease=False, make_latest='false'))
    rid = draft['id']
    require(draft['draft'] is True and draft['tag_name'] == tag, 'GitHub did not create a draft')
    for name, (size, _) in sorted(m['assets'].items()):
        hub.upload(rid, Path(folder) / name, size)
    problems = differences(listed(hub, rid), m['assets'])
    require(not problems, f'The draft {rid} does not hold the inventory\'s files. Nothing is public. '
            'The next run deletes the draft and starts again.\n' + '\n'.join(problems))
    # Nobody else may have published or tagged it meanwhile.
    require(hub.get(f'releases/tags/{tag}') is None and tag_ref(hub, tag) is None and
            [r['id'] for r in drafts(hub, tag)] == [rid], f'Another release or tag for {tag} appeared. Nothing is public.')
    row = hub.write('PATCH', f'releases/{rid}', dict(draft=False, make_latest='false'))
    print(f'Published {tag}: https://github.com/{repo}/releases/tag/{tag}', flush=True)
    try:
        row = settled(lambda: (lambda r: r if r and not r['draft'] else None)(hub.get(f'releases/{rid}')),
                      f'the release {tag} as published', hub)
        if row['tag_name'] != tag or row['name'] != m['title']:
            raise public_failure(repo, tag, f"its tag or title is {row['tag_name']!r}, {row['name']!r}")
        commit = settled(lambda: tag_ref(hub, tag), f'the tag {tag}', hub)
        if commit != m['target']:
            raise public_failure(repo, tag, f"its tag names {commit}, not the target {m['target']}")
        problems = differences(listed(hub, rid), m['assets'])
        if problems:
            raise public_failure(repo, tag, 'its files are not the inventory\'s:\n' + '\n'.join(problems))
    except pipeline.Unsure as error:
        raise SystemExit(f'::error::The release {tag} was published, but the check did not finish: {error}. '
                         'Nothing was deleted. Re-run the job: it checks the published release again and downloads '
                         'every file.')
    anonymous(hub, m)
    return 'published'


def anonymous(hub, m):
    """Download every file without credentials, then record that with the commit status. Deletes nothing."""
    repo, tag = m['repository'], m['tag']
    try:
        for name, (size, digest) in sorted(m['assets'].items()):
            try:
                hub.download(f'https://github.com/{repo}/releases/download/{tag}/{name}', size, digest)
            except Public:
                raise
            except SystemExit as error:
                raise public_failure(repo, tag, f'{name} downloads without signing in with other bytes: {error}')
    except pipeline.Unsure as error:
        raise SystemExit(f'::error::The release {tag} is published, but the download without signing in did not '
                         f'finish: {error}. Nothing was deleted. Re-run the job: until a run has downloaded every '
                         'file, each run on main downloads them again, and no run passes.')
    hub.write('POST', f"statuses/{m['target']}", dict(
        state='success', context=CONTEXT + tag,
        description=f"All {len(m['assets'])} files of {tag} downloaded without signing in, sizes and SHA-256 as pinned"[:140]))
    print(f'Downloaded all {len(m["assets"])} files without signing in: each has its size and SHA-256. '
          f'Recorded as the status {CONTEXT + tag} on {m["target"]}.')


def main(argv, env=os.environ):
    if argv == ['plan']:
        plan(env)
    elif argv[:1] == ['stage'] and len(argv) == 3:
        stage(env, argv[1], argv[2])
    elif argv[:1] == ['publish'] and len(argv) == 2:
        publish(env, argv[1])
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
