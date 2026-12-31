# SPDX-License-Identifier: MIT
"""Check a course's built site against its inventory of served files.

    python3 -B check.py --site DIR [--course DIR] [--inventory PATH] [--sources PATH]
                        [--conformance PATH] [--shared-git DIR] [--workflows DIR] [--base-path /name/]

The reusable workflow .github/workflows/course-licence-check.yml runs it on every
pull request and push to a course's main. It uses the Python standard library only.
Paths given relative are read from --course (default: the current directory), and must
stay inside it.

It fails, naming the file and what is missing, when:

- a served file is not in the inventory, an entry matches nothing, or a file matches
  two patterns (every served file needs exactly one entry);
- an entry has no licence (an SPDX expression, or parts with their licences), no
  origin, or not what its origin needs: an upstream file its source URL, a generated
  file the inputs it is made from, which must exist;
- a pattern covers the whole site root, or covers a file that must be named alone: a
  binary, an archive or minified code that the course did not build from named inputs,
  a file pinned by SHA-256, a copyleft file or a source file;
- a served file's SHA-256 differs from its entry's;
- a copyleft part or file (COPYLEFT) has no source, or its source is not pinned: an asset
  of the course's source release inventory with size and SHA-256, or a file the site
  serves whose SHA-256 the inventory pins. A file or part with no source must have a
  licence the check knows needs none (PERMISSIVE): NOASSERTION, free text and unknown
  ids fail (LC-9);
- a served page outside a manual set does not link one of the course's notices, or cannot
  reach the reporting route of shared's licence policy (REPORT) from the page or from a
  notice it links to; a bundle of others' work has no notice beside it with the route;
- a manual set is not one that shared's manual-set tool built and checks
  (platform/manuals/check.py), or the site serves other bytes than its checksums.json;
- a file whose entry says it is the course's own (origin course or generated, by its own path
  or by a pattern) carries another work's licence or copyright mark, or a run of words that the
  course also ships as others' text (others.py), unless an exception names that exact text or
  the entry embeds that permissive text; or it is neither text, a picture nor an archive;
- a holder of the course is a single word or a well-known holder of others' work, or is not on
  the copyright line of its LICENSE and has no reason in the inventory, or is a holder of others'
  work the course ships; a pattern is of origin licence-text; a file that a page embeds has no
  notice among the course's notices;
- a file of origin licence-text is code, a page that is not one of the course's notices or holds a
  script, frame, form, event handler, refresh or javascript: link, or a file that no notice lists
  or names; or it holds licence wording that its own entry does not name, or a run of others' text
  that is not, end to end, licence text the course ships;
- the site serves no files, or the scan of others' text read none: the check never passes on
  nothing;
- with --conformance, CONFORMANCE.json fails shared's validator, with the rules of
  the shared revision it pins, which must be on shared's main (read from --shared-git);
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
sys.path.insert(0, str(HERE))
import others  # noqa: E402
SHARED = HERE.parent.parent
SHARED_REPOSITORY = 'snowch-labs/course-and-lab-shared'
# The reporting route of docs/licence-compliance-and-remediation.md ("Report a concern"). A page
# reaches it when it links here, or links a notice whose text has this address.
REPORT = f'https://github.com/{SHARED_REPOSITORY}/blob/main/docs/licence-compliance-and-remediation.md'
ORIGINS = ('course', 'upstream', 'generated', 'licence-text', 'source')
ENTRY_KEYS = {'licence', 'origin', 'sha256', 'upstream', 'inputs', 'source', 'parts', 'notice', 'note', 'embeds'}
PART_KEYS = {'name', 'licence', 'source', 'note'}
TOP_KEYS = {'schema', 'notices', 'manual_sets', 'files', 'exempt_pages', 'holders', 'others_text'}
# The course's licence file at the root of its checkout, whose copyright lines name the course's
# holders for the scan of others' marks (others.py), with the inventory's "holders".
LICENCE_FILES = ('LICENSE', 'LICENSE.txt', 'LICENSE.md', 'LICENCE', 'LICENCE.txt', 'LICENCE.md', 'COPYING')
PAGE_SUFFIXES = ('.html', '.htm', '.xhtml')
# A bundle is an archive or a program. One with others' work in it needs a notice beside it, its own
# entry and its SHA-256.
BUNDLE_SUFFIXES = ('.gz', '.xz', '.bz2', '.zst', '.lz', '.lz4', '.tar', '.tgz', '.zip', '.7z', '.rar', '.cpio',
                   '.bin', '.img', '.iso', '.qcow2', '.vmdk', '.wasm', '.o', '.ko', '.so', '.a', '.elf', '.exe',
                   '.dll', '.dylib', '.jar', '.class', '.deb', '.rpm', '.apk', '.pyc')
# Pictures a course may draw itself and list under a pattern with origin "course".
def is_picture(name, path):
    """True when the file's name and its first bytes both say it is a PNG, JPEG, GIF, WebP, AVIF or ICO."""
    lower = name.lower()
    with open(path, 'rb') as stream:
        head = stream.read(16)
    if lower.endswith('.png'):
        return head.startswith(b'\x89PNG\r\n\x1a\n')
    if lower.endswith(('.jpg', '.jpeg')):
        return head.startswith(b'\xff\xd8\xff')
    if lower.endswith('.gif'):
        return head.startswith((b'GIF87a', b'GIF89a'))
    if lower.endswith('.webp'):
        return head[:4] == b'RIFF' and head[8:12] == b'WEBP'
    if lower.endswith('.avif'):
        return head[4:8] == b'ftyp' and head[8:12] in (b'avif', b'avis')
    if lower.endswith('.ico'):
        return head[:4] == b'\0\0\1\0'
    return False
# Code whose longest line is longer than this is treated as minified or generated.
MINIFIED_LINE = 2000
CODE_SUFFIXES = ('.js', '.mjs', '.cjs', '.css')
# Licences that ask for the source of what they cover, or (GFDL) a transparent copy. A choice that
# offers one of them counts too, which errs on the side of shipping source. Matched at the start of
# a licence id in SPDX ids, Debian copyright short names and plain names. Share-alike licences for
# content, such as CC-BY-SA and ODbL, ask for no source offer and are not here.
COPYLEFT = re.compile(
    r'(?<![A-Za-z0-9])(?:A|L)?GPL|(?<![A-Za-z0-9])(?:GFDL|GNU|MPL|EPL|CPL|CPAL|CDDL|EUPL|OSL|NPOSL|CECILL|'
    r'SSPL|RPL|RPSL|NPL|APSL|QPL|Sleepycat|MS-RL|SimPL|Watcom|Mozilla|Eclipse|Parity|copyleft-next|'
    r'CERN-OHL-(?:S|W|1)|SPL|SISSL|LiLiQ-R|eCos|IPL|OCLC|UCL|OSET-PL|Frameworx|CUA-OPL|Motosoto|NOKOS|'
    r'LPL|ErlPL|Vim|OCCT-PL|Interbase|YPL|Zimbra|RHeCos|gSOAP|Sendmail-Open-Source)', re.I)
# SPDX ids that ask for no source offer. A file or part with no source must have only these.
# An id that is not here needs a source, or must be added here after review.
PERMISSIVE = {i.lower() for i in (
    '0BSD', 'AFL-2.1', 'AFL-3.0', 'Apache-1.0', 'Apache-1.1', 'Apache-2.0', 'Artistic-2.0', 'Beerware',
    'BlueOak-1.0.0', 'BSD-1-Clause', 'BSD-2-Clause', 'BSD-2-Clause-Patent', 'BSD-3-Clause', 'BSD-3-Clause-Clear',
    'BSD-4-Clause', 'BSD-4-Clause-UC', 'BSD-Source-Code', 'BSL-1.0', 'bzip2-1.0.6', 'CC0-1.0', 'CC-BY-1.0',
    'CC-BY-2.0', 'CC-BY-2.5', 'CC-BY-3.0', 'CC-BY-4.0', 'CC-BY-SA-1.0', 'CC-BY-SA-2.0', 'CC-BY-SA-2.5',
    'CC-BY-SA-3.0', 'CC-BY-SA-4.0', 'CC-PDDC', 'curl', 'FTL', 'HPND', 'ICU', 'IJG', 'Info-ZIP', 'ISC',
    'libpng-2.0', 'Libpng', 'MIT', 'MIT-0', 'MIT-CMU', 'MS-PL', 'NCSA', 'ODbL-1.0', 'OFL-1.1', 'OpenSSL',
    'PHP-3.01', 'PostgreSQL', 'PSF-2.0', 'Python-2.0', 'SGI-B-2.0', 'Spencer-94', 'TCL', 'Unicode-3.0',
    'Unicode-DFS-2015', 'Unicode-DFS-2016', 'Unlicense', 'UPL-1.0', 'W3C', 'W3C-20150513', 'WTFPL', 'X11',
    'Xnet', 'Zlib', 'zlib-acknowledgement', 'ZPL-2.1')}
UNKNOWN = ('NOASSERTION', 'NONE')
SPDX_ID = re.compile(r'(?:DocumentRef-[A-Za-z0-9.-]+:)?[A-Za-z0-9][A-Za-z0-9.-]*\+?')
DIGEST = re.compile(r'[0-9a-f]{64}')
REVISION = re.compile(r'[0-9a-f]{40}')
# The manual-set tool's check, run on each set's folder in the course.
MANUAL_CHECK = [sys.executable, '-I', '-B', str(SHARED / 'platform/manuals/check.py')]
# An exempt_pages pattern may cover at most this share of the site's pages.
MAX_EXEMPT_SHARE = 0.5


def sha256(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


# --- Licences -------------------------------------------------------------------------------

def spdx_problem(expression):
    """None when the text parses as an SPDX licence expression, or a short reason.

    Only the syntax is checked here: ids, AND, OR, WITH and brackets. needs_source says whether
    the ids are ones the check knows."""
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


def licence_ids(expression):
    """The licence ids of an SPDX expression, without the exceptions named after WITH."""
    tokens = re.findall(r'\(|\)|[^\s()]+', expression)
    return [t for i, t in enumerate(tokens)
            if t not in ('(', ')', 'AND', 'OR', 'WITH') and not (i and tokens[i - 1] == 'WITH')]


def needs_source(licence):
    """None when a file under this licence needs no source, or why it does: a copyleft id, or a
    licence that is not an SPDX expression of ids the check knows (PERMISSIVE)."""
    if copyleft(licence):
        return 'copyleft'
    if spdx_problem(licence):
        return 'not an SPDX expression the check knows'
    unknown = [i for i in licence_ids(licence) if i.lower() not in PERMISSIVE]
    if unknown:
        return f'{", ".join(unknown)} is not a licence the check knows needs no source'
    return None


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


def covers_root(pattern):
    """A pattern that would take any file at the top of the site, whatever its name."""
    rx = pattern_regex(pattern)
    return key_outside(pattern) or all(rx.fullmatch(probe) for probe in ('probe.wasm', 'probe.bin', 'probe.x9'))


def key_outside(key):
    """A key that does not name a path from the site root."""
    return key.startswith('/') or '..' in key.split('/')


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


def is_minified(name, path):
    """Code that is not in the form people edit: a .min. file, or a line longer than MINIFIED_LINE."""
    lower = name.lower()
    if '.min.' in lower:
        return True
    if not lower.endswith(CODE_SUFFIXES):
        return False
    with open(path, 'rb') as stream:
        return any(len(line) > MINIFIED_LINE for line in stream)


def compiled(name, path):
    """Why a file is not plain text that someone wrote, or None: a bundle, other binary data, or
    minified code."""
    if is_archive(name, path):
        return 'an archive or a program'
    if not is_text(path):
        return None if is_picture(name, path) else 'not text'
    if is_minified(name, path):
        return 'minified code'
    return None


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


def resolve(page, href, files, base_path=''):
    """The served file a link from page opens, or None for another site, a fragment or a missing file.
    A link from the root (/name/...) resolves when it starts with base_path, the site's own path."""
    parts = urllib.parse.urlsplit(href)
    if parts.scheme or parts.netloc or not parts.path:
        return None
    path = urllib.parse.unquote(parts.path)
    if path.startswith('/'):
        if not base_path or not (path + '/').startswith(base_path):
            return None
        target = PurePosixPath(path[len(base_path):] or '.')
    else:
        target = PurePosixPath(page).parent / path
    stack = []
    for piece in target.parts:
        if piece == '..':
            if not stack:
                return None
            stack.pop()
        elif piece not in ('.', ''):
            stack.append(piece)
    name = '/'.join(stack)
    if parts.path.endswith('/') or name == '':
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


def course_path(course, value):
    """value as a path inside the course, or None when it is not one (absolute, .., or a link out)."""
    if not isinstance(value, str) or not value or value.startswith('/') or '..' in value.split('/'):
        return None
    path = course / value
    try:
        path.resolve().relative_to(Path(course).resolve())
    except ValueError:
        return None
    return path


def check_manual_set(prefix, listing, course, files, err):
    """A manual set that shared's manual-set tool built: its folder in the course has the tool's
    pages.json and packages.lock, the tool's check passes on it, and every file its checksums.json
    lists is text, committed with those bytes and served with them. Returns the served names."""
    in_set = {}
    path = course_path(course, listing)
    if path is None or path.name != 'checksums.json':
        err(f'manual set {prefix}: give the path of its checksums.json in the course')
        return in_set
    folder = path.parent
    listed = load_json(path, f'manual set {prefix}', err)
    digests = listed.get('sha256') if isinstance(listed, dict) else None
    if not isinstance(digests, dict):
        if listed is not None:
            err(f'manual set {prefix}: {listing} has no "sha256" map')
        return in_set
    missing = [n for n in ('pages.json', 'packages.lock') if not (folder / n).is_file()]
    if missing:
        err(f'manual set {prefix}: {", ".join(missing)} missing beside {listing}. Only a set that '
            'platform/manuals built is a manual set here; list other files in "files"')
        return in_set
    tool = subprocess.run(MANUAL_CHECK + [str(folder)], capture_output=True, text=True)
    if tool.returncode != 0:
        lines = [x for x in tool.stdout.splitlines() + tool.stderr.splitlines() if x.strip()]
        for line in lines[:20]:
            err(f'manual set {prefix}: platform/manuals/check.py: {line}')
        return in_set
    for inner, pinned in sorted(digests.items()):
        name = f'{prefix}/{inner}'
        committed = folder / inner
        if not committed.is_file() or committed.is_symlink() or sha256(committed) != pinned:
            err(f'{name}: the course\'s {folder.relative_to(course).as_posix()}/{inner} is not the file '
                f'{listing} pins')
        elif name not in files:
            err(f'{name}: listed in {listing}, but the site does not serve it')
        elif sha256(files[name]) != pinned:
            err(f'{name}: its SHA-256 is not the one in {listing}')
        elif not is_text(files[name]):
            err(f'{name}: a manual set holds text only')
        else:
            in_set[name] = prefix
    return in_set


# The first bytes of archives and programs. A file named as a bundle that does not start with one is
# read as text when it is text, so a name alone cannot hide text from the scan.
ARCHIVE_MAGIC = (b'\x1f\x8b', b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08', b'BZh', b'\xfd7zXZ\x00',
                 b'\x28\xb5\x2f\xfd', b'7z\xbc\xaf\x27\x1c', b'Rar!\x1a\x07', b'\x00asm', b'\x7fELF',
                 b'MZ', b'\xca\xfe\xba\xbe', b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe', b'!<arch>\n',
                 b'\xed\xab\xee\xdb', b'070701', b'070707', b'\xc7\x71', b'LZIP', b'\x04\x22\x4d\x18',
                 b'QFI\xfb', b'KDMV', b'\x89LZO')


def reads_as_text(name, path):
    """True when the file decodes as clean text (others.decode, others.is_clean)."""
    if path.stat().st_size > others.TEXT_LIMIT:
        return False
    text, _ = others.decode(name, path.read_bytes())
    return text is not None and others.is_clean(text)


def is_archive(name, path):
    """An archive or a program: its first bytes say so (ARCHIVE_MAGIC, or "ustar" for tar and
    "CD001" for an ISO image), or its name does (BUNDLE_SUFFIXES), and it does not read as text.
    Neither its name nor its first bytes alone can keep text from being read: "MZ" or "BZh" at the
    start of a page is text."""
    with open(path, 'rb') as stream:
        head = stream.read(32 * 1024 + 8)
    marked = head.startswith(ARCHIVE_MAGIC) or head[257:262] == b'ustar' or b'CD001' in head[32769:32774]
    return (marked or is_bundle(name)) and not reads_as_text(name, path)


def binary(name, path):
    """A picture or an archive, which the scan of others' text does not read."""
    return is_picture(name, path) or is_archive(name, path)


def course_holders(course, inventory, err):
    """(holders, listed): the course's copyright holders, normalised, and those of them that only the
    inventory gives. The holders on the first copyright line of the licence file at the root of the
    course (others.holders_from) count as they are. A name in the inventory's "holders" counts when it
    is on that line too, or when it is given as {"name", "reason"} with a reason of six words or more,
    for a reviewer to judge. Each must pass others.holder_problem."""
    items = inventory.get('holders', [])
    if not isinstance(items, list):
        err('inventory: "holders" must list the names the course\'s own copyright lines give')
        items = []
    own = []
    for name in LICENCE_FILES:
        path = Path(course) / name
        if path.is_file() and not path.is_symlink():
            own = others.holders_from(path.read_text(encoding='utf-8', errors='replace'))
            break
    names, listed = list(own), []
    for item in items:
        name = item.get('name') if isinstance(item, dict) else item
        if not isinstance(name, str) or not others.normal(name):
            err('inventory: each of "holders" is a name, or {"name", "reason"}')
            continue
        if others.normal(name) in [others.normal(n) for n in own]:
            continue
        reason = item.get('reason') if isinstance(item, dict) else None
        if isinstance(item, dict) and set(item) - {'name', 'reason'}:
            err(f'inventory: holder "{name}": unknown field')
        if not isinstance(reason, str) or len(re.findall(r'\w{2,}', reason)) < others.REASON_WORDS:
            err(f'inventory: holder "{name}" is not on the copyright line of the course\'s LICENSE. Give it as '
                f'{{"name", "reason"}}, with why the course\'s own files carry that name, in at least '
                f'{others.REASON_WORDS} words')
            continue
        names.append(name)
        listed.append(others.normal(name))
    holders = []
    for name in names:
        problem = others.holder_problem(name)
        if problem:
            err(f'inventory: holder "{name}" cannot be the course\'s: {problem}')
            listed = [n for n in listed if n != others.normal(name)]
        else:
            holders.append(others.normal(name))
    if not holders:
        err('inventory: no copyright holder for the course. Give "holders", or a LICENSE at the root of the '
            'course with its copyright line')
    return holders, listed


def check_site(site, inventory, course=Path('.'), sources=None, base_path='', notes=None):
    """Return the list of problems. An empty list means the site matches its inventory. Lines for
    the reader of a pass go to notes, when it is a list."""
    errors = []
    err = errors.append
    course = Path(course)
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
    if not files:
        return errors + [f'the site serves no files: {site} is empty. The check never passes on nothing']

    # Manual sets: every file a set's checksums.json lists is served with those bytes. Any other
    # file under the folder (a course's own reader page, the set's build inputs) needs an entry.
    in_set = {}
    manual_sets = inventory.get('manual_sets') or {}
    if not isinstance(manual_sets, dict):
        err('inventory: "manual_sets" must map folders of the site to the course path of their checksums.json')
        manual_sets = {}
    for prefix, listing in manual_sets.items():
        in_set.update(check_manual_set(prefix.strip('/'), listing, course, files, err))

    # Every other served file has exactly one entry: its own path, or one pattern.
    exact = {k: v for k, v in entries.items() if not is_pattern(k)}
    patterns = {k: pattern_regex(k) for k in entries if is_pattern(k)}
    matched = {k: [] for k in entries}
    for key in patterns:
        if covers_root(key):
            err(f'{key}: a pattern that takes any file at the top of the site. Name a folder or a suffix')
    for name in files:
        if name in in_set:
            continue
        if name in exact:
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
    embedded_somewhere = {item for entry in entries.values()
                          if isinstance(entry, dict) and isinstance(entry.get('embeds'), list)
                          for item in entry['embeds'] if isinstance(item, str)}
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
                    if not isinstance(item, str) or course_path(course, item.rstrip('/') or '.') is None:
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
        if 'embeds' in entry:
            embeds = entry['embeds']
            if origin not in ('course', 'generated'):
                err(f'{label}: only a file of the course\'s own has "embeds"')
            elif not isinstance(embeds, list) or not embeds:
                err(f'{label}: "embeds" lists the served upstream files whose text the file holds')
            else:
                own = [i.lower() for i in licence_ids(entry.get('licence', ''))] \
                    if not spdx_problem(entry.get('licence', '')) else []
                for item in embeds:
                    target = entries.get(item) if isinstance(item, str) and not is_pattern(item) else None
                    if not isinstance(target, dict) or target.get('origin') != 'upstream' or item not in files:
                        err(f'{label}: embeds {item!r}, which is not a served file with an exact entry of '
                            'origin upstream')
                        continue
                    theirs = target.get('licence', '')
                    if target.get('parts') or spdx_problem(theirs) or needs_source(theirs):
                        err(f'{label}: embeds {item}, whose licence ({theirs or "in parts"}) needs its source or '
                            'is not one the check knows needs none. Text under it needs an exact entry of its own')
                    elif any(i.lower() not in own for i in licence_ids(theirs)):
                        err(f'{label}: embeds {item} under {theirs}, which its own licence '
                            f'({entry.get("licence")}) does not name')
                    elif not target.get('notice'):
                        err(f'{label}: embeds {item}, whose entry needs "notice": the notice that each page '
                            'holding its text links')

        names = matched.get(key, [])
        pattern = is_pattern(key)
        own = origin in ('course', 'generated')
        bundle = (any(is_bundle(n) for n in names) or bool(parts)) and origin != 'source'
        has_source = bool(entry.get('source')) and not parts
        licence = entry.get('licence', '')
        why = None if origin in ('licence-text', 'source') or parts or not licence else needs_source(licence)
        is_copyleft = origin not in ('licence-text', 'source') and (
            copyleft(licence) or any(copyleft(p.get('licence', '')) for p in parts or [] if isinstance(p, dict)))
        if pattern:
            if origin == 'licence-text':
                err(f'{label}: a pattern cannot be of origin licence-text. Name each licence text and notice')
                continue
            if origin == 'source' or 'sha256' in entry or is_copyleft or why or (bundle and not own):
                err(f'{label}: a pattern cannot cover a file pinned by SHA-256, a source file, a file that '
                    'needs its source or a bundle with others\' work in it. Name each file')
                continue
            if origin != 'generated':
                for name in names:
                    kind = compiled(name, files[name])
                    if kind:
                        err(f'{name}: {kind}, under the pattern {key}. Name it alone, or list it under a '
                            'generated pattern with the inputs that build it')
        if origin == 'source':
            sources_kept.add(key)
        if (origin in ('upstream', 'source') or is_copyleft or bundle) and not pattern:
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
            elif PurePosixPath(notice).parent != PurePosixPath(key).parent:
                err(f'{label}: its notice {notice} is not in the same folder')
            elif not is_text(files[notice]) or REPORT not in files[notice].read_text(encoding='utf-8'):
                err(f'{label}: its notice {notice} does not give the reporting route ({REPORT})')
        elif 'notice' in entry and key in embedded_somewhere and not pattern:
            notice = entry.get('notice')
            if notice not in notices:
                err(f'{label}: its notice {notice!r} must be one of the course\'s "notices"')
        elif 'notice' in entry and (not bundle or own):
            err(f'{label}: only a bundle with others\' work in it, or a file that a page embeds, has "notice"')

        def check_source(what, source):
            if not isinstance(source, list) or not source:
                err(f'{what}: needs its source. List it: "release:<asset>", "site:<path>" or "self"')
                return
            for pointer in source:
                kind, _, value = str(pointer).partition(':')
                if pointer == 'self':
                    reason = ('a pattern' if pattern else 'not served' if key not in files
                              else 'generated' if origin == 'generated' else compiled(key, files[key])
                              or (None if is_text(files[key]) else 'not text'))
                    if reason:
                        err(f'{what}: "self" is only for text that people wrote and edit, not {reason}')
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

        if not parts and (why or has_source):
            check_source(f'{label} ({why})' if why else label, entry.get('source'))
        if parts and 'source' in entry:
            err(f'{label}: with parts, each part gives its own source')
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
                continue
            part_why = needs_source(part['licence'])
            if part_why or part.get('source'):
                check_source(f'{what}, under {part["licence"]} ({part_why})' if part_why else what,
                             part.get('source'))
    for key in sorted(sources_kept - referenced):
        err(f'{key}: a source file that no entry names as its source (site:{key})')

    # Pages outside manual sets: each links a notice, and reaches the reporting route. A set's pages
    # carry their own notices (platform/manuals); the course's pages link to the set.
    exempt = inventory.get('exempt_pages') or {}
    if not isinstance(exempt, dict):
        err('inventory: "exempt_pages" must map patterns to reasons')
        exempt = {}
    pages = [n for n in files if n.lower().endswith(PAGE_SUFFIXES) and n not in in_set]
    exempt_rx, used = {}, {}
    for key, reason in exempt.items():
        if not isinstance(reason, str) or len(re.findall(r'\w{2,}', reason)) < 6:
            err(f'exempt_pages {key}: give the reason, in at least six words')
        exempt_rx[key] = pattern_regex(key)
        used[key] = 0
    reaching = {n for n in notices if n in files and is_text(files[n])
                and REPORT in files[n].read_text(encoding='utf-8', errors='replace')}
    for name in pages:
        hits = [k for k, rx in exempt_rx.items() if rx.fullmatch(name)]
        if hits:
            for k in hits:
                used[k] += 1
            continue
        hrefs = page_links(files[name])
        targets = {resolve(name, h, files, base_path) for h in hrefs}
        if not targets & set(notices):
            err(f'{name}: links none of the course\'s notices ({", ".join(notices) or "none listed"})')
        if not any(is_report(h) for h in hrefs) and not targets & reaching:
            err(f'{name}: cannot reach the reporting route. Link {REPORT}#report-a-concern, or a notice that has it')
    exempted = sum(1 for name in pages if any(rx.fullmatch(name) for rx in exempt_rx.values()))
    for key, count in used.items():
        if not count:
            err(f'exempt_pages {key}: matches no served page')
    if exempted > MAX_EXEMPT_SHARE * len(pages):
        err(f'exempt_pages: exempt {exempted} of {len(pages)} pages. An exemption is for a few pages')

    # Others' text in the files the inventory calls the course's own (others.py).
    entry_of = {name: key for key, names in matched.items() for name in names}
    records = {f'{prefix.strip("/")}/{name}' for prefix in manual_sets
               for name in ('pages.json', 'packages.lock', 'checksums.json')}
    def links(page):
        return {resolve(page, h, files, base_path) for h in page_links(files[page])}
    holders, listed = course_holders(course, inventory, err)
    found, said = others.scan(files, entry_of, entries, in_set, holders,
                              inventory.get('others_text') or {}, binary, copyleft, links,
                              notices=set(notices), records=records & set(entry_of), listed=listed)
    errors.extend(found)
    if isinstance(notes, list):
        notes.extend(said)
    return errors


def check_conformance(path, shared_git=None, rules_path=None):
    """shared's validator on CONFORMANCE.json, with the rules of the revision it pins, which must be
    on shared's main when shared_git is given."""
    errors = []
    answers = load_json(path, 'CONFORMANCE.json', errors.append)
    if answers is None:
        return errors
    revision = str(answers.get('shared_revision', '')) if isinstance(answers, dict) else ''
    if rules_path:
        rules = load_json(rules_path, 'rules', errors.append)
    elif shared_git and REVISION.fullmatch(revision):
        on_main = subprocess.run(['git', '-C', str(shared_git), 'merge-base', '--is-ancestor', revision, 'origin/main'],
                                 capture_output=True, text=True)
        if on_main.returncode != 0:
            return [f'CONFORMANCE.json: shared_revision {revision} is not a commit on shared\'s main']
        result = subprocess.run(['git', '-C', str(shared_git), 'show', f'{revision}:conformance/rules.json'],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return [f'CONFORMANCE.json: shared_revision {revision} has no conformance/rules.json']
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
    """A path the caller gave, which must stay inside the course checkout, links resolved."""
    path = course_path(Path(course), value.rstrip('/') or '.') if value not in ('', '.') else Path(course)
    if path is None:
        raise SystemExit(f'{what} must be a path inside the course: {value}')
    return path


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
    parser.add_argument('--base-path', default='',
                        help='the path the site is served at, such as /network-lab/, for links from the root')
    args = parser.parse_args(argv)
    course = Path(args.course)
    site = Path(args.site) if args.site_outside else inside(course, args.site, '--site')
    if not site.is_dir():
        raise SystemExit(f'--site {site} is not a folder')
    base_path = args.base_path
    if base_path and not (base_path.startswith('/') and base_path.endswith('/')):
        raise SystemExit('--base-path must start and end with /')
    errors = []
    inventory = load_json(inside(course, args.inventory, '--inventory'), 'inventory', errors.append)
    sources = None
    if args.sources:
        sources = load_json(inside(course, args.sources, '--sources'), 'source release inventory', errors.append)
    notes = []
    if inventory is not None and (not args.sources or sources is not None):
        errors += check_site(site, inventory, course, sources, base_path, notes)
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
    for note in notes:
        print(note)
    print(f'{len(files)} served files match the inventory. This is technical evidence, not a legal opinion.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
