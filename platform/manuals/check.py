#!/usr/bin/env python3
"""Check a manual set: the committed copy in a course's manuals/, or a build's output.

  check.py <set dir> [--course <manuals dir>] [--reconvert]

<set dir> holds pages/, licences/, source/, index.json, search.json, NOTICE.md and LICENCES.md.
--course is the directory with the course's pages.json and packages.lock (default: <set dir>).
--reconvert also converts every committed source again (mandoc, docutils, Asciidoctor) and
compares the text with the page; it fails when a converter is missing. Exits 1 on any failure.

What it enforces (docs/licensing-checklist.md, "Reference material shipped with a course"):
- LC-5: every page ends with its notice block: a licence link to a file that exists, a link to a
  committed source file that exists, the source online, and the dated note of changes naming
  the course that converted it. A document also names the work, its authors or copyright, what
  was taken and, under a CC licence, the licence URL and the disclaimer. A page that asks for
  its licence inline (MIT, BSD) has it verbatim. A man page names its copyright holders or authors:
  a header shown has a copyright or Author(s): line, a Debian stanza's lines are the stanza's, and
  a Debian copyright file that is not machine-readable is shown whole, verbatim.
- LC-6: a source page's code is exactly its committed source file (and, with --reconvert, every
  page's text is what the converter makes of its committed source).
- LC-7: every page's source files are committed; every Git file in source/ matches packages.lock.
- LC-8: every licence text and Debian copyright file a page uses is shipped and not empty, and
  every page is listed in NOTICE.md and LICENCES.md.
- LC-9: every document left out is listed with its reason in LICENCES.md and is not in the set.
- LC-11: a page under GFDL-*, or whose committed source mentions the GFDL, has the owner's approval
  in pages.json: licence.gfdl_approved with who approved it, the date and where its rules are kept.
- LC-13: a PSF-2.0 page (Python's documentation) has its licence verbatim and a copyright line in
  its notice, outside the licence text.
- And: links and anchors resolve, ids are unique, nothing the manual reader refuses (scripts, style
  sheets and attributes, embedded documents, SVG animation, event handlers, script addresses), sizes are
  under the limits, and pages marked in_guest come from the guest's package versions.
"""
import argparse
import collections
import hashlib
import html
import html.parser
import json
import os
import re
import shutil
import subprocess
import sys

LIMITS = {"page": 400_000, "pages_total": 3_000_000, "search": 400_000, "index": 300_000}
NOTE_RE = re.compile(r"Converted from the original .+? to HTML(?: with [^:]+?)? on (?P<date>\d{4}-\d{2}-\d{2}): [^.]*? added; text unchanged\.")
TOOL = os.path.dirname(os.path.abspath(__file__))


def render_rules():
    """render.py, for the rules a page must keep, which both share."""
    sys.path.insert(0, TOOL)
    import render
    return render


def debian_copyright_notice(p, conf, notice, text, licences_md):
    """LC-5 for the copyright lines a Debian page's notice takes from Debian's copyright file
    (text, as committed in licences/debian/): copyright.debian_stanza shows the Copyright field
    of a stanza of a machine-readable file; copyright.debian_file shows a file that is not
    machine-readable, whole and verbatim, and it must name a holder."""
    r, out = render_rules(), []
    cp = conf.get("copyright") or {}
    shown = re.search(r'<pre class="notice-debian-copyright">(.*?)</pre>', notice, re.S)
    if cp.get("debian_file"):
        said = re.search(r'<p class="notice-debian-file">(.*?)</p>\s*<pre class="notice-debian-copyright">', notice, re.S)
        if not said or r.DEBIAN_FILE_SENTENCE not in html.unescape(re.sub(r"<[^>]+>", "", said.group(1))):
            out.append(f"{p['id']}: its notice does not say, right before Debian's copyright file, that the file is "
                       "not machine-readable and names the package's holders, not this page's alone (LC-5)")
        row = next((l for l in licences_md.split("\n") if l.startswith("| [") and f"](pages/{p['id']}.html)" in l), "")
        if r.DEBIAN_FILE_NOTE not in row:
            out.append(f"{p['id']}: its row in LICENCES.md does not say that Debian's whole copyright file stands for "
                       "the package's holders (LC-5)")
        if r.debian_file_problem(text):
            out.append(f"{p['id']}: copyright.debian_file: {r.debian_file_problem(text)} (LC-5)")
        if not shown:
            out.append(f"{p['id']}: no copy of Debian's copyright file in its notice (copyright.debian_file, LC-5)")
        elif html.unescape(shown.group(1)) != text.rstrip():
            out.append(f"{p['id']}: the copy of Debian's copyright file in its notice is not the committed file, verbatim (LC-5)")
    elif shown:
        out.append(f"{p['id']}: its notice shows Debian's whole copyright file, and pages.json does not set copyright.debian_file")
    if cp.get("debian_stanza"):
        if not r.is_dep5(text):
            out.append(f"{p['id']}: copyright.debian_stanza, but Debian's copyright file for {p['source_package']} is not "
                       "machine-readable (DEP-5): use copyright.debian_file (LC-5)")
        else:
            want = next((st for st in r.dep5_stanzas(text) if " ".join(st["Files"].split()) == cp["debian_stanza"]), None)
            got = re.search(r'<pre class="notice-copyright">(.*?)</pre>', notice, re.S)
            if want is None:
                out.append(f"{p['id']}: Debian's copyright file has no 'Files: {cp['debian_stanza']}' stanza (LC-5)")
            elif not got or html.unescape(got.group(1)) != want.get("Copyright", "").strip():
                out.append(f"{p['id']}: the copyright lines in its notice are not those of the 'Files: "
                           f"{cp['debian_stanza']}' stanza of Debian's copyright file (LC-5)")
    return out


def text_of(fragment):
    fragment = re.sub(r"<(script|style)\b[^>]*>.*?</\1\s*>", "", fragment, flags=re.I | re.S)
    t = re.sub(r"<[^>]+>", "", fragment)
    t = html.unescape(t).replace("\u00a0", " ")
    return re.sub(r"\s+", " ", t).strip()


def noepoch(v):
    return re.sub(r"^\d+:", "", v)


def read_lock(path):
    lock = {}
    if not os.path.exists(path):
        return lock
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        kind, pkg, ver, sha = line.split()
        lock[(kind, pkg)] = (ver, sha)
    return lock


def check(root, course=None, reconvert=False, guest=True):
    """Return a list of problems with the set in root. An empty list means it passes."""
    course = course or root
    errors = []
    err = errors.append
    cfg_path = os.path.join(course, "pages.json")
    cfg = json.load(open(cfg_path)) if os.path.exists(cfg_path) else {}
    lock = read_lock(os.path.join(course, "packages.lock"))
    limits = dict(LIMITS, **cfg.get("limits", {}))
    conf_pages = {}
    for p in cfg.get("pages", []):
        pid = p.get("id") or f"{p.get('name')}.{p.get('section')}"
        conf_pages[pid] = p
    if cfg.get("kernel"):
        conf_pages[cfg["kernel"]["name"]] = cfg["kernel"]

    meta = json.load(open(os.path.join(root, "index.json")))
    pages = meta["pages"]
    # The checks of attribution, inline licences, left-out pages and pins need the course's
    # inputs: without them, a set with documents or Git pages fails rather than passing unchecked.
    if any(p.get("kind") == "document" or p.get("repository") for p in pages):
        if not os.path.exists(cfg_path):
            err(f"no pages.json in {course}: the set's documents and Git pages cannot be checked without it (--course)")
        if not os.path.exists(os.path.join(course, "packages.lock")):
            err(f"no packages.lock in {course}: the set's Git pages cannot be checked against their pins (--course)")
    ids = [p["id"] for p in pages]
    if len(set(ids)) != len(ids):
        err("index.json: page ids repeat")
    ids = set(ids)
    notice_md = open(os.path.join(root, "NOTICE.md")).read()
    licences_md = open(os.path.join(root, "LICENCES.md")).read()
    total = 0
    texts = {}
    for p in pages:
        kind = p.get("kind", "man")
        if kind not in ("man", "document", "source"):
            err(f"{p['id']}: unknown kind {kind}")
            continue
        path = os.path.join(root, p["file"])
        if not os.path.exists(path):
            err(f"{p['id']}: missing {p['file']}")
            continue
        h = open(path, encoding="utf-8").read()
        size = len(h.encode())
        total += size
        if size > limits["page"]:
            err(f"{p['id']}: {size} bytes, over {limits['page']}")
        bad = render_rules().unsafe_markup(h)
        if bad:
            err(f"{p['id']}: {bad}, which the manual reader refuses or removes")
        page_ids = re.findall(r'\sid="([^"]+)"', h)
        dup = {i for i in page_ids if page_ids.count(i) > 1}
        if dup:
            err(f"{p['id']}: duplicate ids {sorted(dup)[:5]}")
        for a in p["anchors"]:
            if a["id"] not in page_ids:
                err(f"{p['id']}: anchor #{a['id']} not in page")
        for href in re.findall(r'(?:href|src)="([^"]+)"', h):
            href = html.unescape(href)
            if href.startswith(("http://", "https://", "mailto:")):
                continue
            if href.startswith("#"):
                if href[1:] not in page_ids:
                    err(f"{p['id']}: in-page link {href} has no target")
                continue
            target, _, frag = href.partition("#")
            if target.startswith("../"):
                f = os.path.normpath(os.path.join(os.path.dirname(path), target))
                if not os.path.exists(f):
                    err(f"{p['id']}: link {href} -> missing file")
                continue
            if not target.endswith(".html") or target[:-5] not in ids:
                err(f"{p['id']}: link {href} is not a page in the set")
            elif frag:
                th = open(os.path.join(root, "pages", target)).read()
                if f'id="{frag}"' not in th:
                    err(f"{p['id']}: link {href}: no such anchor")
        # Licence notice block (LC-5).
        m = re.search(r'<footer class="man-notice" id="licence-notice">(.*?)</footer>\s*</article>\s*$', h, re.S)
        if not m:
            err(f"{p['id']}: no licence notice block at the end of the page")
            continue
        n = m.group(1)
        texts[p["id"]] = (kind, h[:m.start()])
        if kind == "man":
            cp = conf_pages.get(p["id"], {}).get("copyright") or {}
            if not any(cp.get(k) for k in render_rules().COPYRIGHT_SOURCES):
                err(f"{p['id']}: pages.json names no copyright holders or authors (copyright.header, "
                    "sections, debian_stanza or debian_file)")
            if cp.get("header"):
                hm = re.search(r'<pre class="notice-header">(.*?)</pre>', n, re.S)
                first = os.path.join(root, p["source_files"][0]) if p.get("source_files") else None
                roff = open(first, encoding="utf-8").read() if first and os.path.isfile(first) else None
                if roff is None:
                    err(f"{p['id']}: its committed source is missing, so the header in its notice cannot be checked")
                elif not hm:
                    err(f"{p['id']}: no copy of the page's header in its notice")
                elif html.unescape(hm.group(1)) != render_rules().leading_comments(roff):
                    err(f"{p['id']}: the header in the notice is not the committed page's header, verbatim")
                elif not render_rules().header_credits(html.unescape(hm.group(1))):
                    err(f"{p['id']}: the page's header, shown in its notice, has no copyright line "
                        "and no Author: or Authors: line (LC-5)")
        if conf_pages.get(p["id"], {}).get("converter") == "sphinx" and not re.search(
                r'<a class="source" href="[^"]*conf\.py"', n):
            err(f"{p['id']}: the notice does not link the Sphinx configuration (conf.py) the page was built with")
        if p.get("text_sha256") or conf_pages.get(p["id"], {}).get("converter") == "sphinx":
            body = re.sub(r'^<article[^>]*>\n', "", h[:m.start()])
            if hashlib.sha256(text_of(body).encode()).hexdigest() != p.get("text_sha256"):
                err(f"{p['id']}: the page's text is not the text the build made (text_sha256 in index.json)")
        lic = re.findall(r'<a class="licence" href="([^"]+)"', n)
        if not lic:
            err(f"{p['id']}: notice block has no licence link")
        for l in lic:
            f = os.path.normpath(os.path.join(os.path.dirname(path), l))
            if not os.path.exists(f) or not os.path.getsize(f):
                err(f"{p['id']}: licence text {l} missing or empty")
        lf = os.path.join(root, p["licence_file"])
        if not os.path.exists(lf) or not os.path.getsize(lf):
            err(f"{p['id']}: licence file {p['licence_file']} missing or empty")
        srcs = re.findall(r'<a class="source" href="([^"]+)"', n)
        if not srcs:
            err(f"{p['id']}: notice block has no link to its committed source")
        for s in srcs:
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(path), s))):
                err(f"{p['id']}: source file {s} missing")
        for s in p["source_files"]:
            if not os.path.exists(os.path.join(root, s)):
                err(f"{p['id']}: source file {s} missing")
        note = NOTE_RE.search(html.unescape(n))
        if not note:
            err(f"{p['id']}: notice block has no dated modification notice")
        elif cfg.get("converted_on"):
            # The note's date is the page's own converted_on (a man page), or else the set's.
            want = conf_pages.get(p["id"], {}).get("converted_on") or cfg["converted_on"]
            if note.group("date") != want:
                err(f"{p['id']}: its note of changes is dated {note.group('date')}, and pages.json says {want}")
        if "Converted by the " not in n:
            err(f"{p['id']}: notice block does not name who converted the page")
        debian = "deb_sha256" in p
        if debian:
            if "sources.debian.org/src/" not in n:
                err(f"{p['id']}: notice block has no sources.debian.org link")
            dc = os.path.join(root, "licences", "debian", f"{p['source_package']}_{noepoch(p['source_version'])}.copyright.txt")
            if not os.path.exists(dc) or not os.path.getsize(dc):
                err(f"{p['id']}: Debian copyright file for {p['source_package']} missing or empty")
            else:
                errors += debian_copyright_notice(p, conf_pages.get(p["id"], {}), n, open(dc, encoding="utf-8").read(),
                                                  licences_md)
        else:
            for key in ("repository", "commit", "path", "sha256"):
                if not p.get(key):
                    err(f"{p['id']}: index entry has no {key}")
            if p.get("source_url") and f'href="{p["source_url"]}"' not in n:
                err(f"{p['id']}: notice block has no link to the source online")
            if p.get("commit") and p["commit"] not in n:
                err(f"{p['id']}: notice block does not give the commit")
            got = lock.get(("file", f"{p.get('package')}/{p.get('path')}"))
            if lock and (not got or got[1] != p.get("sha256") or got[0] != p.get("commit")):
                err(f"{p['id']}: commit or SHA-256 differs from packages.lock")
        conf = conf_pages.get(p["id"], {})
        if kind == "document" and not debian:
            if "<cite>" not in n:
                err(f"{p['id']}: notice block does not name the work")
            if "Taken: " not in n:
                err(f"{p['id']}: notice block does not say what was taken")
            if p["licence"].startswith("CC-"):
                if "creativecommons.org/licenses/" not in n:
                    err(f"{p['id']}: notice block has no licence URL")
                if "Disclaimer of Warranties" not in n:
                    err(f"{p['id']}: notice block does not refer to the disclaimer")
            att = conf.get("attribution", {})
            if conf and not (att.get("authors") or att.get("copyright")):
                err(f"{p['id']}: attribution needs authors or copyright")
        needs_inline = conf.get("copyright", {}).get("inline_licence") or (
            not debian and re.match(r"^(MIT|BSD-[23]-Clause|PSF-2\.0)", p["licence"]))
        approval = (conf.get("licence") or {}).get("gfdl_approved")
        gfdl = f"{p['licence']} without" if p["licence"].startswith("GFDL") else None
        for s in [] if gfdl else p["source_files"]:
            if os.path.exists(os.path.join(root, s)):
                marker = render_rules().gfdl_marker(open(os.path.join(root, s), encoding="utf-8", errors="replace").read())
                if marker:
                    gfdl = f"{s} mentions \"{marker}\" (the GFDL), and there is no"
                    break
        if gfdl and approval is None:
            err(f"{p['id']}: {gfdl} licence.gfdl_approved in pages.json (LC-11)")
        elif approval is not None and render_rules().gfdl_approval_problem(approval):
            err(f"{p['id']}: {render_rules().gfdl_approval_problem(approval)} (LC-11)")
        # The copyright line must be in the notice itself: the inline licence text has its own.
        outside = re.sub(r'<pre class="notice-licence">.*?</pre>', "", n, flags=re.S)
        if p["licence"] == "PSF-2.0" and not re.search(r"Copyright|\u00a9|&copy;", outside):
            err(f"{p['id']}: PSF-2.0 asks that its copyright notice be kept, and the notice block has none "
                "outside the licence text (LC-13)")
        if needs_inline:
            pm = re.search(r'<pre class="notice-licence">(.*?)</pre>', n, re.S)
            want = open(lf, encoding="utf-8").read().rstrip() if os.path.exists(lf) else None
            if not pm or html.unescape(pm.group(1)) != want:
                err(f"{p['id']}: the licence is not reproduced verbatim in the notice block")
        if kind == "source":
            cm = re.search(r'<pre class="source-code"><code>(.*?)</code></pre>', h, re.S)
            if not cm:
                err(f"{p['id']}: no code block")
            else:
                code = cm.group(1)
                lines = re.findall(r'<span class="line" id="L(\d+)">', code)
                if [int(x) for x in lines] != list(range(1, len(lines) + 1)):
                    err(f"{p['id']}: line anchors are not L1 to L{len(lines)}")
                shown = html.unescape(re.sub(r"<[^>]+>", "", code))
                committed = os.path.join(root, p["source_files"][0])
                if os.path.exists(committed):
                    orig = open(committed, encoding="utf-8").read()
                    if shown != (orig[:-1] if orig.endswith("\n") else orig):
                        err(f"{p['id']}: the code shown is not exactly {p['source_files'][0]} (LC-6)")
        check_drawn(p, h, root, conf, notice_md, licences_md, err)
        for f in conf.get("extensions") or []:
            committed = f"source/{p.get('package')}-{(p.get('commit') or '')[:12]}/{f}"
            if committed not in p.get("source_files", []) or p.get("extensions", []).count(committed) != 1:
                err(f"{p['id']}: the project extension {f} ran, and is not committed and listed with the page")
            elif f"extension {f} ran" not in html.unescape(n):
                err(f"{p['id']}: the notes do not say that the project extension {f} ran")
        # The BibTeX file the citations were formatted from is committed, listed and noted.
        bib = conf.get("bibliography")
        if bib:
            committed = f"source/{p.get('package')}-{(p.get('commit') or '')[:12]}/{bib}"
            if committed not in p.get("source_files", []) or p.get("bibliography") != committed:
                err(f"{p['id']}: its citations were formatted from {bib}, which is not committed and listed with the page")
            elif not re.search(r"\d+ citation\(s\) formatted by this tool \(not by asciidoctor-bibtex\) from "
                               + re.escape(bib) + ",", html.unescape(n)):
                err(f"{p['id']}: the notes do not say that this tool formatted the citations from {bib}")
        elif conf and p.get("bibliography"):
            err(f"{p['id']}: index.json lists a bibliography, and pages.json does not")
        # Every extension that ran is one the owner approved, by repository, path and SHA-256.
        for committed in p.get("extensions", []):
            path = os.path.join(root, committed)
            digest = hashlib.sha256(open(path, "rb").read()).hexdigest() if os.path.isfile(path) else None
            if not render_rules().approved_extension(p.get("repository"), committed.split("/", 2)[-1], digest):
                err(f"{p['id']}: the project extension {committed} is not an approved one (render.py's "
                    "APPROVED_EXTENSIONS, each with the owner's approval)")
        if f"\n| {p['title']} | {p['package']} {p['version']} | `{p['licence']}` |" not in notice_md:
            err(f"{p['id']}: not listed in NOTICE.md")
        if f"pages/{p['id']}.html" not in licences_md:
            err(f"{p['id']}: not listed in LICENCES.md")
    # Git sources: every committed file matches its pin (LC-7).
    for (kind, name), (commit, url) in lock.items():
        if kind != "git":
            continue
        d = os.path.join(root, "source", f"{name}-{commit[:12]}")
        if not os.path.isdir(d):
            continue
        for dirpath, _, files in os.walk(d):
            for f in files:
                rel = os.path.relpath(os.path.join(dirpath, f), d).replace(os.sep, "/")
                pin = lock.get(("file", f"{name}/{rel}"))
                if not pin:
                    err(f"source/{name}-{commit[:12]}/{rel}: no file line in packages.lock")
                elif hashlib.sha256(open(os.path.join(dirpath, f), "rb").read()).hexdigest() != pin[1]:
                    err(f"source/{name}-{commit[:12]}/{rel}: differs from the SHA-256 in packages.lock")
    # Left out (LC-9).
    for lo in cfg.get("left_out", []):
        if not lo.get("reason", "").strip():
            err(f"left out {lo.get('name')}: no reason")
        elif f"| {lo['name']} | {lo['reason']} |" not in licences_md:
            err(f"left out {lo['name']}: not listed with its reason in LICENCES.md")
        named = [dict(p, deb_path=conf_pages.get(p["id"], {}).get("deb_path"),
                      upstream=conf_pages.get(p["id"], {}).get("upstream"),
                      work_title=(conf_pages.get(p["id"], {}).get("attribution") or {}).get("title")) for p in pages]
        hit = render_rules().left_out_hits(lo.get("name") or "", render_rules().page_keys(named))
        if hit:
            err(f"left out {lo['name']}: but it is in the set ({hit})")
    if total > limits["pages_total"]:
        err(f"pages total {total} bytes, over {limits['pages_total']}")
    for name, lim in (("search.json", limits["search"]), ("index.json", limits["index"])):
        size = os.path.getsize(os.path.join(root, name))
        if size > lim:
            err(f"{name}: {size} bytes, over {lim}")
    search = json.load(open(os.path.join(root, "search.json")))
    if {s["id"] for s in search["pages"]} != ids:
        err("search.json pages differ from index.json")
    for f in os.listdir(os.path.join(root, "pages")):
        if f.endswith(".html") and f[:-5] not in ids:
            err(f"pages/{f} is not in index.json")
        elif not f.endswith(".html"):
            # Nothing of a converter or diagram tool ships: no style sheet, font or script.
            err(f"pages/{f}: pages/ holds only the pages (a tool's style sheet, font or script must not ship)")
    in_guest = [p for p in pages if p.get("in_guest")]
    if cfg.get("guest_packages") and guest:
        versions = {}
        for row in open(os.path.join(course, cfg["guest_packages"])):
            if row.strip() and not row.startswith("#"):
                name, version = row.split()[:2]
                versions[name] = version
        for p in in_guest:
            if p["package"] not in versions:
                err(f"{p['id']}: marked in_guest, but {p['package']} is not in {cfg['guest_packages']}")
            elif versions[p["package"]] != p["version"]:
                err(f"{p['id']}: from {p['package']} {p['version']}, but the guest has {versions[p['package']]}")
    check_checksums(root, err)
    if reconvert:
        errors += reconvert_text(root, pages, texts, cfg)
    return errors, len(pages), total, len(in_guest)


class _SvgScan(html.parser.HTMLParser):
    """The elements, attributes, comments and text runs of one drawn diagram's SVG."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bad, self.texts, self.attr_values, self.depth = [], [], [], 0
        self.text = None

    def handle_starttag(self, tag, attrs):
        rules = render_rules()
        tags = {t.lower(): t for t in rules.SVG_ELEMENTS}
        if tag not in tags:
            self.bad.append(f"a <{tag}> element")
        names = {a.lower(): a for a in rules.SVG_ATTRIBUTES}  # the parser lowers names (viewBox)
        for name, value in attrs:
            if name not in names:
                self.bad.append(f"a {name} attribute")
            elif not rules.svg_value_ok(names[name], value or ""):
                self.bad.append(f"{name}={(value or '')[:40]!r}, a value svg-rules.json does not allow")
            self.attr_values.append(value or "")
        if tag == "text":
            self.text = []

    def handle_endtag(self, tag):
        if tag == "text" and self.text is not None:
            self.texts.append("".join(self.text))
            self.text = None

    def handle_data(self, data):
        if self.text is not None:
            self.text.append(data)
        elif data.strip():
            self.texts.append(data)

    def handle_comment(self, data):
        self.bad.append("a comment")

    def handle_pi(self, data):
        self.bad.append("a processing instruction")

    def handle_decl(self, decl):
        self.bad.append("a declaration")

    def unknown_decl(self, data):
        # <![CDATA[...]]> and other marked sections: the parser would otherwise pass them over.
        self.bad.append("a CDATA section" if data.upper().startswith("CDATA[") else "a marked section")


# Words that name a diagram tool, its makers or a licence: none may be in a drawn diagram, in
# its text or its attributes, whatever the page's source says (a page that draws with a tool
# names it in its source, as [wavedrom] or [bytefield]).
TOOL_MARKERS = ("wavedrom", "bytefield", "deep symmetry", "eclipse public", "epl-", "licen", "copyright",
                "clojure", "generated by")


def check_drawn(p, h, root, conf, notice_md, licences_md, err):
    """A page's drawn diagrams: each is a tool the page's index entry names, as many as it says;
    each tool is in LICENCES.md and NOTICE.md; and a diagram holds only drawing, with no text
    but the page's own (from its committed source files) and numbers, so that no code or text of
    the tool is in the set."""
    known = render_rules().RENDERERS
    drawn = re.findall(r'<div(?: id="[^"]*")? class="imageblock diagram" data-drawn="([^"]+)">\n<div class="content">(.*?)</div>', h, re.S)
    counts = collections.Counter(t for t, _ in drawn)
    listed = {r["tool"]: r for r in p.get("renderers", [])}
    for tool in sorted(set(counts) | set(listed)):
        if tool not in known:
            err(f"{p['id']}: a diagram drawn by {tool}, which is not a diagram tool of this tool")
            continue
        if counts[tool] != listed.get(tool, {}).get("drew"):
            err(f"{p['id']}: {counts[tool]} {tool} diagram(s) in the page, but index.json lists "
                f"{listed.get(tool, {}).get('drew', 0)}")
        r = known[tool]
        if conf and tool not in (conf.get("draw") or []):
            err(f"{p['id']}: has {tool} diagrams, but pages.json's draw does not name {tool}")
        if listed.get(tool) and (listed[tool].get("version"), listed[tool].get("licence")) != (r["version"], r["licence"]):
            err(f"{p['id']}: index.json names {tool} {listed[tool].get('version')}, not the tool's pin {r['version']}")
        line = render_rules().renderer_line(r)
        if f"| {line} |" not in licences_md:
            err(f"{p['id']}: {r['name']} drew its diagrams, and LICENCES.md does not list it with its licence")
        if line not in notice_md:
            err(f"{p['id']}: {r['name']} drew its diagrams, and NOTICE.md does not name it with its licence")
    if not drawn:
        return
    source = ""
    for f in p.get("source_files", []):
        path = os.path.join(root, f)
        if os.path.exists(path):
            source += open(path, "rb").read().decode("utf-8", "replace") + "\n"
    source = re.sub(r"\s+", " ", source)
    for n, (tool, svg) in enumerate(drawn, 1):
        scan = _SvgScan()
        scan.feed(svg)
        scan.close()
        where = f"{p['id']}: {tool} diagram {n}"
        if not svg.startswith("<svg") or not svg.endswith("</svg>"):
            err(f"{where}: is not one SVG")
        for b in sorted(set(scan.bad)):
            err(f"{where}: has {b}, which a drawn diagram may not hold")
        for value in scan.attr_values + scan.texts:
            low = value.lower()
            hit = next((m for m in TOOL_MARKERS if m in low), None)
            if hit:
                err(f"{where}: has {value[:60]!r}, which names a tool or a licence: none of a tool's text may ship")
        for t in scan.texts:
            t = re.sub(r"\s+", " ", t).strip()
            if t and not re.fullmatch(r"[0-9]+|[0-9A-Fa-f]", t) and t not in source:
                err(f"{where}: its text {t[:60]!r} is not in the page's source files: a diagram's text must be the page's own")


def check_checksums(root, err):
    """Every committed file must be the one the build wrote: checksums.json, written by render.py,
    lists each file's SHA-256 (the Debian sources as apt checked them against the signed .dsc,
    the Git files as pinned in packages.lock)."""
    rules = render_rules()
    path = os.path.join(root, "checksums.json")
    if not os.path.exists(path):
        err("checksums.json is missing: build the set with build.sh, which writes it")
        return
    sums = json.load(open(path)).get("sha256", {})
    present = rules.set_files(root)
    for f in present:
        if f not in sums:
            err(f"{f} is not in checksums.json")
        elif hashlib.sha256(open(os.path.join(root, f), "rb").read()).hexdigest() != sums[f]:
            err(f"{f}: its SHA-256 is not the one in checksums.json (the file changed after the build)")
    for f in sorted(set(sums) - set(present)):
        err(f"{f}: in checksums.json, but missing")


def reconvert_text(root, pages, texts, cfg):
    """Convert each committed source again and compare the visible text with the page (LC-6)."""
    errors = []
    sys.path.insert(0, TOOL)
    import render
    for p in pages:
        kind, body = texts.get(p["id"], (None, None))
        if body is None:
            continue
        frag = re.sub(r'^<article[^>]*>\n', "", body)
        gone = [s for s in p.get("source_files", []) if not os.path.isfile(os.path.join(root, s))]
        if gone:
            # check() has already reported each one; there is nothing to convert again.
            errors.append(f"{p['id']}: --reconvert: its committed source {gone[0]} is missing")
            continue
        rst = p.get("section") == "kernel" or (kind == "document" and "deb_sha256" in p)
        if kind == "man" and not rst:
            if not shutil.which("mandoc"):
                errors.append("--reconvert: mandoc is not installed")
                break
            roff = open(os.path.join(root, p["source_files"][0]), encoding="utf-8").read()
            # Exactly the text mandoc makes of the roff after render.py's table rewrite (which
            # moves font macros into their cells and is deterministic), and the same characters
            # as it makes of the roff as installed.
            conv = text_of(render.mandoc(render.preprocess_tables(roff)[0])[0])
            orig = text_of(render.mandoc(roff)[0])
            if conv != text_of(frag):
                errors.append(f"{p['id']}: the page's text is not what mandoc makes of {p['source_files'][0]}")
            elif collections.Counter("".join(orig.split())) != collections.Counter("".join(conv.split())):
                errors.append(f"{p['id']}: the table rewrite changed the text of {p['source_files'][0]}")
        elif rst:
            try:
                from docutils.core import publish_parts
            except ImportError:
                errors.append("--reconvert: docutils is not installed")
                continue
            import io
            rst = open(os.path.join(root, p["source_files"][0]), encoding="utf-8").read()
            parts = publish_parts(rst, writer_name="html5", settings_overrides=render.DOCUTILS_SETTINGS | {
                "report_level": 5, "warning_stream": io.StringIO()})
            if text_of(parts["html_title"] + parts["body"]) != text_of(frag):
                errors.append(f"{p['id']}: the page's text is not what docutils makes of {p['source_files'][0]}")
        elif kind == "document" and next((c for c in cfg.get("pages", []) if c.get("id") == p["id"]),
                                         {}).get("converter") == "sphinx":
            # A Sphinx page needs its pinned build environment: build.sh --verify rebuilds the
            # set and compares it. Here its text is compared with the digest the build stored.
            print(f"check.py: --reconvert cannot run Sphinx for {p['id']}: its text is checked against the build's "
                  "digest; build.sh --verify rebuilds it", file=sys.stderr)
        elif kind == "document":
            ruby = os.environ.get("RUBY", "ruby")
            if not shutil.which(ruby):
                errors.append("--reconvert: ruby is not installed")
                continue
            base = os.path.join(root, "source", f"{p['package']}-{p['commit'][:12]}")
            conf = next((c for c in cfg.get("pages", []) if c.get("id") == p["id"]), {})
            if conf.get("draw"):
                mods = render.node_modules()
                missing = [n for t in conf["draw"] for n, *_ in render.RENDERERS.get(t, {}).get("packages", [])
                           if not (mods and os.path.isdir(os.path.join(mods, n)))]
                if missing:
                    errors.append(f"{p['id']}: --reconvert: the diagram tools are not installed "
                                  f"({'MANUALS_NODE_MODULES is not set' if not mods else mods + ' has no ' + ', '.join(missing)}): "
                                  "unpack them with python3 render.py fetch-renderers <dir>, then set MANUALS_NODE_MODULES=<dir>")
                    continue
            attrs = {}
            for f in conf.get("attribute_files", []):
                for line in open(os.path.join(base, f), encoding="utf-8").read().splitlines():
                    m = re.match(r"^:([A-Za-z0-9_][A-Za-z0-9_-]*!?):(?:\s+(.*))?$", line)
                    if m:
                        attrs[m.group(1)] = m.group(2) or ""
            attrs.update(conf.get("attributes", {}))
            r = subprocess.run([ruby, os.path.join(TOOL, "adoc.rb")], capture_output=True, input=json.dumps(
                render.adoc_args(dict(conf, path=p["path"]), base, attrs)).encode())
            if r.returncode:
                errors.append(f"{p['id']}: --reconvert: asciidoctor failed: {r.stderr.decode()[-300:]}")
                continue
            if text_of(json.loads(r.stdout)["html"]) != text_of(frag):
                errors.append(f"{p['id']}: the page's text is not what Asciidoctor makes of {p['path']}")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("root")
    ap.add_argument("--course")
    ap.add_argument("--reconvert", action="store_true")
    ap.add_argument("--no-guest", action="store_true",
                    help="skip the guest_packages check (its file can be outside the manuals directory; "
                         "build.sh runs it on the host)")
    a = ap.parse_args(argv)
    errors, n, total, in_guest = check(os.path.abspath(a.root), a.course and os.path.abspath(a.course), a.reconvert,
                                       not a.no_guest)
    if errors:
        print("\n".join(errors))
        print(f"check.py: {len(errors)} problem(s) in {a.root}")
        return 1
    print(f"check.py: {n} pages OK in {a.root} ({total} bytes of pages); "
          f"{in_guest} pages in the guest, each from the guest's package version")
    return 0


if __name__ == "__main__":
    sys.exit(main())
