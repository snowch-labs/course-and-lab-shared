#!/usr/bin/env python3
"""Render a course's manual set. Runs inside the build container (stage.sh), after the pinned
inputs are downloaded and checked into <out>/work. Writes <out>/pages, <out>/licences,
<out>/source, <out>/index.json, <out>/search.json, <out>/NOTICE.md and <out>/LICENCES.md.

Generalised from Network Lab's manuals/render.py (snowch-labs/network-lab). For the same
inputs it writes the same bytes.

Nothing in a page's text is changed: mandoc (manual pages), docutils (reStructuredText) and
Asciidoctor (AsciiDoc) convert it to HTML, and a source file is escaped line by line. Then
this script adds ids, links between pages in the set, and the licence notice. Every step is
deterministic, so a rebuild from the same packages.lock gives the same bytes.

  render.py                 render the set (MANUALS: the course's manuals dir, MANUALS_OUT: output)
  render.py plan-files SRC  print the files of Debian source package SRC that the set reads
  render.py git-files       print <name>/<path> of every repository file the set reads
  render.py update-lock     re-pin packages.lock (in the container; see build.sh)
"""
import collections
import datetime
import gzip
import hashlib
import html
import html.parser
import io
import json
import os
import re
import shutil
import subprocess
import sys

TOOL = os.path.dirname(os.path.abspath(__file__))
SOURCES = "https://sources.debian.org/src"
DEFAULT_CONVERTER = "course-and-lab-shared platform/manuals/render.py"
# A page id names a file, pages/<id>.html, and a link. Man pages such as _exit(2) start with "_".
ID_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]*$")
DEBIAN_RELEASE = "Debian 12 (bookworm)"

# Set by init().
M = O = W = None
CFG = {}
DATE = None
LOCK = {}
LICENCES = {}


def die(msg):
    print("render.py: " + msg, file=sys.stderr)
    sys.exit(1)


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ---------------------------------------------------------------- configuration

BUILTIN_LICENCES = {
    "GPL-1.0-or-later": {"name": "GNU General Public License, version 1 or any later version",
                         "file": "GPL-1.0.txt", "from": "common:GPL-1"},
    "GPL-2.0-only": {"name": "GNU General Public License, version 2", "file": "GPL-2.0.txt", "from": "common:GPL-2"},
    "GPL-2.0-or-later": {"name": "GNU General Public License, version 2 or any later version",
                         "file": "GPL-2.0.txt", "from": "common:GPL-2"},
    "CC-BY-SA-4.0": {"name": "Creative Commons Attribution-ShareAlike 4.0 International",
                     "file": "CC-BY-SA-4.0.txt", "from": "shared:CC-BY-SA-4.0.txt", "share_alike": True,
                     "url": "https://creativecommons.org/licenses/by-sa/4.0/"},
    "CC-BY-4.0": {"name": "Creative Commons Attribution 4.0 International",
                  "file": "CC-BY-4.0.txt", "from": "shared:CC-BY-4.0.txt",
                  "url": "https://creativecommons.org/licenses/by/4.0/"},
    # The Linux man-pages project. Before 6.0 a page carried its licence text in its header
    # between %%%LICENSE_START(<marker>) and %%%LICENSE_END; from 6.0 most pages carry an SPDX
    # line, and the text is in the source package's LICENSES/ directory.
    "Linux-man-pages-1-para": {"name": "Linux man-pages one-paragraph licence (VERBATIM_ONE_PARA)",
                               "title": "Linux man-pages one-paragraph licence",
                               "file": "Linux-man-pages-1-para.txt", "header_marker": "VERBATIM_ONE_PARA"},
    "Linux-man-pages-copyleft": {"name": "Linux man-pages copyleft licence",
                                 "file": "Linux-man-pages-copyleft.txt",
                                 "adaptation": "This HTML version is a processed version of the page. It is distributed with "
                                               "its source, under the same permission notice as the original.",
                                 "from": "src:manpages:LICENSES/Linux-man-pages-copyleft.txt"},
    "BSD-4-Clause-UC": {"name": "BSD 4-Clause \"Original\" licence (University of California)",
                        "file": "BSD-4-Clause-UC.txt", "from": "src:manpages:LICENSES/BSD-4-Clause-UC.txt"},
    "BSD-4-Clause-Shortened": {"name": "BSD 4 Clause Shortened (University of California / LBL licence)",
                               "file": "BSD-4-Clause-Shortened-{source}.txt", "per_page": "header"},
    # Licences whose text must go with every copy: the page's copyright.inline_licence must be
    # set. PSF-2.0 also asks that its copyright notice be kept (clause 2).
    "MIT": {"name": "MIT License", "inline": True},
    "BSD-2-Clause": {"name": "BSD 2-Clause License", "inline": True},
    "BSD-3-Clause": {"name": "BSD 3-Clause License", "inline": True},
    "PSF-2.0": {"name": "Python Software Foundation License Version 2", "inline": True, "copyright_line": True},
}

# The GNU Free Documentation License has rules this tool does not keep (invariant sections,
# cover texts, the history section). A page under it, or whose source names it, stops the build
# unless pages.json records the owner's approval for that page: licence.gfdl_approved (LC-11).
GFDL_MARKERS = ("GNU Free Documentation License", "Invariant Sections", "Front-Cover Texts")
GFDL_APPROVAL = {"by": "who approved it", "date": "the date, YYYY-MM-DD",
                 "kept": "where the course keeps the GFDL's rules for the page"}


def gfdl_approval_problem(value):
    """What is wrong with a licence.gfdl_approved value, or None when it records the owner's
    approval: {"by": who approved it, "date": "YYYY-MM-DD", "kept": where the course keeps the
    GFDL's rules (invariant sections, cover texts, history) for the page}."""
    want = "licence.gfdl_approved must be {" + ", ".join(f'"{k}": {v}' for k, v in GFDL_APPROVAL.items()) + "}"
    if not isinstance(value, dict) or set(value) != set(GFDL_APPROVAL):
        return want
    if not all(isinstance(v, str) for v in value.values()):
        return want
    if len(re.findall(r"\w", value["by"])) < 2:
        return "licence.gfdl_approved.by must name who approved it"
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value["date"]):
            raise ValueError
        datetime.date.fromisoformat(value["date"])
    except ValueError:
        return "licence.gfdl_approved.date must be a date, YYYY-MM-DD"
    if len(re.findall(r"\w+", value["kept"])) < 2:
        return "licence.gfdl_approved.kept must say where the course keeps the GFDL's rules for the page"
    return None

# Diagram tools: npm packages that draw.js runs at build time, with no network, to draw a
# document's diagram blocks as static SVG (a page names them in "draw"). Nothing of them is in
# the set: no code, style sheet, font or text, only SVG drawn from the page's own source, which
# check.py checks. Each package is pinned here by version and the SHA-256 of its npm tarball
# (the registry's sha512 integrity was checked when it was added), with the licence its
# package.json states, which the build checks again in the unpacked package. A course's
# packages.lock records the same pins as npm lines (UPDATE_LOCK=1 writes them). Change a pin on
# purpose, review the package's licence, and record it in docs/licensing/review-history.md.
NPM_REGISTRY = "https://registry.npmjs.org"
RENDERERS = {
    "wavedrom": {
        "name": "WaveDrom", "version": "3.11.1", "licence": "MIT", "what": "register diagram",
        "url": "https://github.com/wavedrom/wavedrom",
        # wavedrom and the packages it loads (json5 reads the diagram's source).
        "packages": [
            ("wavedrom", "3.11.1", "MIT", "362216719de0d65dd45f3e7b9bfc28a5e771bfde6b90014283ba624c16d5eeb0"),
            ("bit-field", "1.12.0", "MIT", "0dbe133b734136e9ea81e0f6862e59dc36b0bb8ac7a51dcb4c29ed0cf66530ce"),
            ("onml", "2.5.0", "MIT", "80622602ccc67874084f9044ed5143744bf96971b51c3f1582ec3cc2435a46f6"),
            ("json5", "2.2.3", "MIT", "08afb33db600d11fc89b98fac4054f19d5d3e0fe527063116150e1ecc2d2377b"),
            ("tspan", "0.4.0", "MIT", "c8543e0487873737692442b7e310c018deb44f8cd35a3127f3822c9e154c4e72"),
            ("logidrom", "1.3.0", "MIT", "1622319166fa4146e40c2722900fbd8bc521a75592a8e70f73220761c1579eea"),
            ("estraverse", "5.3.0", "BSD-2-Clause", "3e8d45da5b8085a4a8d51368ffead5b551a502c286978962a05d5c8e0d72fda6"),
            ("sax", "1.8.1", "BlueOak-1.0.0", "1a2d92ca6e5cae746f3e984cd74cb486cdb06b26d7787bff9b0235fc0d70e0e7"),
        ]},
    "bytefield": {
        "name": "bytefield-svg", "version": "1.12.0", "licence": "EPL-2.0", "what": "bytefield diagram",
        "url": "https://github.com/Deep-Symmetry/bytefield-svg",
        # Its lib.js is one compiled bundle (ClojureScript with SCI, analemma and the Closure
        # Library, as its deps.edn lists). Its two dependencies are for its command line only,
        # which draw.js does not use, so they are not installed. The owner approved running it
        # at build time on 2026-12-28 (docs/licensing/review-history.md).
        "packages": [
            ("bytefield-svg", "1.12.0", "EPL-2.0", "22891f6eb94015e86ad9207265837ae0659e8841c596d60c7c8bbfda16a497b1"),
        ]},
}
# Project extensions that may run: a page lists them in "extensions", and Asciidoctor runs each
# in-process, so only a file reviewed and approved by the owner may. Each is one file of one
# repository, by its SHA-256 (a new pin of the repository whose file changes needs a new
# review). Add one only with the owner's approval, recorded here and in
# docs/licensing/review-history.md; render.py and check.py refuse any other.
APPROVED_EXTENSIONS = [
    # The RISC-V ISA manual's macros (insn:, csr:, ext: and others) at 2c955229 (tag
    # riscv-isa-release-2c95522-2026-12-21). It defines inline macros and a postprocessor that
    # reads the document's catalogue, and reads and writes no file and no network.
    {"repository": "https://github.com/riscv/riscv-isa-manual", "path": "src/lib/macros.rb",
     "sha256": "f15ac2c37b22f3373dec0af74bf80473897fd651a261e8c12ed755f9abb09993",
     "approved": "the owner, 2026-12-28"},
]


def same_repository(a, b):
    norm = lambda u: re.sub(r"(\.git)?/*$", "", (u or "").strip()).lower()
    return norm(a) == norm(b)


def approved_extension(url, path, digest):
    """The approval for a project extension, or None: the repository's URL, the file's path in
    it and its SHA-256 must be one entry of APPROVED_EXTENSIONS."""
    return next((e for e in APPROVED_EXTENSIONS if same_repository(e["repository"], url)
                 and e["path"] == path and e["sha256"] == digest), None)


# What a drawn diagram's SVG may hold: draw.js keeps only these elements and attributes, each
# value of its kind, and check.py checks every drawn diagram against the same file.
SVG_RULES = json.load(open(os.path.join(TOOL, "svg-rules.json")))
SVG_ELEMENTS = set(SVG_RULES["elements"])
SVG_ATTRIBUTES = set(SVG_RULES["attributes"])


def svg_value_ok(attribute, value):
    """Whether a drawn diagram's attribute may have this value (svg-rules.json)."""
    kind = SVG_RULES["attributes"].get(attribute)
    return (kind is not None and not re.search(SVG_RULES["refused_anywhere"], value, re.I)
            and re.fullmatch(SVG_RULES["kinds"][kind], value) is not None)


def init(manuals, out, cfg=None, lock_text=None):
    """Point the renderer at a course's manuals directory and an output directory."""
    global M, O, W, CFG, DATE, LOCK, LICENCES
    M, O = manuals, out
    W = os.path.join(O, "work")
    CFG = cfg if cfg is not None else json.load(open(os.path.join(M, "pages.json")))
    DATE = CFG["converted_on"]
    if lock_text is None:
        lp = os.path.join(M, "packages.lock")
        lock_text = open(lp).read() if os.path.exists(lp) else ""
    LOCK = read_lock(lock_text)
    LICENCES = {k: dict(v) for k, v in BUILTIN_LICENCES.items()}
    RENDERERS_CHECKED.clear()
    for spdx, entry in CFG.get("licences", {}).items():
        LICENCES[spdx] = dict(entry)
    validate_cfg(CFG)


def safe_rel(value, what):
    """A relative path from pages.json or packages.lock: no absolute path, no '..'."""
    if (not isinstance(value, str) or not value or "\x00" in value or value.startswith(("/", "\\", "-"))
            or re.match(r"^[A-Za-z]:", value) or ".." in re.split(r"[/\\]", value)):
        die(f"{what}: {value!r} must be a relative path inside its folder, without '..'")
    return value


NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")
PATH_KEYS = ("path", "deb_path", "base_dir", "bibliography")
PATH_LIST_KEYS = ("upstream", "attribute_files", "extensions")


def validate_cfg(cfg):
    """Every path pages.json gives must stay inside its folder, and every name must be plain."""
    pages = list(cfg.get("pages", [])) + ([cfg["kernel"]] if cfg.get("kernel") else [])
    for p in pages:
        pid = p.get("id") or f"{p.get('name')}.{p.get('section')}"
        for key in ("id", "repository", "source", "binary"):
            rule = ID_RE if key == "id" else NAME_RE
            if p.get(key) is not None and not rule.match(str(p[key])):
                die(f"{pid}: {key} {p[key]!r} must be a plain name")
        for key in PATH_KEYS:
            if p.get(key) is not None:
                safe_rel(p[key], f"{pid}: {key}")
        for key in PATH_LIST_KEYS:
            for v in p.get(key) or []:
                safe_rel(v, f"{pid}: {key}")
        for tool in p.get("draw") or []:
            if tool not in RENDERERS:
                die(f"{pid}: draw names {tool!r}; the tool draws {', '.join(sorted(RENDERERS))}")
        if p.get("draw") and not isinstance(p["draw"], list):
            die(f"{pid}: draw must be a list of diagram tools")
        if p.get("converted_on") is not None:
            # A man page converted later than the rest of the set gives its own date for its note.
            # Network Lab's kernel document is reStructuredText, whose note has the set's date.
            if p is cfg.get("kernel"):
                die(f"{pid}: converted_on is for a man page; the kernel document has the set's date")
            if p.get("kind", "man") != "man":
                die(f"{pid}: converted_on is for a man page; a {p['kind']} page has the set's date")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(p["converted_on"])):
                die(f"{pid}: converted_on must be a date, YYYY-MM-DD")
            try:
                datetime.date.fromisoformat(p["converted_on"])
            except ValueError:
                die(f"{pid}: converted_on must be a date, YYYY-MM-DD")
        lic = p.get("licence") or {}
        if lic.get("file") is not None:
            safe_rel(lic["file"], f"{pid}: licence.file")
        for v in lic.get("extra_files", []):
            safe_rel(v, f"{pid}: licence.extra_files")
        for where, _ in lic.get("evidence", []):
            if where != "page":
                safe_rel(where.split(":", 1)[1] if where.startswith("upstream:") else where, f"{pid}: licence evidence")
        s = p.get("sphinx") or {}
        for key in ("autodoc_files", "uses"):
            for v in s.get(key, []):
                safe_rel(re.sub(r"\s+\(.*\)\s*$", "", v), f"{pid}: sphinx.{key}")
        if s.get("template"):
            safe_rel(s["template"], f"{pid}: sphinx.template")
    for name, spec in cfg.get("licence_files", {}).items():
        safe_rel(name, f"licence_files {name}")
        kind, _, rest = spec.partition(":")
        if kind in ("src", "git"):
            rest = rest.partition(":")[2]
        safe_rel(rest, f"licence_files {name}: {spec}")
    for spdx, entry in cfg.get("licences", {}).items():
        if entry.get("file"):
            safe_rel(entry["file"].replace("{source}", "x").replace("{id}", "x"), f"licences {spdx}: file")
    for b, c in cfg.get("sphinx_builds", {}).items():
        if not isinstance(c, dict):
            continue
        if not NAME_RE.match(b):
            die(f"sphinx_builds: {b!r} must be a plain name")
        for key in ("docs_dir", "conf_file", "package_root"):
            if c.get(key):
                safe_rel(c[key], f"sphinx_builds.{b}.{key}")
        for v in c.get("python_path", []):
            if v != ".":
                safe_rel(v, f"sphinx_builds.{b}.python_path")


def inside(base, path, what):
    """A path the build writes: it must be inside base, whatever it was made from."""
    real, root = os.path.realpath(path), os.path.realpath(base)
    if not real.startswith(root + os.sep):
        die(f"{what}: {path} is outside {base}")
    return path


def read_lock(text):
    lock = {}
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("#") or not line.strip():
            continue
        parts = line.split()
        if len(parts) != 4:
            die(f"packages.lock line {n}: four fields expected")
        kind, pkg, ver, sha = parts
        if kind not in ("bin", "src", "tool", "git", "file", "pip", "npm"):
            die(f"packages.lock line {n}: unknown kind {kind}")
        if kind == "git" and not re.match(r"^[0-9a-f]{40}$", ver):
            die(f"packages.lock line {n}: a git line needs the full 40-character commit")
        if kind == "git" and not re.match(r"^https://[^\s'\"\\]+$", sha):
            die(f"packages.lock line {n}: a git line's URL must be https://")
        if kind in ("bin", "src", "tool", "git", "npm") and not NAME_RE.match(pkg):
            die(f"packages.lock line {n}: {pkg!r} must be a plain name")
        if kind == "file":
            repo, _, path = pkg.partition("/")
            if not NAME_RE.match(repo):
                die(f"packages.lock line {n}: {repo!r} must be a plain name")
            safe_rel(path, f"packages.lock line {n}")
        lock[(kind, pkg)] = (ver, sha)
    return lock


def noepoch(v):
    return re.sub(r"^\d+:", "", v)


def src_ver(src):
    return LOCK[("src", src)][0]


def src_dir(src):
    return os.path.join(W, "src", src)


def git_commit(repo):
    if ("git", repo) not in LOCK:
        die(f"repository {repo} has no git line in packages.lock")
    return LOCK[("git", repo)][0]


def git_url(repo):
    return LOCK[("git", repo)][1]


def git_dir(repo):
    return os.path.join(W, "git", repo)


def git_label(repo):
    return CFG.get("repositories", {}).get(repo, {}).get("version") or git_commit(repo)[:12]


def git_title(repo):
    return CFG.get("repositories", {}).get(repo, {}).get("title") or repo


def git_read(repo, path, binary=False):
    """A file from a pinned repository, checked against its file line in packages.lock."""
    if UPDATING:
        fp = os.path.join(git_dir(repo), path)
        if not os.path.realpath(fp).startswith(os.path.realpath(git_dir(repo)) + os.sep):
            die(f"{repo}/{path} is a symbolic link to a file outside the repository")
        data = open(fp, "rb").read()
        return data if binary else data.decode("utf-8")
    key = ("file", f"{repo}/{path}")
    if key not in LOCK:
        die(f"{repo}/{path} is read but has no file line in packages.lock: pin it")
    commit, want = LOCK[key]
    if commit != git_commit(repo):
        die(f"{repo}/{path}: its file line is for commit {commit}, not the git line's {git_commit(repo)}")
    fp = os.path.join(git_dir(repo), path)
    if not os.path.isfile(fp):
        die(f"{repo}/{path} not found at {git_commit(repo)}")
    if not os.path.realpath(fp).startswith(os.path.realpath(git_dir(repo)) + os.sep):
        die(f"{repo}/{path} is a symbolic link to a file outside the repository")
    data = open(fp, "rb").read()
    if hashlib.sha256(data).hexdigest() != want:
        die(f"{repo}/{path}: SHA-256 differs from packages.lock")
    return data if binary else data.decode("utf-8")


def git_online(repo, path):
    url = git_url(repo).rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    commit = git_commit(repo)
    if url.startswith("https://github.com/"):
        return f"{url}/blob/{commit}/{path}", f"{url[8:]}/blob/{commit[:12]}/{path}"
    return url, url.split("://", 1)[-1]


def git_source_dir(repo):
    return f"{repo}-{git_commit(repo)[:12]}"


def deb_file(binary):
    d = os.path.join(W, "deb")
    for f in sorted(os.listdir(d)):
        if f.startswith(binary + "_") and f.endswith(".deb"):
            return os.path.join(d, f)
    die("no .deb for " + binary)


def course_line():
    c = CFG.get("course") or die("pages.json has no course: {\"name\", \"url\"}")
    url = c["url"]
    return (f' Converted by the {html.escape(c["name"])} course '
            f'(<a href="{url}">{html.escape(url.split("://", 1)[-1])}</a>, {html.escape(c.get("converter", DEFAULT_CONVERTER))}).')


# ---------------------------------------------------------------- debian/copyright (DEP-5)

def dep5_stanzas(text):
    out = []
    for para in re.split(r"\n\s*\n", text):
        fields, key = {}, None
        for line in para.splitlines():
            m = re.match(r"^([A-Za-z-]+):\s?(.*)$", line)
            if m and not line.startswith((" ", "\t")):
                key = m.group(1)
                fields[key] = m.group(2)
            elif key:
                fields[key] += "\n" + line
        if "Files" in fields:
            out.append(fields)
    return out


def is_dep5(text):
    """Whether a debian/copyright file is in Debian's machine-readable format (DEP-5): its first
    field is Format (or Format-Specification, before version 1.0). Field names are not case
    sensitive, and a byte order mark before it does not count."""
    return re.match(r"(?:format|format-specification)[ \t]*:", text.lstrip("\ufeff"), re.I) is not None


# A line of a copyright file that names a holder: the word "copyright" and a year on one line.
COPYRIGHT_NOTICE_RE = re.compile(r"(?i)\bcopyright\b.*\b(?:1[89]|20)\d\d\b")
# Lines that do not name the package's upstream holders: the FSF's line in a GPL or LGPL text
# pasted into the file, and the Debian packaging's own copyright.
NOT_UPSTREAM_RE = re.compile(r"(?i)free software foundation|debian|packag")


def upstream_copyright_lines(text):
    """The lines of a free-form debian/copyright that name a holder of the package itself: the
    word "copyright" and a year, not the FSF's line of a licence text, and not the Debian
    packaging's (the line, or the heading it is indented under, names Debian or packaging, as
    in "The Debian packaging is:"). A person still confirms that they are the upstream holders."""
    rows, out = text.split("\n"), []
    for i, line in enumerate(rows):
        if not COPYRIGHT_NOTICE_RE.search(line) or NOT_UPSTREAM_RE.search(line):
            continue
        indent = len(line) - len(line.lstrip())
        heading = ""
        for back in reversed(rows[:i]):
            if back.strip() and len(back) - len(back.lstrip()) < indent and re.search(r"[A-Za-z]", back):
                heading = back
                break
        if not NOT_UPSTREAM_RE.search(heading):
            out.append(line.strip())
    return out


def debian_file_problem(text):
    """Why a debian/copyright file cannot stand, whole, for a page's copyright and authors
    (copyright.debian_file), or None. It must not be machine-readable: a DEP-5 file says which
    stanza covers the page, and copyright.debian_stanza shows that one. And it must name at
    least one holder: a line with the word "copyright" and a year. check.py asks the same."""
    if is_dep5(text):
        return ("debian/copyright is machine-readable (DEP-5): show the stanza that covers the page "
                "with copyright.debian_stanza, not copyright.debian_file")
    if not upstream_copyright_lines(text):
        return ("debian/copyright has no copyright line for the package itself (the word copyright and a year, "
                "not the FSF's line of a licence text and not the Debian packaging's), so it names no holder")
    return None


def debian_copyright_text(src):
    return open(os.path.join(src_dir(src), "debian", "copyright"), encoding="utf-8").read()


def dep5_stanza(src, files_value):
    text = debian_copyright_text(src)
    if not is_dep5(text):
        # Without this, a page would ship with no copyright lines and no error.
        die(f"{src}: debian/copyright is not machine-readable (DEP-5), so it has no 'Files: {files_value}' "
            "stanza. To show the whole file in the notice, use copyright.debian_file")
    for st in dep5_stanzas(text):
        if " ".join(st["Files"].split()) == files_value:
            return st
    die(f"{src}: no 'Files: {files_value}' stanza in debian/copyright")


def dep5_for_path(src, path):
    """The DEP-5 stanza that applies to a path: the last matching Files pattern wins."""
    text = debian_copyright_text(src)
    if not is_dep5(text):
        return None
    hit = None
    for st in dep5_stanzas(text):
        for pat in st["Files"].split():
            rx = "^" + re.escape(pat).replace(r"\*", ".*").replace(r"\?", ".") + "$"
            if re.match(rx, path):
                hit = st
    return hit


# ---------------------------------------------------------------- roff handling

def font_macro_inline(macro, args):
    """.B/.I/.BI/.BR/... as inline font escapes: same text, same fonts."""
    words = re.findall(r'"[^"]*"|(?:\\.|[^\s\\])+', args)  # roff arguments: "\ " does not split
    words = [w[1:-1] if w.startswith('"') and w.endswith('"') else w for w in words]
    if macro in ("B", "I"):
        return "\\f" + macro + " ".join(words) + "\\fR"
    fonts = [macro[0], macro[1]]
    return "".join("\\f" + fonts[i % 2] + w for i, w in enumerate(words)) + "\\fR"


def preprocess_tables(roff):
    """mandoc does not run macro lines inside tbl tables: it prints their text in a row of its
    own, without the font. Rewrite font-macro lines there as the equivalent inline font escapes,
    so the text stays in its cell with its font. Returns the roff and the list of changes for
    the modification notice."""
    out, changes, in_tbl = [], [], False
    for n, line in enumerate(roff.split("\n"), 1):
        if line.startswith(".TS"):
            in_tbl = True
        elif line.startswith(".TE"):
            in_tbl = False
        elif in_tbl:
            m = re.match(r"^\.(B|I|BI|IB|BR|RB|IR|RI)(?:\s+(.*))?$", line)
            if m and m.group(2):
                out.append(font_macro_inline(m.group(1), m.group(2)))
                changes.append(f"line {n}: the .{m.group(1)} macro inside a table was written as inline font escapes, so its text stays in its table cell")
                continue
        out.append(line)
    return "\n".join(out), changes


def leading_comments(roff):
    lines, rows = [], roff.split("\n")
    # A page may have its title line first and its copyright comments right below (unbound(8)).
    if rows[0].startswith(".TH "):
        rows = rows[1:]
    for line in rows:
        if re.match(r"^[.']\\\"", line) or line.strip() in (".", ""):
            lines.append(line)
        else:
            break
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def has_copyright_line(header):
    """Whether a page's header names its copyright: the word "copyright", in any case, as a
    whole word (LC-5). check.py checks the header in each committed notice the same way."""
    return re.search(r"\bcopyright\b", header, re.I) is not None


# A header written by a generator (DocBook XSL's "Generator:", or a "DO NOT EDIT" banner). Its
# Author: line is the generator's template, often a placeholder, so it credits no one.
GENERATED_HEADER_RE = re.compile(r"(?im)^[.']\\\"\s*(?:generator\s*:|.*\bdo not edit\b|.*\bgenerated (?:from|by)\b)")
# What an Author: line holds when it names no one.
AUTHOR_PLACEHOLDER_RE = re.compile(r"(?i)fixme|\btodo\b|\btbd\b|\btba\b|\btbc\b|\bxxx\b|\bunknown\b|\bnone\b"
                                   r"|\bn/a\b|\banonymous\b|\bnobody\b|\bsee\b|\bauthors?\b|\bplaceholder\b"
                                   r"|\byour name\b|\b(?:john|jane) doe\b|\binconnu\b|\bdesconocido\b|\bunbekannt\b")
# Values that are a placeholder when they are the whole value, though the word can be part of a name.
AUTHOR_PLACEHOLDER_VALUES = {"name", "various", "somebody", "someone", "maintainer", "root", "nn", "xx"}


def author_names(value):
    """Whether the value of an Author: line is plausibly a person's or a group's name: it does
    not start with a placeholder's mark ([, $, <, ( or punctuation), holds no placeholder word
    (FIXME, TBD, unknown, none, see, author ...) and has a word of two or more letters."""
    v = value.strip()
    if not v or not (v[0].isalpha()):
        return False
    if AUTHOR_PLACEHOLDER_RE.search(v):
        return False
    if " ".join(re.findall(r"[^\W\d_]+", v)).lower() in AUTHOR_PLACEHOLDER_VALUES:
        return False
    return re.search(r"[^\W\d_]{2,}", v) is not None


def has_author_line(header):
    """Whether a page's header names its authors on a labelled comment line, "Author:" or
    "Authors:" (ipvsadm(8)), in any case, with what is plausibly a name after it. Prose such as
    "Written by" is not enough, and nor is any Author: line in a generator's header."""
    if GENERATED_HEADER_RE.search(header):
        return False
    return any(author_names(m.group(1)) for m in
               re.finditer(r"^[.']\\\"\s*authors?\s*:(.*)$", header, re.I | re.M))


def header_credits(header):
    """Whether a header shown in a notice names the copyright holders or authors (LC-5): a
    copyright line or an author line. check.py checks the committed notice the same way."""
    return has_copyright_line(header) or has_author_line(header)


def leading_code_comments(text):
    """The comment block at the top of a source file (C, assembly, shell or Makefile style)."""
    lines, in_block = [], False
    for line in text.split("\n"):
        s = line.strip()
        if in_block:
            lines.append(line)
            if "*/" in s:
                in_block = False
            continue
        if s.startswith("/*"):
            lines.append(line)
            in_block = "*/" not in s
        elif s.startswith(("//", "#")) and not s.startswith(("#include", "#define", "#if", "#ifdef", "#ifndef", "#pragma")):
            lines.append(line)
        elif not s and lines:
            lines.append(line)
        else:
            break
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def mandoc(roff):
    r = subprocess.run(["mandoc", "-T", "html", "-O", "fragment"], input=roff.encode(),
                       capture_output=True, check=True)
    lint = subprocess.run(["mandoc", "-T", "lint", "-W", "unsupp"], input=roff.encode(),
                          capture_output=True)
    msgs = [re.sub(r"^mandoc: <stdin>:", "line ", l) for l in (lint.stdout + lint.stderr).decode().splitlines() if "UNSUPP" in l]
    return r.stdout.decode(), msgs


def summarise_unsupp(msgs):
    """Group mandoc's UNSUPP notes: 'line 260:4: UNSUPP: ignoring macro in table: sp' x N."""
    groups = {}
    for m in msgs:
        mm = re.match(r"^line (\d+):\d+: UNSUPP: (.*)$", m)
        if not mm:
            groups.setdefault(m, []).append(None)
            continue
        groups.setdefault(mm.group(2), []).append(int(mm.group(1)))
    out = []
    for what, lines in sorted(groups.items()):
        lines = [l for l in lines if l is not None]
        where = ""
        if lines:
            where = f" at line {lines[0]}" if len(lines) == 1 else f" {len(lines)} times, lines {min(lines)} to {max(lines)}"
        why = ""
        if re.search(r"ignoring macro in table: (sp|br)$", what):
            why = " (vertical space or a line break inside a table cell; no text)"
        out.append(f"mandoc: {what}{where}{why}")
    return out


# ---------------------------------------------------------------- HTML post-processing

# What a page may not hold: the shared reader (platform/shell/src/manual-reader.mjs) refuses a
# page with any of these, and check.py refuses them too. Elements that can hold text stop the
# build; the others hold none, so the converters remove them and say so in the page's notes.
REFUSED_WITH_TEXT = ("iframe", "frame", "frameset", "object", "embed", "applet", "noscript", "template")
REFUSED_NO_TEXT = ("script", "style", "link", "meta", "base", "animate", "animateMotion", "animateTransform", "set")
REFUSED_RE = re.compile(r"<(" + "|".join(REFUSED_WITH_TEXT + REFUSED_NO_TEXT) + r")(?=[\s/>])", re.I)
URL_ATTRS = ("href", "src", "srcset", "poster", "action", "formaction", "xlink:href", "data", "background", "cite")
BAD_URL_RE = re.compile(r"\s(" + "|".join(re.escape(a) for a in URL_ATTRS) +
                        r""")\s*=\s*(["'])\s*(?:javascript|vbscript|data\s*:\s*text/html)[^"']*\2""", re.I)
HANDLER_RE = re.compile(r"""\son[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", re.I)


class _MarkupScan(html.parser.HTMLParser):
    """Reads tags and attributes as a browser would (a "/" between attributes, unquoted values,
    character references in values), for the reader's rules."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = None

    def handle_starttag(self, tag, attrs):
        if self.found:
            return
        refused = {t.lower(): t for t in REFUSED_WITH_TEXT + REFUSED_NO_TEXT}
        if tag.lower() in refused:
            tag = refused[tag.lower()]
            self.found = f"{'an' if tag[0] in 'aeiou' else 'a'} <{tag}> element"
            return
        for name, value in attrs:
            name = name.lower()
            if name == "style":
                self.found = "a style attribute"
            elif name.startswith("on"):
                self.found = "an event handler attribute"
            elif name in URL_ATTRS and value is not None:
                # browsers ignore whitespace and control characters in a URL's scheme
                v = re.sub(r"[\x00-\x20]", "", value).lower()
                if v.startswith(("javascript:", "vbscript:", "data:text/html")):
                    self.found = "a javascript:, vbscript: or data:text/html address"
            if self.found:
                return


def unsafe_markup(fragment):
    """What in a page the reader would refuse or remove, as a short description, or None."""
    scan = _MarkupScan()
    scan.feed(fragment)
    scan.close()
    return scan.found


def remove_refused(frag, pid, notes):
    """Remove what the reader refuses and holds no text (style sheets, scripts, SVG animation,
    link/meta/base, event handlers, script addresses); stop on an element that can hold text."""
    m = re.search(r"<(" + "|".join(REFUSED_WITH_TEXT) + r")(?=[\s/>])", frag, re.I)
    if m:
        die(f"{pid}: the page has a <{m.group(1)}> element, which the reader refuses: leave the page out")
    counts = collections.Counter()
    for tag in REFUSED_NO_TEXT:
        pat = re.compile(rf"<{tag}(?=[\s/>])[^>]*?/>|<{tag}(?=[\s/>])[^>]*>.*?</{tag}\s*>|<{tag}(?=[\s/>])[^>]*>", re.I | re.S)
        frag, n = pat.subn("", frag)
        if n:
            counts[tag] += n
    frag, n = HANDLER_RE.subn("", frag)
    if n:
        counts["event handler attribute"] += n
    frag, n = BAD_URL_RE.subn("", frag)
    if n:
        counts["script address"] += n
    if counts:
        what = ", ".join(f"{n} {t if ' ' in t else '<' + t + '>'}" for t, n in sorted(counts.items()))
        notes.append(f"removed what the reader does not allow, which holds no text: {what}")
    left = unsafe_markup(frag)
    if left:
        die(f"{pid}: the page still has {left}, which the reader refuses, in a form the tool does not remove: "
            "leave the page out")
    return frag


def text_of(fragment):
    fragment = re.sub(r"<(script|style)\b[^>]*>.*?</\1\s*>", "", fragment, flags=re.I | re.S)
    t = re.sub(r"<[^>]+>", "", fragment)
    t = html.unescape(t).replace("\u00a0", " ")
    return re.sub(r"\s+", " ", t).strip()


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "section"


def option_token(text):
    """'-c count' -> 'c'; '--interface=X' -> 'interface'; 'via [ FAMILY ] ADDRESS' -> 'via';
    'ip_forward - BOOLEAN' -> 'ip_forward'; 'neigh/default/gc_thresh1' -> 'neigh.default.gc_thresh1'
    (the sysctl name's dotted form). Case is kept: ping's -i and -I differ."""
    first = re.split(r"[\s,=\[{(|]", text.strip(), maxsplit=1)[0]
    tok = re.sub(r"[^A-Za-z0-9_.:+-]", "", first.lstrip("-").replace("/", "."))
    tok = tok.strip(".:")
    return tok


class Anchors:
    def __init__(self):
        self.used, self.list = set(), []

    def add(self, base, label, kind, context):
        aid = base
        if aid in self.used and context:
            aid = f"{context}-{base}"
        n = 2
        root = aid
        while aid in self.used:
            aid = f"{root}-{n}"
            n += 1
        self.used.add(aid)
        self.list.append({"id": aid, "label": label if len(label) <= 80 else label[:79] + "…", "kind": kind})
        return aid


def add_ids(frag, strip_all=True):
    """Give every heading and every option/term an id. Removes the converter's own ids first,
    so the ids depend only on this function."""
    frag = re.sub(r'<a class="permalink" href="#[^"]*">(.*?)</a>', r"\1", frag, flags=re.S)
    strip = r"[a-z][a-z0-9]*" if strip_all else r"section|h[1-6]|dt"
    frag = re.sub(r'(<(?:' + strip + r')\b[^>]*?) id="[^"]*"', r"\1", frag)
    A = Anchors()
    A.used.update(re.findall(r'\sid="([^"]+)"', frag))  # ids the converter keeps (footnotes)
    current = [None]
    pat = re.compile(
        r'(?P<h><(?P<ht>h[1-6])(?P<ha>[^>]*)>(?P<hc>(?:(?!</h[1-6]>).)*?)</(?P=ht)>)'
        r'|(?P<dt><dt(?P<da>[^>]*)>(?P<dc>(?:(?!</dt>).)*?)</dt>)'
        r'|(?P<p><p class="Pp">(?P<pc><b>(?:(?!</p>).)*?)</p>(?P<pn>\s*<div class="Bd-indent">))', re.S)

    def rep(m):
        if m.group("h"):
            label = text_of(m.group("hc"))
            aid = A.add(slug(label), label, "section", None)
            current[0] = aid
            return f'<{m.group("ht")}{m.group("ha")} id="{aid}">{m.group("hc")}</{m.group("ht")}>'
        if m.group("dt"):
            label = text_of(m.group("dc"))
            if not label:
                return m.group(0)
            tok = option_token(label) or slug(label)
            aid = A.add(tok, label, "term", current[0])
            return f'<dt{m.group("da")} id="{aid}">{m.group("dc")}</dt>'
        label = text_of(m.group("pc"))
        tok = option_token(label) or slug(label)
        aid = A.add(tok, label, "term", current[0])
        return f'<p class="Pp" id="{aid}">{m.group("pc")}</p>{m.group("pn")}'

    frag = pat.sub(rep, frag)
    # A link of an mdoc page to one of its own sections (.Sx) names the title: #TIME_FORMATS.
    return re.sub(r'(<a class="Sx" href="#)([^"]*)"', lambda m: m[1] + slug(m[2]) + '"', frag), A.list


def doc_ids(frag):
    """Anchors for an Asciidoctor document. The author's ids are kept (lessons and other
    chapters link to them); a heading without one, and every term of a description list, gets
    one from its text."""
    A = Anchors()
    A.used.update(re.findall(r'\sid="([^"]+)"', frag))
    current = [None]
    pat = re.compile(
        r'(?P<h><(?P<ht>h[1-6])(?P<ha>[^>]*)>(?P<hc>(?:(?!</h[1-6]>).)*?)</(?P=ht)>)'
        r'|(?P<dt><dt(?P<da>[^>]*)>(?P<dc>(?:(?!</dt>).)*?)</dt>)', re.S)

    def rep(m):
        if m.group("h"):
            label = text_of(m.group("hc"))
            if not label:
                return m.group(0)
            have = re.search(r'\sid="([^"]+)"', m.group("ha")) or re.search(
                r'<section id="([^"]+)">(?:\s|<span id="[^"]*"></span>)*$', frag[:m.start()])
            if have:
                A.list.append({"id": have.group(1), "label": label if len(label) <= 80 else label[:79] + "…", "kind": "section"})
                current[0] = have.group(1)
                return m.group(0)
            aid = A.add(slug(label), label, "section", None)
            current[0] = aid
            return f'<{m.group("ht")}{m.group("ha")} id="{aid}">{m.group("hc")}</{m.group("ht")}>'
        label = text_of(m.group("dc"))
        if not label:
            return m.group(0)
        have = re.search(r'\sid="([^"]+)"', m.group("da"))
        if have:
            A.list.append({"id": have.group(1), "label": label if len(label) <= 80 else label[:79] + "…", "kind": "term"})
            return m.group(0)
        tok = option_token(label) or slug(label)
        aid = A.add(tok, label, "term", current[0])
        return f'<dt{m.group("da")} id="{aid}">{m.group("dc")}</dt>'

    return pat.sub(rep, frag), A.list


def link_xrefs(frag, targets, self_id):
    """name(N) and <b>name</b>(N) become links when the page is in the set."""
    links = []

    def resolve(name, sec):
        key = f"{name}.{sec}"
        if key in targets["exact"]:
            return targets["exact"][key]
        cands = targets["name"].get(name, [])
        if len(cands) == 1:
            return cands[0]
        return None

    pat = re.compile(r'<(b|i)>([A-Za-z_][\w.+-]*)</\1>(?:\s|&#x00A0;)?\(([1-8])[a-z]*\)'
                     r'|(?<![\w/.>-])([A-Za-z_][\w.+-]*)(?:\s|&#x00A0;)?\(([1-8])[a-z]*\)')

    def rep(m):
        name, sec = (m.group(2), m.group(3)) if m.group(1) else (m.group(4), m.group(5))
        tgt = resolve(name, sec)
        if not tgt or tgt == self_id:
            return m.group(0)
        links.append(tgt)
        return f'<a class="xr" href="{tgt}.html">{m.group(0)}</a>'

    parts = re.split(r"(<a\b.*?</a>|<[^>]+>)", frag, flags=re.S)
    # Work on text between anchors only; tags are rejoined untouched.
    out, buf = [], ""
    for p in parts:
        if p.startswith("<a") and p.endswith("</a>"):
            out.append(pat.sub(rep, buf)); buf = ""; out.append(p)
        else:
            buf += p
    out.append(pat.sub(rep, buf))
    return "".join(out), sorted(set(links))


def nested_wrap(frag):
    out, depth, i = [], 0, 0
    for m in re.finditer(r"<table\b|</table>", frag):
        out.append(frag[i:m.start()])
        if m.group(0) == "<table":
            if depth == 0:
                out.append('<div class="table-wrap">')
            depth += 1
            out.append("<table")
        else:
            depth -= 1
            out.append("</table>")
            if depth == 0:
                out.append("</div>")
        i = m.end()
    out.append(frag[i:])
    return "".join(out)


# mandoc writes the look of a few table cells as style attributes. The course's pages allow no
# style attribute (its Content-Security-Policy and its shared style check), so the same look is
# named by a class, which the reader styles. Only these three are expected.
STYLE_CLASSES = (
    ('<table class="tbl" border="1" style="border-style: solid;"', '<table class="tbl tbl-box" border="1"'),
    ('<td style="vertical-align: top;"', '<td class="td-top"'),
    (' style="text-align: center;"', ' class="td-center"'),
    # tbl's rules between rows and between columns, as in ascii(7); the reader's CSS draws them.
    ('<tr style="border-bottom-style: solid;"', '<tr class="tr-rule"'),
    ('<td style="border-right-style: solid;"', '<td class="td-rule"'),
    ('<dd style="width: auto;">', '<dd>'),   # ssh(1): the width that a <dd> has anyway
)


def classes_for_styles(frag):
    for old, new in STYLE_CLASSES:
        frag = frag.replace(old, new)
    if " style=" in frag:
        die("an unexpected style attribute: " + frag[frag.index(" style="):][:80])
    return frag


# ---------------------------------------------------------------- licences

def licence_entry(page):
    spdx = page["licence"]["spdx"]
    if spdx not in LICENCES:
        die(f"{page['id']}: licence {spdx} is not known. Add it to pages.json \"licences\" with its text, "
            "or move the page to \"left_out\" with the reason. Do not guess.")
    return LICENCES[spdx]


def licence_name(page):
    return licence_entry(page).get("name") or page["licence"]["spdx"]


def licence_file(page):
    if page["licence"].get("file"):
        return page["licence"]["file"]
    entry = licence_entry(page)
    if not entry.get("file"):
        die(f"{page['id']}: licence {page['licence']['spdx']} needs the project's own text: give licence.file "
            "and a licence_files entry")
    return entry["file"].format(source=page.get("source", ""), id=page["id"])


def read_from_spec(spec):
    kind, _, rest = spec.partition(":")
    if kind == "src":
        src, _, path = rest.partition(":")
        return open(os.path.join(src_dir(src), path), "rb").read()
    if kind == "git":
        repo, _, path = rest.partition(":")
        return git_read(repo, path, binary=True)
    if kind == "common":
        p = os.path.join(W, "common-licenses", rest)
        if not os.path.exists(p):
            p = os.path.join("/usr/share/common-licenses", rest)
        return open(p, "rb").read()
    if kind == "course":
        return open(os.path.join(M, rest), "rb").read()
    if kind == "shared":
        return open(os.path.join(TOOL, "licence-texts", rest), "rb").read()
    die(f"unknown licence file source {spec}")


def write_licences(pages):
    L = os.path.join(O, "licences")
    os.makedirs(os.path.join(L, "debian"), exist_ok=True)
    written = {}

    def put(name, data):
        if name in written and written[name] != data:
            die(f"licences/{name} would be written twice with different text")
        written[name] = data
        open(inside(L, os.path.join(L, name), "a licence file"), "wb").write(data)

    for name, spec in CFG.get("licence_files", {}).items():
        put(name, read_from_spec(spec))
    by_spdx = collections.defaultdict(list)
    for p in pages:
        by_spdx[p["licence"]["spdx"]].append(p)
    for spdx, ps in sorted(by_spdx.items()):
        entry = licence_entry(ps[0])
        if entry.get("header_marker"):
            # One text, exactly as it stands in the header of every page that uses it.
            marker = entry["header_marker"]
            texts = set()
            for p in ps:
                m = re.search(r"%%%LICENSE_START\(" + re.escape(marker) + r"\)\n(.*?)\n[.']\\\" %%%LICENSE_END", p["_text"], re.S)
                if not m:
                    die(p["id"] + f": {marker} block not found")
                texts.add("\n".join(re.sub(r"^[.']\\\" ?", "", l) for l in m.group(1).split("\n")))
            if len(texts) != 1:
                die(f"the {marker} text differs between pages: check each one")
            title = entry.get("title", entry.get("name", spdx))
            put(licence_file(ps[0]), (
                f"{title} (SPDX: {spdx}), as it stands in the\n"
                f"header of each page that uses it (%%%LICENSE_START({marker})):\n\n" + texts.pop() + "\n").encode())
        elif entry.get("per_page") == "header":
            # The licence exactly as it stands in each page's header.
            for p in ps:
                hdr = "\n".join(re.sub(r"^[.']\\\"\s?", "", l) for l in leading_comments(p["_text"]).split("\n"))
                put(licence_file(p), (
                    f"Licence of {p['name']}({p['section']}) from Debian package {p['binary']} {LOCK[('bin', p['binary'])][0]},\n"
                    f"exactly as it stands in the page's header (SPDX: {spdx}):\n\n" + hdr.strip() + "\n").encode())
        elif entry.get("from"):
            for p in ps:
                put(licence_file(p), read_from_spec(entry["from"]))
        for p in ps:
            if not os.path.exists(os.path.join(L, licence_file(p))):
                die(f"{p['id']}: licences/{licence_file(p)} is not written: add it to licence_files")
            for f in p["licence"].get("extra_files", []):
                if not os.path.exists(os.path.join(L, f)):
                    die(f"{p['id']}: licences/{f} is not written: add it to licence_files")
    # Debian's copyright file for every Debian source package used.
    for src in sorted({p["source"] for p in pages if p.get("source")}):
        shutil.copy(os.path.join(src_dir(src), "debian", "copyright"),
                    os.path.join(L, "debian", f"{src}_{noepoch(src_ver(src))}.copyright.txt"))
    for name in os.listdir(L):
        if os.path.isfile(os.path.join(L, name)) and not os.path.getsize(os.path.join(L, name)):
            die("empty licence file " + name)


def check_evidence(page, text):
    for where, needle in page["licence"].get("evidence", []):
        if where == "page":
            hay = text
        elif page.get("repository"):
            hay = git_read(page["repository"], where.split(":", 1)[1] if where.startswith("upstream:") else where)
        elif where.startswith("upstream:"):
            hay = open(os.path.join(src_dir(page["source"]), where.split(":", 1)[1]), encoding="utf-8", errors="replace").read()
        else:
            hay = open(os.path.join(src_dir(page["source"]), where), encoding="utf-8", errors="replace").read()
        if needle not in hay:
            die(f"{page['id']}: licence evidence not found: '{needle}' in {where}. Review the licence before rebuilding.")
    if not page["licence"].get("evidence"):
        die(f"{page['id']}: no licence evidence. Record where the licence was read (LC-4).")
    licence_rules(page, text)


def gfdl_marker(text):
    """The first GFDL marker in a page's source text, or None."""
    low = text.lower()
    return next((m for m in GFDL_MARKERS if m.lower() in low), None)


def licence_rules(page, text):
    lic = page["licence"]
    spdx = lic["spdx"]
    if "gfdl_approved" in lic:
        problem = gfdl_approval_problem(lic["gfdl_approved"])
        if problem:
            die(f"{page['id']}: {problem}")
    else:
        if spdx.startswith("GFDL"):
            die(f"{page['id']}: {spdx}: the tool does not keep the GFDL's rules (invariant sections, cover texts). "
                "Leave the page out, or record the owner's approval in licence.gfdl_approved")
        marker = gfdl_marker(text)
        if marker:
            die(f"{page['id']}: its source mentions \"{marker}\" (the GFDL). Check its licence; to ship it, "
                "record the owner's approval in licence.gfdl_approved")
    entry = licence_entry(page)
    cp = page.get("copyright") or {}
    # (A Debian page's licence text is in its package's debian/copyright, committed with it.)
    if entry.get("inline") and page.get("repository") and not cp.get("inline_licence"):
        die(f"{page['id']}: {spdx} must go with every copy: set copyright.inline_licence")
    if entry.get("copyright_line") and not ((page.get("attribution") or {}).get("copyright") or cp.get("header")):
        die(f"{page['id']}: {spdx} asks that its copyright notice be kept: set attribution.copyright to it "
            "(or copyright.header)")


# ---------------------------------------------------------------- notice block

def licence_paragraphs(page, e):
    lic = page["licence"]
    spdx = lic["spdx"]
    parts = [f'<p>Licence: <a class="licence" href="../licences/{licence_file(page)}">{e(licence_name(page))}</a> '
             f'(SPDX: <code>{e(spdx)}</code>), as stated in {e(lic["read_from"])}.'
             + (f' Licence URL: <a href="{lic["url"]}">{lic["url"]}</a>.' if lic.get("url") else "")
             + "</p>"]
    if licence_entry(page).get("adaptation"):
        parts.append(f"<p>{e(licence_entry(page)['adaptation'])}</p>")
    return parts


# What the notice says of a whole copyright file (copyright.debian_file). check.py requires it,
# word for word, so that nobody reads the file as this page's own credits.
DEBIAN_FILE_SENTENCE = ("The file is not in Debian's machine-readable format, so it does not say which of the "
                        "package's files each line covers: it names the copyright holders and authors of the "
                        "package as a whole, not of this page alone. It is reproduced whole and verbatim:")


def debian_file_paragraphs(src, ver, text, e):
    """copyright.debian_file: Debian's whole copyright file, verbatim, for a package whose file is
    not machine-readable, after DEBIAN_FILE_SENTENCE."""
    return [f'<p class="notice-debian-file">Copyright and authors, from Debian\'s copyright file for this package '
            f'(<a href="../licences/debian/{src}_{noepoch(ver)}.copyright.txt">debian/copyright</a>). '
            f'{e(DEBIAN_FILE_SENTENCE)}</p>',
            f'<pre class="notice-debian-copyright">{e(text.rstrip())}</pre>']


def notice_block(page, header, stanza, sections, extra_changes, source_files, online_path, debian_file=None):
    """The notice for a Debian page: a manual page, or a document from a Debian source package."""
    lic = page["licence"]
    spdx = lic["spdx"]
    src, ver = page["source"], src_ver(page["source"])
    bver = LOCK[("bin", page["binary"])][0]
    e = html.escape
    parts = [f'<footer class="man-notice" id="licence-notice">', '<h2 class="notice-title">Licence and source</h2>']
    parts.append(f'<p>From the {DEBIAN_RELEASE} package <b>{e(page["binary"])}</b> version <b>{e(bver)}</b> '
                 f'(source package {e(src)} {e(ver)}).</p>')
    parts += licence_paragraphs(page, e)
    if licence_entry(page).get("share_alike"):
        parts.append("<p>This HTML version is an adaptation of the original page and is licensed under the same "
                     f"licence, {'CC BY-SA 4.0' if spdx == 'CC-BY-SA-4.0' else e(licence_name(page))}. The original's authors and copyright are in its AUTHORS and COPYRIGHT "
                     "sections above.</p>")
    for f in [x for x in lic.get("extra_files", []) if x != licence_file(page)]:
        parts.append(f'<p>See also: <a class="licence" href="../licences/{f}">{e(f)}</a>.</p>')
    if page["copyright"].get("inline_licence"):
        parts += inline_licence(page, e)
    if header:
        parts.append("<p>The page's original header, reproduced verbatim:</p>")
        parts.append(f'<pre class="notice-header">{e(header)}</pre>')
    if sections:
        links = ", ".join(f'<a href="#{a}">{e(t)}</a>' for a, t in sections)
        parts.append(f"<p>Authors and copyright as stated in the page: {links}.</p>")
    if stanza:
        parts.append(f'<p>Copyright, from Debian\'s copyright file for this package (<a href="../licences/debian/'
                     f'{src}_{noepoch(ver)}.copyright.txt">debian/copyright</a>, "Files: {e(" ".join(stanza["Files"].split()))}"):</p>')
        parts.append(f'<pre class="notice-copyright">{e(stanza.get("Copyright", "").strip())}</pre>')
    if debian_file is not None:
        parts += debian_file_paragraphs(src, ver, debian_file, e)
    links = []
    for kind, rel, path in source_files:
        links.append(f'<a class="source" href="../source/{rel}">{e(path)}</a> ({kind})')
    parts.append("<p>Source of this page, unmodified: " + "; ".join(links) + ". "
                 f'Online: <a href="{SOURCES}/{src}/{noepoch(ver)}/{online_path}/">sources.debian.org/src/{e(src)}/{e(noepoch(ver))}/{e(online_path)}</a>.</p>')
    mod = f"Converted from the original manual page to HTML on {page.get('converted_on', DATE)}: anchors and links added; text unchanged."
    if page.get("_rst"):
        mod = f"Converted from the original reStructuredText document to HTML on {DATE}: anchors and links added; text unchanged."
    parts.append(f'<p class="notice-modified">{e(mod)}{course_line()}</p>')
    if extra_changes:
        parts.append("<p>Rendering notes (formatting only; no text was removed):</p><ul class=\"notice-changes\">"
                     + "".join(f"<li>{e(c)}</li>" for c in extra_changes) + "</ul>")
    parts.append("</footer>")
    return "\n".join(parts)


def inline_licence(page, e):
    text = open(os.path.join(O, "licences", licence_file(page)), encoding="utf-8").read()
    return ["<p>The licence, reproduced verbatim:</p>", f'<pre class="notice-licence">{e(text.rstrip())}</pre>']


def git_notice(page, kind_words, header, extra_changes, used, what_added, tool=None, course_sources=()):
    """The notice for a page from a Git repository: a document or a source file."""
    lic = page["licence"]
    e = html.escape
    repo = page["repository"]
    commit = git_commit(repo)
    parts = ['<footer class="man-notice" id="licence-notice">', '<h2 class="notice-title">Licence and source</h2>']
    att = page.get("attribution") or {}
    if att:
        line = f'<p>From <cite>{e(att["title"])}</cite>'
        if att.get("authors"):
            line += f', by {e(att["authors"])}'
        parts.append(line + f'. Repository: {e(git_title(repo))}, version {e(git_label(repo))} '
                     f'(commit <code>{commit}</code>).</p>')
        if att.get("copyright"):
            parts.append(f'<p>Copyright: {e(att["copyright"])}</p>')
    else:
        parts.append(f'<p>From {e(git_title(repo))}, version {e(git_label(repo))} (commit <code>{commit}</code>).</p>')
    parts += licence_paragraphs(page, e)
    if lic["spdx"].startswith("CC-"):
        parts.append("<p>This HTML version is an adaptation of the original, made as the note below says. "
                     f"It is offered under the same licence, {e(licence_name(page))}. The licensor offers the original "
                     "as-is, with no warranties: see section 5 of the licence, Disclaimer of Warranties and "
                     "Limitation of Liability.</p>")
    for f in [x for x in lic.get("extra_files", []) if x != licence_file(page)]:
        parts.append(f'<p>See also: <a class="licence" href="../licences/{f}">{e(f)}</a>.</p>')
    if page["copyright"].get("inline_licence"):
        parts += inline_licence(page, e)
    if header:
        parts.append("<p>The file's original header, reproduced verbatim:</p>")
        parts.append(f'<pre class="notice-header">{e(header)}</pre>')
    links = [f'<a class="source" href="../source/{git_source_dir(repo)}/{p}">{e(p)}</a>' for p in used]
    url, shown = git_online(repo, page["path"])
    parts.append("<p>Source of this page, unmodified: " + "; ".join(links) + f" (from {e(git_url(repo))} at commit "
                 f'<code>{commit}</code>). Online: <a href="{url}">{e(shown)}</a>.</p>')
    if course_sources:
        parts.append("<p>The course's own file used to build it: " + "; ".join(
            f'<a class="source" href="../source/{e(f)}">{e(f.split("/", 1)[1])}</a>' for f in course_sources) + ".</p>")
    mod = f"Converted from the original {kind_words} to HTML{' with ' + tool if tool else ''} on {DATE}: {what_added} added; text unchanged."
    if page.get("taken"):
        mod += f" Taken: {page['taken'].rstrip('.')}."
    parts.append(f'<p class="notice-modified">{e(mod)}{course_line()}</p>')
    if extra_changes:
        parts.append("<p>Rendering notes (formatting only; no text was removed):</p><ul class=\"notice-changes\">"
                     + "".join(f"<li>{e(c)}</li>" for c in extra_changes) + "</ul>")
    parts.append("</footer>")
    return "\n".join(parts)


# ---------------------------------------------------------------- sources

def copy_source(src, ver, relpath, data=None, from_path=None):
    rel = f"{src}-{noepoch(ver)}/{relpath}"
    dst = inside(os.path.join(O, "source"), os.path.join(O, "source", rel), "a source file")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if data is not None:
        open(dst, "wb").write(data)
    else:
        shutil.copy(from_path, dst)
    return rel


def copy_git_source(repo, path):
    rel = f"{git_source_dir(repo)}/{path}"
    dst = inside(os.path.join(O, "source"), os.path.join(O, "source", rel), "a source file")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(git_read(repo, path, binary=True))
    return rel


# ---------------------------------------------------------------- the kinds

def normalise_pages():
    """The page list in the order of index.json, with ids and kinds. Network Lab's top-level
    `kernel` is one Debian reStructuredText document at the end."""
    pages = []
    seen = set()
    for p in CFG["pages"]:
        p = dict(p)
        kind = p.setdefault("kind", "man")
        if kind == "man":
            p["id"] = f"{p['name']}.{p['section']}"
        elif kind in ("document", "source"):
            if "id" not in p:
                die(f"a {kind} page needs an id: {json.dumps(p)[:80]}")
        else:
            die(f"unknown kind {kind}")
        p.setdefault("copyright", {})
        if p["copyright"].get("debian_file") and not p.get("source"):
            die(f"{p['id']}: copyright.debian_file is Debian's copyright file: a page from Git has none")
        pages.append(p)
    if CFG.get("kernel"):
        k = dict(CFG["kernel"])
        k.update({"kind": "document", "format": "rst", "id": k["name"], "_legacy_kernel": True})
        k.setdefault("copyright", {})
        pages.append(k)
    for p in pages:
        if not ID_RE.match(p["id"]) or p["id"] in seen:
            die(f"page id {p['id']!r} is not valid or not unique")
        seen.add(p["id"])
        if not p.get("licence", {}).get("spdx"):
            die(f"{p['id']}: no licence. If the licence is unclear, move the page to left_out with the reason.")
    keys = page_keys([{"id": p["id"], "name": p.get("name"), "section": p.get("section"), "path": p.get("path"),
                       "repository": p.get("repository"), "deb_path": p.get("deb_path"),
                       "upstream": p.get("upstream"), "work_title": (p.get("attribution") or {}).get("title")}
                      for p in pages])
    for lo in CFG.get("left_out", []):
        if not lo.get("name") or not lo.get("reason", "").strip():
            die("every left_out entry needs a name and a reason")
        hit = left_out_hits(lo["name"], keys)
        if hit:
            die(f"{lo['name']} is both in the set ({hit}) and left out")
    return pages


def page_keys(pages):
    """Every name a page of the set can be given in left_out, mapped to its id: the id, a man
    page's name alone, name(section) and name.section, its deb_path and upstream paths, a Git
    page's path (with and without its repository), and a document's work title."""
    keys = {}
    for p in pages:
        keys[p["id"].lower()] = p["id"]
        if p.get("name"):
            keys.setdefault(p["name"].lower(), p["id"])
        if p.get("name") and p.get("section"):
            for k in (f"{p['name']}({p['section']})", f"{p['name']}.{p['section']}"):
                keys[k.lower()] = p["id"]
        for k in [p.get("deb_path")] + list(p.get("upstream") or []) + [p.get("work_title")]:
            if k:
                keys[k.strip().lower()] = p["id"]
        if p.get("path"):
            keys[p["path"].lower()] = p["id"]
            if p.get("repository"):
                keys[f"{p['repository']}/{p['path']}".lower()] = p["id"]
    return keys


def left_out_hits(name, keys):
    """The id of a page of the set that a left_out name refers to, or None. The name may be a
    page's id, a man page as name(section) or name.section, or text that names a page's path."""
    n = name.strip().lower()
    cands = {n, re.sub(r"^(.+?)\s*\(([0-9a-z]+)\)$", r"\1.\2", n)}
    cands |= {f"{a}.{b}" for a, b in re.findall(r"([\w.+:-]+)\(([0-9][0-9a-z]*)\)", n)}
    cands |= set(re.findall(r"[\w.+-]+(?:/[\w.+-]+)+", n))
    for c in cands:
        if c in keys:
            return keys[c]
    return None


# Where a man page's notice takes its copyright holders or authors from (LC-5).
COPYRIGHT_SOURCES = ("header", "sections", "debian_stanza", "debian_file")


def man_copyright_rules(p):
    """LC-5 for a man page: its notice names the copyright holders or authors. At least one of
    copyright.header (the page's own header, verbatim), copyright.sections (its AUTHORS or
    COPYRIGHT sections), copyright.debian_stanza (its Debian copyright stanza) or
    copyright.debian_file (Debian's whole copyright file, when it is not machine-readable). A
    licence whose text is in each page's header (the Linux man-pages licences, a header_marker
    or per_page header licence) needs the header."""
    cp = p.get("copyright") or {}
    if not any(cp.get(k) for k in COPYRIGHT_SOURCES):
        die(f"{p['id']}: the notice must name the copyright holders or authors: set copyright.header, "
            "copyright.sections, copyright.debian_stanza or copyright.debian_file")
    if cp.get("debian_stanza") and cp.get("debian_file"):
        die(f"{p['id']}: copyright.debian_stanza and copyright.debian_file both name Debian's copyright file: "
            "a machine-readable file has stanzas (debian_stanza), and any other is shown whole (debian_file)")
    entry = licence_entry(p)
    if (p["licence"]["spdx"].startswith("Linux-man-pages") or entry.get("header_marker")
            or entry.get("per_page") == "header") and not cp.get("header"):
        die(f"{p['id']}: {p['licence']['spdx']} is stated in the page's header: set copyright.header")


def render_man(p, targets):
    roff = p["_text"]
    check_evidence(p, roff)
    man_copyright_rules(p)
    src, ver = p["source"], src_ver(p["source"])
    bver, bsha = LOCK[("bin", p["binary"])]
    # Corresponding source: the roff exactly as installed by the .deb (decompressed), and the
    # upstream file(s) it is made from when they differ.
    files = [("as installed by the .deb", copy_source(src, ver, "installed/" + p["deb_path"][:-3], data=p["_raw"]), p["deb_path"][:-3])]
    for up in p["upstream"]:
        fp = os.path.join(src_dir(src), up)
        if not os.path.exists(fp):
            die(f"{p['id']}: upstream source {up} not found")
        if open(fp, "rb").read() != p["_raw"]:
            files.append(("source package", copy_source(src, ver, "upstream/" + up, from_path=fp), up))
    pre, changes = preprocess_tables(roff)
    frag, unsupp = mandoc(pre)
    orig_text = text_of(mandoc(roff)[0])
    conv_text = text_of(frag)
    # Every character (spaces aside: roff's .BR joins its arguments) must still be there.
    if collections.Counter("".join(orig_text.split())) != collections.Counter("".join(conv_text.split())):
        die(p["id"] + ": the table rewrite changed the text")
    # .UR given an e-mail address: link it as mailto: (the text is unchanged).
    frag = re.sub(r'href="([^":/#]+@[^":/#]+)"', r'href="mailto:\1"', frag)
    frag, anchors = add_ids(frag)
    frag, links = link_xrefs(frag, targets, p["id"])
    frag = nested_wrap(frag)
    frag = classes_for_styles(frag)
    if text_of(frag) != conv_text:
        die(p["id"] + ": post-processing changed the text")
    header = leading_comments(roff) if p["copyright"].get("header") else ""
    if p["copyright"].get("header") and not header_credits(header):
        die(p["id"] + ": no copyright line in the page's header, and no Author: or Authors: line. Show the header "
            "only where it names them or carries the licence; name them with copyright.sections, "
            "copyright.debian_stanza or copyright.debian_file")
    stanza = dep5_stanza(src, p["copyright"]["debian_stanza"]) if p["copyright"].get("debian_stanza") else None
    whole = None
    if p["copyright"].get("debian_file"):
        whole = debian_copyright_text(src)
        if debian_file_problem(whole):
            die(f"{p['id']}: copyright.debian_file: {debian_file_problem(whole)}")
    secs = []
    for want in p["copyright"].get("sections", []):
        hit = [a for a in anchors if a["kind"] == "section" and a["label"].upper().startswith(want)]
        if not hit:
            die(f"{p['id']}: section {want} not found")
        secs.append((hit[0]["id"], hit[0]["label"]))
    extra = changes + summarise_unsupp(unsupp)
    notice = notice_block(p, header, stanza, secs, extra, files, p["upstream"][0], debian_file=whole)
    name_line = ""
    m = re.search(r'<h1[^>]*id="name"[^>]*>.*?</h1>\s*(.*?)</section>', frag, re.S)
    if m:
        name_line = text_of(m.group(1))
    desc = re.split(r"\s+(?:\\-|-|—)\s+", name_line, maxsplit=1)[-1] if name_line else ""
    title = f"{p['name']}({p['section']})"
    body = (f'<article class="man-page" data-page="{p["id"]}" lang="en">\n{frag}\n{notice}\n</article>\n')
    open(os.path.join(O, "pages", p["id"] + ".html"), "w").write(body)
    deb_stanza = dep5_for_path(src, p["upstream"][0])
    entry = {
        "id": p["id"], "file": f"pages/{p['id']}.html", "name": p["name"], "section": p["section"],
        "title": title, "description": desc, "aliases": p.get("aliases", []),
        "command": p.get("command"), "in_guest": not p.get("not_in_guest", False) if p.get("command") else None,
        "package": p["binary"], "version": bver, "deb_sha256": bsha,
        "source_package": src, "source_version": ver,
        "source_url": f"{SOURCES}/{src}/{noepoch(ver)}/{p['upstream'][0]}/",
        "source_files": [f"source/{r}" for _, r, _ in files],
        "licence": p["licence"]["spdx"], "licence_file": f"licences/{licence_file(p)}",
        "licence_read_from": p["licence"]["read_from"],
        "debian_copyright_licence": (deb_stanza or {}).get("License", "").split("\n")[0] or "(not machine-readable)",
        "links_to": links, "anchors": anchors,
    }
    return entry, frag


DOCUTILS_SETTINGS = {"halt_level": 5, "embed_stylesheet": False, "syntax_highlight": "none",
                     "initial_header_level": 2, "doctitle_xform": True,
                     "file_insertion_enabled": False, "raw_enabled": False}


def render_rst_debian(k, targets):
    """A reStructuredText document from a Debian source package (Network Lab's kernel document)."""
    src = k["source"]
    kver = src_ver(src)
    rst_path = os.path.join(src_dir(src), k["path"])
    rst = open(rst_path, encoding="utf-8").read()
    k["_rst"] = True
    check_evidence(k, rst)
    from docutils.core import publish_parts
    import io
    warn = io.StringIO()
    # No file insertion (.. include:: would read any path) and no raw content (raw :url: would
    # fetch over the network). A system message would go into the page as text, so any one
    # stops the build.
    parts = publish_parts(rst, writer_name="html5", settings_overrides=DOCUTILS_SETTINGS | {
        "report_level": 2, "warning_stream": warn})
    frag = parts["html_title"] + parts["body"]
    if warn.getvalue().strip() or "system-message" in frag:
        die(f"{k['id']}: docutils reported a problem, which would go into the page: "
            f"{(warn.getvalue().strip() or 'a system message in the body')[:400]}")
    raw_text = text_of(frag)
    # Section ids from docutils move to the heading (same scheme as the manual pages).
    old_ids = re.findall(r'<section id="([^"]+)">\s*<h(\d)>(.*?)</h\2>', frag, re.S)
    frag, anchors = add_ids(frag, strip_all=False)
    for old, _, htext in old_ids:
        new = next(a["id"] for a in anchors if a["kind"] == "section" and a["label"] == text_of(htext))
        frag = frag.replace(f'href="#{old}"', f'href="#{new}"')
    frag, links = link_xrefs(frag, targets, k["id"] if not k.get("_legacy_kernel") else None)
    frag = nested_wrap(frag)
    removed = []
    frag = remove_refused(frag, k["id"], removed)
    if text_of(frag) != raw_text:
        die(k["id"] + ": post-processing changed the text")
    rel = copy_source(src, kver, k["path"], from_path=rst_path)
    whole = None
    if k["copyright"].get("debian_file"):
        if k["copyright"].get("debian_stanza"):
            die(f"{k['id']}: copyright.debian_stanza and copyright.debian_file both name Debian's copyright file")
        whole = debian_copyright_text(src)
        if debian_file_problem(whole):
            die(f"{k['id']}: copyright.debian_file: {debian_file_problem(whole)}")
        stanza = None
    else:
        stanza = dep5_stanza(src, k["copyright"].get("debian_stanza", "*"))
    extra = [l for l in warn.getvalue().splitlines() if l.strip()] + removed
    kind_label = "kernel source" if src == "linux" else "source package"
    notice = notice_block(k, rst.split("\n", 1)[0], stanza, [], extra, [(kind_label, rel, k["path"])], k["path"],
                          debian_file=whole)
    cls = "man-page kernel-doc" if k.get("_legacy_kernel") else "man-page doc-page"
    open(os.path.join(O, "pages", k["id"] + ".html"), "w").write(
        f'<article class="{cls}" data-page="{k["id"]}" lang="en">\n{frag}\n{notice}\n</article>\n')
    kbver, kbsha = LOCK[("bin", k["binary"])]
    entry = {"id": k["id"]}
    if not k.get("_legacy_kernel"):
        entry["kind"] = "document"
    entry.update({
        "file": f"pages/{k['id']}.html", "name": k["name"] if k.get("_legacy_kernel") else k["id"],
        "section": "kernel" if k.get("_legacy_kernel") else "",
        "title": f"{k['title']} (Linux kernel documentation)" if k.get("_legacy_kernel") else k["title"],
        "description": k.get("description", ""),
        "aliases": [], "command": None, "in_guest": None,
        "package": k["binary"], "version": kbver, "deb_sha256": kbsha,
        "source_package": src, "source_version": kver,
        "source_url": f"{SOURCES}/{src}/{kver}/{k['path']}/",
        "source_files": [f"source/{rel}"],
        "licence": k["licence"]["spdx"], "licence_file": f"licences/{licence_file(k)}",
        "licence_read_from": k["licence"]["read_from"],
        "debian_copyright_licence": stanza.get("License", "").split("\n")[0],
        "links_to": links, "anchors": anchors,
    })
    return entry, frag


def adoc_attributes(p):
    attrs = {}
    for f in p.get("attribute_files", []):
        for line in git_read(p["repository"], f).splitlines():
            m = re.match(r"^:([A-Za-z0-9_][A-Za-z0-9_-]*!?):(?:\s+(.*))?$", line)
            if m:
                attrs[m.group(1)] = m.group(2) or ""
    attrs.update(p.get("attributes", {}))
    return attrs


def node_modules():
    """Where stage.sh unpacked the diagram tools (MANUALS_NODE_MODULES overrides it), or None
    outside a build (check.py --reconvert run by hand) when MANUALS_NODE_MODULES is not set."""
    if os.environ.get("MANUALS_NODE_MODULES"):
        return os.environ["MANUALS_NODE_MODULES"]
    return os.path.join(W, "node", "node_modules") if W else None


def adoc_args(p, root, attrs):
    """What adoc.rb is given for a page, with the repository (or its committed copy) at root:
    render.py and check.py --reconvert convert it the same way."""
    args = {"file": os.path.join(root, p["path"]),
            "base_dir": os.path.join(root, p.get("base_dir") or os.path.dirname(p["path"])),
            "root": root, "attributes": attrs}
    if p.get("draw"):
        args["draw"] = {"node": os.environ.get("NODE", "node"), "script": os.path.join(TOOL, "draw.js"),
                        "modules": node_modules(), "tools": list(p["draw"])}
    if p.get("bibliography"):
        args["bibliography"] = os.path.join(root, p["bibliography"])
    if p.get("extensions"):
        args["extensions"] = [os.path.join(root, f) for f in p["extensions"]]
    return args


RENDERERS_CHECKED = {}
# Debian 12's nodejs package holds the node command; the engine (libnode.so.108) is in this
# package, which nodejs depends on at its exact version. It is pinned with its own tool line, so stage.sh checks its
# SHA-256 too. (The node-* packages it depends on, such as node-acorn, install at the archive's
# versions; draw.js loads none of them.)
NODE_LIBRARY = "libnode108"


def npm_lock_pins():
    """packages.lock's npm lines, each one a pin of a diagram tool the set's pages draw with:
    only those are fetched and unpacked where draw.js loads modules from."""
    want = {(n, v, d) for t in renderers_used() for n, v, _, d in RENDERERS[t]["packages"]}
    got = [(pk, v, d) for (kd, pk), (v, d) in sorted(LOCK.items()) if kd == "npm"]
    for name, ver, digest in got:
        if (name, ver, digest) not in want:
            die(f"packages.lock: npm {name} {ver} {digest} is not a pin of a diagram tool the set's pages draw "
                "with (render.py's RENDERERS): only those may be fetched; run UPDATE_LOCK=1")
    return got


def check_renderer(tool):
    """A diagram tool is the one pinned here: packages.lock has its npm lines and no others,
    the unpacked packages are those versions under the licences recorded here, and Node (and
    its library package) is the pinned one. Returns the versions draw.js reports."""
    if tool in RENDERERS_CHECKED:
        return RENDERERS_CHECKED[tool]
    r = RENDERERS[tool]
    for name, ver, spdx, digest in r["packages"]:
        got = LOCK.get(("npm", name))
        if not UPDATING and got != (ver, digest):
            die(f"{r['name']}: packages.lock must pin npm {name} {ver} {digest} (the tool's pin): run UPDATE_LOCK=1")
    if not UPDATING:
        npm_lock_pins()
    names = [n for n, *_ in r["packages"]]
    res = subprocess.run([os.environ.get("NODE", "node"), os.path.join(TOOL, "draw.js"), node_modules(), "--versions", *names],
                         capture_output=True, env=dict(os.environ, NODE_PATH=node_modules()))
    if res.returncode:
        die(f"{r['name']} is not installed in {node_modules()}: {res.stderr.decode()[-300:]}")
    found = json.loads(res.stdout)
    for name, ver, spdx, _ in r["packages"]:
        if found[name]["version"] != ver:
            die(f"{r['name']}: {name} {found[name]['version']} is installed, but the tool pins {ver}")
        if found[name]["license"] != spdx:
            die(f"{r['name']}: {name}'s package.json says its licence is {found[name]['license']!r}, not {spdx}: "
                "review it before it runs")
    pin = LOCK.get(("tool", "nodejs"))
    if not UPDATING and not os.environ.get("MANUALS_UNPINNED_TOOLS"):
        if not pin:
            die("a page with diagrams needs a pinned Node: add a tool nodejs line to packages.lock")
        if re.split(r"[+~-]", noepoch(pin[0]))[0] != found["node"]:
            die(f"Node {found['node']} is installed, but packages.lock pins {pin[0]}")
        lib = LOCK.get(("tool", NODE_LIBRARY))
        if not lib or lib[0] != pin[0]:
            die(f"a page with diagrams needs Node's library pinned too: packages.lock must have a tool {NODE_LIBRARY} "
                f"line at nodejs's version {pin[0]} (UPDATE_LOCK=1 writes it)")
    RENDERERS_CHECKED[tool] = found
    return found


def asciidoctor(p):
    """Convert one AsciiDoc file with the pinned Asciidoctor. Returns the HTML, the warnings,
    the files it included and Asciidoctor's version."""
    repo = p["repository"]
    git_read(repo, p["path"])  # checks the pin
    for tool in p.get("draw") or []:
        check_renderer(tool)
    if p.get("bibliography"):
        git_read(repo, p["bibliography"])
    for f in p.get("extensions") or []:
        digest = hashlib.sha256(git_read(repo, f, binary=True)).hexdigest()
        if not approved_extension(git_url(repo), f, digest):
            die(f"{p['id']}: the extension {f} of {git_url(repo)} (SHA-256 {digest}) is not an approved project "
                "extension: each needs the owner's approval, recorded in render.py's APPROVED_EXTENSIONS")
    args = adoc_args(p, git_dir(repo), adoc_attributes(p))
    r = subprocess.run([os.environ.get("RUBY", "ruby"), os.path.join(TOOL, "adoc.rb")], input=json.dumps(args).encode(),
                       capture_output=True)
    if r.returncode:
        die(f"{p['id']}: asciidoctor failed: {r.stderr.decode()[-500:]}")
    res = json.loads(r.stdout.decode())
    pin = LOCK.get(("tool", "ruby-asciidoctor"))
    if not UPDATING and not os.environ.get("MANUALS_UNPINNED_TOOLS"):
        if not pin:
            die("an AsciiDoc page needs a pinned Asciidoctor: add a tool ruby-asciidoctor line to packages.lock")
        if noepoch(pin[0]).split("-")[0] != res["version"]:
            die(f"Asciidoctor {res['version']} is installed, but packages.lock pins {pin[0]}")
    return res


DIAGRAM_TOOLS = ("wavedrom", "bytefield", "graphviz", "ditaa", "plantuml", "mermaid", "svgbob")


def unsupported_adoc(text, p=None):
    """Things in the source that this conversion shows as their source text, for the notes. The
    text is the page's and every file it includes; tools the page draws are left out."""
    p = p or {}
    notes = []
    for tool in DIAGRAM_TOOLS:
        if tool in (p.get("draw") or []):
            continue
        n = len(re.findall(rf"^\[{tool}\b|^{tool}::", text, re.M))
        if n:
            notes.append(f"{n} {tool} diagram block(s) are shown as their source text (the diagram tool is not run)")
    n = len(re.findall(r"\bstem:\[|^\[stem\]|latexmath:\[|^\[latexmath\]", text, re.M))
    if n:
        notes.append(f"{n} formula(s) are shown as their LaTeX source (no maths renderer)")
    n = len(re.findall(r"\bcite:\[", text))
    if n and not p.get("bibliography"):
        notes.append(f"{n} citation(s) are shown as the cite macro (the bibliography is not included)")
    return notes


def drawn_notes(p, res):
    """What the page's diagram tools and citations added, for the notes, and the index entry's
    renderers."""
    notes, used = [], []
    for tool in p.get("draw") or []:
        r = RENDERERS[tool]
        n = res.get("drawn", {}).get(tool, 0)
        if not n:
            die(f"{p['id']}: draw names {tool}, but the page has no {tool} block")
        notes.append(f"{n} {r['what']}(s) drawn as SVG at build time with {r['name']} {r['version']} ({r['licence']}), "
                     f"from the diagram's source in the files above; nothing of {r['name']} is in the page")
        used.append({"tool": tool, "name": r["name"], "version": r["version"], "licence": r["licence"], "drew": n})
    if p.get("bibliography"):
        if not res.get("cited"):
            die(f"{p['id']}: bibliography is set, but the page cites nothing")
        where = ("where the source puts bibliography::[]" if "bibliography::[]" in res.get("_text_all", "")
                 else 'at the end of the page, under the heading "Bibliography"')
        unshown = res.get("unshown_fields") or []
        notes.append(f"{res['cited']} citation(s) formatted by this tool (not by asciidoctor-bibtex) from "
                     f"{p['bibliography']}, committed with the page's source; the list of the "
                     f"{len(res['cited_keys'])} work(s) cited was added {where}. It shows each work's authors or "
                     "editors, date, title, where it appeared (journal or book, volume, number, pages, series, "
                     "edition), publisher and address, how it was published, note, DOI and URL, as the file gives them"
                     + (f"; these fields of the cited entries are not shown: {', '.join(unshown)}" if unshown else ""))
    for f in p.get("extensions") or []:
        notes.append(f"the project's own Asciidoctor extension {f} ran, as pages.json lists it, and is committed "
                     "with the page's source: its macros (such as an instruction's or a register's name) are "
                     "written as that file writes them")
    return notes, used


def render_document(p, targets):
    if p.get("format", "asciidoc") == "rst" and not p.get("repository"):
        return render_rst_debian(p, targets)
    if p.get("format") == "sphinx":
        die(f"{p['id']}: Sphinx is a converter, not a format: write \"converter\": \"sphinx\"")
    if p.get("converter") == "sphinx":
        return render_sphinx(p, targets)
    if p.get("converter", "asciidoctor") != "asciidoctor":
        die(f"{p['id']}: unknown converter {p['converter']}")
    if p.get("format") not in (None, "asciidoc"):
        die(f"{p['id']}: unknown format {p['format']}")
    repo = p["repository"]
    text = git_read(repo, p["path"])
    check_evidence(p, text)
    for f in ("title", "taken", "attribution"):
        if not p.get(f):
            die(f"{p['id']}: a document needs {f}")
    if not p["attribution"].get("title") or not (p["attribution"].get("authors") or p["attribution"].get("copyright")):
        die(f"{p['id']}: attribution needs the work's title and its authors or copyright")
    res = asciidoctor(p)
    frag = res["html"]
    raw_text = text_of(frag)
    if re.search(r"Unresolved directive|include file not found", frag + "\n".join(res["warnings"])):
        die(f"{p['id']}: an include was not resolved: pin every included file")
    frag, anchors = doc_ids(frag)
    used = [p["path"]]
    for inc in res["includes"]:
        if inc not in used:
            git_read(repo, inc)
            used.append(inc)
    for f in p.get("attribute_files", []):
        if f not in used:
            used.append(f)
    # Images: shown from the committed source.
    def img(m):
        srcpath = html.unescape(m.group(2))
        if re.match(r"^[a-z]+:", srcpath):
            die(f"{p['id']}: image {srcpath} is not a file in the repository")
        rel = os.path.normpath(os.path.join(p.get("images_base") or os.path.dirname(p["path"]), srcpath))
        if rel.startswith(".."):
            die(f"{p['id']}: image {srcpath} is outside the repository")
        git_read(repo, rel, binary=True)
        if rel not in used:
            used.append(rel)
        return f'{m.group(1)}../source/{git_source_dir(repo)}/{html.escape(rel)}"'
    frag = re.sub(r'(<img\b[^>]*?\ssrc=")([^"]+)"', img, frag)
    # The page's text and every text file it includes, for the notes on what is shown as source.
    text_all = "\n".join([text] + [git_read(repo, f, binary=True).decode("utf-8", "replace") for f in res["includes"] if f != p["path"]])
    res["_text_all"] = text_all
    p["_frag"], p["_anchors"], p["_used"], p["_res"], p["_raw_text"], p["_text"] = frag, anchors, used, res, raw_text, text_all
    return None, None


def finish_document(p, targets, doc_anchor_pages):
    """Second pass, once every document's ids are known: links to other pages in the set."""
    frag = p["_frag"]
    own = set(re.findall(r'\sid="([^"]+)"', frag))
    notes = []
    unresolved = 0

    def xref(m):
        nonlocal unresolved
        target = m.group(2)
        if target in own:
            return m.group(0)
        other = doc_anchor_pages.get(target)
        if other and other != p["id"]:
            p.setdefault("_links", set()).add(other)
            return f'{m.group(1)}{other}.html#{target}"{m.group(3)}{m.group(4)}</a>'
        unresolved += 1
        return m.group(4)

    frag = re.sub(r'(<a\b[^>]*?\shref=")#([^"]+)"([^>]*>)(.*?)</a>', xref, frag, flags=re.S)
    if unresolved:
        notes.append(f"{unresolved} cross-reference(s) to parts of the work that are not in this set are shown as text, without a link")
    frag, links = link_xrefs(frag, targets, p["id"])
    links = sorted(set(links) | p.get("_links", set()))
    frag = nested_wrap(frag)
    if " style=" in frag:
        frag = re.sub(r'\sstyle="[^"]*"', "", frag)
        notes.append("inline style attributes (widths of table columns and images) were removed; the reader styles the page")
    frag = remove_refused(frag, p["id"], notes)
    if text_of(frag) != p["_raw_text"]:
        die(p["id"] + ": post-processing changed the text")
    res = p["_res"]
    counts = collections.Counter(res["warnings"])
    extra = [f"asciidoctor: {w}" + (f" ({n} times)" if n > 1 else "") for w, n in counts.items()]
    drawn, renderers = drawn_notes(p, res)
    extra += drawn + unsupported_adoc(p["_text"], p) + notes
    used_rel = [copy_git_source(p["repository"], f) for f in p["_used"]]
    notice = git_notice(p, "AsciiDoc document", "", extra, p["_used"], "anchors and links", f"Asciidoctor {res['version']}")
    open(os.path.join(O, "pages", p["id"] + ".html"), "w").write(
        f'<article class="man-page doc-page" data-page="{p["id"]}" lang="en">\n{frag}\n{notice}\n</article>\n')
    entry = git_entry(p, "document", p["title"], used_rel, links, p["_anchors"])
    if renderers:
        entry["renderers"] = renderers
    if p.get("bibliography"):
        entry["bibliography"] = f"source/{git_source_dir(p['repository'])}/{p['bibliography']}"
    if p.get("extensions"):
        entry["extensions"] = [f"source/{git_source_dir(p['repository'])}/{f}" for f in p["extensions"]]
    return entry, frag



# ---------------------------------------------------------------- Sphinx

SPHINX_RUNS = {}
SPHINX_HOLDER = "manuals-pages"
SPHINX_GENERATED = "manuals-generated"


def is_sphinx(p):
    return p["kind"] == "document" and p.get("converter") == "sphinx"


def sphinx_build_name(p):
    return (p.get("sphinx") or {}).get("conf") or p["repository"]


def sphinx_builds():
    return sorted({sphinx_build_name(p) for p in normalise_pages() if is_sphinx(p)})


def sphinx_cfg(build):
    c = CFG.get("sphinx_builds", {}).get(build)
    if not c:
        die(f"Sphinx pages use the build {build}, which is not in sphinx_builds in pages.json")
    for f in ("docs_dir", "packages"):
        if not c.get(f):
            die(f"sphinx_builds.{build} needs {f}")
    if c.get("python") and not re.fullmatch(r"\d+\.\d+\.\d+", c["python"]):
        die(f"sphinx_builds.{build}.python must be an exact version such as 3.12.7, not {c['python']}")
    return c


# Packages a build may never install, whatever pages.json says, when it installs the package
# named: they would make the pages describe another project or another version. numba-cuda is
# released separately and replaces Numba's built-in CUDA target and its docstrings, so a Numba
# build with it would document numba-cuda's version, not the Numba version the build pins.
ALWAYS_FORBIDDEN = {"numba": ["numba-cuda"]}


def must_not_install(build):
    c = sphinx_cfg(build)
    out = list(c.get("must_not_install", []))
    # the packages named, and those pinned for the build as dependencies
    names = {pip_name(n) for n in c["packages"]} | {pip_name(pk.split("/", 1)[1]) for (kd, pk) in LOCK
                                                     if kd == "pip" and pk.startswith(build + "/")}
    for pkg, forbidden in ALWAYS_FORBIDDEN.items():
        if pkg in names:
            out += [f for f in forbidden if pip_name(f) not in map(pip_name, out)]
    return out


def sphinx_repo(build):
    return sphinx_cfg(build).get("repository", build)


def sphinx_pages(build):
    return [p for p in normalise_pages() if is_sphinx(p) and sphinx_build_name(p) == build]


def sphinx_python(build):
    return os.environ.get("MANUALS_SPHINX_PYTHON") or os.path.join(W, "venv", build, "bin", "python")


def sphinx_docname(build, p):
    """The page's document name in the build: a source file under docs_dir, or the page
    autosummary writes for the object named in sphinx.autosummary."""
    s = p.get("sphinx") or {}
    if s.get("autosummary"):
        return f"{SPHINX_GENERATED}/{s['autosummary']}"
    docs = sphinx_cfg(build)["docs_dir"].rstrip("/") + "/"
    if not p["path"].startswith(docs):
        die(f"{p['id']}: {p['path']} is not under {docs}; a page of another file needs sphinx.autosummary")
    return os.path.splitext(p["path"][len(docs):])[0]


def sphinx_uses(p):
    """Repository files the page's text also comes from, declared in pages.json: sphinx.uses
    (each "path (why)"), sphinx.autodoc_files and sphinx.template."""
    s = p.get("sphinx") or {}
    out = [u.split(" ", 1)[0] for u in s.get("uses", [])]
    out += s.get("autodoc_files", [])
    if s.get("template"):
        out.append(s["template"])
    return out


def sphinx_run(build):
    """Build the listed pages of one Sphinx build, once: a copy of docs_dir with only those
    pages included, and the course's conf.py in place of the project's when conf_file is set."""
    if build in SPHINX_RUNS:
        return SPHINX_RUNS[build]
    c = sphinx_cfg(build)
    repo = sphinx_repo(build)
    root = git_dir(repo)
    pages = sphinx_pages(build)
    work = os.path.join(W, "sphinx", build)
    shutil.rmtree(work, ignore_errors=True)
    src = os.path.join(work, "src")
    shutil.copytree(os.path.join(root, c["docs_dir"]), src, symlinks=True)
    upstream_conf = os.path.join(root, c["docs_dir"], "conf.py")
    if c.get("conf_file"):
        conf = os.path.join(M, c["conf_file"])
        if not os.path.isfile(conf):
            die(f"sphinx_builds.{build}.conf_file: {c['conf_file']} not found in the course's manuals folder")
        shutil.copy(conf, os.path.join(src, "conf.py"))
    else:
        git_read(repo, os.path.join(c["docs_dir"], "conf.py"))
    include, rst_docs, auto = [f"{SPHINX_HOLDER}.rst", f"{SPHINX_GENERATED}/*"], [], []
    for p in pages:
        git_read(repo, p["path"])
        for f in sphinx_uses(p):
            git_read(repo, f, binary=True)
        d = sphinx_docname(build, p)
        if (p.get("sphinx") or {}).get("autosummary"):
            auto.append(p["sphinx"]["autosummary"])
            continue
        rst_docs.append(d)
        rel = p["path"][len(c["docs_dir"].rstrip("/")) + 1:]
        include.append(rel)
        # pages that autosummary writes for a listed page (not shipped; their links become text)
        for t in re.findall(r"^\s+:toctree:\s*(\S+)", git_read(repo, p["path"]), re.M):
            include.append(os.path.normpath(os.path.join(os.path.dirname(rel), t)) + "/*")
    holder = ["Pages", "=====", "", ".. toctree::", "   :hidden:", ""] + [f"   {d}" for d in rst_docs]
    if auto:
        holder += ["", ".. autosummary::", f"   :toctree: {SPHINX_GENERATED}/", ""] + [f"   {a}" for a in auto]
    open(os.path.join(src, SPHINX_HOLDER + ".rst"), "w").write("\n".join(holder) + "\n")
    overrides = dict(c.get("overrides", {}), root_doc=SPHINX_HOLDER, master_doc=SPHINX_HOLDER,
                     include_patterns=include)
    if auto:
        overrides["autosummary_generate"] = True
    args = {"srcdir": src, "outdir": os.path.join(work, "html"), "doctreedir": os.path.join(work, "doctrees"),
            "docs": [sphinx_docname(build, p) for p in pages], "overrides": overrides,
            "python_path": [os.path.join(root, d) for d in c.get("python_path", [])],
            "must_not_install": must_not_install(build),
            "titles_from": os.path.join(root, c["docs_dir"])}
    env = dict(os.environ, MANUALS_REPOSITORY=root, MANUALS_UPSTREAM_CONF=upstream_conf,
               MANUALS_DOCS_DIR=os.path.join(root, c["docs_dir"]), PYTHONHASHSEED="0", LC_ALL="C.UTF-8",
               SOURCE_DATE_EPOCH=str(int(datetime.datetime.strptime(DATE, "%Y-%m-%d")
                                         .replace(tzinfo=datetime.timezone.utc).timestamp())))
    r = subprocess.run([sphinx_python(build), "-I", os.path.join(TOOL, "sphinx_build.py")],
                       input=json.dumps(args).encode(), capture_output=True, cwd=src, env=env)
    if r.returncode:
        die(f"sphinx build {build} failed: {r.stderr.decode()[-1500:]}")
    res = json.loads(r.stdout.decode())
    res["src"], res["repo"], res["build"] = src, repo, build
    res["conf_sha"] = sha256(os.path.join(src, "conf.py")) if c.get("conf_file") else None
    if not UPDATING and not os.environ.get("MANUALS_UNPINNED_TOOLS"):
        pin = LOCK.get(("pip", f"{build}/sphinx"))
        if not pin:
            die(f"sphinx build {build}: no pinned Sphinx: add pip {build}/... lines to packages.lock (UPDATE_LOCK=1 does)")
        if pin[0] != res["version"]:
            die(f"sphinx build {build}: Sphinx {res['version']} ran, but packages.lock pins {pin[0]}")
        want = c.get("python")
        if want and not os.environ.get("MANUALS_SPHINX_PYTHON") and res["python"] != want:
            die(f"sphinx build {build}: Python {res['python']} ran, but sphinx_builds.{build}.python is {want}")
    SPHINX_RUNS[build] = res
    return res


def sphinx_body(page_html):
    """The page's body in Sphinx's basic theme: <div class="body" role="main">…</div>."""
    mark = '<div class="body" role="main">'
    start = page_html.index(mark) + len(mark)
    depth, i = 1, start
    for m in re.finditer(r"<div\b|</div>", page_html[start:]):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0:
            i = start + m.start()
            break
    body = page_html[start:i].strip()
    return re.sub(r'\s*<div class="clearer"></div>$', "", body)


def installed_copy(res, rel, package_root):
    """The installed file of the package for repository path rel, or None."""
    if package_root and not rel.startswith(package_root.rstrip("/") + "/"):
        return None
    inner = rel[len(package_root.rstrip("/")) + 1:] if package_root else rel
    for site in res["site_packages"]:
        f = os.path.join(site, inner)
        if os.path.isfile(f):
            return f
    return None


def repo_path_for(res, path):
    """A file the build read, as a path in the repository, or None for a file the build made
    itself (the course's conf.py, the list of pages, pages autosummary wrote). An installed
    module must have the same bytes as the repository's file at the pinned commit."""
    repo, c = res["repo"], sphinx_cfg(res["build"])
    real = os.path.realpath(path)
    src = os.path.realpath(res["src"])
    if real.startswith(src + os.sep):
        rel = os.path.relpath(real, src)
        if rel == "conf.py" and c.get("conf_file"):
            return None
        repo_rel = os.path.normpath(os.path.join(c["docs_dir"], rel))
        if not os.path.isfile(os.path.join(git_dir(repo), repo_rel)):
            return None
        return repo_rel
    root = os.path.realpath(git_dir(repo))
    if real.startswith(root + os.sep):
        return os.path.relpath(real, root)
    m = re.search(r"[/\\]site-packages[/\\](.+)$", path)
    if m:
        rel = os.path.normpath(os.path.join(c.get("package_root", ""), m.group(1)))
        cand = os.path.join(git_dir(repo), rel)
        if os.path.isfile(cand) and open(cand, "rb").read() == open(path, "rb").read():
            return rel
        die(f"sphinx build {res['build']}: autodoc read {m.group(1)} from the installed package, and it is not "
            f"the same file as {rel} at the pinned commit. Pin the package version that matches the commit.")
    die(f"sphinx build {res['build']}: a page was made from {path}, which is not in the repository")


def sphinx_link_target(docname, href):
    """(docname, fragment) of an internal link from docname, or None."""
    target, _, frag = href.partition("#")
    if not target:
        return docname, frag
    if not target.endswith(".html"):
        return None
    full = os.path.normpath(os.path.join(os.path.dirname(docname), target))[:-5]
    return full.replace(os.sep, "/"), frag


def sphinx_used_files(p, res, doc):
    """Every repository file the page was made from, pinned: its source, what Sphinx recorded
    (includes, autodoc modules), the docstrings' modules, the declared files, and the files
    the titles of references outside the set were read from."""
    build, repo = res["build"], res["repo"]
    c = sphinx_cfg(build)
    used = [p["path"]]
    found = []
    for dep in doc["deps"] + doc["docstring_files"] + doc["title_files"]:
        rel = repo_path_for(res, dep)
        if rel and rel not in found:
            found.append(rel)
    declared = sphinx_uses(p)
    docstring_files(p, res, doc, declared)
    for rel in declared:
        if rel.endswith(".py") and rel in (p.get("sphinx") or {}).get("autodoc_files", []):
            inst = installed_copy(res, rel, c.get("package_root", ""))
            if inst:
                repo_path_for(res, inst)        # dies if the installed file differs
            elif not c.get("python_path"):
                die(f"{p['id']}: {rel} is in sphinx.autodoc_files but the build has no installed copy of it")
    for dep in doc["deps"]:
        # a module autodoc's analyzer read (attribute comments): it must be the pinned file
        inst = installed_copy(res, repo_path_for(res, dep) or "", c.get("package_root", "")) if dep.endswith(".py") else None
        if inst:
            repo_path_for(res, inst)
    for rel in found + declared:
        if rel not in used:
            git_read(repo, rel, binary=True)
            used.append(rel)
    return used


def docstring_lines(text):
    """The lines of a docstring that name its source: those long enough to be its own words."""
    lines = [l.strip() for l in text.splitlines()]
    long = [l for l in lines if len(l) >= 16]
    return long or [l for l in lines if len(l) >= 4]


DOCSTRING_SOURCES = (".py", ".c", ".h", ".c.src", ".h.src", ".cpp", ".pyx")


class DocstringSource:
    """A file a docstring may be written in, to look its lines up: Python, where a line may fill
    a template (str.format or %), or C, where one string may be split into adjacent literals."""

    PLACEHOLDER = re.compile(r"\{[^{}]*\}|%(?:\([^)]*\))?[-+ #0]*\d*(?:\.\d+)?[sdrfgx]")

    def __init__(self, text, name):
        if not name.endswith(".py"):
            # "a " "b" is one C string: join the literals, and read \n as the end of a line
            text = re.sub(r'"\s*(?:\\\n\s*)?"', "", text).replace("\\n", "\n")
        self.text = text
        self.templates = []
        for line in text.splitlines():
            line = line.strip()
            # the line itself, each string literal in it, and the text before its first quote
            # (the end of a triple-quoted string: 'Alias (%s %s).""" % (...)')
            pieces = {line, re.split(r"[\"']", line)[0].strip()}
            pieces.update(a or b for a, b in re.findall(r'"([^"]*)"|\'([^\']*)\'', line))
            for t in pieces:
                parts = self.PLACEHOLDER.split(t.strip())
                fixed = len("".join(parts))
                if len(parts) > 1 and fixed >= 8:
                    self.templates.append((re.compile(".{1,40}?".join(re.escape(x) for x in parts)), fixed))

    def has(self, line):
        if line in self.text:
            return True
        # A template line must give most of the line itself: its fixed text at least half of
        # the line, each placeholder filling at most 40 characters.
        return any(t.fullmatch(line) and fixed * 2 >= len(line) for t, fixed in self.templates)


def docstring_files(p, res, doc, declared):
    """Each object the page documents must have its docstring's text in a file the page lists
    (sphinx.autodoc_files or sphinx.uses), so the text is pinned and committed. That is the file
    that defines the object, or the file that sets its docstring (NumPy's add_newdoc), or, for a
    compiled object, the file its docstring is written in."""
    texts = {}

    def text(rel):
        if rel not in texts:
            try:
                texts[rel] = git_read(res["repo"], rel)
            except SystemExit:
                raise
            except Exception:
                texts[rel] = ""
        return texts[rel]
    searchable = {}

    def found(rel, line):
        if rel not in searchable:
            searchable[rel] = DocstringSource(text(rel), rel)
        return searchable[rel].has(line)
    candidates = [d for d in declared if d.endswith(DOCSTRING_SOURCES)]
    if p["path"].endswith(".py") and p["path"] not in candidates:
        candidates.append(p["path"])
    problems = []
    for name, o in sorted(doc.get("objects", {}).items()):
        lines = docstring_lines(o["doc"])
        if not lines:
            continue
        defining = repo_path_for(res, o["file"]) if o.get("file") else None
        # Every line must be in some listed file (lines may come from different files).
        missing = [l for l in lines if not any(found(f, l) for f in candidates)]
        if not missing:
            continue
        if defining and not [l for l in missing if not found(defining, l)]:
            problems.append(f"the docstring of {o['what']} {name} is in {defining}: add it to sphinx.autodoc_files")
            continue
        where = "none of the files the page lists" if len(missing) == len(lines) else "part in no file the page lists"
        problems.append(f"the docstring of {o['what']} {name} is in {where}"
                        + (f" (it is defined in {defining}, but its text is not there)" if defining else "")
                        + ": add the file that sets it (for NumPy, often _add_newdocs.py) to sphinx.autodoc_files"
                        + f"; the first line not found: {missing[0][:100]!r}")
    if problems:
        die(f"{p['id']}: " + f"\n{p['id']}: ".join(problems[:40])
            + (f"\n... and {len(problems) - 40} more" if len(problems) > 40 else ""))


def sphinx_runs_upstream_conf(build):
    """Whether the project's conf.py runs: always without a course conf_file, and when the
    course's conf.py reads it (MANUALS_UPSTREAM_CONF)."""
    c = sphinx_cfg(build)
    if not c.get("conf_file"):
        return True
    return "MANUALS_UPSTREAM_CONF" in open(os.path.join(M, c["conf_file"]), encoding="utf-8").read()


def copy_course_source(path):
    """A file of the course's own (its Sphinx conf.py), committed under source/course/."""
    rel = f"course/{safe_rel(path, 'conf_file')}"
    dst = inside(os.path.join(O, "source"), os.path.join(O, "source", rel), "a source file")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy(os.path.join(M, path), dst)
    return rel


def render_sphinx(p, targets):
    build = sphinx_build_name(p)
    res = sphinx_run(build)
    repo, c = res["repo"], sphinx_cfg(build)
    s = p.get("sphinx") or {}
    text = git_read(repo, p["path"])
    check_evidence(p, text)
    for f in ("title", "taken", "attribution"):
        if not p.get(f):
            die(f"{p['id']}: a document needs {f}")
    if s.get("autosummary") and not s.get("template"):
        die(f"{p['id']}: an autosummary page needs sphinx.template, the template file it is written from")
    docname = sphinx_docname(build, p)
    doc = res["docs"][docname]
    body = sphinx_body(doc["html"])
    m = re.search(r'<a class="reference external"[^>]*\stitle="\(in [^"]*\)"', body)
    if m:
        die(f"{p['id']}: a link that intersphinx made from another project's inventory: {m.group(0)[:160]}")
    # The "¶" links Sphinx adds after each heading are its own, not the document's.
    body = re.sub(r'<a class="headerlink" href="[^"]*"[^>]*>.*?</a>', "", body, flags=re.S)
    raw_text = text_of(body)
    by_doc = {sphinx_docname(build, q): q["id"] for q in sphinx_pages(build)}
    notes, unlinked, links = [], [0], set()

    def link(m):
        href = html.unescape(m.group(2))
        if re.match(r"^(https?:|mailto:|#)", href):
            return m.group(0)
        t = sphinx_link_target(docname, href)
        if t and t[0] == docname:
            return f'{m.group(1)}#{t[1]}"{m.group(3)}{m.group(4)}</a>' if t[1] else m.group(4)
        if t and t[0] in by_doc:
            links.add(by_doc[t[0]])
            return f'{m.group(1)}{by_doc[t[0]]}.html{"#" + t[1] if t[1] else ""}"{m.group(3)}{m.group(4)}</a>'
        unlinked[0] += 1
        return m.group(4)
    body = re.sub(r'(<a\b[^>]*?\shref=")([^"]*)"([^>]*>)(.*?)</a>', link, body, flags=re.S)
    unlinked[0] += doc.get("explicit_refs", 0)
    if unlinked[0]:
        notes.append(f"{unlinked[0]} link(s) to pages of the manual that are not in this set are shown as text, without a link")
    for w in doc["warnings"]:
        if re.search(r"undefined label|unknown document", w):
            die(f"{p['id']}: a reference shows its target's name, not the title upstream shows: {w}")
    if doc["titled_refs"]:
        notes.append(f"{doc['titled_refs']} reference(s) to sections outside this set show the section's title, "
                     "read from the pinned source as Sphinx would, as text")
    used = sphinx_used_files(p, res, doc)
    dropped = [0]

    def img(m):
        name = os.path.basename(html.unescape(m.group(2)))
        src = res["images"].get(name)
        rel = repo_path_for(res, src) if src else None
        if not rel:
            dropped[0] += 1
            return ""
        git_read(repo, rel, binary=True)
        if rel not in used:
            used.append(rel)
        return f'{m.group(1)}../source/{git_source_dir(repo)}/{html.escape(rel)}"{m.group(3)}'
    body = re.sub(r'(<img\b[^>]*?\ssrc=")([^"]+)"([^>]*>)', img, body)
    if dropped[0]:
        notes.append(f"{dropped[0]} image(s) that the build generated (not files in the repository) are not included")
    machine = res["machine"]
    if machine in raw_text:
        if not s.get("platform_text"):
            die(f"{p['id']}: the page says \"{machine}\", the machine that built it: describe that text in sphinx.platform_text")
        notes.append(f"some text depends on the machine that builds the documentation; this page was built on {machine} "
                     f"(Python {res['python']}): {s['platform_text'].rstrip('.')}")
    elif s.get("platform_text"):
        die(f"{p['id']}: sphinx.platform_text is set, but the page does not name the build machine ({machine})")
    # The configuration that ran is committed with every page: it can add text (rst_prolog,
    # rst_epilog, substitutions, docstring handlers), and so can the project's own extensions.
    upstream_conf = os.path.join(c["docs_dir"], "conf.py")
    course_sources = []
    if c.get("conf_file"):
        notes.append(f"built with the course's Sphinx configuration {c['conf_file']} (SHA-256 {res['conf_sha']}) "
                     f"in place of the project's {upstream_conf}")
        course_sources.append(copy_course_source(c["conf_file"]))
    if sphinx_runs_upstream_conf(build) and upstream_conf not in used:
        git_read(repo, upstream_conf, binary=True)
        used.append(upstream_conf)
    for f in res.get("extension_files", []):
        rel = repo_path_for(res, f)
        if not rel:
            die(f"{p['id']}: the build loaded the extension {f}, which is not a file of the repository")
        if rel not in sphinx_uses(p):
            die(f"{p['id']}: the build loaded the project's extension {rel}, which can add text: add it to sphinx.uses")
    frag, anchors = doc_ids(body)
    frag, xlinks = link_xrefs(frag, targets, p["id"])
    links |= set(xlinks)
    frag = nested_wrap(frag)
    if " style=" in frag:
        frag = re.sub(r'\sstyle="[^"]*"', "", frag)
        notes.append("inline style attributes were removed; the reader styles the page")
    frag = remove_refused(frag, p["id"], notes)
    if text_of(frag) != raw_text:
        die(p["id"] + ": post-processing changed the text")
    counts = collections.Counter(w.replace(res["src"] + "/", c["docs_dir"].rstrip("/") + "/")
                                 for w in doc["warnings"])
    extra = [f"sphinx: {w}" + (f" ({n} times)" if n > 1 else "") for w, n in counts.items()] + notes
    used_rel = [copy_git_source(repo, f) for f in used]
    if s.get("autosummary"):
        kind_words = "Python docstrings (through Sphinx's autosummary)"
    else:
        kind_words = {".md": "Markdown document", ".ipynb": "notebook"}.get(os.path.splitext(p["path"])[1],
                                                                            "reStructuredText document")
    notice = git_notice(p, kind_words, "", extra, used, "anchors and links", f"Sphinx {res['version']}",
                        course_sources)
    open(os.path.join(O, "pages", p["id"] + ".html"), "w").write(
        f'<article class="man-page doc-page" data-page="{p["id"]}" lang="en">\n{frag}\n{notice}\n</article>\n')
    entry = git_entry(p, "document", p["title"], used_rel, sorted(links), anchors)
    entry["source_files"] += [f"source/{f}" for f in course_sources]
    # Sphinx cannot run again outside the build's environment: check.py compares the page's
    # text with this digest, and build.sh --verify rebuilds the page.
    entry["text_sha256"] = hashlib.sha256(text_of(frag).encode()).hexdigest()
    return entry, frag


C_KEYWORDS = {"if", "for", "while", "switch", "return", "sizeof", "else", "do"}


def source_symbols(path, lines):
    """Line numbers and names of function definitions (C) and global labels (assembly)."""
    syms = []
    ext = os.path.splitext(path)[1]
    for i, line in enumerate(lines):
        name = None
        if ext in (".c", ".h"):
            m = re.match(r"^(?:[A-Za-z_][\w\s\*]*?[\s\*])?([A-Za-z_]\w*)\s*\([^;]*\)\s*\{?\s*$", line)
            if m and not line[0].isspace() and m.group(1) not in C_KEYWORDS:
                nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
                if line.rstrip().endswith("{") or nxt == "{":
                    name = m.group(1)
        elif ext in (".S", ".s"):
            m = re.match(r"^([A-Za-z_][\w.]*):", line)
            if m:
                name = m.group(1)
        if name:
            syms.append((i + 1, name))
    return syms


def render_source(p, targets):
    repo = p["repository"]
    text = git_read(repo, p["path"])
    check_evidence(p, text)
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    A = Anchors()
    A.used.update({"top", "licence-notice"})
    title = p.get("title") or p["path"]
    anchors = [{"id": "top", "label": title, "kind": "section"}]
    sym_at = {}
    for n, name in source_symbols(p["path"], lines):
        aid = A.add(name, name, "symbol", None)
        sym_at[n] = aid
    anchors += [a for a in A.list]
    out = []
    for n, line in enumerate(lines, 1):
        sym = f'<span class="sym" id="{sym_at[n]}"></span>' if n in sym_at else ""
        out.append(f'<span class="line" id="L{n}">{sym}{html.escape(line, quote=False)}</span>')
    code = "\n".join(out)
    frag = (f'<h1 class="source-title" id="top">{html.escape(title)}</h1>\n'
            f'<pre class="source-code"><code>{code}</code></pre>')
    # The code's text is exactly the file's.
    shown = html.unescape(re.sub(r"<[^>]+>", "", code))
    if shown != "\n".join(lines):
        die(p["id"] + ": the code view changed the text")
    header = leading_code_comments(text) if p["copyright"].get("header") else ""
    rel = copy_git_source(repo, p["path"])
    notice = git_notice(p, "source file", header, [], [p["path"]], "line anchors")
    open(os.path.join(O, "pages", p["id"] + ".html"), "w").write(
        f'<article class="man-page source-page" data-page="{p["id"]}" lang="en">\n{frag}\n{notice}\n</article>\n')
    e = git_entry(p, "source", title, [rel], [], anchors)
    return e, frag


def git_entry(p, kind, title, rels, links, anchors):
    repo = p["repository"]
    url, _ = git_online(repo, p["path"])
    return {
        "id": p["id"], "kind": kind, "file": f"pages/{p['id']}.html", "name": p["id"], "section": "",
        "title": title, "description": p.get("description", ""),
        "aliases": [], "command": None, "in_guest": None,
        "package": repo, "version": git_label(repo),
        "repository": git_url(repo), "commit": git_commit(repo), "path": p["path"],
        "sha256": LOCK[("file", f"{repo}/{p['path']}")][1],
        "source_url": url, "source_files": [f"source/{r}" for r in rels],
        "licence": p["licence"]["spdx"], "licence_file": f"licences/{licence_file(p)}",
        "licence_read_from": p["licence"]["read_from"],
        "links_to": links, "anchors": anchors,
    }


# ---------------------------------------------------------------- main

def main():
    for d in ("pages", "licences", "source"):
        shutil.rmtree(os.path.join(O, d), ignore_errors=True)
        os.makedirs(os.path.join(O, d))
    pages = normalise_pages()
    mans = [p for p in pages if p["kind"] == "man"]
    targets = {"exact": {}, "name": {}}
    for p in mans:
        targets["exact"][p["id"]] = p["id"]
        targets["name"].setdefault(p["name"], []).append(p["id"])
        for a in p.get("aliases", []):
            targets["exact"][f"{a}.{p['section']}"] = p["id"]
            targets["name"].setdefault(a, []).append(p["id"])

    # Unpack every manual page's roff from its .deb (following .so links).
    debroot = os.path.join(W, "x")
    for p in mans:
        path = os.path.join(debroot, p["binary"], p["deb_path"])
        raw = gzip.open(path).read()
        p["_raw"] = raw
        p["_text"] = raw.decode("utf-8")
        if re.match(r"^\.so ", p["_text"]):
            die(p["id"] + ": is a .so link; point deb_path at its target")
    for p in pages:
        if p["kind"] == "source":
            p["_text"] = git_read(p["repository"], p["path"])

    # Licence texts first: an inline licence is read from licences/.
    write_licences(pages)
    entries, frags = {}, {}
    for p in pages:
        if p["kind"] == "man":
            entries[p["id"]], frags[p["id"]] = render_man(p, targets)
        elif p["kind"] == "document":
            entries[p["id"]], frags[p["id"]] = render_document(p, targets)
        else:
            entries[p["id"]], frags[p["id"]] = render_source(p, targets)
    doc_anchor_pages = {}
    for p in pages:
        if p["kind"] == "document" and "_frag" in p:
            for aid in re.findall(r'\sid="([^"]+)"', p["_frag"]):
                doc_anchor_pages.setdefault(aid, p["id"])
    for p in pages:
        if p["kind"] == "document" and "_frag" in p:
            entries[p["id"]], frags[p["id"]] = finish_document(p, targets, doc_anchor_pages)

    index, search = [], []
    for p in pages:
        e = entries[p["id"]]
        index.append(e)
        search.append(search_entry(p["id"], e["title"], e["description"], frags[p["id"]], e["anchors"]))
    meta = {"format": 1, "converted_on": DATE}
    if CFG.get("distribution"):
        meta["distribution"] = CFG["distribution"]
    kernel = next((p for p in pages if p.get("_legacy_kernel")), None)
    if kernel:
        meta["kernel"] = f"{kernel['binary']} ({LOCK[('bin', kernel['binary'])][0]})"
    meta["packages"] = [lock_entry(kd, pk, v, s) for (kd, pk), (v, s) in sorted(LOCK.items())]
    meta["pages"] = index
    json.dump(meta, open(os.path.join(O, "index.json"), "w"), separators=(",", ":"), ensure_ascii=False)
    json.dump({"format": 1, "pages": search}, open(os.path.join(O, "search.json"), "w"),
              separators=(",", ":"), ensure_ascii=False)
    write_docs(pages, index)
    write_checksums()
    print(f"render.py: {len(index)} pages")


CHECKSUMMED = ("pages", "licences", "source", "index.json", "search.json", "NOTICE.md", "LICENCES.md")


def set_files(root):
    """Every file of a set that checksums.json covers, as paths relative to the set."""
    out = []
    for top in CHECKSUMMED:
        path = os.path.join(root, top)
        if os.path.isfile(path):
            out.append(top)
        for d, dirs, files in os.walk(path):
            dirs.sort()
            out += [os.path.relpath(os.path.join(d, f), root) for f in sorted(files)]
    return out


def write_checksums():
    """checksums.json: the SHA-256 of every committed file, taken as the build wrote it, so that
    check.py can tell when one (a Debian source, a licence, a page) is changed afterwards."""
    sums = {f: hashlib.sha256(open(os.path.join(O, f), "rb").read()).hexdigest() for f in set_files(O)}
    with open(os.path.join(O, "checksums.json"), "w") as f:
        json.dump({"format": 1, "sha256": sums}, f, indent=0, sort_keys=True)
        f.write("\n")


def lock_entry(kind, pkg, ver, sha):
    if kind == "git":
        return {"kind": kind, "package": pkg, "version": ver, "url": sha}
    return {"kind": kind, "package": pkg, "version": ver, "sha256": sha}


def search_entry(pid, title, desc, frag, anchors):
    """Compact search data: headings and options with their anchors, and one short text chunk per
    anchor (the first ~120 characters that follow it)."""
    h = [[a["label"], a["id"]] for a in anchors if a["kind"] == "section"]
    o = [[a["label"][:80], a["id"]] for a in anchors if a["kind"] in ("term", "symbol")]
    chunks = []
    ids = [a["id"] for a in anchors]
    pos = [(m.start(), m.group(1)) for m in re.finditer(r' id="([^"]+)"', frag) if m.group(1) in ids]
    for i, (start, aid) in enumerate(pos):
        # The text between this anchor's tag and the tag that holds the next anchor: cut at
        # whole tags, so that no scrap of markup (such as '<h1 class="Sh"') ends an excerpt.
        end = frag.rfind("<", start, pos[i + 1][0]) if i + 1 < len(pos) else len(frag)
        seg = frag[start:max(end, start)]
        seg = re.sub(r"^[^>]*>", "", seg)
        t = text_of(seg)
        if len(t) > 120:
            t = t[:120].rsplit(" ", 1)[0] + " …"
        if t:
            chunks.append([aid, t])
    return {"id": pid, "t": title, "d": desc, "h": h, "o": o, "c": chunks}


DEFAULT_REQUIREMENTS = (
    "- **Notice of changes**: every page ends with a notice block with a dated note: \"Converted from the original … "
    "to HTML on {converted_on}: … added; text unchanged.\", the course that converted it, and any rendering notes. "
    "A document's note also says which part of the work was taken.\n"
    "- **Notice retention and attribution**: the notice block gives the copyright and authors as the source states "
    "them (the original header verbatim where the licence asks for it, the copyright lines from Debian's copyright "
    "file, or the work's title, authors and copyright), the licence and a link to the source.\n"
    "- **Licence text**: the notice block links to the full licence text in `licences/`; Debian's copyright file for "
    "each Debian source package is in `licences/debian/`. A licence that must go with every copy (MIT, BSD) is also "
    "reproduced in the page's notice block where the page asks for it.\n"
    "- **Source**: the unmodified source of every page is committed in `source/`, and linked from the notice block, "
    "with a link to the same file online.\n"
    "- **Text unchanged**: mandoc, docutils and Asciidoctor convert the text, and the build fails if adding ids and "
    "links changes any word. A source file's code view is checked to be exactly the file. What a converter cannot "
    "show as the original does is listed in the page's rendering notes.\n")


DEBIAN_FILE_NOTE = ("Copyright and authors: Debian's copyright file is not machine-readable, so the notice shows it "
                    "whole and verbatim, as the package's, not this page's alone.")


def write_docs(pages, index):
    by_id = {e["id"]: e for e in index}
    rows, nrows = [], []
    for p in pages:
        e = by_id[p["id"]]
        lic = p["licence"]
        if "deb_sha256" in e:
            note = lic.get("note", "")
            if (p.get("copyright") or {}).get("debian_file"):
                # Say how the page is credited, so that a reviewer sees it in the list.
                note = (note + " " if note else "") + DEBIAN_FILE_NOTE
            rows.append(f"| [{e['title']}](pages/{e['id']}.html) | {e['package']} | {e['version']} | {e['source_package']} {e['source_version']} "
                        f"| `{lic['spdx']}` | {lic['read_from']} | {e['debian_copyright_licence']} | {note} |")
        else:
            rows.append(f"| [{e['title']}](pages/{e['id']}.html) | {e['package']} | {e['version']} | {e['path']} at `{e['commit'][:12]}` "
                        f"| `{lic['spdx']}` | {lic['read_from']} | (not a Debian package) | {lic.get('note', '')} |")
        srcs = ", ".join("[%s](%s)" % (x.split("/", 1)[1], x) for x in e["source_files"])
        nrows.append(f"| {e['title']} | {e['package']} {e['version']} | `{lic['spdx']}` | [{e['licence_file'].split('/')[-1]}]({e['licence_file']}) "
                     f"| {srcs} |")
    lmd = CFG.get("licences_md", {})
    requirements = lmd.get("requirements", DEFAULT_REQUIREMENTS).replace("{converted_on}", DATE)
    left = ""
    if CFG.get("left_out"):
        left = ("\n## Left out\n\nThese were considered and are not in the set, because their licence is unclear "
                "or does not allow it:\n\n| Document | Reason |\n|---|---|\n"
                + "\n".join(f"| {x['name']} | {x['reason']} |" for x in CFG["left_out"]) + "\n")
    tools_md, tools_notice = renderer_docs(index)
    open(os.path.join(O, "LICENCES.md"), "w").write(
        "# Manual pages: licence review\n\n"
        f"Generated by `{lmd.get('generator', DEFAULT_CONVERTER)}`; do not edit by hand. One row per page in the set.\n"
        "Where the page's own licence and Debian's copyright file differ, the page's own licence governs.\n\n"
        "| Page | Binary package | Version | Source package | Licence (SPDX) | Where it was read | debian/copyright says | Notes |\n"
        "|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n\n"
        "## How each requirement is met\n\n" + requirements + left + tools_md)
    nmd = CFG.get("notice_md", {})
    intro = nmd.get("intro", (
        "The pages in `pages/` are HTML conversions of other people's reference material: manual pages from\n"
        "Debian 12 (bookworm) packages, chapters of project manuals and source files, as the table says.\n"
        "Each is distributed under its own licence, listed below; the course's own files are under its own licence.\n"
        "Each page was converted to HTML on {converted_on}: anchors and links were added; the text is unchanged.\n"
        "Each page's notice block gives its copyright lines, its licence and links to its unmodified source.\n"))
    footer = nmd.get("footer", "")
    open(os.path.join(O, "NOTICE.md"), "w").write(
        "# Notices for the manual pages\n\n" + intro.replace("{converted_on}", DATE) + "\n"
        "| Page | Package | Licence | Licence text | Source |\n|---|---|---|---|---|\n" + "\n".join(nrows) + "\n"
        + tools_notice + ("\n" + footer.replace("{converted_on}", DATE) if footer else ""))


def renderer_line(r):
    """How LICENCES.md and NOTICE.md name a diagram tool; check.py looks for these words."""
    return f"{r['name']} {r['version']} (`{r['licence']}`)"


def renderer_docs(index):
    """The sections of LICENCES.md and NOTICE.md on the tools that drew diagrams and formatted
    citations, when any page has them. Empty otherwise, so a set without them is unchanged."""
    used = {}
    for e in index:
        for r in e.get("renderers", []):
            used.setdefault(r["tool"], []).append(e)
    cites = [e for e in index if e.get("bibliography")]
    if not used and not cites:
        return "", ""
    rows = []
    for tool, pages in sorted(used.items()):
        r = RENDERERS[tool]
        pk = ", ".join(f"{n} {v} (`{spdx}`)" for n, v, spdx, _ in r["packages"])
        rows.append(f"| {renderer_line(r)} | {r['url']} | {pk} | "
                    + ", ".join(f"[{e['title']}](pages/{e['id']}.html)" for e in pages) + " | Nothing |")
    md = ("\n## Tools that drew diagrams\n\n"
          "These tools ran at build time, in the render container with no network, to draw diagrams from the "
          "pages' own source as static SVG. Nothing of them is in the set: no code, style sheet, font or text of "
          "theirs, only the drawing (`check.py` checks each diagram's elements, attributes and text).\n\n"
          "| Tool | Project | Packages run (npm, pinned by SHA-256) | Pages | What of it is in the set |\n"
          "|---|---|---|---|---|\n" + "\n".join(rows) + "\n") if rows else ""
    if cites:
        md += ("\n## Citations\n\nCitations were formatted by this tool (`platform/manuals/bib.rb`), not by a "
               "third-party extension, from each work's own BibTeX file, which is committed with the page's source: "
               + ", ".join(f"[{e['title']}](pages/{e['id']}.html) from `{e['bibliography']}`" for e in cites) + ".\n")
    notice = ""
    if rows:
        notice += ("\nDiagrams were drawn at build time from the pages' own source with "
                   + ", ".join(renderer_line(RENDERERS[t]) for t in sorted(used))
                   + ". Nothing of these tools is in the set: see `LICENCES.md`.\n")
    if cites:
        notice += "\nCitations were formatted by this tool from each work's own BibTeX file, committed in `source/`.\n"
    return md, notice


# ---------------------------------------------------------------- helpers for stage.sh

def files_read_from_debian_source(src):
    """The files of a Debian source package the set reads, for a source unpacked in part."""
    pages = normalise_pages()
    files = {"debian/copyright"}
    for p in pages:
        if p.get("source") == src and p["kind"] == "document":
            files.add(p["path"])
        if p.get("source") == src and p["kind"] == "man":
            # The upstream files a manual page is made from, such as bpftool's .rst in linux.
            files.update(p.get("upstream", []))
        if p.get("source") == src:
            for where, _ in p["licence"].get("evidence", []):
                if where != "page":
                    files.add(where.split(":", 1)[1] if where.startswith("upstream:") else where)
    for spec in list(CFG.get("licence_files", {}).values()) + [e.get("from", "") for e in LICENCES.values()]:
        if spec.startswith(f"src:{src}:"):
            files.add(spec.split(":", 2)[2])
    return sorted(files)


def git_files_read():
    """<repo>/<path> of every file the set reads from a repository, besides includes and
    images (which Asciidoctor finds)."""
    out = set()
    for p in normalise_pages():
        if p.get("repository"):
            r = p["repository"]
            out.add(f"{r}/{p['path']}")
            for f in p.get("attribute_files", []) + p.get("extensions", []):
                out.add(f"{r}/{f}")
            for where, _ in p["licence"].get("evidence", []):
                if where != "page":
                    out.add(f"{r}/{where.split(':', 1)[1] if where.startswith('upstream:') else where}")
    for p in normalise_pages():
        if is_sphinx(p):
            for f in sphinx_uses(p):
                out.add(f"{p['repository']}/{f}")
    for b in sphinx_builds():
        if sphinx_runs_upstream_conf(b):
            out.add(f"{sphinx_repo(b)}/{os.path.join(sphinx_cfg(b)['docs_dir'], 'conf.py')}")
    for spec in CFG.get("licence_files", {}).values():
        if spec.startswith("git:"):
            _, repo, path = spec.split(":", 2)
            out.add(f"{repo}/{path}")
    return sorted(out)


def man_binaries():
    return sorted({p["binary"] for p in normalise_pages() if p["kind"] == "man"})


def partial_sources():
    return CFG.get("partial_sources", ["linux"])


def is_asciidoc(p):
    return p["kind"] == "document" and p.get("repository") and p.get("converter", "asciidoctor") == "asciidoctor"


def needs_asciidoctor():
    return any(is_asciidoc(p) for p in normalise_pages())


def renderers_used():
    return sorted({t for p in normalise_pages() for t in (p.get("draw") or [])})


def renderer_lock_lines():
    """The npm lines for the diagram tools the set's pages draw with: the tool's own pins."""
    return [f"npm {n} {v} {d}" for t in renderers_used() for n, v, _, d in RENDERERS[t]["packages"]]


def fetch_npm(packages, dest):
    """Download npm tarballs from the registry, check each SHA-256, and unpack each into
    dest/<name> (a flat node_modules). No npm runs, so no install script does. Every member
    must be a plain file or folder under the tarball's package/ folder."""
    import tarfile
    import urllib.request
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    for name, ver, digest in packages:
        if not NAME_RE.match(name) or not NAME_RE.match(ver):
            die(f"npm {name} {ver}: not a plain name and version")
        url = f"{NPM_REGISTRY}/{name}/-/{name}-{ver}.tgz"
        with urllib.request.urlopen(url, timeout=120) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != digest:
            die(f"npm {name} {ver}: the download does not match its SHA-256 in packages.lock")
        top = os.path.join(dest, name)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            for m in tar.getmembers():
                rel = m.name.split("/", 1)
                if len(rel) != 2 or not (m.isfile() or m.isdir()):
                    die(f"npm {name} {ver}: {m.name} is not a plain file under package/")
                safe_rel(rel[1], f"npm {name} {ver}")
                out = inside(top, os.path.join(top, rel[1]), f"npm {name}")
                if m.isdir():
                    os.makedirs(out, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, "wb") as f:
                    f.write(tar.extractfile(m).read())


def apt(*args):
    return subprocess.run(["apt-cache", *args], capture_output=True, check=True).stdout.decode()


def candidate(pkg):
    m = re.search(r"Candidate:\s*(\S+)", apt("policy", pkg))
    return m.group(1) if m and m.group(1) != "(none)" else None


def deb_sha(pkg, ver):
    m = re.search(r"^SHA256:\s*(\S+)", apt("show", f"{pkg}={ver}"), re.M)
    return m.group(1)


def newest(versions):
    import functools

    def cmp(a, b):
        if a == b:
            return 0
        return -1 if subprocess.run(["dpkg", "--compare-versions", a, "lt", b]).returncode == 0 else 1
    return sorted(set(versions), key=functools.cmp_to_key(cmp))[-1]


def write_lock(lines):
    head = "# kind package version sha256 (written by UPDATE_LOCK=1 build.sh; checked on every build)\n"
    open(os.path.join(M, "packages.lock"), "w").write(head + "".join(l + "\n" for l in lines))


def converter_tools(pages):
    """The Debian packages of the converters a set uses. UPDATE_LOCK pins each with a tool line:
    the exact .deb, whose SHA-256 stage.sh checks before installing it."""
    need = []
    if needs_asciidoctor():
        need.append("ruby-asciidoctor")
    if any(p["kind"] == "man" for p in pages):
        need.append("mandoc")
    if any(p["kind"] == "document" and not p.get("repository") for p in pages):
        need.append("python3-docutils")
    if any(p.get("draw") for p in pages):
        need += ["nodejs", NODE_LIBRARY]
    return need


def verify_dsc(dsc):
    """Check every file a .dsc lists (Checksums-Sha256) against it, in the .dsc's folder: for a
    source package kept in the cache, whose files apt checked only when it downloaded them."""
    text = open(dsc, encoding="utf-8", errors="replace").read()
    m = re.search(r"^Checksums-Sha256:\n((?: .*\n?)*)", text, re.M)
    rows = [row.split() for row in (m.group(1) if m else "").splitlines() if row.strip()]
    if not rows:
        die(f"{dsc}: no Checksums-Sha256 field")
    for want, _, name in rows:
        safe_rel(name, f"{dsc}: a file it lists")
        path = os.path.join(os.path.dirname(dsc), name)
        if not os.path.isfile(path):
            die(f"{dsc}: {name} is missing")
        if sha256(path) != want:
            die(f"{dsc}: {name} does not match its SHA-256 in the .dsc (a damaged or changed cache)")


def update_lock_debian():
    """Re-pin bin, src and tool lines to the archive's current versions. git and file lines are kept."""
    pages = normalise_pages()
    bins = [pk for (kd, pk) in LOCK if kd == "bin"]
    for b in [p["binary"] for p in pages if p.get("binary")]:
        if b not in bins:
            bins.append(b)
    srcs = [pk for (kd, pk) in LOCK if kd == "src"]
    for s in [p["source"] for p in pages if p.get("source")]:
        if s not in srcs:
            srcs.append(s)
    tools = [pk for (kd, pk) in LOCK if kd == "tool"]
    tools += [t for t in converter_tools(pages) if t not in tools]
    lines = []
    for b in bins:
        real, v = b, candidate(b)
        if v is None and b.startswith("linux-image-"):
            # A kernel image of an older ABI: follow the flavour's metapackage to the current one.
            meta = "linux-image-" + b.rsplit("-", 1)[1]
            m = re.search(r"Depends: (linux-image-\S+)", apt("depends", meta))
            real = m.group(1) if m else die(f"{b}: no candidate, and {meta} names no image")
            v = candidate(real)
        if v is None:
            die(f"{b}: not in the archive")
        lines.append(f"bin {real} {v} {deb_sha(real, v)}")
    for s in srcs:
        text = apt("showsrc", s)
        v = newest(re.findall(r"^Version: (\S+)", text, re.M))
        dsc = None
        for para in text.split("\n\n"):
            if re.search(r"^Version: " + re.escape(v) + "$", para, re.M):
                m = re.search(r"^Checksums-Sha256:\n((?: .*\n?)*)", para, re.M)
                for row in (m.group(1) if m else "").splitlines():
                    f = row.split()
                    if len(f) == 3 and f[2].endswith(".dsc"):
                        dsc = f[0]
        lines.append(f"src {s} {v} {dsc or die(s + ': no .dsc checksum')}")
    for t in tools:
        v = candidate(t)
        lines.append(f"tool {t} {v} {deb_sha(t, v)}")
    lines += [f"git {pk} {v} {s}" for (kd, pk), (v, s) in LOCK.items() if kd == "git"]
    lines += [f"pip {pk} {v} {s}" for (kd, pk), (v, s) in LOCK.items() if kd == "pip"]
    lines += renderer_lock_lines()
    lines += [f"file {pk} {v} {s}" for (kd, pk), (v, s) in sorted(LOCK.items()) if kd == "file"]
    write_lock(lines)


def pip_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def pip_requirements(build):
    out = []
    for (kd, pk), (v, s) in sorted(LOCK.items()):
        if kd == "pip" and pk.startswith(build + "/"):
            out.append(f"{pk.split('/', 1)[1]}=={v} --hash=sha256:{s}")
    if not out:
        die(f"sphinx build {build}: no pip lines in packages.lock: run UPDATE_LOCK=1")
    if build == "_uv":
        return out
    for name in must_not_install(build):
        if any(o.startswith(pip_name(name) + "==") for o in out):
            die(f"sphinx build {build}: packages.lock pins {name}, which must_not_install forbids")
    return out


def update_lock_pip():
    """Pin every Python package each Sphinx build needs: sphinx_builds.<build>.packages and
    everything they depend on, as wheels for the build's own Python, one file each."""
    lines = [f"{kd} {pk} {v} {s}" for (kd, pk), (v, s) in LOCK.items() if kd != "pip" or pk.startswith("_uv/")]
    for build in sphinx_builds():
        reqs = [f"{k}=={v}" for k, v in sorted(sphinx_cfg(build)["packages"].items())]
        d = os.path.join(W, "pip-download", build)
        shutil.rmtree(d, ignore_errors=True)
        subprocess.run([sphinx_python(build), "-m", "pip", "download", "-q", "--only-binary", ":all:",
                        "--dest", d, *reqs], check=True)
        for f in sorted(os.listdir(d)):
            m = re.match(r"^(.+?)-(\d[^-]*?)-.*\.whl$", f)
            if not m:
                die(f"cannot read the name and version of {f}")
            name = pip_name(m.group(1))
            if name in map(pip_name, must_not_install(build)):
                die(f"sphinx build {build}: {name} would be installed, and must_not_install forbids it")
            lines.append(f"pip {build}/{name} {m.group(2)} {sha256(os.path.join(d, f))}")
    write_lock(lines)


UV_VERSION = "0.9.5"


def update_lock_uv():
    """Pin the uv wheel that installs the Python versions Sphinx builds name."""
    d = os.path.join(W, "pip-download", "_uv")
    shutil.rmtree(d, ignore_errors=True)
    subprocess.run([os.path.join(W, "uv", "bin", "pip"), "download", "-q", "--no-deps", "--only-binary", ":all:",
                    "--dest", d, f"uv=={UV_VERSION}"], check=True)
    (f,) = os.listdir(d)
    lines = [f"{kd} {pk} {v} {s}" for (kd, pk), (v, s) in LOCK.items() if not pk.startswith("_uv/")]
    write_lock(lines + [f"pip _uv/uv {UV_VERSION} {sha256(os.path.join(d, f))}"])
    LOCK.update(read_lock(open(os.path.join(M, "packages.lock")).read()))


UPDATING = False


def update_lock_git():
    """Pin the SHA-256 of every repository file the set reads, at the commits already pinned:
    the pages, their attribute files, licence evidence and licence files, and every file an
    AsciiDoc page includes or shows as an image."""
    global UPDATING
    UPDATING = True
    want = set(git_files_read())
    for p in normalise_pages():
        if is_asciidoc(p):
            res = asciidoctor(p)
            for inc in res["includes"]:
                want.add(f"{p['repository']}/{inc}")
            for src in re.findall(r'<img\b[^>]*?\ssrc="([^"]+)"', res["html"]):
                rel = os.path.normpath(os.path.join(p.get("images_base") or os.path.dirname(p["path"]), html.unescape(src)))
                want.add(f"{p['repository']}/{rel}")
    for build in sphinx_builds():
        res = sphinx_run(build)
        for p in sphinx_pages(build):
            doc = res["docs"][sphinx_docname(build, p)]
            for dep in doc["deps"] + doc["docstring_files"] + doc["title_files"]:
                rel = repo_path_for(res, dep)
                if rel:
                    want.add(f"{res['repo']}/{rel}")
            for name, src in res["images"].items():
                if "_images/" + name in doc["html"]:
                    rel = repo_path_for(res, src)
                    if rel:
                        want.add(f"{res['repo']}/{rel}")
    lines = [f"{kd} {pk} {v} {s}" for (kd, pk), (v, s) in LOCK.items() if kd != "file"]
    for f in sorted(want):
        repo, path = f.split("/", 1)
        data = open(os.path.join(git_dir(repo), path), "rb").read()
        lines.append(f"file {f} {git_commit(repo)} {hashlib.sha256(data).hexdigest()}")
    write_lock(lines)


if __name__ == "__main__":
    if sys.argv[1:2] == ["fetch-renderers"]:
        # For CI and tests: every diagram tool's packages, at the tool's pins, into a folder.
        fetch_npm([(n, v, d) for r in RENDERERS.values() for n, v, _, d in r["packages"]], sys.argv[2])
        sys.exit(0)
    init(os.environ.get("MANUALS", "/m"), os.environ.get("MANUALS_OUT") or os.path.join(os.environ.get("MANUALS", "/m"), "out"))
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    if cmd == "render":
        main()
    elif cmd == "plan-files":
        print("\n".join(files_read_from_debian_source(sys.argv[2])))
    elif cmd == "git-files":
        print("\n".join(git_files_read()))
    elif cmd == "bins":
        print("\n".join(man_binaries()))
    elif cmd == "partial-sources":
        print("\n".join(partial_sources()))
    elif cmd == "verify-dsc":
        verify_dsc(sys.argv[2])
    elif cmd == "converter-tools":
        print("\n".join(converter_tools(normalise_pages())))
    elif cmd == "fetch-npm":
        fetch_npm(npm_lock_pins(), node_modules())
    elif cmd == "needs-node":
        sys.exit(0 if renderers_used() else 1)
    elif cmd == "needs-asciidoctor":
        sys.exit(0 if needs_asciidoctor() else 1)
    elif cmd == "sphinx-builds":
        for b in sphinx_builds():
            print(b, sphinx_cfg(b).get("python", "-"))
    elif cmd == "pip-requirements":
        print("\n".join(pip_requirements(sys.argv[2])))
    elif cmd == "update-lock-uv":
        update_lock_uv()
    elif cmd == "update-lock-pip":
        update_lock_pip()
    elif cmd == "update-lock-debian":
        update_lock_debian()
    elif cmd == "update-lock-git":
        update_lock_git()
    else:
        die("unknown command " + cmd)
