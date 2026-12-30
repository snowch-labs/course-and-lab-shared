"""Download a pinned Debian file by URL when apt's index no longer lists its version.

    python3 fetch_pinned.py deb PACKAGE VERSION SHA256 [DIR]   # a bin or tool line: the .deb
    python3 fetch_pinned.py src PACKAGE VERSION SHA256 [DIR]   # a src line: the .dsc and its files

Debian's index lists only the newest version of a package in each suite, so a pinned version
can leave it (bookworm-security after an update, or a suite after a point release) while the
file is still in the archive's pool, or on snapshot.debian.org. stage.sh runs this only after
apt has not found the pinned version. It tries, in order:

  1. deb.debian.org's pool, in debian/ and debian-security/, in the folders that apt-cache
     names for the package's other versions, and the folder that the source name gives;
  2. snapshot.debian.org, through its machine-readable API (/mr/), which names each file by
     its SHA-1, and serves it from /file/<sha1>.

Nothing is kept unless it has the pinned SHA-256 (and, from snapshot, the size it records). A
source package's .dsc must have the pinned SHA-256; its other files must have the SHA-256 that
the .dsc lists. When no place gives those bytes, it stops and names the pin. It writes the
files into DIR (default: the current folder) under the names apt would give them.
"""
import hashlib
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

DEBIAN = "https://deb.debian.org"
ARCHIVES = (f"{DEBIAN}/debian", f"{DEBIAN}/debian-security")
SNAPSHOT = "https://snapshot.debian.org"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]*$")
VERSION_RE = re.compile(r"^(?:[0-9]+:)?[A-Za-z0-9.+~-]+$")
FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+~_-]*$")
LIMIT = 1 << 30   # no pinned Debian file is near 1 GiB
# The CA bundle that apt and git read in the container (stage.sh puts an HTTPS proxy's there).
# Python reads it only through the openssl package's links, which the container may not have.
CA_FILE = "/etc/ssl/certs/ca-certificates.crt"


class NotFound(Exception):
    pass


def die(msg):
    print("fetch_pinned.py: " + msg, file=sys.stderr)
    sys.exit(1)


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to https:. The SHA-256 decides what is kept either way."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != "https":
            raise urllib.error.URLError(f"{req.full_url}: redirected to {newurl}, which is not https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def get(url):
    """The body of url, or None for a 404 (or 410). Other failures stop the build."""
    ctx = ssl.create_default_context(cafile=CA_FILE if os.path.isfile(CA_FILE) else None)
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), HttpsOnly)
    try:
        with opener.open(url, timeout=300) as r:
            data = r.read(LIMIT + 1)
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return None
        raise
    if len(data) > LIMIT:
        raise ValueError(f"{url}: over {LIMIT} bytes")
    return data


def pool_prefix(source):
    return source[:4] if source.startswith("lib") and len(source) > 3 else source[0]


def apt_cache(*args):
    """apt-cache's output, or '' when it has nothing (or is not there, as in the tests)."""
    try:
        return subprocess.run(["apt-cache", *args], capture_output=True, text=True).stdout
    except OSError:
        return ""


def architectures():
    try:
        arch = subprocess.run(["dpkg", "--print-architecture"], capture_output=True, text=True).stdout.strip()
    except OSError:
        arch = ""
    return [a for a in (arch, "all") if a]


def deb_folders(package):
    """Pool folders that may hold package's .debs: those of the versions apt-cache lists, then the
    folder of its source package's name (the package's own name when apt-cache names none)."""
    info = apt_cache("show", package)
    folders = [os.path.dirname(f) for f in re.findall(r"^Filename: (\S+)$", info, re.M)]
    sources = [s for s in re.findall(r"^Source: (\S+)", info, re.M) if NAME_RE.match(s)] or [package]
    for s in sources:
        for pool in ("pool/main", "pool/updates/main"):
            folders.append(f"{pool}/{pool_prefix(s)}/{s}")
    return list(dict.fromkeys(f for f in folders if re.match(r"^pool/[A-Za-z0-9/+._-]+$", f)))


def src_folders(package):
    folders = [f"{pool}/{pool_prefix(package)}/{package}" for pool in ("pool/main", "pool/updates/main")]
    info = apt_cache("showsrc", package)
    folders = [d for d in re.findall(r"^Directory: (\S+)$", info, re.M) if re.match(r"^pool/[A-Za-z0-9/+._-]+$", d)] + folders
    return list(dict.fromkeys(folders))


def from_pool(folders, name, check):
    """The first copy of name in a pool folder that check accepts."""
    tried = []
    for archive in ARCHIVES:
        for folder in folders:
            url = f"{archive}/{folder}/{urllib.parse.quote(name)}"
            try:
                data = get(url)
            except (urllib.error.URLError, OSError, ValueError) as e:
                tried.append(f"{url} ({e})")
                continue
            tried.append(url)
            if data is not None and check(data, url):
                return data
    raise NotFound(", ".join(tried) or "no pool folder")


def from_snapshot(kind, package, version, name, check):
    """name from snapshot.debian.org: the API lists the package version's files by SHA-1."""
    what = "binary" if kind == "deb" else "package"
    files = "binfiles" if kind == "deb" else "srcfiles"
    url = f"{SNAPSHOT}/mr/{what}/{urllib.parse.quote(package)}/{urllib.parse.quote(version)}/{files}?fileinfo=1"
    data = get(url)
    if data is None:
        raise NotFound(url)
    try:
        listing = json.loads(data)
        info = listing.get("fileinfo", {})
        rows = [row for row in listing.get("result", []) if isinstance(row, dict)]
    except (ValueError, AttributeError) as e:
        raise NotFound(f"{url}: not a listing ({e})")
    for row in rows:
        h = row.get("hash", "")
        if not re.match(r"^[0-9a-f]{40}$", h):
            continue
        sizes = [i.get("size") for i in info.get(h, []) if isinstance(i, dict) and i.get("name") == name]
        if not sizes:
            continue
        body = get(f"{SNAPSHOT}/file/{h}")
        if body is None:
            continue
        if any(s is not None and s != len(body) for s in sizes):
            print(f"fetch_pinned.py: {name} from snapshot has {len(body)} bytes, not the {sizes[0]} it lists: not used", file=sys.stderr)
            continue
        if hashlib.sha1(body).hexdigest() != h:
            print(f"fetch_pinned.py: {name} from snapshot does not have the SHA-1 {h} it lists: not used", file=sys.stderr)
            continue
        if check(body, f"{SNAPSHOT}/file/{h}"):
            return body
    raise NotFound(url)


def fetch(kind, package, version, name, check):
    """The bytes of name: the pool first, then snapshot. check(data, url) says whether they are right."""
    folders = deb_folders(package) if kind == "deb" else src_folders(package)
    tried = []
    for how in (lambda: from_pool(folders, name, check), lambda: from_snapshot(kind, package, version, name, check)):
        try:
            return how()
        except NotFound as e:
            tried.append(str(e))
        except (urllib.error.URLError, OSError, ValueError) as e:
            tried.append(f"error: {e}")
    raise NotFound("; ".join(tried))


def digest_check(want, label):
    def check(data, url):
        got = hashlib.sha256(data).hexdigest()
        if got != want:
            print(f"fetch_pinned.py: {url}: SHA-256 {got}, not the pinned {want} of {label}: not used", file=sys.stderr)
            return False
        return True
    return check


def write(folder, name, data):
    path = os.path.join(folder, name)
    try:
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    finally:
        if os.path.exists(path + ".part"):
            os.remove(path + ".part")
    print(f"fetch_pinned.py: {name}: the pinned bytes")


def fetch_deb(package, version, sha, folder="."):
    plain = version.split(":", 1)[-1]
    label = f"{package} {version}"
    tried = []
    for arch in architectures():
        name = f"{package}_{plain}_{arch}.deb"
        try:
            data = fetch("deb", package, version, name, digest_check(sha, label))
        except NotFound as e:
            tried.append(f"{arch}: {e}")
            continue
        write(folder, name, data)
        return os.path.join(folder, name)
    die(f"no place has the pinned {label} ({sha}): {'; '.join(tried)}")


def dsc_files(text):
    m = re.search(r"^Checksums-Sha256:\n((?: .*\n?)*)", text, re.M)
    rows = [row.split() for row in (m.group(1) if m else "").splitlines() if row.strip()]
    if not rows or any(len(r) != 3 or not re.match(r"^[0-9a-f]{64}$", r[0]) or not FILE_RE.match(r[2]) for r in rows):
        raise ValueError("no usable Checksums-Sha256 field")
    return [(r[2], r[0]) for r in rows]


def fetch_src(package, version, sha, folder="."):
    plain = version.split(":", 1)[-1]
    label = f"source {package} {version}"
    dsc = f"{package}_{plain}.dsc"
    try:
        text = fetch("src", package, version, dsc, digest_check(sha, label))
        files = dsc_files(text.decode("utf-8", "replace"))
    except (NotFound, ValueError) as e:
        die(f"no place has the pinned .dsc of {label} ({sha}): {e}")
    for name, want in files:
        try:
            data = fetch("src", package, version, name, digest_check(want, f"{name} in {dsc}"))
        except NotFound as e:
            die(f"no place has {name} of {label} with the SHA-256 its .dsc lists ({want}): {e}")
        write(folder, name, data)
    write(folder, dsc, text)
    return os.path.join(folder, dsc)


def main(argv):
    if len(argv) not in (4, 5) or argv[0] not in ("deb", "src"):
        die(__doc__)
    kind, package, version, sha = argv[:4]
    if not NAME_RE.match(package) or not VERSION_RE.match(version) or not re.match(r"^[0-9a-f]{64}$", sha):
        die(f"{kind} {package} {version} {sha}: not a package, version and SHA-256")
    folder = argv[4] if len(argv) == 5 else "."
    (fetch_deb if kind == "deb" else fetch_src)(package, version, sha, folder)


if __name__ == "__main__":
    main(sys.argv[1:])
