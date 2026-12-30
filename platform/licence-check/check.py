# SPDX-License-Identifier: MIT
"""Check a course's built site against its inventory of served files.

    python3 -B check.py --site DIR [--course DIR] [--inventory PATH] [--sources PATH]
                        [--conformance PATH] [--shared-git DIR] [--workflows DIR]

The reusable workflow .github/workflows/course-licence-check.yml runs it on every
pull request and push to a course's main. It uses the Python standard library only.
Paths given relative are read from --course (default: the current directory).

It fails, naming the file and what is missing, when:

- a served file is not in the inventory, an entry matches nothing, or a file matches
  two patterns (every served file needs exactly one entry);
- an entry has no licence (an SPDX expression, or parts with their licences), no
  origin, or not what its origin needs: an upstream file its source URL and
  SHA-256, a generated file the inputs it is made from, which must exist;
- a served file's SHA-256 differs from its entry's;
- a copyleft part or file (COPYLEFT: the GPL family, LGPL, AGPL, GFDL, MPL, EPL,
  CPL, CDDL, EUPL, OSL and similar) has no source, or its source is not pinned:
  an asset of the course's source release inventory with size and SHA-256, or a
  file the site serves whose SHA-256 the inventory pins;
- a served page does not link to one of the course's notices, or cannot reach the
  reporting route of shared's licence policy (REPORT) from the page or from a notice
  it links to; a bundle (an archive or a program) has no notice with the route;
- with --conformance, CONFORMANCE.json fails shared's validator, with the rules of
  the shared revision it pins (read from --shared-git when given);
- with --workflows, the course's workflows do not call this check as LC-27 asks
  (callers.py).

A passing check is technical evidence, not a legal opinion. It cannot tell whether a
licence was read correctly, whether a source builds the binary it is listed for, or
whether a file marked as the course's own really is. Those stay with the reviews in
docs/licensing-checklist.md (LC-1, LC-2, LC-25) and the independent licensing review.
"""
import argparse
import hashlib
import html.parser
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import urllib.parse

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent.parent
SHARED_REPOSITORY = 'snowch-labs/course-and-lab-shared'
# The reporting route of docs/licence-compliance-and-remediation.md ("Report a concern"). A page
# reaches it when it links here, or links a notice whose text has this address.
REPORT = f'https://github.com/{SHARED_REPOSITORY}/blob/main/docs/licence-compliance-and-remediation.md'
ORIGINS = ('course', 'upstream', 'generated', 'licence-text', 'source')
ENTRY_KEYS = {'licence', 'origin', 'sha256', 'upstream', 'inputs', 'source', 'parts', 'notice', 'note'}
PART_KEYS = {'name', 'licence', 'source', 'note'}
TOP_KEYS = {'schema', 'notices', 'manual_sets', 'files', 'exempt_pages'}
# A bundle is an archive or a program. One with others' work in it needs a notice beside it, its own
# entry and its SHA-256.
BUNDLE_SUFFIXES = ('.gz', '.xz', '.bz2', '.zst', '.tar', '.tgz', '.zip', '.7z', '.bin', '.img', '.iso',
                   '.wasm', '.o', '.ko', '.so', '.a', '.elf', '.exe', '.dll', '.jar', '.deb', '.rpm')
# Licences that ask for the source of what they cover, or (GFDL) a transparent copy. A choice that
# offers one of them counts too, which errs on the side of shipping source. Matched at the start of
# a licence id in SPDX ids, Debian copyright short names and plain names.
COPYLEFT = re.compile(
    r'(?<![A-Za-z0-9])(?:A|L)?GPL|(?<![A-Za-z0-9])(?:GFDL|GNU|MPL|EPL|CPL|CDDL|EUPL|OSL|CECILL|SSPL|RPL|'
    r'RPSL|NPL|APSL|QPL|Sleepycat|MS-RL|SimPL|Watcom|Mozilla|Eclipse)', re.I)
UNKNOWN = ('NOASSERTION', 'NONE')
SPDX_ID = re.compile(r'(?:DocumentRef-[A-Za-z0-9.-]+:)?[A-Za-z0-9][A-Za-z0-9.-]*\+?')
DIGEST = re.compile(r'[0-9a-f]{64}')
REVISION = re.compile(r'[0-9a-f]{40}')


def sha256(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


# --- Licences -------------------------------------------------------------------------------

def spdx_problem(expression):
    """None when the text parses as an SPDX licence expression, or a short reason.

    Only the syntax is checked: ids, AND, OR, WITH and brackets. Whether each id is on the SPDX
    list is not, so a misspelt id passes here and is left to review."""
    if not isinstance(expression, str) or not expression.strip():
        return 'it is empty'
    tokens = re.findall(r'\(|\)|[^\s()]+', expression)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def term():
        nonlocal pos
        tok = peek()
        if tok == '(':
            pos += 1
            problem = expr()
            if problem:
                return problem
            if peek() != ')':
                return 'a bracket is not closed'
            pos += 1
            return None
        if tok is None or tok in ('AND', 'OR', 'WITH', ')') or not SPDX_ID.fullmatch(tok):
            return f'"{tok}" is not a licence id' if tok else 'it ends too soon'
        if tok.lower() in ('and', 'or', 'with'):
            return f'"{tok}" must be written {tok.upper()}'
        pos += 1
        if peek() == 'WITH':
            pos += 1
            exception = peek()
            if exception is None or not SPDX_ID.fullmatch(exception) or exception in ('AND', 'OR', 'WITH'):
                return 'WITH needs an exception id'
            pos += 1
        return None

    def expr():
        nonlocal pos
        problem = term()
        while not problem and peek() in ('AND', 'OR'):
            pos += 1
            problem = term()
        return problem

    problem = expr()
    if not problem and pos != len(tokens):
        problem = f'"{tokens[pos]}" is not expected there'
    return problem


def copyleft(licence):
    return bool(COPYLEFT.search(licence or ''))


# --- Served files and patterns ---------------------------------------------------------------

def served_files(site):
    """{path from the site root: Path} of every file under site, hidden files included. A link is
    reported, not followed: Pages serves the file a link points to, which the inventory must name."""
    found, links = {}, []
    for folder, dirs, files in os.walk(site, followlinks=False):
        for name in dirs + files:
            path = Path(folder) / name
            rel = path.relative_to(site).as_posix()
            if path.is_symlink():
                links.append(rel)
            elif name in files:
                found[rel] = path
    return dict(sorted(found.items())), sorted(links)


def pattern_regex(pattern):
    """A path pattern: * and ? within one folder name, **/ for any number of folders, a trailing
    / for everything under a folder."""
    if pattern.endswith('/'):
        pattern += '**'
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out.append('(?:[^/]+/)*')
            i += 3
        elif pattern.startswith('**', i):
            out.append('.*')
            i += 2
        elif pattern[i] == '*':
            out.append('[^/]*')
            i += 1
        elif pattern[i] == '?':
            out.append('[^/]')
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile(''.join(out))


def is_pattern(key):
    return key.endswith('/') or any(c in key for c in '*?')


def is_text(path):
    data = path.read_bytes()
    if b'\0' in data:
        return False
    try:
        data.decode('utf-8')
    except UnicodeDecodeError:
        return False
    return True


def is_bundle(name):
    return name.lower().endswith(BUNDLE_SUFFIXES)


# --- Links in pages ---------------------------------------------------------------------------

class Links(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag in ('a', 'area', 'link'):
            for key, value in attrs:
                if key == 'href' and value:
                    self.hrefs.append(value.strip())


def page_links(path):
    parser = Links()
    parser.feed(path.read_text(encoding='utf-8', errors='replace'))
    return parser.hrefs


def resolve(page, href, files):
    """The served file a link from page opens, or None for another site, a fragment or a missing file."""
    parts = urllib.parse.urlsplit(href)
    if parts.scheme or parts.netloc or not parts.path or parts.path.startswith('/'):
        return None
    target = PurePosixPath(page).parent / urllib.parse.unquote(parts.path)
    stack = []
    for piece in target.parts:
        if piece == '..':
            if not stack:
                return None
            stack.pop()
        elif piece not in ('.', ''):
            stack.append(piece)
    name = '/'.join(stack)
    if href.split('#')[0].split('?')[0].endswith('/') or name == '':
        name = (name + '/index.html').lstrip('/')
    if name in files:
        return name
    if name + '/index.html' in files:
        return name + '/index.html'
    return None


def is_report(href):
    parts = urllib.parse.urlsplit(href)
    return parts.scheme == 'https' and f'{parts.netloc}{parts.path}' == REPORT[len('https://'):]


# --- The check --------------------------------------------------------------------------------

def load_json(path, what, err):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        err(f'{what}: {path} does not exist')
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        err(f'{what}: {path} is not JSON ({error})')
    return None


def source_pins(sources):
    """{pointer: digest} of everything a release: source pointer may name: each asset, and each
    named group of assets (a key of "sources", as Network Lab's sources.json has)."""
    pins, problems = {}, []
    assets = sources.get('assets') if isinstance(sources, dict) else None
    if not isinstance(assets, dict):
        return pins, ['the source release inventory has no assets']
    for name, pin in assets.items():
        if not isinstance(pin, dict) or not DIGEST.fullmatch(str(pin.get('sha256', ''))) \
                or not isinstance(pin.get('size'), int) or isinstance(pin.get('size'), bool):
            problems.append(f'source release inventory: asset {name} needs its size and SHA-256')
        else:
            pins[name] = pin['sha256']
    for key, group in (sources.get('sources') or {}).items():
        names = group.get('assets') if isinstance(group, dict) else None
        if names and all(n in pins for n in names):
            pins[key] = ','.join(pins[n] for n in names)
    return pins, problems


def check_site(site, inventory, course=Path('.'), sources=None):
    """Return the list of problems. An empty list means the site matches its inventory."""
    errors = []
    err = errors.append
    if not isinstance(inventory, dict) or inventory.get('schema') != 1:
        return ['inventory: must be an object with "schema": 1']
    for key in sorted(set(inventory) - TOP_KEYS):
        err(f'inventory: unknown field "{key}"')
    entries = inventory.get('files')
    if not isinstance(entries, dict) or not entries:
        return errors + ['inventory: "files" must map paths or patterns to entries']
    files, links = served_files(site)
    for name in links:
        err(f'{name}: a symbolic link. Serve the file itself')

    # Manual sets built with platform/manuals: the set's checksums.json, in the course, pins each file
    # of the set. Every file it lists must be served with those bytes; any other file under the
    # folder (a course's own reader page, the set's build inputs) needs an entry like any file.
    in_set = {}
    manual_sets = inventory.get('manual_sets') or {}
    if not isinstance(manual_sets, dict):
        err('inventory: "manual_sets" must map folders of the site to the course path of their checksums.json')
        manual_sets = {}
    for prefix, listing in manual_sets.items():
        prefix = prefix.strip('/')
        if not isinstance(listing, str) or listing.startswith('/') or '..' in listing.split('/'):
            err(f'manual set {prefix}: give the path of its checksums.json in the course')
            continue
        listed = load_json(course / listing, f'manual set {prefix}', err)
        digests = listed.get('sha256') if isinstance(listed, dict) else None
        if not isinstance(digests, dict):
            if listed is not None:
                err(f'manual set {prefix}: {listing} has no "sha256" map')
            continue
        for inner, pinned in sorted(digests.items()):
            name = f'{prefix}/{inner}'
            if name not in files:
                err(f'{name}: listed in {listing}, but the site does not serve it')
            elif sha256(files[name]) != pinned:
                err(f'{name}: its SHA-256 is not the one in {listing}')
            else:
                in_set[name] = prefix

    # Every other served file has exactly one entry: its own path, or one pattern.
    exact = {k: v for k, v in entries.items() if not is_pattern(k)}
    patterns = {k: pattern_regex(k) for k in entries if is_pattern(k)}
    matched = {k: [] for k in entries}
    owner = {}
    for name in files:
        if name in in_set:
            continue
        if name in exact:
            owner[name] = name
            matched[name].append(name)
            continue
        hits = [k for k, rx in patterns.items() if rx.fullmatch(name)]
        under_set = next((p for p in manual_sets if name.startswith(p.strip('/') + '/')), None)
        if under_set and hits:
            err(f'{name}: in the manual set folder {under_set}, but neither its checksums.json nor an entry of '
                'its own lists it. A pattern does not cover a file there')
        elif not hits:
            err(f'{name}: served, but the inventory does not list it. Add it with its licence and origin')
        elif len(hits) > 1:
            err(f'{name}: matches more than one pattern ({", ".join(hits)}). Name the file, or make them not overlap')
        else:
            owner[name] = hits[0]
            matched[hits[0]].append(name)
    for key, names in matched.items():
        if not names:
            err(f'{key}: in the inventory, but the site serves no such file')

    pins, problems = source_pins(sources) if sources is not None else ({}, [])
    errors.extend(problems)
    notices = inventory.get('notices')
    if not isinstance(notices, list) or not notices or not all(isinstance(n, str) for n in notices):
        err('inventory: "notices" must list the served files that are the course\'s licence notices')
        notices = []
    for notice in notices:
        if notice not in files:
            err(f'notice {notice}: the site does not serve it')
        elif not is_text(files[notice]):
            err(f'notice {notice}: not a UTF-8 text file')

    sources_kept, referenced = set(), set()
    for key, entry in entries.items():
        label = key
        if not isinstance(entry, dict):
            err(f'{label}: the entry must be an object')
            continue
        for field in sorted(set(entry) - ENTRY_KEYS):
            err(f'{label}: unknown field "{field}"')
        origin = entry.get('origin')
        if origin not in ORIGINS:
            err(f'{label}: origin must be one of {", ".join(ORIGINS)}')
        parts = entry.get('parts')
        if 'licence' in entry:
            problem = spdx_problem(entry['licence'])
            if problem:
                err(f'{label}: licence "{entry["licence"]}" is not an SPDX expression: {problem}')
            elif any(t in UNKNOWN for t in re.findall(r'[^\s()]+', entry['licence'])):
                err(f'{label}: licence {entry["licence"]} is not known. Leave the file out until it is (LC-9)')
        elif not parts:
            err(f'{label}: no licence. Give an SPDX expression, or parts with their licences')
        if parts is not None and (not isinstance(parts, list) or not parts):
            err(f'{label}: parts must be a non-empty list')
            parts = []
        if origin == 'upstream':
            upstream = entry.get('upstream')
            if not isinstance(upstream, dict) or not str(upstream.get('url', '')).startswith('https://'):
                err(f'{label}: an upstream file needs "upstream" with the https "url" of its source')
            for field in sorted(set(upstream or {}) - {'name', 'version', 'url', 'revision'}):
                err(f'{label}: upstream: unknown field "{field}"')
        elif 'upstream' in entry:
            err(f'{label}: only an upstream file has "upstream"')
        if origin == 'generated':
            inputs = entry.get('inputs')
            if not isinstance(inputs, list) or not inputs:
                err(f'{label}: a generated file needs "inputs", the course files it is made from')
            else:
                for item in inputs:
                    if not isinstance(item, str) or not item or item.startswith('/') or '..' in item.split('/'):
                        err(f'{label}: input {item!r} must be a path in the course')
                    elif is_pattern(item):
                        rx = pattern_regex(item)
                        if not any(rx.fullmatch(p.relative_to(course).as_posix())
                                   for p in course.rglob('*') if p.is_file()):
                            err(f'{label}: input {item} matches no file in the course')
                    elif not (course / item).exists():
                        err(f'{label}: input {item} does not exist in the course')
        elif 'inputs' in entry:
            err(f'{label}: only a generated file has "inputs"')

        names = matched.get(key, [])
        pattern = is_pattern(key)
        own = origin in ('course', 'generated')
        bundle = (any(is_bundle(n) for n in names) or bool(parts)) and origin != 'source'
        licences = [entry.get('licence', '')] + [p.get('licence', '') for p in parts or [] if isinstance(p, dict)]
        needs_source = origin not in ('licence-text', 'source') and any(copyleft(lic) for lic in licences)
        if pattern and (origin == 'source' or 'sha256' in entry or needs_source or bundle and not own):
            err(f'{label}: a pattern cannot cover a file pinned by SHA-256, a source file, a copyleft file or a '
                'bundle with others\' work in it. Name each file')
            continue
        if origin == 'source':
            sources_kept.add(key)
        if (origin in ('upstream', 'source') or needs_source or bundle) and not pattern:
            if not DIGEST.fullmatch(str(entry.get('sha256', ''))):
                err(f'{label}: needs its "sha256", the bytes that were reviewed')
        if 'sha256' in entry and not pattern and key in files and DIGEST.fullmatch(str(entry['sha256'])):
            if sha256(files[key]) != entry['sha256']:
                err(f'{label}: its SHA-256 is not the one in the inventory')
        if bundle and not own and not pattern:
            notice = entry.get('notice')
            if not isinstance(notice, str) or notice not in files:
                err(f'{label}: a bundle needs "notice", a served text file beside it with its licences and '
                    'the reporting route')
            elif not is_text(files[notice]) or REPORT not in files[notice].read_text(encoding='utf-8'):
                err(f'{label}: its notice {notice} does not give the reporting route ({REPORT})')
        elif 'notice' in entry and (not bundle or own):
            err(f'{label}: only a bundle with others\' work in it has "notice"')

        def check_source(what, source, binary):
            if not isinstance(source, list) or not source:
                err(f'{what}: copyleft, with no source. List its source: "release:<asset>", "site:<path>" or "self"')
                return
            for pointer in source:
                kind, _, value = str(pointer).partition(':')
                if pointer == 'self':
                    if binary or pattern or key not in files or not is_text(files[key]):
                        err(f'{what}: "self" is only for a text file that is its own source')
                elif kind == 'release':
                    if sources is None:
                        err(f'{what}: its source {pointer} needs the source release inventory (--sources)')
                    elif value not in pins:
                        err(f'{what}: its source {pointer} is not pinned in the source release inventory')
                elif kind == 'site':
                    target = entries.get(value) if value in exact else None
                    if value not in files:
                        err(f'{what}: its source {pointer} is not served')
                    elif target is None or not DIGEST.fullmatch(str(target.get('sha256', ''))):
                        err(f'{what}: its source {pointer} needs its own entry with its sha256')
                    else:
                        referenced.add(value)
                else:
                    err(f'{what}: source {pointer!r} must be "release:<asset>", "site:<path>" or "self"')

        binary = bundle or any(is_bundle(n) for n in names) or (key in files and not is_text(files[key]))
        if needs_source and not parts:
            check_source(label, entry.get('source'), binary)
        elif 'source' in entry and not parts:
            check_source(label, entry.get('source'), binary)
        for i, part in enumerate(parts or []):
            what = f'{label}: part {part.get("name") if isinstance(part, dict) else i + 1}'
            if not isinstance(part, dict):
                err(f'{what}: must be an object')
                continue
            for field in sorted(set(part) - PART_KEYS):
                err(f'{what}: unknown field "{field}"')
            if not part.get('name'):
                err(f'{what}: no name')
            if not isinstance(part.get('licence'), str) or not part['licence'].strip():
                err(f'{what}: no licence')
            elif copyleft(part['licence']) or 'source' in part:
                check_source(f'{what}, under {part["licence"]}' if copyleft(part['licence']) else what,
                             part.get('source'), True)

    for key in sorted(sources_kept - referenced):
        err(f'{key}: a source file that no entry names as its source (site:{key})')

    # Pages: each links a notice, and reaches the reporting route.
    exempt = inventory.get('exempt_pages') or {}
    if not isinstance(exempt, dict):
        err('inventory: "exempt_pages" must map patterns to reasons')
        exempt = {}
    exempt_rx = {}
    for key, reason in exempt.items():
        if not isinstance(reason, str) or len(re.findall(r'\w{2,}', reason)) < 6:
            err(f'exempt_pages {key}: give the reason, in at least six words')
        exempt_rx[key] = pattern_regex(key)
    used = set()
    reaching = {n for n in notices if n in files and is_text(files[n])
                and REPORT in files[n].read_text(encoding='utf-8', errors='replace')}
    for name in files:
        if not name.endswith(('.html', '.htm')) or name in in_set:
            continue
        hits = [k for k, rx in exempt_rx.items() if rx.fullmatch(name)]
        if hits:
            used.update(hits)
            continue
        hrefs = page_links(files[name])
        targets = {resolve(name, h, files) for h in hrefs}
        if not targets & set(notices):
            err(f'{name}: links none of the course\'s notices ({", ".join(notices) or "none listed"})')
        if not any(is_report(h) for h in hrefs) and not targets & reaching:
            err(f'{name}: cannot reach the reporting route. Link {REPORT}#report-a-concern, or a notice that has it')
    for key in exempt:
        if key not in used:
            err(f'exempt_pages {key}: matches no served page')
    return errors


def check_conformance(path, shared_git=None, rules_path=None):
    """shared's validator on CONFORMANCE.json, with the rules of the revision it pins."""
    errors = []
    answers = load_json(path, 'CONFORMANCE.json', errors.append)
    if answers is None:
        return errors
    revision = str(answers.get('shared_revision', '')) if isinstance(answers, dict) else ''
    if rules_path:
        rules = load_json(rules_path, 'rules', errors.append)
    elif shared_git and REVISION.fullmatch(revision):
        result = subprocess.run(['git', '-C', str(shared_git), 'show', f'{revision}:conformance/rules.json'],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return [f'CONFORMANCE.json: shared_revision {revision} is not a commit of shared with '
                    'conformance/rules.json']
        rules = json.loads(result.stdout)
    else:
        rules = load_json(SHARED / 'conformance/rules.json', 'rules', errors.append)
    if rules is None:
        return errors
    sys.path.insert(0, str(SHARED / 'conformance'))
    import validate
    problems, _ = validate.validate(answers, rules)
    return errors + [f'CONFORMANCE.json: {p}' for p in problems]


def inside(course, value, what):
    """A path the caller gave, which must stay inside the course checkout."""
    path = Path(value)
    if path.is_absolute() or '..' in path.parts:
        raise SystemExit(f'{what} must be a path inside the course: {value}')
    return course / path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--course', default='.', help='the course checkout')
    parser.add_argument('--site', required=True, help='the built site, as Pages serves it')
    parser.add_argument('--site-outside', action='store_true',
                        help='--site is a directory outside the course (a downloaded artifact)')
    parser.add_argument('--inventory', default='served-files.json')
    parser.add_argument('--sources', default='', help="the course's source release inventory, if it has one")
    parser.add_argument('--conformance', default='', help='CONFORMANCE.json, to validate')
    parser.add_argument('--shared-git', default='', help="a clone of shared with the course's pinned revision")
    parser.add_argument('--workflows', default='', help="the course's workflows folder, for the LC-27 check")
    args = parser.parse_args(argv)
    course = Path(args.course)
    site = Path(args.site) if args.site_outside else inside(course, args.site, '--site')
    if not site.is_dir():
        raise SystemExit(f'--site {site} is not a folder')
    errors = []
    inventory = load_json(inside(course, args.inventory, '--inventory'), 'inventory', errors.append)
    sources = None
    if args.sources:
        sources = load_json(inside(course, args.sources, '--sources'), 'source release inventory', errors.append)
    if inventory is not None and (not args.sources or sources is not None):
        errors += check_site(site, inventory, course, sources)
    if args.conformance:
        errors += check_conformance(inside(course, args.conformance, '--conformance'),
                                    Path(args.shared_git) if args.shared_git else None)
    if args.workflows:
        sys.path.insert(0, str(HERE))
        import callers
        errors += callers.check(inside(course, args.workflows, '--workflows'),
                                Path(args.shared_git) if args.shared_git else None)
    for error in errors:
        print('error:', error, file=sys.stderr)
    if errors:
        print(f'{len(errors)} problem(s). This check is technical evidence, not a legal opinion.', file=sys.stderr)
        return 1
    files, _ = served_files(site)
    print(f'{len(files)} served files match the inventory. This is technical evidence, not a legal opinion.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
