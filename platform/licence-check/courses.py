# SPDX-License-Identifier: MIT
"""LC-27, checked from shared: every course calls the shared licence check, or is pending with an
open adoption issue.

    python3 -B courses.py [--registry courses.json] [--shared-git DIR] [--report FILE]

.github/workflows/licence-check-courses.yml runs this on every pull request and push to shared's
main and once a day. It reads, through GitHub's REST API with a read-only token:

- each course in the registry (courses.json): the workflows on its default branch, which it checks
  with callers.py exactly as the course's own run of the check would; its CONFORMANCE.json; and,
  for a pending course, its adoption issue;
- the organisation's public repositories, and the course links on its home page, to find a course
  that is not in the registry.

It fails, with one line per course, when:

- an adopted course's workflows do not call the check as LC-27 asks (callers.py);
- a pending course's adoption issue is missing, closed, in another repository or a pull request;
- a pending course's "until" date (YYYY-MM-DD, UTC) has passed and its workflows still fail callers.py;
- a pending course answers LC-27 "meets" in its CONFORMANCE.json while its workflows fail callers.py;
- a public repository of the organisation with GitHub Pages or a CONFORMANCE.json, or a course
  linked from the organisation's home page, is not in the registry as a course or a non-course;
- the registry is malformed, or any API call fails: an answer it cannot read is a failure, never a
  pass.

It cannot see private repositories, which the token cannot list; none serves Pages today. Notes,
such as a pending course that now calls the check, are printed but do not fail the run. The report
shows a pending course as "pending until <date>" (or "no date set") with the number of problems it
still has to fix, never as "ok".
"""
import argparse
import base64
import contextlib
import datetime
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import callers  # noqa: E402

REPO = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+')
STATUSES = ('adopted', 'pending')
RULE = 'LC-27'


class ApiError(Exception):
    pass


class Api:
    """GitHub's REST API, read only. get() returns the decoded JSON, or None for a 404 when
    missing_ok; any other answer raises ApiError."""

    def __init__(self, token, base='https://api.github.com'):
        self.token, self.base = token, base.rstrip('/')

    def get(self, path, missing_ok=False):
        url = path if path.startswith('https://') else f'{self.base}/{path.lstrip("/")}'
        items, many = [], False
        while url:
            request = urllib.request.Request(url, headers={
                'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28',
                'User-Agent': 'course-licence-check', **({'Authorization': f'Bearer {self.token}'} if self.token else {})})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    data = json.load(response)
                    link = response.headers.get('Link') or ''
            except urllib.error.HTTPError as error:
                if error.code == 404 and missing_ok:
                    return None
                raise ApiError(f'GET {path}: HTTP {error.code}') from None
            except (urllib.error.URLError, OSError, ValueError) as error:
                raise ApiError(f'GET {path}: {error}') from None
            following = re.search(r'<([^>]+)>;\s*rel="next"', link)
            if isinstance(data, list):
                items.extend(data)
                many = True
            elif many:
                raise ApiError(f'GET {path}: a page of the list is not a list')
            else:
                return data
            url = following.group(1) if following else None
        return items


def load_registry(path):
    """(registry, problems)."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        return None, [f'registry {path}: cannot read it ({error})']
    problems = []
    if not isinstance(data, dict) or data.get('schema') != 1:
        return None, [f'registry {path}: must be an object with "schema": 1']
    for key in sorted(set(data) - {'schema', 'org', 'home', 'courses', 'not_courses'}):
        problems.append(f'registry: unknown field "{key}"')
    if not isinstance(data.get('org'), str) or not data['org']:
        problems.append('registry: "org" must name the organisation')
    home = data.get('home')
    if home is not None and (not isinstance(home, str) or not REPO.fullmatch(home.partition(':')[0])
                             or not home.partition(':')[2]):
        problems.append('registry: "home" must be "<owner>/<repo>:<path of the home page>"')
    courses = data.get('courses')
    if not isinstance(courses, dict) or not courses:
        problems.append('registry: "courses" must map each course repository to its status')
        courses = {}
    for repo, entry in courses.items():
        if not REPO.fullmatch(repo):
            problems.append(f'registry: {repo} is not "<owner>/<repo>"')
        if not isinstance(entry, dict) or entry.get('status') not in STATUSES:
            problems.append(f'registry: {repo} needs "status": adopted or pending')
            continue
        for key in sorted(set(entry) - {'status', 'issue', 'until', 'note'}):
            problems.append(f'registry: {repo}: unknown field "{key}"')
        if 'until' in entry and (entry['status'] != 'pending' or until(entry) is False):
            problems.append(f'registry: {repo}: "until" is for a pending course, as YYYY-MM-DD, or empty')
        if entry['status'] == 'pending':
            issue = str(entry.get('issue', ''))
            if not re.fullmatch(rf'https://github\.com/{re.escape(repo)}/issues/[1-9][0-9]*', issue):
                problems.append(f'registry: {repo} is pending, so it needs "issue", an issue in {repo} '
                                '(https://github.com/<owner>/<repo>/issues/<n>)')
    others = data.get('not_courses') or {}
    if not isinstance(others, dict):
        problems.append('registry: "not_courses" must map repositories to the reason each is not a course')
        others = {}
    for repo, reason in others.items():
        if repo in courses:
            problems.append(f'registry: {repo} is both a course and not a course')
        if not isinstance(reason, str) or len(re.findall(r'\w{2,}', reason)) < 6:
            problems.append(f'registry: not_courses {repo}: give the reason, in at least six words')
    return {**data, 'courses': courses, 'not_courses': others}, problems


def until(entry):
    """The date a pending course must have adopted the check by, None when not set, or False
    when it is not a date."""
    value = entry.get('until', '')
    if value == '':
        return None
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        return False
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return False


def contents(api, repo, path, ref, missing_ok=False):
    quoted = urllib.parse.quote(path)
    return api.get(f'repos/{repo}/contents/{quoted}?ref={urllib.parse.quote(ref)}', missing_ok=missing_ok)


def file_text(api, repo, path, ref, missing_ok=False):
    item = contents(api, repo, path, ref, missing_ok)
    if item is None:
        return None
    if not isinstance(item, dict) or item.get('type') != 'file' or item.get('encoding') != 'base64':
        raise ApiError(f'{repo}: {path} is not a file the API returns whole')
    try:
        return base64.b64decode(item.get('content') or '').decode('utf-8')
    except (ValueError, UnicodeDecodeError) as error:
        raise ApiError(f'{repo}: {path} is not UTF-8 text ({error})') from None


def workflow_problems(api, repo, ref, shared_git):
    """callers.py's (problems, notes) on the course's workflows at ref."""
    listing = contents(api, repo, '.github/workflows', ref, missing_ok=True) or []
    if not isinstance(listing, list):
        raise ApiError(f'{repo}: .github/workflows is not a folder')
    with tempfile.TemporaryDirectory() as tmp:
        for item in listing:
            name = str(item.get('name', '')) if isinstance(item, dict) else ''
            if not name.endswith(('.yml', '.yaml')) or '/' in name or name.startswith('.'):
                continue
            text = file_text(api, repo, f'.github/workflows/{name}', ref)
            (Path(tmp) / name).write_text(text, encoding='utf-8')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            problems = [p.replace(tmp, '.github/workflows') for p in callers.check(tmp, shared_git)]
    notes = [line[len('note: '):] for line in out.getvalue().splitlines() if line.startswith('note: ')]
    return problems, notes


def lc27_answer(api, repo, ref):
    """The course's CONFORMANCE.json verdict for LC-27, or None."""
    text = file_text(api, repo, 'CONFORMANCE.json', ref, missing_ok=True)
    if text is None:
        return None
    try:
        answer = json.loads(text).get('answers', {}).get(RULE)
    except (ValueError, AttributeError):
        raise ApiError(f'{repo}: CONFORMANCE.json is not a JSON object') from None
    return answer.get('verdict') if isinstance(answer, dict) else None


def check_course(api, repo, entry, shared_git=None, today=None):
    """(problems, notes, remaining) for one course: remaining is the number of callers.py problems a
    pending course still has to fix."""
    problems, notes = [], []
    info = api.get(f'repos/{repo}')
    if not isinstance(info, dict) or not info.get('default_branch'):
        raise ApiError(f'{repo}: the API gave no default branch')
    ref = info['default_branch']
    if info.get('archived'):
        notes.append(f'{repo}: archived; move it to not_courses if it no longer serves a course')
    found, found_notes = workflow_problems(api, repo, ref, shared_git)
    notes += [f'{repo}: {n}' for n in found_notes]
    if entry['status'] == 'adopted':
        problems += [f'{repo}: {p}' for p in found]
        return problems, notes, 0
    link = str(entry.get('issue', ''))
    number = re.fullmatch(rf'https://github\.com/{re.escape(repo)}/issues/([1-9][0-9]*)', link)
    issue = api.get(f'repos/{repo}/issues/{number.group(1)}') if number else None
    if not number:
        pass  # load_registry has reported it
    elif not isinstance(issue, dict) or 'pull_request' in issue:
        problems.append(f'{repo}: pending, but {entry["issue"]} is not an issue')
    elif issue.get('state') != 'open':
        problems.append(f'{repo}: pending, but its adoption issue {entry["issue"]} is {issue.get("state")}. '
                        'Reopen it, or adopt the check and mark the course adopted in courses.json')
    due = until(entry)
    if found and due and (today or datetime.datetime.now(datetime.timezone.utc).date()) > due:
        problems.append(f'{repo}: pending until {due}, which has passed, and its workflows still fail {RULE}: '
                        f'{found[0]}')
    if found:
        verdict = lc27_answer(api, repo, ref)
        if verdict == 'meets':
            problems.append(f'{repo}: CONFORMANCE.json answers {RULE} "meets", but its workflows fail it: {found[0]}')
        notes.append(f'{repo}: pending ({link}); {len(found)} problem(s) to fix to adopt, first: {found[0]}')
    else:
        notes.append(f'{repo}: pending, but its workflows now call the check as {RULE} asks. Mark it adopted '
                     'in courses.json')
    return problems, notes, len(found)


def discover(api, registry):
    """Problems for repositories that look like courses but are not in the registry."""
    known = set(registry['courses']) | set(registry['not_courses'])
    org = registry['org']
    problems = []
    for repo in api.get(f'orgs/{org}/repos?type=public&per_page=100'):
        name = repo.get('full_name') if isinstance(repo, dict) else None
        if not name:
            raise ApiError(f'orgs/{org}/repos: an entry has no full_name')
        if name in known or repo.get('archived') or repo.get('fork'):
            continue
        if repo.get('has_pages'):
            problems.append(f'{name}: serves GitHub Pages but is not in courses.json. Add it as a course, '
                            'pending with an adoption issue, or under not_courses with the reason')
        elif contents(api, name, 'CONFORMANCE.json', repo.get('default_branch') or 'HEAD', missing_ok=True):
            problems.append(f'{name}: has a CONFORMANCE.json but is not in courses.json')
    home = registry.get('home')
    if home:
        repo, _, path = home.partition(':')
        info = api.get(f'repos/{repo}')
        page = file_text(api, repo, path, info.get('default_branch') or 'HEAD')
        for link in sorted(set(re.findall(r'href="/([A-Za-z0-9_.-]+)/"', page))):
            if f'{org}/{link}' not in known:
                problems.append(f'{org}/{link}: the home page ({home}) links it, but it is not in courses.json')
    return problems


def run(api, registry_path, shared_git=None, today=None):
    """(problems, notes, lines): lines is the report, one line or more per course."""
    registry, problems = load_registry(registry_path)
    notes, lines = [], []
    if registry is None:
        return problems, notes, problems[:]
    for repo, entry in sorted(registry['courses'].items()):
        if not isinstance(entry, dict) or entry.get('status') not in STATUSES:
            continue
        try:
            found, found_notes, remaining = check_course(api, repo, entry, shared_git, today)
        except ApiError as error:
            found, found_notes, remaining = [f'{repo}: could not read it, so it fails ({error})'], [], 0
        problems += found
        notes += found_notes
        if found:
            state = 'FAIL'
        elif entry['status'] == 'adopted':
            state = 'ok'
        else:
            due = until(entry)
            state = (f'pending until {due}' if due else 'pending, no date set') + \
                (f', {remaining} problem(s) to fix to adopt' if remaining else ', now calls the check')
        lines.append(f'{repo} ({entry["status"]}): {state}')
        lines += [f'  - {p}' for p in found]
    try:
        found = discover(api, registry)
    except ApiError as error:
        found = [f'could not list the organisation\'s repositories, so the run fails ({error})']
    problems += found
    lines += [f'unregistered: {p}' for p in found]
    return problems, notes, lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--registry', default=str(HERE / 'courses.json'))
    parser.add_argument('--shared-git', default='', help='a clone of shared with origin/main, to check pins')
    parser.add_argument('--report', default='', help='write the report here as Markdown')
    args = parser.parse_args(argv)
    api = Api(os.environ.get('GITHUB_TOKEN', ''), os.environ.get('GITHUB_API_URL', 'https://api.github.com'))
    problems, notes, lines = run(api, args.registry, Path(args.shared_git) if args.shared_git else None)
    for line in lines:
        print(line)
    for note in notes:
        print('note:', note)
    for problem in problems:
        print('error:', problem, file=sys.stderr)
    if args.report:
        body = '\n'.join(lines + [''] + [f'note: {n}' for n in notes]).replace('`', "'")
        Path(args.report).write_text(f'{len(problems)} problem(s).\n\n```text\n{body}\n```\n', encoding='utf-8')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
