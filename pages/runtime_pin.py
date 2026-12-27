"""Check the Linux demo's runtime pin, runtime.json, and write its source block.

The demo page starts the runtime-linux release that runtime.json pins, from
that release's own Pages folder. This script runs the course checks of the
runtime release contract, section 5:

1. the tag is a published prerelease pointing at the pinned commit;
2. the release's inventory.json has the pinned SHA-256, and agrees with
   the release's SHA256SUMS;
3. its attestation (run by the workflow with gh attestation verify);
4. Pages serves every Pages row at runtime_url with status 200, no
   redirect and the listed bytes, and every source file downloads
   anonymously: by size on pull requests, in full before a deploy and
   weekly;
5. the static HTML rules for the demo page (see check_html);
6. the built site holds no file of the runtime. The site's own MIT licence
   files may have the same bytes as the runtime's `licence` row.

Adapted from C Foundry's runtime_pin.py at 2e6c8a3, under the same owner's
MIT licence.

Usage, from the repository root:
  runtime_pin.py pin                  check runtime.json alone
  runtime_pin.py release DIR          fetch the release's inventory.json and
                                      SHA256SUMS into DIR and run checks 1-2
  runtime_pin.py archive              check the offline archive Settings names
  runtime_pin.py lists DIR            fetch and check those two files only,
                                      without the GitHub API
  runtime_pin.py pages DIR            check 4, Pages rows (needs DIR)
  runtime_pin.py sources DIR [--full] check 4, source files
  runtime_pin.py runtime DIR          unpack the version folder from the
                                      release's offline archive into DIR and
                                      check every file (for the browser test)
  runtime_pin.py site DIR SITE        check 6 on a built site
  runtime_pin.py fill DIR             write the block into the demo's pages
  runtime_pin.py html DIR             check 5 on the demo's pages
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import html
import html.parser
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request

PIN = Path('runtime.json')
# Every page that can start the runtime.
PAGES = [Path('pages/linux/index.html'), Path('pages/linux/gpu-check.html')]
SCRIPT = Path('pages/linux/linux.mjs')
# Runtimes the demo may pin, and where each says to report a concern.
# The release check compares the address with the runtime's own
# release/site.json at the pinned commit.
RUNTIMES = {
    'snowch-labs/runtime-linux': {
        'name': 'runtime-linux',
        'report': 'https://github.com/snowch-labs/course-and-lab-shared/blob/main/docs/licence-compliance-and-remediation.md#report-a-concern',
    },
}
KEYS = {'repository', 'tag', 'commit', 'inventory_sha256', 'runtime_url'}
HEX40 = re.compile(r'^[0-9a-f]{40}$')
HEX64 = re.compile(r'^[0-9a-f]{64}$')
KINDS = {'runtime', 'notice', 'licence', 'source'}
# A row's served path inside the version folder.
SAFE = re.compile(r'^(?!/)(?!.*(?:^|/)\.\.?(?:/|$))[A-Za-z0-9._+/-]+$')
# Content signatures of files a course never ships (contract section 5,
# "What a course never ships").
SIGNATURES = {b'\x7fELF': 'ELF', b'\0asm': 'WebAssembly', b'\x1f\x8b': 'gzip',
              b'070701': 'cpio', b'070707': 'cpio'}
FORBIDDEN_NAMES = re.compile(r'(\.(wasm|bin|cpio|gz|tgz|tar|o|a|so|img|iso|qcow2)$)|(^|/)(prepared|v86|libv86)[^/]*$',
                             re.IGNORECASE)
# Course files allowed to have the same bytes as a runtime `licence` row,
# with the row's path inside the version folder. Check 6 allows no other
# match, and none on a `notice` row.
COURSE_LICENCES = {'licence.txt': 'LICENSE', 'lab/LICENSE': 'LICENSE'}
USER_AGENT = 'shared-demo-runtime-check'
# The token goes to this host only, never to Pages or a download.
API_HOST = 'api.github.com'
# Hosts reached over plain HTTP in the unit tests only.
LOCAL_TEST_HOSTS = set()
TRIES = 5
MAX_WAIT = 60
# inventory.json is 0.34 MB and SHA256SUMS 0.13 MB for v0.2.0-rc.1.
MAX_LIST = 8_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_pin(path=PIN):
    """runtime.json, checked. Returns the one runtime entry with its version."""
    data = json.loads(Path(path).read_text())
    require(isinstance(data, dict) and set(data) == {'runtimes'}, 'runtime.json must hold only "runtimes"')
    runtimes = data['runtimes']
    require(isinstance(runtimes, list) and len(runtimes) == 1, 'The demo pins exactly one runtime')
    pin = runtimes[0]
    require(isinstance(pin, dict) and set(pin) == KEYS, 'A runtime pin has exactly ' + ', '.join(sorted(KEYS)))
    require(pin['repository'] in RUNTIMES, 'Unknown runtime repository ' + str(pin['repository']))
    name = RUNTIMES[pin['repository']]['name']
    match = re.fullmatch(re.escape(name) + r'-(v\d+\.\d+\.\d+(?:-rc\.\d+)?)', str(pin['tag']))
    require(match, 'Unexpected tag ' + str(pin['tag']))
    require(HEX40.match(str(pin['commit'])), 'The commit must be 40 lowercase hex digits')
    require(HEX64.match(str(pin['inventory_sha256'])), 'inventory_sha256 must be 64 lowercase hex digits')
    url = urllib.parse.urlsplit(str(pin['runtime_url']))
    # The address is one setting. It is checked, never built from a fixed path.
    require(url.scheme == 'https' and url.netloc and url.path.endswith('/') and not url.query and
            not url.fragment and not url.username and not url.password, 'runtime_url must be an https folder address')
    require(url.path.rstrip('/').split('/')[-1] == match.group(1), 'runtime_url must end in the version folder')
    return {**pin, 'name': name, 'version': match.group(1)}


def read_sums(text):
    sums = {}
    for line in text.splitlines():
        digest, name = line.split('  ', 1)
        require(HEX64.match(digest) and name not in sums, 'Bad SHA256SUMS row ' + line)
        sums[name] = digest
    return sums


def read_inventory(pin, inventory, sums):
    """Check the inventory bytes against the pin and SHA256SUMS. Returns
    {'pages': [(path, size, sha)], 'sources': [(url, name, size, sha)]}."""
    require(len(inventory) <= MAX_LIST and len(sums) <= MAX_LIST, 'inventory.json or SHA256SUMS is too large')
    require(sha256(inventory).hexdigest() == pin['inventory_sha256'], 'inventory.json does not have the pinned SHA-256')
    data = json.loads(inventory)
    require(data.get('runtime') == pin['name'] and data.get('tag') == pin['tag'] and
            data.get('version') == pin['version'] and data.get('commit') == pin['commit'],
            'inventory.json names another runtime, tag, version or commit')
    folder = pin['name'] + '/' + pin['version'] + '/'
    download = 'https://github.com/' + pin['repository'] + '/releases/download/' + pin['tag'] + '/'
    pages, sources, listed = [], [], {}
    for row in data['files']:
        require(row.get('kind') in KINDS and isinstance(row.get('size'), int) and row['size'] >= 0 and
                HEX64.match(str(row.get('sha256'))), 'Bad inventory row ' + json.dumps(row)[:200])
        if row['kind'] == 'source':
            url = row['url']
            require(url.startswith(download) and '/' not in url[len(download):], 'Source outside the release: ' + url)
            name = url[len(download):]
            require(SAFE.match(name), 'Unsafe source file name: ' + name)
            sources.append((url, name, row['size'], row['sha256']))
            key = name
        else:
            path = row['path']
            require(path.startswith(folder) and SAFE.match(path[len(folder):]), 'Row outside the version folder: ' + path)
            pages.append((path[len(folder):], row['size'], row['sha256'], row['kind']))
            key = path
        require(key not in listed, 'Duplicate inventory row ' + key)
        listed[key] = row['sha256']
    require(sources and pages, 'The inventory lists no source or no Pages file')
    require(read_sums(sums) == listed, 'SHA256SUMS and inventory.json list different files or digests')
    return {'pages': pages, 'sources': sources}


def opener(follow=True):
    handlers = [] if follow else [NoRedirect()]
    return urllib.request.build_opener(*handlers)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, 'redirected to ' + newurl, headers, fp)


def retry_wait(error, attempt):
    """Seconds to wait before the next try: Retry-After when it is a whole
    number of seconds, capped at MAX_WAIT, else a growing default."""
    value = (error.headers.get('Retry-After') or '').strip() if error.headers else ''
    seconds = int(value) if value.isdigit() else 5 * attempt
    return min(max(seconds, 1), MAX_WAIT)


def request(url, *, method='GET', headers=None, follow=True, token=None):
    """Open url with retries on 429, 5xx and network errors. Anonymous unless
    token and url is on API_HOST. A request with the token follows no
    redirect, so the token never leaves API_HOST."""
    headers = {'User-Agent': USER_AGENT, **(headers or {})}
    if token and urllib.parse.urlsplit(url).hostname == API_HOST:
        headers['Authorization'] = 'Bearer ' + token
        follow = False
    for attempt in range(1, TRIES + 1):
        try:
            response = opener(follow).open(urllib.request.Request(url, method=method, headers=headers), timeout=120)
            final = urllib.parse.urlsplit(response.geturl())
            require(final.scheme == 'https' or final.hostname in LOCAL_TEST_HOSTS, 'Not HTTPS: ' + response.geturl())
            return response
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == TRIES:
                raise
            wait = retry_wait(error, attempt)
        except (OSError, http.client.HTTPException):
            if attempt == TRIES:
                raise
            wait = 5 * attempt
        time.sleep(wait)


class CutShort(OSError):
    """A download ended before the server's stated length, or the connection
    broke during it. This says nothing about the file."""


def pieces(response):
    """The body in pieces. Raises CutShort when it does not arrive whole."""
    length, count = response.headers.get('Content-Length'), 0
    try:
        while chunk := response.read(1 << 20):
            count += len(chunk)
            yield chunk
    except (http.client.HTTPException, OSError) as error:
        raise CutShort(f'the connection broke after {count} bytes') from error
    if length and length.isdigit() and count < int(length):
        raise CutShort(f'the connection ended after {count} of {length} bytes')


def whole(url, read, **options):
    """read(response) for url, asked again from the start when the download is
    cut short. A complete file with other bytes is never asked for again."""
    for attempt in range(1, TRIES + 1):
        response = request(url, **options)
        try:
            return read(response)
        except CutShort as error:
            if attempt == TRIES:
                raise CutShort(f'the download of {url} was cut short {TRIES} times ({error})') from error
        finally:
            response.close()
        time.sleep(5 * attempt)


def measure(url, size, out=None):
    """(bytes, SHA-256) of a large file, written to out if given. It stops
    reading once the file is larger than size."""
    def read(response):
        hasher, count = sha256(), 0
        if out:
            out.seek(0)
            out.truncate()
        for chunk in pieces(response):
            hasher.update(chunk)
            count += len(chunk)
            if out:
                out.write(chunk)
            if count > size:
                break
        return count, hasher.hexdigest()
    return whole(url, read)


def small(url, **options):
    return whole(url, read_limited, **options)


def read_limited(response, limit=None):
    """A small file's bytes, refused when over limit (MAX_LIST by default)."""
    limit = MAX_LIST if limit is None else limit
    length = response.headers.get('Content-Length')
    require(not (length and length.isdigit() and int(length) > limit), response.geturl() + ' is too large')
    data = b''
    for chunk in pieces(response):
        data += chunk
        require(len(data) <= limit, response.geturl() + ' is too large')
    return data


def fetch_lists(pin, directory):
    """The release's inventory.json and SHA256SUMS, checked. No GitHub API.
    Two files already in directory are checked, not fetched again."""
    download = 'https://github.com/' + pin['repository'] + '/releases/download/' + pin['tag'] + '/'
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for name in ('inventory.json', 'SHA256SUMS'):
        if not (directory / name).exists():
            (directory / name).write_bytes(small(download + name))
    return rows_from(pin, directory)


def fetch_release(pin, directory):
    """Checks 1 and 2. Writes inventory.json and SHA256SUMS into directory."""
    api = 'https://' + API_HOST + '/repos/' + pin['repository']
    token = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    api_headers = {'Accept': 'application/vnd.github+json'}

    def api_json(url):
        return json.loads(small(url, headers=api_headers, token=token))

    release = api_json(api + '/releases/tags/' + urllib.parse.quote(pin['tag']))
    require(release.get('prerelease') is True and release.get('draft') is False,
            'The tag is not a published prerelease')
    target = api_json(api + '/git/ref/tags/' + urllib.parse.quote(pin['tag']))['object']
    if target['type'] == 'tag':
        # An annotated tag: its object names the commit.
        require(str(target.get('url', '')).startswith(api + '/git/tags/'), 'Unexpected tag object address')
        target = api_json(target['url'])['object']
    require(target['type'] == 'commit' and target['sha'] == pin['commit'], 'The tag does not point at the pinned commit')
    # The reporting route on the page must be the runtime's own.
    site = json.loads(small('https://raw.githubusercontent.com/' + pin['repository'] + '/' +
                            pin['commit'] + '/release/site.json'))
    require(site.get('report') == RUNTIMES[pin['repository']]['report'], 'The reporting route differs from the runtime\'s')
    rows = fetch_lists(pin, directory)
    print(f"Release {pin['tag']} at {pin['commit']}: prerelease, inventory SHA-256 {pin['inventory_sha256']},",
          len(rows['pages']), 'Pages rows,', len(rows['sources']), 'source files')
    return rows


def rows_from(pin, directory):
    directory = Path(directory)
    for name in ('inventory.json', 'SHA256SUMS'):
        require((directory / name).stat().st_size <= MAX_LIST, name + ' is too large')
    return read_inventory(pin, (directory / 'inventory.json').read_bytes(), (directory / 'SHA256SUMS').read_text())


def check_pages(pin, rows, workers=8):
    """Check 4, Pages: status 200, no redirect, the listed bytes."""
    def one(row):
        path, size, digest = row[:3]
        url = pin['runtime_url'] + path
        try:
            # No Accept-Encoding: the server sends the stored bytes.
            body = whole(url, lambda response: b''.join(pieces(response)), follow=False)
        except urllib.error.HTTPError as error:
            return f'{path}: HTTP {error.code} {error.reason}'
        except CutShort as error:
            return f'{path}: {error}. The file was not compared.'
        if len(body) != size or sha256(body).hexdigest() != digest:
            return f'{path}: {len(body)} bytes, not the listed bytes'
        return None
    with ThreadPoolExecutor(workers) as pool:
        failures = [f for f in pool.map(one, rows['pages']) if f]
    require(not failures, 'Pages does not serve the listed files:\n' + '\n'.join(failures[:20]))
    print('Pages serves all', len(rows['pages']), 'rows at', pin['runtime_url'], 'with the listed bytes')


def check_sources(rows, full=False):
    """Check 4, sources, anonymously. By size, or the whole file by SHA-256."""
    for url, name, size, digest in rows['sources']:
        if full:
            require(measure(url, size) == (size, digest), f'{name}: not the listed bytes')
            print(f'{name}: {size} bytes, SHA-256 {digest}, downloaded in full')
            continue
        total = None
        try:
            response = request(url, method='HEAD')
            if response.status == 200:
                total = int(response.headers.get('Content-Length', -1))
        except urllib.error.HTTPError:
            pass
        if total is None:
            # Signed asset addresses may refuse HEAD. One byte gives the size.
            response = request(url, headers={'Range': 'bytes=0-0'})
            found = re.fullmatch(r'bytes 0-0/(\d+)', response.headers.get('Content-Range', ''))
            require(response.status == 206 and found, f'{name}: no size from the server')
            total = int(found.group(1))
        require(total == size, f'{name}: {total} bytes, the inventory lists {size}')
        print(f'{name}: exists, {size} bytes')


def check_site(rows, root):
    """Check 6: the built site holds no runtime file, by name, by content signature or by
    digest. One exception: a file named in COURSE_LICENCES may have the same
    bytes as the runtime `licence` row named there, because the course and the
    runtime are both MIT. The runtime may serve that text again as a `notice`
    row (contract decision 63). Each such match is printed for a person to
    confirm. Any other match fails, including one on a `notice` row alone."""
    digests = {}
    for path, size, digest, kind in rows['pages']:
        digests.setdefault(digest, []).append((path, kind))
    for _, name, size, digest in rows['sources']:
        digests.setdefault(digest, []).append((name, 'source'))
    failures, notes = [], []
    for path in sorted(Path(root).rglob('*')):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        if FORBIDDEN_NAMES.search(relative):
            failures.append(relative + ': forbidden name')
        kind = next((kind for magic, kind in SIGNATURES.items() if data.startswith(magic)), None)
        if kind is None and data[257:262] == b'ustar':
            kind = 'tar'
        if kind:
            failures.append(relative + ': ' + kind + ' content')
        matches = digests.get(sha256(data).hexdigest(), [])
        named = (COURSE_LICENCES.get(relative), 'licence')
        if named in matches and all(match == named or match[1] == 'notice' for match in matches):
            notes.append(f'{relative} has the same bytes as the runtime\'s ' +
                         ', '.join(f'{kind} row {name}' for name, kind in matches))
        elif matches:
            failures.append(f'{relative}: same bytes as the runtime\'s ' +
                            ', '.join(f'{name} ({kind} row)' for name, kind in matches))
    require(not failures, 'The site holds forbidden files:\n' + '\n'.join(failures))
    for note in notes:
        print('Allowed:', note)
    print('The site holds no runtime file')


def megabytes(size):
    if size >= 1_000_000:
        return f'{size / 1_000_000:.0f} MB' if size >= 10_000_000 else f'{size / 1_000_000:.1f} MB'
    return f'{size / 1000:.0f} KB' if size >= 10_000 else f'{size / 1000:.1f} KB'


def block(pin, rows):
    """The runtime part of the page's Source and licences block, as static
    HTML. The page adds its own course links around it. The fragment holds
    no heading, disclosure or hidden attribute, so the page decides how the
    block shows: inside the Source and licences section, which one closed
    <details> wraps from outside (contract decision 47)."""
    e = lambda text: html.escape(text, quote=True)
    label = e(pin['name'] + ' ' + pin['version'])
    release = 'https://github.com/' + pin['repository'] + '/releases/tag/' + pin['tag']
    items = ''.join(
        f'<li><a href="{e(url)}">{e(name)}</a>, {size:,} bytes ({megabytes(size)}). SHA-256 <code>{digest}</code></li>\n'
        for url, name, size, digest in rows['sources'])
    return (f'<div class="runtime-sources" data-runtime="{e(pin["tag"])}">\n'
            f'<p>Linux and its compilers run in {label}.</p>\n'
            f'<p class="source-links"><a href="{e(pin["runtime_url"] + "index.html")}">Runtime notices, licences and build instructions</a></p>\n'
            f'<p>Complete corresponding source for exactly this version:</p>\n'
            f'<ul class="source-files">\n{items}</ul>\n'
            f'<p class="source-links"><a href="{e(release)}">{label} release and offline archive</a> '
            f'<a href="{e(RUNTIMES[pin["repository"]]["report"])}">Report missing source or a licence concern</a></p>\n'
            f'</div>\n')


BLOCK = re.compile(r'<div class="runtime-sources" data-runtime="[^"]*">\n.*?</div>\n', re.DOTALL)


def load_archive(pin, script=SCRIPT):
    """The offline archive the demo's Settings names: its url, size and
    SHA-256, read from the page's script. It must be the pinned release's."""
    found = re.search(r"const ARCHIVE = \{\s*url: '([^']+)',\s*size: ([\d_]+),\s*sha256: '([0-9a-f]{64})',\s*\};",
                      Path(script).read_text())
    require(found, f'{script}: no ARCHIVE to read')
    url, size, digest = found.group(1), int(found.group(2)), found.group(3)
    require(url == 'https://github.com/' + pin['repository'] + '/releases/download/' + pin['tag'] + '/' +
            pin['tag'] + '-offline.tar', f'{script}: ARCHIVE is not the pinned release\'s offline archive')
    return url, size, digest


def check_archive(pin, script=SCRIPT):
    """The archive's size and digest are those GitHub lists for the file."""
    url, size, digest = load_archive(pin, script)
    release = json.loads(small('https://' + API_HOST + '/repos/' + pin['repository'] + '/releases/tags/' +
                               urllib.parse.quote(pin['tag']), headers={'Accept': 'application/vnd.github+json'},
                               token=os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')))
    asset = next((row for row in release['assets'] if row['browser_download_url'] == url), None)
    require(asset and asset['size'] == size and asset.get('digest') == 'sha256:' + digest,
            f'{script}: ARCHIVE has another size or SHA-256 than the published file')
    print('The offline archive in Settings is the published file,', size, 'bytes')


def check_tree(pin, rows, root):
    """root holds exactly the runtime's Pages rows, with the listed bytes."""
    folder = Path(root) / pin['name'] / pin['version']
    wanted = {path: (size, digest) for path, size, digest, _ in rows['pages']}
    held = {p.relative_to(folder).as_posix(): p for p in folder.rglob('*') if p.is_symlink() or not p.is_dir()}
    require(set(held) == set(wanted), f'{folder} does not hold exactly the listed files')
    for path, (size, digest) in wanted.items():
        file = held[path]
        require(not file.is_symlink() and file.stat().st_size == size and
                sha256(file.read_bytes()).hexdigest() == digest, f'{path}: not the listed bytes')


def unpack(archive, top, folder, directory):
    """Write the regular files under top + folder of the tar into directory."""
    with tarfile.open(archive) as tar:
        for item in tar:
            name = item.name.removeprefix(top)
            if name == item.name or not name.startswith(folder) or item.isdir():
                continue
            require(item.isfile() and SAFE.match(name), 'Unexpected member ' + item.name)
            target = Path(directory) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(item) as source, target.open('xb') as out:
                shutil.copyfileobj(source, out)


def fetch_runtime(pin, directory, script=SCRIPT):
    """The published runtime, for the browser test: the version folder from
    the release's offline archive, every file checked against the inventory.
    A folder that is already there is checked, not fetched again."""
    directory = Path(directory)
    rows = fetch_lists(pin, directory)
    folder = pin['name'] + '/' + pin['version']
    if not (directory / folder).exists():
        url, size, digest = load_archive(pin, script)
        archive = directory / 'offline.tar.part'
        try:
            with archive.open('wb') as out:
                got = measure(url, size, out)
            require(got == (size, digest), 'The offline archive is not the published file')
            unpack(archive, pin['tag'] + '/', folder + '/', directory)
        finally:
            archive.unlink(missing_ok=True)
    check_tree(pin, rows, directory)
    print('Runtime for the browser test:', len(rows['pages']), 'files with the published bytes')
    return rows


def fill(pin, rows, pages):
    """Write the block into each page, in place of the one there. The block
    holds no nested div, so its first </div> line ends it."""
    text = block(pin, rows)
    for page in pages:
        old = page.read_text()
        require(len(BLOCK.findall(old)) == 1, f'{page}: expected one runtime block to replace')
        page.write_text(BLOCK.sub(lambda match: text, old))
    print('Wrote the', pin['tag'], 'block into the demo\'s pages')


class Visible(html.parser.HTMLParser):
    """What a reader sees without scripts, as shared's
    platform/release/pipeline.py Visible class reads it: text and link
    targets outside script, style, template and hidden elements. It also
    notes, for each visible text run and link, whether it is inside the
    Source and licences section or the header, and where each runtime
    block starts. For the collapsed block it also notes each details
    element: its summary's text, and the disclosures and panels around it.
    Every link target, hidden or not, is kept in all_links."""
    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
    CONCEALED = {'script', 'style', 'template'}
    PANELS = {'dialog', 'menu'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.text, self.links, self.all_links, self.blocks = [], [], [], [], []
        # The details elements.
        self.details = []
        # The names of the visible buttons in main, outside closed panels.
        # For each open element, the buttons just before this point in it.
        self.buttons, self.button, self.rows = [], None, [[]]
        # The text of the Source and licences section, with how many
        # disclosures and panels are around each run.
        self.source_text = []
        self.link = None

    def hidden(self):
        return any(entry[1] for entry in self.stack)

    def inside(self, name):
        return any(entry[2] == name for entry in self.stack)

    def panels(self):
        """What the reader must open to see this point: each details (but not
        for its own summary, which always shows), dialog, menu or popover."""
        return [entry[3] for i, entry in enumerate(self.stack) if entry[3] is not None and
                not (isinstance(entry[3], dict) and len(self.stack) > i + 1 and self.stack[i + 1][0] == 'summary')]

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        concealed = tag in self.CONCEALED or 'hidden' in values
        place = ('sources' if values.get('id') == 'source-and-licences' else
                 tag if tag in ('header', 'main') else None)
        visible = not (concealed or self.hidden())
        panel = None
        if tag == 'details':
            panel = {'open': 'open' in values, 'visible': visible, 'inside': self.panels(), 'summary': []}
            self.details.append(panel)
        elif tag in self.PANELS or 'popover' in values:
            panel = tag
        before = list(self.rows[-1])
        if tag == 'button':
            if visible and self.inside('main') and not self.panels():
                self.button = {'label': values.get('aria-label'), 'text': []}
                self.buttons.append(self.button)
                self.rows[-1].append(self.button)
        else:
            self.rows[-1].clear()
        if tag == 'a' and 'href' in values:
            self.all_links.append(values['href'])
            if visible:
                self.link = {'href': values['href'], 'text': [], 'sources': self.inside('sources') or place == 'sources',
                             'header': self.inside('header') or place == 'header', 'main': self.inside('main'),
                             'after': before, 'panels': self.panels()}
                self.links.append(self.link)
        if 'data-runtime' in values:
            self.blocks.append({'runtime': values['data-runtime'], 'visible': visible,
                                'sources': self.inside('sources') and visible, 'panels': self.panels()})
        if tag not in self.VOID:
            self.stack.append((tag, concealed, place, panel))
            self.rows.append([])

    def handle_startendtag(self, tag, attrs):
        # HTML ignores the slash, so <div hidden/> stays open.
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == 'a':
            self.link = None
        if tag == 'button':
            self.button = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                del self.rows[i + 1:]
                return

    def handle_data(self, data):
        if not self.hidden():
            run = ' '.join(data.split())
            self.text.append(run)
            if run:
                self.rows[-1].clear()
            if self.button is not None:
                self.button['text'].append(run)
            if run and self.inside('sources') and not any(entry[0] == 'summary' for entry in self.stack):
                self.source_text.append((run, len(self.panels())))
            if self.link is not None:
                self.link['text'].append(run)
            for i, entry in enumerate(self.stack[1:]):
                if entry[0] == 'summary' and isinstance(self.stack[i][3], dict):
                    self.stack[i][3]['summary'].append(run)


# The names of a button that runs a program ("Run", "Build and run") and of
# one that only starts the runtime ("Start Linux").
RUNS = re.compile(r'\W*(run\b|.*\band run\b)', re.I)
STARTS = re.compile(r'\W*start\b(?! again)', re.I)


def start_link(reader):
    """Whether the page shows a "Source and licences" link to its block where
    the runtime starts: right after a row of buttons, one of which is a Run
    button. Without a Run button in main, a Start button counts; without
    either, the link may be anywhere in main. The header is the older place.
    It passes until every course has moved the link (owner decision,
    2026-12-22). A button's name is all this can see: which Run button is the
    main one is for the course's own browser test."""
    def named(names, buttons):
        return [button for button in buttons
                if names.match(button['label'] or ' '.join(filter(None, button['text'])))]
    names = next((names for names in (RUNS, STARTS) if named(names, reader.buttons)), None)

    def beside(link):
        return (link['main'] and not link['sources'] and not link['panels'] and
                (names is None or bool(named(names, link['after']))))
    return any(link['href'] == '#source-and-licences' and
               ' '.join(filter(None, link['text'])) == 'Source and licences' and
               (link['header'] or beside(link)) for link in reader.links)


WARNINGS = ('Use trusted code only', 'Keep secrets out of the guest')


def runtime_links(pin, hrefs):
    """Links that name the runtime or its repository, and whether each
    names exactly the pinned version."""
    name = RUNTIMES[pin['repository']]['name']
    release = 'https://github.com/' + pin['repository'] + '/releases/'
    allowed = (release + 'tag/' + pin['tag'], release + 'download/' + pin['tag'] + '/')
    host = urllib.parse.urlsplit(pin['runtime_url'])
    for href in hrefs:
        url = urllib.parse.urlsplit(href)
        path = url.path
        if href.startswith('https://github.com/' + pin['repository']):
            yield href, href == allowed[0] or href.startswith(allowed[1])
        elif (url.netloc in ('', host.netloc)) and re.search(r'(^|/)' + re.escape(name) + r'(/|$)', path):
            yield href, href.startswith(pin['runtime_url']) or (not url.netloc and path.startswith(host.path))


def check_html(pin, rows, pages):
    """Check 5, the static HTML rules (contract section 5, "Its own HTML"),
    on each page that can start the runtime. The page is read as shared's
    pipeline.py Visible class reads it, so text in script, style, template
    or a hidden element does not count.

    - The block this script writes appears once, byte for byte, as a
      visible element inside the Source and licences section.
    - A visible "Source and licences" link to that section stands beside a
      Run button in the main part of the page, or anywhere there when it has
      no Run or Start button. A link in the header passes too, until every course has moved
      its link. A page with neither is refused.
    - One details element, closed by default, wraps the section from
      outside. Its summary reads "Source and licences" and shows without
      opening anything: the details is in no other details, dialog, menu
      or popover (contract decision 47).
    - "Use trusted code only" and "Keep secrets out of the guest" each
      appear once on the page, in one run of text, at the start of the
      section's content and in no further disclosure. The page's first-start
      introduction shows them in plain sight (contract section 5, "The two
      safety warnings"). pages/linux-test.cjs checks that.
    - Every link on the page that names the runtime, hidden or not, names
      exactly the pinned version: the release page, a release download of
      the pinned tag, or a file under runtime_url. "latest" never passes.

    People still review what CSS can hide."""
    expected = block(pin, rows)
    for page in pages:
        text = Path(page).read_text()
        reader = Visible()
        reader.feed(text)
        reader.close()
        require(text.count(expected) == 1, f'{page}: the runtime block is missing, changed or repeated')
        blocks = [entry for entry in reader.blocks if entry['runtime'] == pin['tag']]
        require(len(reader.blocks) == len(blocks) == 1, f'{page}: expected one runtime block, for {pin["tag"]}')
        require(blocks[0]['sources'], f'{page}: the runtime block is hidden or outside the Source and licences section')
        panels = blocks[0]['panels']
        require(len(panels) == 1 and isinstance(panels[0], dict) and not panels[0]['inside'],
                f'{page}: the runtime block must be in one details, and in no other closed panel')
        require(not panels[0]['open'], f'{page}: the details around the runtime block must be closed by default')
        require(panels[0]['visible'] and ' '.join(filter(None, panels[0]['summary'])) == 'Source and licences',
                f'{page}: the details around the runtime block needs a visible summary, "Source and licences"')
        sources = [link for link in reader.links if link['sources']]
        for url, *_ in rows['sources']:
            require(any(link['href'] == url for link in sources), f'{page}: no visible link to {url} in the block')
        require(start_link(reader),
                f'{page}: no visible "Source and licences" link to the block beside a Run button, or in the header')
        for warning in WARNINGS:
            require(sum(run.count(warning) for run in reader.text) == 1,
                    f'{page}: "{warning}" must appear once, in one run of visible text')
        start, around = '', 0
        for run, depth in reader.source_text:
            if all(warning in start for warning in WARNINGS):
                break
            start, around = (start + ' ' + run).strip(), max(around, depth)
        require(re.match(r'Use trusted code only\. Keep secrets out of the guest\b', start) and around == 1,
                f'{page}: the Source and licences section must start with the two warnings')
        wrong = [href for href, ok in runtime_links(pin, reader.all_links) if not ok]
        require(not wrong, f'{page}: links that do not name the pinned runtime: ' + ', '.join(wrong))
    print('The demo\'s pages pass the static HTML rules')


def main(argv):
    pin = load_pin()
    command, args = (argv[0], argv[1:]) if argv else ('pin', [])
    if command == 'pin':
        print(f"runtime.json pins {pin['tag']} at {pin['commit']}, served at {pin['runtime_url']}")
    elif command == 'release' and len(args) == 1:
        fetch_release(pin, args[0])
    elif command == 'pages' and len(args) == 1:
        check_pages(pin, rows_from(pin, args[0]))
    elif command == 'sources' and len(args) in (1, 2) and args[1:] in ([], ['--full']):
        check_sources(rows_from(pin, args[0]), full=args[1:] == ['--full'])
    elif command == 'lists' and len(args) == 1:
        fetch_lists(pin, args[0])
    elif command == 'archive' and not args:
        check_archive(pin)
    elif command == 'runtime' and len(args) == 1:
        fetch_runtime(pin, args[0])
    elif command == 'site' and len(args) == 2:
        check_site(rows_from(pin, args[0]), args[1])
    elif command == 'block' and len(args) == 1:
        sys.stdout.write(block(pin, rows_from(pin, args[0])))
    elif command == 'fill' and len(args) == 1:
        fill(pin, rows_from(pin, args[0]), PAGES)
    elif command == 'html' and args:
        check_html(pin, rows_from(pin, args[0]), args[1:] or PAGES)
    else:
        raise SystemExit(__doc__)


def cli(argv):
    """main, with a plain message instead of a traceback when a check fails
    or a host does not answer."""
    try:
        main(argv)
    except urllib.error.HTTPError as error:
        raise SystemExit(f'Check failed: HTTP {error.code} {error.reason} from {error.url}')
    except CutShort as error:
        raise SystemExit(f'Check not finished: {error}. The file was not compared, so this is no sign of a changed file. Run the check again.')
    except (OSError, http.client.HTTPException) as error:
        raise SystemExit(f'Check failed: no answer ({getattr(error, "reason", error)}). This is transient; try again later.')
    except (ValueError, KeyError, TypeError) as error:
        raise SystemExit('Check failed: ' + str(error))


if __name__ == '__main__':
    cli(sys.argv[1:])
