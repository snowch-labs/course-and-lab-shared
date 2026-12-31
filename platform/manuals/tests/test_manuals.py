"""Tests for platform/manuals: render.py and check.py on small fixtures, one set with every kind.

Run from platform/manuals:  python3 -m unittest discover -s tests -v

The fixtures (tests/fixtures/) stand in for what stage.sh downloads, so no Docker or network is
needed. Converting needs mandoc, docutils and Asciidoctor (Ruby). Without them the tests that
convert are skipped, unless MANUALS_REQUIRE_TOOLS=1 (as in CI), when they fail.
Network Lab's byte-for-byte rebuild is tests/network_lab_rebuild.sh (it needs Docker).
"""
import contextlib
import copy
import gzip
import hashlib
import html
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import urllib.error
import urllib.request
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.dirname(HERE)
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, TOOL)
import check  # noqa: E402
import fetch_pinned  # noqa: E402
import render  # noqa: E402

BOOK = "b" * 40
PROJ = "c" * 40
PYDOC = "d" * 40
REQUIRE = os.environ.get("MANUALS_REQUIRE_TOOLS") == "1"


def find_ruby():
    for ruby in [os.environ.get("RUBY"), "ruby", "/usr/bin/ruby"]:
        if ruby and shutil.which(ruby) and subprocess.run(
                [ruby, "-e", 'require "asciidoctor"; print Asciidoctor::VERSION'], capture_output=True).returncode == 0:
            return ruby
    return None


RUBY = find_ruby()
try:
    import docutils  # noqa: F401
    DOCUTILS = True
except ImportError:
    DOCUTILS = False
TOOLS = bool(shutil.which("mandoc") and RUBY and DOCUTILS)


def find_sphinx_python():
    for py in [os.environ.get("MANUALS_SPHINX_PYTHON"), sys.executable]:
        if py and subprocess.run([py, "-c", "import sphinx"], capture_output=True).returncode == 0:
            return py
    return None


SPHINX_PY = find_sphinx_python()


def find_node_modules():
    """Node and the diagram tools at the tool's pins (render.py fetch-renderers <dir>)."""
    mods = os.environ.get("MANUALS_NODE_MODULES")
    if mods and shutil.which(os.environ.get("NODE", "node")) and os.path.isdir(os.path.join(mods, "wavedrom")):
        return mods
    return None


NODE_MODULES = find_node_modules()


def needs_draw(test):
    if (TOOLS and NODE_MODULES) or REQUIRE:
        return test
    return unittest.skip("Node and the diagram tools are needed: python3 render.py fetch-renderers <dir>, "
                         "then MANUALS_NODE_MODULES=<dir>")(test)


def needs_tools(test):
    if TOOLS or REQUIRE:
        return test
    return unittest.skip("mandoc, docutils and Asciidoctor are needed (set MANUALS_REQUIRE_TOOLS=1 to fail instead)")(test)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


PAGES = {
    "converted_on": "2026-12-28",
    "distribution": "Test fixtures",
    "course": {"name": "Test", "url": "https://example.org/test-course"},
    "licences": {
        "LicenseRef-fixture-one-para": {"name": "Fixture one-paragraph licence", "title": "Fixture one-paragraph licence",
                                        "file": "fixture-one-para.txt", "header_marker": "FIXTURE_ONE_PARA"}},
    "licence_files": {"demo-tools-LICENSE.txt": "src:demo-tools:LICENSE", "proj-LICENSE.txt": "git:proj:LICENSE",
                      "book-LICENSE.txt": "git:book:LICENSE"},
    "repositories": {"book": {"title": "Fixture Book", "version": "v1"}},
    "left_out": [{"name": "secret(1)", "reason": "Test: its licence is unclear."}],
    "pages": [
        {"name": "demo", "section": "1", "binary": "demo-tools", "source": "demo-tools",
         "deb_path": "usr/share/man/man1/demo.1.gz", "upstream": ["man/demo.1"], "command": "demo",
         "licence": {"spdx": "MIT", "read_from": "the page's header", "file": "demo-tools-LICENSE.txt",
                     "evidence": [["page", "SPDX-License-Identifier: MIT"], ["LICENSE", "Permission is hereby granted"]]},
         "copyright": {"header": True, "debian_stanza": "*", "inline_licence": True, "sections": ["AUTHORS"]}},
        {"name": "other", "section": "7", "binary": "demo-docs", "source": "demo-docs",
         "deb_path": "usr/share/man/man7/other.7.gz", "upstream": ["man/other.7"],
         "licence": {"spdx": "LicenseRef-fixture-one-para", "read_from": "the page's header",
                     "evidence": [["page", "%%%LICENSE_START(FIXTURE_ONE_PARA)"]]},
         "copyright": {"header": True}},
        {"kind": "document", "id": "settings", "format": "rst", "source": "demo-docs", "binary": "demo-docs",
         "path": "doc/settings.rst", "title": "Settings", "description": "Test settings",
         "licence": {"spdx": "MIT", "read_from": "the file's SPDX header", "file": "demo-tools-LICENSE.txt",
                     "evidence": [["page", ".. SPDX-License-Identifier: MIT"]]},
         "copyright": {"debian_stanza": "*"}},
        {"kind": "document", "id": "book-basics", "repository": "book", "path": "src/chapter.adoc",
         "title": "Fixture Machine Basics", "description": "The test chapter",
         "taken": "the chapter \"Basics\", whole",
         "attribution": {"title": "The Fixture Book", "authors": "Christopher Snow",
                         "copyright": "Copyright 2026 Christopher Snow."},
         "attribute_files": ["src/attrs.adoc"],
         "licence": {"spdx": "CC-BY-4.0", "read_from": "LICENSE", "url": "https://creativecommons.org/licenses/by/4.0/",
                     "evidence": [["LICENSE", "Attribution 4.0 International"]], "extra_files": ["book-LICENSE.txt"]},
         "copyright": {}},
        {"kind": "source", "id": "proj-sample.c", "repository": "proj", "path": "kernel/sample.c",
         "description": "A counter",
         "licence": {"spdx": "MIT", "read_from": "LICENSE", "file": "proj-LICENSE.txt",
                     "evidence": [["LICENSE", "Permission is hereby granted"]]},
         "copyright": {"inline_licence": True, "header": True}},
    ],
}


def asciidoctor_version():
    return subprocess.run([RUBY, "-e", 'require "asciidoctor"; print Asciidoctor::VERSION'],
                          capture_output=True, check=True).stdout.decode()


def make_inputs(tmp, pages=None, drop_file=None, edit=None):
    """A course's manuals dir (m) and the work tree stage.sh would leave (o/work)."""
    m, o = os.path.join(tmp, "m"), os.path.join(tmp, "o")
    w = os.path.join(o, "work")
    os.makedirs(m)
    for src in ("demo-tools", "demo-docs"):
        shutil.copytree(os.path.join(FIX, "debian", src), os.path.join(w, "src", src))
    debs = {"demo-tools": [("man/demo.1", "usr/share/man/man1/demo.1.gz"),
                           ("man/_exit.2", "usr/share/man/man2/_exit.2.gz")],
            "demo-docs": [("man/other.7", "usr/share/man/man7/other.7.gz")]}
    os.makedirs(os.path.join(w, "deb"))
    for binary, files in debs.items():
        for frm, to in files:
            dst = os.path.join(w, "x", binary, to)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(os.path.join(FIX, "debian", binary, frm), "rb") as f, gzip.GzipFile(dst, "wb", mtime=0) as g:
                g.write(f.read())
    for repo in ("book", "proj", "pydoc"):
        shutil.copytree(os.path.join(FIX, "git", repo), os.path.join(w, "git", repo))
    if edit:
        edit(os.path.join(w, "git"))
    lock = ["# test lock",
            "bin demo-tools 1.0-1 " + "1" * 64, "bin demo-docs 2.0-1 " + "2" * 64,
            "src demo-tools 1.0-1 " + "3" * 64, "src demo-docs 2.0-1 " + "4" * 64,
            f"git book {BOOK} https://github.com/example/book", f"git proj {PROJ} https://github.com/example/proj"]
    if RUBY:
        lock.append(f"tool ruby-asciidoctor {asciidoctor_version()}-1 " + "5" * 64)
    lock.append(f"git pydoc {PYDOC} https://github.com/example/pydoc")
    if any(p.get("draw") for p in (pages or PAGES)["pages"]):
        lock += [f"npm {n} {v} {d}" for r in render.RENDERERS.values() for n, v, _, d in r["packages"]]
        node = subprocess.run([os.environ.get("NODE", "node"), "--version"], capture_output=True).stdout.decode().strip()
        lock.append(f"tool nodejs {node.lstrip('v')}+dfsg-1 " + "8" * 64)
        lock.append(f"tool libnode108 {node.lstrip('v')}+dfsg-1 " + "9" * 64)
    if SPHINX_PY:
        v = subprocess.run([SPHINX_PY, "-c", "import sphinx; print(sphinx.__version__)"], capture_output=True).stdout.decode().strip()
        lock += [f"pip pydoc/sphinx {v} " + "6" * 64, f"pip pydoc-course/sphinx {v} " + "7" * 64]
    for repo, commit in (("book", BOOK), ("proj", PROJ), ("pydoc", PYDOC)):
        root = os.path.join(w, "git", repo)
        for dirpath, _, files in os.walk(root):
            for f in files:
                rel = os.path.relpath(os.path.join(dirpath, f), root)
                if f"{repo}/{rel}" != drop_file:
                    lock.append(f"file {repo}/{rel} {commit} {sha(os.path.join(dirpath, f))}")
    open(os.path.join(m, "packages.lock"), "w").write("\n".join(lock) + "\n")
    os.makedirs(os.path.join(m, "sphinx"))
    shutil.copy(os.path.join(FIX, "course-conf.py"), os.path.join(m, "sphinx", "pydoc-conf.py"))
    json.dump(pages or PAGES, open(os.path.join(m, "pages.json"), "w"), indent=1)
    return m, o


def render_set(tmp, pages=None, drop_file=None):
    m, o = make_inputs(tmp, pages, drop_file)
    if RUBY:
        os.environ["RUBY"] = RUBY
    render.UPDATING = False
    render.init(m, o)
    err = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
        try:
            render.main()
        except SystemExit:
            raise AssertionError("render.py stopped: " + err.getvalue())
    return m, o


def render_fails(tmp, pages=None, drop_file=None, edit=None):
    m, o = make_inputs(tmp, pages, drop_file, edit)
    err = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
        try:
            render.init(m, o)
            render.main()
        except SystemExit:
            return err.getvalue()
    raise AssertionError("render.py did not stop")


class Units(unittest.TestCase):
    def test_lock_lines(self):
        lock = render.read_lock(f"bin a 1 x\ngit r {'a' * 40} https://h/r\nfile r/p {'a' * 40} y\n")
        self.assertEqual(lock[("git", "r")], ("a" * 40, "https://h/r"))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            render.read_lock("git r abc https://h/r\n")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            render.read_lock("bin a 1\n")

    def test_source_symbols(self):
        lines = open(os.path.join(FIX, "git", "proj", "kernel", "sample.c")).read().split("\n")
        self.assertEqual(render.source_symbols("kernel/sample.c", lines), [(7, "next"), (12, "reset")])
        self.assertEqual(render.source_symbols("entry.S", ["_entry:", "  li a0, 1", "loop: j loop"]),
                         [(1, "_entry"), (3, "loop")])

    def test_leading_code_comments(self):
        self.assertEqual(render.leading_code_comments("/* a\n * b */\n\nint x;\n"), "/* a\n * b */")
        self.assertEqual(render.leading_code_comments("#include <x>\n// no\n"), "")

    def test_shipped_licence_texts(self):
        want = {"CC-BY-4.0.txt": "d557539df68e771cc1eedcc91d13f70fca930e508d11eedcafa4b15db49e3744",
                "CC-BY-SA-4.0.txt": "cde7883b9050a1104f4ac19a1572aafd6e5d7323b68351aaf51fbf4beba54966"}
        for name, digest in want.items():
            self.assertEqual(sha(os.path.join(TOOL, "licence-texts", name)), digest, name)

    def test_network_lab_fields_are_wording_only(self):
        add = json.load(open(os.path.join(HERE, "network-lab.json")))["add"]
        # Its own wording, licence names and files, and its size budgets: nothing that changes a page's text.
        self.assertEqual(set(add), {"platform", "course", "licences", "licence_files", "guest_packages",
                                    "notice_md", "licences_md", "kernel", "limits"})
        self.assertEqual(add["kernel"].keys(), {"description"})


# A man page whose name, and so whose id, starts with an underscore.
EXIT_PAGE = {"name": "_exit", "section": "2", "binary": "demo-tools", "source": "demo-tools",
             "deb_path": "usr/share/man/man2/_exit.2.gz", "upstream": ["man/_exit.2"],
             "licence": {"spdx": "MIT", "read_from": "the page's header", "file": "demo-tools-LICENSE.txt",
                         "evidence": [["page", "SPDX-License-Identifier: MIT"]]},
             "copyright": {"header": True, "debian_stanza": "*"}}


class PageIds(unittest.TestCase):
    def test_leading_underscore_only_is_added(self):
        for pid in ("_exit.2", "__syscall.2", "_", "demo.1"):
            self.assertTrue(render.ID_RE.match(pid), pid)
        for pid in ("", ".exit", "-exit", "+exit", "_exit+.2", "_a/b", "_a\\b", "../_exit", "/_exit", "_a b", "_a#b"):
            self.assertFalse(render.ID_RE.match(pid), pid)

    def test_pages_json_id(self):
        render.validate_cfg({"pages": [{"kind": "document", "id": "_notes"}]})
        for key, value in (("id", "._notes"), ("id", "_a/b"), ("source", "_pkg"), ("binary", "_pkg"), ("repository", "_repo")):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                render.validate_cfg({"pages": [{key: value}]})


@needs_tools
class RenderUnderscorePage(unittest.TestCase):
    """_exit(2), rendered and checked with the rest of the set."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.m, cls.o = render_set(cls.tmp, dict(PAGES, pages=PAGES["pages"] + [EXIT_PAGE]))
        cls.by_id = {p["id"]: p for p in json.load(open(os.path.join(cls.o, "index.json")))["pages"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def read(self, *path):
        with open(os.path.join(self.o, *path), encoding="utf-8") as f:
            return f.read()

    def test_check_passes(self):
        errors, n, _, _ = check.check(self.o, self.m, reconvert=True)
        self.assertEqual(errors, [])
        self.assertEqual(n, 6)

    def test_id_file_and_links(self):
        self.assertEqual(self.by_id["_exit.2"]["file"], "pages/_exit.2.html")
        self.assertIn('data-page="_exit.2"', self.read("pages", "_exit.2.html"))
        self.assertEqual(self.by_id["_exit.2"]["links_to"], ["demo.1"])
        self.assertIn("_exit.2", self.by_id["demo.1"]["links_to"])
        self.assertIn('<a class="xr" href="_exit.2.html">', self.read("pages", "demo.1.html"))
        for listed in ("LICENCES.md", "NOTICE.md", "search.json"):
            self.assertIn("_exit", self.read(listed), listed)

    def test_check_reports_a_missing_page(self):
        path = os.path.join(self.o, "pages", "_exit.2.html")
        body = self.read("pages", "_exit.2.html")
        os.remove(path)
        try:
            errors = "\n".join(check.check(self.o, self.m)[0])
        finally:
            with open(path, "w", encoding="utf-8") as f:
                f.write(body)
        self.assertIn("_exit.2: missing pages/_exit.2.html", errors)


@needs_tools
class RenderAllKinds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.m, cls.o = render_set(cls.tmp)
        cls.index = json.load(open(os.path.join(cls.o, "index.json")))
        cls.by_id = {p["id"]: p for p in cls.index["pages"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def page(self, pid):
        return open(os.path.join(self.o, "pages", pid + ".html"), encoding="utf-8").read()

    def test_check_passes(self):
        errors, n, _, _ = check.check(self.o, self.m)
        self.assertEqual(errors, [])
        self.assertEqual(n, 5)

    def test_check_reconvert_passes(self):
        errors, _, _, _ = check.check(self.o, self.m, reconvert=True)
        self.assertEqual(errors, [])

    def test_index(self):
        self.assertEqual([p["id"] for p in self.index["pages"]],
                         ["demo.1", "other.7", "settings", "book-basics", "proj-sample.c"])
        self.assertNotIn("kind", self.by_id["demo.1"])
        self.assertEqual(self.by_id["settings"]["kind"], "document")
        self.assertEqual(self.by_id["book-basics"]["kind"], "document")
        self.assertEqual(self.by_id["proj-sample.c"]["kind"], "source")
        self.assertEqual(self.by_id["proj-sample.c"]["path"], "kernel/sample.c")
        self.assertEqual(self.by_id["proj-sample.c"]["title"], "kernel/sample.c")
        self.assertEqual(self.by_id["book-basics"]["commit"], BOOK)
        self.assertEqual(self.by_id["book-basics"]["version"], "v1")
        self.assertEqual(self.by_id["demo.1"]["links_to"], ["other.7"])
        self.assertEqual(self.by_id["settings"]["links_to"], ["demo.1"])
        self.assertIn({"kind": "git", "package": "book", "version": BOOK, "url": "https://github.com/example/book"},
                      self.index["packages"])
        self.assertNotIn("kernel", self.index)

    def test_man_page(self):
        h = self.page("demo.1")
        self.assertIn('<pre class="notice-header">', h)
        self.assertIn("SPDX-License-Identifier: MIT", h)
        self.assertIn('<pre class="notice-licence">', h)
        self.assertIn('<a class="xr" href="other.7.html">', h)
        self.assertIn("Converted by the Test course", h)
        self.assertIn({"id": "v", "label": "-v", "kind": "term"}, self.by_id["demo.1"]["anchors"])

    def test_header_licence_and_table_rewrite(self):
        text = open(os.path.join(self.o, "licences", "fixture-one-para.txt")).read()
        self.assertIn("(%%%LICENSE_START(FIXTURE_ONE_PARA))", text)
        self.assertIn("Test licence paragraph: this page may be copied for the tests", text)
        self.assertIn("inside a table was written as inline font escapes", self.page("other.7"))

    def test_document(self):
        h = self.page("book-basics")
        self.assertIn('<article class="man-page doc-page" data-page="book-basics"', h)
        self.assertIn("Fixture Machine Basics", h)      # attributes from attrs.adoc
        self.assertIn('id="basics"', h)                  # the author's own ids are kept
        self.assertIn('href="#regs"', h)                 # a link inside the chapter stays
        self.assertNotIn('href="#later-chapter"', h)     # one to a chapter not in the set is text
        self.assertIn("1 cross-reference(s) to parts of the work that are not in this set", h)
        self.assertIn("wavedrom diagram block(s) are shown as their source text", h)
        self.assertIn('src="../source/book-bbbbbbbbbbbb/src/images/fig.svg"', h)
        # an inline SVG keeps its text and loses what the reader refuses; its file is committed
        self.assertIn('<text x="2" y="14">bit</text>', h)
        self.assertNotIn("<style>", h)
        self.assertIn("removed what the reader does not allow, which holds no text: 1 &lt;animate&gt;, 1 &lt;style&gt;", h)
        self.assertIn("source/book-bbbbbbbbbbbb/src/images/styled.svg", self.by_id["book-basics"]["source_files"])
        self.assertIn("Taken: the chapter &quot;Basics&quot;, whole.", h)
        self.assertIn("<cite>The Fixture Book</cite>", h)
        self.assertIn("Disclaimer of Warranties", h)
        self.assertIn('href="https://github.com/example/book/blob/' + BOOK + '/src/chapter.adoc"', h)
        for f in ("src/chapter.adoc", "src/inc/table.adoc", "src/attrs.adoc", "src/images/fig.svg"):
            self.assertTrue(os.path.exists(os.path.join(self.o, "source", "book-bbbbbbbbbbbb", f)), f)
        labels = [a["label"] for a in self.by_id["book-basics"]["anchors"]]
        self.assertIn("r0", labels)
        self.assertEqual(open(os.path.join(self.o, "licences", "CC-BY-4.0.txt"), "rb").read(),
                         open(os.path.join(TOOL, "licence-texts", "CC-BY-4.0.txt"), "rb").read())

    def test_source_page(self):
        h = self.page("proj-sample.c")
        self.assertIn('<span class="line" id="L9">  return ++counter;   // a &amp; b &lt; c</span>', h)
        self.assertIn('<span class="line" id="L7"><span class="sym" id="next"></span>next(void)</span>', h)
        self.assertIn("Converted from the original source file to HTML on 2026-12-28: line anchors added; text unchanged.", h)
        self.assertIn("Copyright (c) 2026 Christopher Snow", h)
        self.assertEqual([a["id"] for a in self.by_id["proj-sample.c"]["anchors"]], ["top", "next", "reset"])

    def test_rst_document(self):
        h = self.page("settings")
        self.assertIn("reStructuredText document", h)
        self.assertIn('<a class="xr" href="demo.1.html">', h)
        self.assertIn({"id": "alpha", "label": "alpha - BOOLEAN", "kind": "term"}, self.by_id["settings"]["anchors"])

    def test_licences_and_notice_lists(self):
        lic = open(os.path.join(self.o, "LICENCES.md")).read()
        self.assertIn("| secret(1) | Test: its licence is unclear. |", lic)
        self.assertIn("(not a Debian package)", lic)
        self.assertTrue(os.path.exists(os.path.join(self.o, "licences", "debian", "demo-docs_2.0-1.copyright.txt")))
        search = json.load(open(os.path.join(self.o, "search.json")))
        src = next(s for s in search["pages"] if s["id"] == "proj-sample.c")
        self.assertEqual(src["o"], [["next", "next"], ["reset", "reset"]])

    def test_deterministic(self):
        tmp = tempfile.mkdtemp()
        try:
            _, o2 = render_set(tmp)
            for f in ("index.json", "search.json", "NOTICE.md", "LICENCES.md"):
                self.assertEqual(open(os.path.join(self.o, f), "rb").read(), open(os.path.join(o2, f), "rb").read(), f)
            for f in os.listdir(os.path.join(self.o, "pages")):
                self.assertEqual(open(os.path.join(self.o, "pages", f), "rb").read(),
                                 open(os.path.join(o2, "pages", f), "rb").read(), f)
        finally:
            shutil.rmtree(tmp)


@needs_tools
class MarkupDetails(unittest.TestCase):
    """C Foundry's adoption: ascii(7)'s table rules, and search excerpts."""

    @needs_tools
    def test_tbl_rules_become_classes(self):
        # mandoc draws tbl's rules between rows and columns with style attributes, which the
        # reader refuses: they become classes the reader's CSS draws
        frag, _ = render.mandoc(".TH T 7\n.SH X\n.TS\nl | l.\na\tb\n_\nc\td\n.TE\n")
        self.assertIn('style="border-bottom-style: solid;"', frag)
        out = render.classes_for_styles(frag)
        self.assertIn('<tr class="tr-rule">', out)
        self.assertIn('<td class="td-rule">', out)
        self.assertNotIn(" style=", out)
        self.assertIsNone(render.unsafe_markup(out))

    def test_search_excerpts_are_text(self):
        # an excerpt ends where the tag of the next anchor starts, not inside it
        frag = ('<h1 class="Sh" id="name">NAME</h1>\n<p>printf - formatted output</p>\n'
                '<dl>\n<dt id="percent">%</dt>\n<dd>A literal percent sign.</dd>\n'
                '<dt id="d">d, i</dt>\n<dd>An int.</dd>\n</dl>\n<h1 class="Sh" id="see">SEE ALSO</h1>\n<p>puts(3)</p>\n')
        anchors = [{"id": "name", "kind": "section", "label": "NAME"}, {"id": "percent", "kind": "term", "label": "%"},
                   {"id": "d", "kind": "term", "label": "d, i"}, {"id": "see", "kind": "section", "label": "SEE ALSO"}]
        chunks = dict(render.search_entry("printf.3", "printf", "", frag, anchors)["c"])
        self.assertEqual(chunks, {"name": "NAME printf - formatted output", "percent": "% A literal percent sign.",
                                  "d": "d, i An int.", "see": "SEE ALSO puts(3)"})
        for text in chunks.values():
            self.assertNotIn("<", text)


class NetworkLabDetails(unittest.TestCase):
    """What Network Lab's own build did that its set needs: a page's own date, a header below
    the title line, mdoc's section links, and pages made from a source unpacked in part."""

    def test_header_below_the_title_line(self):
        # unbound(8) has its title line first, and its copyright comments right below
        roff = '.TH "unbound" "8" "Mar 2023"\n.\\" Copyright (c) 2007, NLnet Labs.\n.\\"\n.SH NAME\n'
        self.assertEqual(render.leading_comments(roff), '.\\" Copyright (c) 2007, NLnet Labs.\n.\\"')
        self.assertEqual(render.leading_comments('.\\" Copyright 2026 A\n.TH X 1\n'), '.\\" Copyright 2026 A')

    def test_mdoc_section_links(self):
        # .Sx links to a section by its title; the section's id is made from the title
        frag = ('<section class="Sh"><h1 class="Sh" id="TIME_FORMATS">TIME FORMATS</h1>\n<p>x</p></section>\n'
                '<p>See <a class="Sx" href="#TIME_FORMATS">TIME FORMATS</a>.</p>')
        out, anchors = render.add_ids(frag)
        self.assertIn('id="time-formats"', out)
        self.assertIn('<a class="Sx" href="#time-formats">', out)
        self.assertEqual([a["id"] for a in anchors], ["time-formats"])

    def test_definition_width(self):
        # ssh(1): mandoc gives a <dd> the width it has anyway
        self.assertEqual(render.classes_for_styles('<dd style="width: auto;">x</dd>'), "<dd>x</dd>")

    def test_man_upstream_from_a_partial_source(self):
        # bpftool's pages are made from .rst files of the kernel source, which is unpacked in part
        pages = copy.deepcopy(PAGES)
        pages["partial_sources"] = ["demo-tools"]
        with tempfile.TemporaryDirectory() as tmp:
            m, o = make_inputs(tmp, pages)
            render.init(m, o)
            self.assertIn("man/demo.1", render.files_read_from_debian_source("demo-tools"))
            self.assertNotIn("man/other.7", render.files_read_from_debian_source("demo-tools"))

    def test_page_date_must_be_a_date(self):
        # 20261229 is a date to fromisoformat, but not YYYY-MM-DD
        for value, kind in (("29 Dec 2026", None), ("2026-02-30", None), ("20261229", None), ("2026-12-29", "document")):
            pages = copy.deepcopy(PAGES)
            target = pages["pages"][2] if kind else pages["pages"][0]
            target["converted_on"] = value
            with tempfile.TemporaryDirectory() as tmp:
                m, o = make_inputs(tmp, pages)
                err = io.StringIO()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                    with self.assertRaises(SystemExit):
                        render.init(m, o)
                self.assertIn("converted_on", err.getvalue())

    def test_kernel_document_has_the_sets_date(self):
        # the kernel document (reStructuredText) has the set's date in its note: a date of its
        # own would be ignored, so it is refused
        pages = copy.deepcopy(PAGES)
        pages["kernel"] = {"name": "settings-doc", "title": "Settings", "binary": "demo-docs", "source": "demo-docs",
                           "path": "doc/settings.rst", "converted_on": "2026-12-29",
                           "licence": {"spdx": "MIT", "read_from": "x", "evidence": [["page", "MIT"]]},
                           "copyright": {"debian_stanza": "*"}}
        with tempfile.TemporaryDirectory() as tmp:
            m, o = make_inputs(tmp, pages)
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                with self.assertRaises(SystemExit):
                    render.init(m, o)
            self.assertIn("the kernel document has the set's date", err.getvalue())

    @needs_tools
    def test_page_with_its_own_date(self):
        pages = copy.deepcopy(PAGES)
        pages["pages"][0]["converted_on"] = "2026-12-29"
        with tempfile.TemporaryDirectory() as tmp:
            m, o = render_set(tmp, pages)
            demo = open(os.path.join(o, "pages", "demo.1.html")).read()
            other = open(os.path.join(o, "pages", "other.7.html")).read()
            self.assertIn("to HTML on 2026-12-29: anchors and links added", demo)
            self.assertIn("to HTML on 2026-12-28: anchors and links added", other)
            self.assertEqual(check.check(o, m)[0], [])
            # pages.json and the note must agree: a date changed in either is caught without a rebuild
            cfg = json.load(open(os.path.join(m, "pages.json")))
            cfg["pages"][0]["converted_on"] = "2026-12-30"
            json.dump(cfg, open(os.path.join(m, "pages.json"), "w"))
            self.assertIn("demo.1: its note of changes is dated 2026-12-29, and pages.json says 2026-12-30",
                          check.check(o, m)[0])
            del cfg["pages"][0]["converted_on"]
            json.dump(cfg, open(os.path.join(m, "pages.json"), "w"))
            self.assertIn("demo.1: its note of changes is dated 2026-12-29, and pages.json says 2026-12-28",
                          check.check(o, m)[0])

    def test_copyright_line(self):
        # the word, in any case, as a whole word: not a substring of another word
        for header in ('.\\" Copyright (c) 2007 A', '.\\" COPYRIGHT 2007 A', '.\\" (C) copyright 2007 A'):
            self.assertTrue(render.has_copyright_line(header), header)
        for header in ('.\\" Copyrighted by nobody', '.\\" opyright 2007', '.\\" Written by A'):
            self.assertFalse(render.has_copyright_line(header), header)

    @needs_tools
    def test_check_finds_a_header_without_a_copyright_line(self):
        # a committed set whose page and notice both lose the copyright line still fails the check
        with tempfile.TemporaryDirectory() as tmp:
            m, o = render_set(tmp)
            entry = next(p for p in json.load(open(os.path.join(o, "index.json")))["pages"] if p["id"] == "other.7")
            src = os.path.join(o, entry["source_files"][0])
            text = open(src).read()
            open(src, "w").write(text.replace("Copyright (c) 2026 Christopher Snow", "Written by Christopher Snow"))
            page = os.path.join(o, "pages", "other.7.html")
            text = open(page).read()
            self.assertIn("Copyright (c) 2026 Christopher Snow", text)
            open(page, "w").write(text.replace("Copyright (c) 2026 Christopher Snow", "Written by Christopher Snow"))
            errors = check.check(o, m)[0]
            self.assertIn("other.7: the page's header, shown in its notice, has no copyright line "
                          "and no Author: or Authors: line (LC-5)", errors)
            self.assertNotIn("other.7: the header in the notice is not the committed page's header, verbatim", errors)

    @needs_tools
    def test_missing_source_is_an_error_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            m, o = render_set(tmp)
            entry = next(p for p in json.load(open(os.path.join(o, "index.json")))["pages"] if p["id"] == "other.7")
            os.remove(os.path.join(o, entry["source_files"][0]))
            errors = check.check(o, m, reconvert=True)[0]
            self.assertIn(f"other.7: source file {entry['source_files'][0]} missing", errors)
            self.assertIn("other.7: its committed source is missing, so the header in its notice cannot be checked", errors)
            self.assertIn(f"other.7: --reconvert: its committed source {entry['source_files'][0]} is missing", errors)

    @needs_tools
    def test_header_without_a_copyright_line(self):
        pages = copy.deepcopy(PAGES)
        with tempfile.TemporaryDirectory() as tmp:
            m, o = make_inputs(tmp, pages)
            page = os.path.join(o, "work", "x", "demo-docs", "usr/share/man/man7/other.7.gz")
            text = gzip.open(page).read().decode()
            text = "\n".join(l for l in text.split("\n") if "opyright" not in l) + "\n"
            # "Copyrighted" is not the word copyright
            text = text.replace(".\\\" %%%LICENSE_START", ".\\\" Copyrighted by nobody\n.\\\" %%%LICENSE_START")
            with gzip.GzipFile(page, "wb", mtime=0) as g:
                g.write(text.encode())
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                with self.assertRaises(SystemExit):
                    render.init(m, o)
                    render.main()
            self.assertIn("no copyright line in the page's header", err.getvalue())


# A debian/copyright that is not machine-readable, laid out as nfs-utils' is in Debian 12: a
# maintainer's preamble, the licences, then the package's copyright lines with no Files fields.
NOT_DEP5 = """This package was debianized by A Maintainer
on Fri,  3 Dec 1999 20:00:00 -0800

Licenses
--------

The software:

  You are free to distribute this software under the terms of
  the MIT licence: see LICENSE.

Copyright Notices
-----------------

  Copyright 1990,1991 by Example University.
  Copyright (C) 2026 Christopher Snow
"""


def demo_credited(copyright):
    """PAGES with demo(1) credited only as `copyright` says (its MIT licence stays inline)."""
    pages = copy.deepcopy(PAGES)
    pages["pages"][0]["copyright"] = dict(copyright, inline_licence=True)
    return pages


def with_debian_copyright(text, package="demo-tools"):
    def edit(git):
        open(os.path.join(os.path.dirname(git), "src", package, "debian", "copyright"), "w").write(text)
    return edit


class CopyrightSources(unittest.TestCase):
    """LC-5: where a man page's notice takes its copyright holders or authors from. A page whose
    Debian copyright file is not machine-readable (nfs-utils' exports(5) and nfs(5)) shows that
    file whole; a header may credit its authors on an Authors: line (ipvsadm(8)); and a page with
    nothing that names anyone still stops the build."""

    def render(self, tmp, pages, edit=None):
        m, o = make_inputs(tmp, pages, edit=edit)
        render.UPDATING = False
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                render.init(m, o)
                render.main()
            except SystemExit:
                return m, o, err.getvalue()
        return m, o, None

    def test_author_line(self):
        for header in ('.\\"     Authors: Mike Wangsmo\n.\\"              Wensong Zhang', '.\\" Author: Ann Example',
                       ".\\\" AUTHORS: Horms", '.\\" Copyright 2007 A'):
            self.assertTrue(render.header_credits(header), header)
        # prose, an empty label, or the word inside a sentence: not an author line
        for header in ('.\\" Written by A', '.\\" Authors:', '.\\" see the Authors: file', '.\\" Copyrighted by A'):
            self.assertFalse(render.header_credits(header), header)

    def test_author_placeholders(self):
        # what DocBook XSL and others write when they know no author, and what a generator writes
        for value in ('[FIXME: author] [see http://www.docbook.org/tdg5/en/html/author]',
                      '[see the "AUTHORS" section]', 'TBD', 'tba', '-', 'unknown', 'Unknown author', 'none',
                      'N/A', '$Author$', '.', '<author>', '(none)', 'see AUTHORS', 'A', '42'):
            self.assertFalse(render.has_author_line('.\\"    Author: ' + value), value)
            self.assertFalse(render.has_author_line('.\\"    Authors: ' + value), value)
        for generated in ('.\\"  Generator: DocBook XSL Stylesheets vsnapshot <http://docbook.sf.net/>',
                          '.\\" DO NOT EDIT! Generated from XML source.', '.\\" Generated by help2man 1.49.3.'):
            self.assertFalse(render.has_author_line(generated + '\n.\\"    Author: Ada Lovelace'), generated)
        self.assertTrue(render.has_author_line('.\\"    Author: Ada Lovelace'))

    def test_more_author_placeholders(self):
        # the delta review's list: still placeholders, in any case
        for value in ('TODO', 'todo: fill in', 'TBC', 'XXX', 'Your Name', 'your name <you@example.org>', 'John Doe',
                      'Jane Doe', 'name', 'Name.', 'placeholder', 'Various', 'various', 'Somebody', 'someone',
                      'maintainer', 'Maintainer', 'root', 'xx', 'NN', 'inconnu', 'Desconocido', 'unbekannt'):
            self.assertFalse(render.has_author_line('.\\"    Author: ' + value), value)
        # a word on the list as part of a real name or a group's name still counts
        for value in ('Mike Wangsmo', 'Horms', 'The Root Group', 'Various Artists Ltd', 'Nameless Collective'):
            self.assertTrue(render.has_author_line('.\\"    Author: ' + value), value)

    @needs_tools
    def test_docbook_placeholder_header_stops_the_build(self):
        # the review's probe: other.7 with DocBook's FIXME author line in place of its copyright line
        def edit(git):
            page = os.path.join(os.path.dirname(git), "x", "demo-docs", "usr/share/man/man7/other.7.gz")
            text = gzip.open(page).read().decode().replace(
                ".\\\" Copyright (c) 2026 Christopher Snow",
                ".\\\"    Author: [FIXME: author] [see http://www.docbook.org/tdg5/en/html/author]")
            with gzip.GzipFile(page, "wb", mtime=0) as g:
                g.write(text.encode())
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err = self.render(tmp, PAGES, edit)
            self.assertIn("other.7: no copyright line in the page's header, and no Author: or Authors: line", err or "")

    def test_dep5_detection(self):
        for text in ("Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n",
                     "\ufeffFormat: https://x\n", "format: https://x\n",
                     "Format-Specification: http://svn.debian.org/wsvn/dep/web/deps/dep5.mdwn?rev=59\n"):
            self.assertTrue(render.is_dep5(text), text)
            self.assertIn("machine-readable (DEP-5)", render.debian_file_problem(text))
        self.assertFalse(render.is_dep5(NOT_DEP5))

    def test_holder_lines(self):
        # only upstream holders count: not the FSF's line of a pasted GPL, not the Debian packaging
        self.assertEqual(render.upstream_copyright_lines(NOT_DEP5),
                         ["Copyright 1990,1991 by Example University.", "Copyright (C) 2026 Christopher Snow"])
        gpl_only = NOT_DEP5.split("Copyright Notices")[0] + (
            "  GNU GENERAL PUBLIC LICENSE\n  Version 2, June 1991\n\n"
            "  Copyright (C) 1989, 1991 Free Software Foundation, Inc.\n")
        packaging_only = NOT_DEP5.split("Copyright Notices")[0] + (
            "The Debian packaging is:\n\n    Copyright (C) 2010 A Maintainer\n\n"
            "The Debian packaging is Copyright 2005 Another Maintainer\n")
        for text in (gpl_only, packaging_only):
            self.assertEqual(render.upstream_copyright_lines(text), [])
            self.assertIn("no copyright line for the package itself", render.debian_file_problem(text))
        self.assertEqual(render.upstream_copyright_lines(packaging_only + "\nCopyright:\n\n    Copyright (C) 2001 Up Stream\n"),
                         ["Copyright (C) 2001 Up Stream"])

    @needs_tools
    def test_header_with_an_author_line(self):
        # ipvsadm(8): its header names its authors and carries its licence, with no copyright line
        def edit(git):
            page = os.path.join(os.path.dirname(git), "x", "demo-docs", "usr/share/man/man7/other.7.gz")
            text = gzip.open(page).read().decode().replace(
                ".\\\" Copyright (c) 2026 Christopher Snow", ".\\\"     Authors: Christopher Snow")
            with gzip.GzipFile(page, "wb", mtime=0) as g:
                g.write(text.encode())
        with tempfile.TemporaryDirectory() as tmp:
            m, o, err = self.render(tmp, PAGES, edit)
            self.assertIsNone(err)
            self.assertIn("Authors: Christopher Snow", open(os.path.join(o, "pages", "other.7.html")).read())
            self.assertEqual(check.check(o, m)[0], [])

    @needs_tools
    def test_debian_file_not_machine_readable(self):
        # exports(5), nfs(5): no copyright in the page, no AUTHORS section, no DEP-5 stanza
        with tempfile.TemporaryDirectory() as tmp:
            m, o, err = self.render(tmp, demo_credited({"debian_file": True}), with_debian_copyright(NOT_DEP5))
            self.assertIsNone(err)
            page = open(os.path.join(o, "pages", "demo.1.html")).read()
            self.assertIn(render.DEBIAN_FILE_SENTENCE, html.unescape(page))
            shown = re.search(r'<pre class="notice-debian-copyright">(.*?)</pre>', page, re.S).group(1)
            self.assertEqual(html.unescape(shown), NOT_DEP5.rstrip())
            self.assertIn(render.DEBIAN_FILE_NOTE, open(os.path.join(o, "LICENCES.md")).read())
            self.assertEqual(check.check(o, m)[0], [])
            self.assertEqual(json.load(open(os.path.join(o, "index.json")))["pages"][0]["debian_copyright_licence"],
                             "(not machine-readable)")

    @needs_tools
    def test_check_debian_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            m, o, err = self.render(tmp, demo_credited({"debian_file": True}), with_debian_copyright(NOT_DEP5))
            self.assertIsNone(err)
            path = os.path.join(o, "pages", "demo.1.html")
            page = open(path).read()
            # a line dropped from the copy in the notice
            open(path, "w").write(page.replace("  Copyright 1990,1991 by Example University.\n", ""))
            self.assertIn("demo.1: the copy of Debian's copyright file in its notice is not the committed file, "
                          "verbatim (LC-5)", check.check(o, m)[0])
            # no copy at all
            open(path, "w").write(re.sub(r'<pre class="notice-debian-copyright">.*?</pre>', "", page, flags=re.S))
            self.assertIn("demo.1: no copy of Debian's copyright file in its notice (copyright.debian_file, LC-5)",
                          check.check(o, m)[0])
            # a copy that pages.json does not ask for
            open(path, "w").write(page)
            cfg = json.load(open(os.path.join(m, "pages.json")))
            cfg["pages"][0]["copyright"] = {"sections": ["AUTHORS"], "inline_licence": True}
            json.dump(cfg, open(os.path.join(m, "pages.json"), "w"))
            self.assertIn("demo.1: its notice shows Debian's whole copyright file, and pages.json does not set "
                          "copyright.debian_file", check.check(o, m)[0])
            # the committed file, edited so that it names nobody
            cfg["pages"][0]["copyright"] = {"debian_file": True, "inline_licence": True}
            json.dump(cfg, open(os.path.join(m, "pages.json"), "w"))
            dc = os.path.join(o, "licences", "debian", "demo-tools_1.0-1.copyright.txt")
            open(dc, "w").write(NOT_DEP5.split("Copyright Notices")[0])
            self.assertTrue(any(e.startswith("demo.1: copyright.debian_file: debian/copyright has no copyright line "
                                             "for the package itself") for e in check.check(o, m)[0]))

    @needs_tools
    def test_check_debian_file_wording(self):
        # the sentence that makes the whole file honest, and the LICENCES.md note, are checked
        # even when checksums.json is written again after they are taken out
        with tempfile.TemporaryDirectory() as tmp:
            m, o, err = self.render(tmp, demo_credited({"debian_file": True}), with_debian_copyright(NOT_DEP5))
            self.assertIsNone(err)
            self.assertEqual(check.check(o, m)[0], [])
            path = os.path.join(o, "pages", "demo.1.html")
            page = open(path).read()
            open(path, "w").write(re.sub(r'<p class="notice-debian-file">.*?</p>', "<p>Copyright:</p>", page, flags=re.S))
            render.write_checksums()
            self.assertEqual(check.check(o, m)[0], [
                "demo.1: its notice does not say, right before Debian's copyright file, that the file is not "
                "machine-readable and names the package's holders, not this page's alone (LC-5)"])
            open(path, "w").write(page)
            lmd = os.path.join(o, "LICENCES.md")
            text = open(lmd).read()
            open(lmd, "w").write(text.replace(" " + render.DEBIAN_FILE_NOTE, ""))
            render.write_checksums()
            self.assertEqual(check.check(o, m)[0], [
                "demo.1: its row in LICENCES.md does not say that Debian's whole copyright file stands for the "
                "package's holders (LC-5)"])

    @needs_tools
    def test_debian_file_that_names_nobody(self):
        # fails closed: a file that is not machine-readable and names no holder credits nobody
        text = NOT_DEP5.split("Copyright Notices")[0]
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err = self.render(tmp, demo_credited({"debian_file": True}), with_debian_copyright(text))
            self.assertIn("demo.1: copyright.debian_file: debian/copyright has no copyright line", err)

    @needs_tools
    def test_debian_file_with_only_the_gpl_or_the_packaging(self):
        head = NOT_DEP5.split("Copyright Notices")[0]
        for text in (head + "  Copyright (C) 1989, 1991 Free Software Foundation, Inc.\n",
                     head + "The Debian packaging is:\n\n    Copyright (C) 2010 A Maintainer\n"):
            with tempfile.TemporaryDirectory() as tmp:
                _, _, err = self.render(tmp, demo_credited({"debian_file": True}), with_debian_copyright(text))
                self.assertIn("demo.1: copyright.debian_file: debian/copyright has no copyright line for the package itself",
                              err or "")

    @needs_tools
    def test_page_that_names_nobody(self):
        # a page with no copyright or author line in its header, no AUTHORS section and a Debian
        # file that names no holder: no option credits anyone, so the build stops
        text = NOT_DEP5.split("Copyright Notices")[0]
        def edit(git):
            with_debian_copyright(text)(git)
            page = os.path.join(os.path.dirname(git), "x", "demo-tools", "usr/share/man/man1/demo.1.gz")
            roff = gzip.open(page).read().decode().replace(".\\\" Copyright (c) 2026 Christopher Snow\n", "")
            with gzip.GzipFile(page, "wb", mtime=0) as g:
                g.write(roff.encode())
        for cp, want in (({"header": True}, "no copyright line in the page's header"),
                         ({"debian_file": True}, "debian/copyright has no copyright line"),
                         ({"debian_stanza": "*"}, "debian/copyright is not machine-readable (DEP-5)"),
                         ({}, "the notice must name the copyright holders or authors")):
            with tempfile.TemporaryDirectory() as tmp:
                _, _, err = self.render(tmp, demo_credited(cp), edit)
                self.assertIn(want, err or "", cp)

    @needs_tools
    def test_debian_file_when_the_file_is_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err = self.render(tmp, demo_credited({"debian_file": True}))
            self.assertIn("debian/copyright is machine-readable (DEP-5): show the stanza", err)

    @needs_tools
    def test_debian_stanza_when_the_file_is_not_machine_readable(self):
        # before, the stanza was None and the notice named nobody, with no error
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err = self.render(tmp, demo_credited({"debian_stanza": "*"}), with_debian_copyright(NOT_DEP5))
            self.assertIn("demo-tools: debian/copyright is not machine-readable (DEP-5), so it has no 'Files: *' stanza", err)

    def test_stanza_and_file_together(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err = self.render(tmp, demo_credited({"debian_file": True, "debian_stanza": "*"}))
            self.assertIn("copyright.debian_stanza and copyright.debian_file both name", err)

    def test_debian_file_on_a_git_page(self):
        pages = copy.deepcopy(PAGES)
        pages["pages"][4]["copyright"]["debian_file"] = True
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err = self.render(tmp, pages)
            self.assertIn("proj-sample.c: copyright.debian_file is Debian's copyright file: a page from Git has none", err)

    @needs_tools
    def test_check_debian_stanza(self):
        # the copyright lines in a notice must be the stanza's, and the file must be DEP-5
        with tempfile.TemporaryDirectory() as tmp:
            m, o = render_set(tmp)
            path = os.path.join(o, "pages", "demo.1.html")
            page = open(path).read()
            self.assertIn('<pre class="notice-copyright">2026 Christopher Snow</pre>', page)
            open(path, "w").write(page.replace('<pre class="notice-copyright">2026 Christopher Snow</pre>',
                                               '<pre class="notice-copyright">2026 Someone Else</pre>'))
            self.assertIn("demo.1: the copyright lines in its notice are not those of the 'Files: *' stanza of "
                          "Debian's copyright file (LC-5)", check.check(o, m)[0])
            open(path, "w").write(page)
            open(os.path.join(o, "licences", "debian", "demo-tools_1.0-1.copyright.txt"), "w").write(NOT_DEP5)
            self.assertIn("demo.1: copyright.debian_stanza, but Debian's copyright file for demo-tools is not "
                          "machine-readable (DEP-5): use copyright.debian_file (LC-5)", check.check(o, m)[0])


class BuildScript(unittest.TestCase):
    def test_verify_removes_its_folder(self):
        # re-review N6: build.sh --verify leaves no temporary folder, however it ends
        with tempfile.TemporaryDirectory() as tmp:
            fake, tmpdir, course = (os.path.join(tmp, d) for d in ("bin", "tmp", "course"))
            for d in (fake, tmpdir, course):
                os.makedirs(d)
            with open(os.path.join(fake, "docker"), "w") as f:
                f.write("#!/bin/sh\nexit 1\n")
            os.chmod(os.path.join(fake, "docker"), 0o755)
            with open(os.path.join(course, "pages.json"), "w") as f:
                f.write("{}")
            env = dict(os.environ, PATH=fake + os.pathsep + os.environ["PATH"], TMPDIR=tmpdir)
            r = subprocess.run(["sh", os.path.join(TOOL, "build.sh"), course, "--verify"], env=env,
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("Docker is not running", r.stderr)
            self.assertEqual(os.listdir(tmpdir), [])


class FetchPinned(unittest.TestCase):
    """fetch_pinned.py, which stage.sh runs when apt's index no longer lists a pinned version.
    The network is a dict of URL to bytes; any other URL is a 404."""
    DEB = b"the pinned deb"
    PIN = hashlib.sha256(DEB).hexdigest()
    NAME = "bpftool_7.1.0+6.1.195-1_i386.deb"
    POOL = "https://deb.debian.org/debian-security/pool/updates/main/l/linux/" + NAME.replace("+", "%2B")
    SHOW = "Package: bpftool\nSource: linux (6.1.196-1)\nVersion: 7.1.0+6.1.196-1\n" \
           "Filename: pool/updates/main/l/linux/bpftool_7.1.0+6.1.196-1_i386.deb\n"

    def run_fetch(self, web, *args, show=SHOW):
        got = []

        def get(url):
            got.append(url)
            if isinstance(web.get(url), Exception):
                raise web[url]
            return web.get(url)
        with tempfile.TemporaryDirectory() as tmp, \
                unittest.mock.patch.object(fetch_pinned, "get", get), \
                unittest.mock.patch.object(fetch_pinned, "apt_cache", lambda *a: show), \
                unittest.mock.patch.object(fetch_pinned, "architectures", lambda: ["i386", "all"]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            try:
                fetch_pinned.main([*args, tmp])
                code = 0
            except SystemExit as e:
                code = e.code
            files = {}
            for name in os.listdir(tmp):
                with open(os.path.join(tmp, name), "rb") as f:
                    files[name] = f.read()
        return code, files, err.getvalue(), got

    def snapshot(self, body, size=None, name=NAME):
        h = hashlib.sha1(body).hexdigest()
        api = ("https://snapshot.debian.org/mr/binary/bpftool/7.1.0%2B6.1.195-1/binfiles?fileinfo=1")
        listing = {"result": [{"architecture": "i386", "hash": h}],
                   "fileinfo": {h: [{"name": name, "size": len(body) if size is None else size}]}}
        return {api: json.dumps(listing).encode(), f"https://snapshot.debian.org/file/{h}": body}

    def test_stage_sh_asks_apt_first(self):
        # The index hit: apt finds the version, and fetch_pinned.py does not run. Each apt line has the fallback.
        with open(os.path.join(TOOL, "stage.sh")) as f:
            stage = f.read()
        lines = [ln.strip() for ln in stage.splitlines() if re.search(r"apt-get (download|source)", ln)]
        self.assertEqual(len(lines), 4)
        self.assertTrue(all("|| pinned " in ln and '"$p" "$v" "$s"' in ln for ln in lines), lines)
        func = next(ln for ln in stage.splitlines() if ln.startswith("pinned() {"))
        with tempfile.TemporaryDirectory() as tmp:
            calls = os.path.join(tmp, "calls")
            for name, code in (("apt-get", "exit ${APT_STATUS}"), ("python3", 'echo "$@" >> ' + calls)):
                with open(os.path.join(tmp, name), "w") as f:
                    f.write(f"#!/bin/sh\n{code}\n")
                os.chmod(os.path.join(tmp, name), 0o755)
            line = lines[1].split("; ", 1)[0] if lines[1].startswith("(") else lines[1]
            script = f'T=/t; p=bpftool; v=1; s=abc\n{func}\n{line}\n'
            for status, want in (("0", ""), ("100", "/t/fetch_pinned.py deb bpftool 1 abc\n")):
                if os.path.exists(calls):
                    os.remove(calls)
                env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], APT_STATUS=status)
                r = subprocess.run(["sh", "-eu", "-c", script], env=env, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                called = ""
                if os.path.exists(calls):
                    with open(calls) as f:
                        called = f.read()
                self.assertEqual(called, want)

    def test_pool(self):
        code, files, _, got = self.run_fetch({self.POOL: self.DEB}, "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
        self.assertEqual(code, 0)
        self.assertEqual(files, {self.NAME: self.DEB})
        self.assertNotIn("snapshot", " ".join(got))

    def test_pool_after_an_error(self):
        # A failure at one place (here TLS, at the main archive's folder) does not end the search.
        main = self.POOL.replace("debian-security/pool/updates", "debian/pool/updates")
        web = {main: urllib.error.URLError("certificate verify failed"), self.POOL: self.DEB}
        code, files, _, got = self.run_fetch(web, "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
        self.assertEqual((code, files), (0, {self.NAME: self.DEB}))
        self.assertIn(main, got)

    def test_pool_folder_from_the_source_name(self):
        # apt-cache knows nothing of the package: the folder comes from its name.
        url = "https://deb.debian.org/debian/pool/main/m/mandoc/mandoc_1.14.6-1%2Bb1_i386.deb"
        code, files, _, _ = self.run_fetch({url: self.DEB}, "deb", "mandoc", "1.14.6-1+b1", self.PIN, show="")
        self.assertEqual((code, list(files)), (0, ["mandoc_1.14.6-1+b1_i386.deb"]))

    def test_snapshot(self):
        code, files, _, _ = self.run_fetch(self.snapshot(self.DEB), "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
        self.assertEqual(code, 0)
        self.assertEqual(files, {self.NAME: self.DEB})

    def test_wrong_digest(self):
        web = {self.POOL: b"other bytes", **self.snapshot(b"other bytes")}
        code, files, err, _ = self.run_fetch(web, "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
        self.assertEqual(code, 1)
        self.assertEqual(files, {})
        self.assertIn("not the pinned", err)
        self.assertIn(f"no place has the pinned bpftool 7.1.0+6.1.195-1 ({self.PIN})", err)

    def test_snapshot_size(self):
        code, files, err, _ = self.run_fetch(self.snapshot(self.DEB, size=1), "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
        self.assertEqual((code, files), (1, {}))
        self.assertIn("not the 1 it lists", err)

    def test_snapshot_sha1(self):
        # A file whose SHA-1 is not the one that snapshot lists for it is not used, whatever else it matches.
        web = self.snapshot(self.DEB)
        h = hashlib.sha1(self.DEB).hexdigest()
        other = "0" * 40
        web = {k.replace(h, other) if k.endswith(h) else k: v for k, v in web.items()}
        web = {k: (v.replace(h.encode(), other.encode()) if "mr/binary" in k else v) for k, v in web.items()}
        code, files, err, _ = self.run_fetch(web, "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
        self.assertEqual((code, files), (1, {}))
        self.assertIn(f"does not have the SHA-1 {other}", err)

    def test_snapshot_listing_that_is_not_one(self):
        api = "https://snapshot.debian.org/mr/binary/bpftool/7.1.0%2B6.1.195-1/binfiles?fileinfo=1"
        for body in (b"[]", b"not json", b'{"result": ["x"], "fileinfo": []}'):
            code, files, err, _ = self.run_fetch({api: body}, "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
            self.assertEqual((code, files), (1, {}), body)
            self.assertIn("no place has the pinned bpftool", err)

    def test_redirects_only_to_https(self):
        handler = fetch_pinned.HttpsOnly()
        req = urllib.request.Request("https://deb.debian.org/debian/pool/main/x/x/x.deb")
        with self.assertRaises(urllib.error.URLError):
            handler.redirect_request(req, None, 302, "Found", {}, "http://deb.debian.org/debian/pool/main/x/x/x.deb")
        self.assertEqual(handler.redirect_request(req, None, 302, "Found", {}, "https://other.example/x.deb").full_url,
                         "https://other.example/x.deb")

    def test_nothing_found(self):
        code, files, err, got = self.run_fetch({}, "deb", "bpftool", "7.1.0+6.1.195-1", self.PIN)
        self.assertEqual((code, files), (1, {}))
        self.assertIn("no place has the pinned bpftool", err)
        self.assertTrue(any("debian-security" in u for u in got) and any("snapshot" in u for u in got))

    def test_needs_a_pin(self):
        for args in (["deb", "bpftool", "7.1.0+6.1.195-1"], ["deb", "bpftool", "7.1.0+6.1.195-1", "x" * 64],
                     ["deb", "../x", "1", self.PIN], ["any", "bpftool", "1", self.PIN]):
            code, files, _, got = self.run_fetch({}, *args)
            self.assertEqual((code, files, got), (1, {}, []), args)

    def dsc_web(self, names):
        """A .dsc that lists names (each file's bytes are its name), on the pool, with its files."""
        rows = "".join(f" {hashlib.sha256(n.encode()).hexdigest()} {len(n)} {n}\n" for n in names)
        dsc = f"Format: 3.0 (quilt)\nSource: linux\nChecksums-Sha256:\n{rows}".encode()
        base = "https://deb.debian.org/debian-security/pool/updates/main/l/linux/"
        web = {base + "linux_6.1.195-1.dsc": dsc, **{base + n: n.encode() for n in names if "/" not in n}}
        return web, hashlib.sha256(dsc).hexdigest()

    def test_source_unsafe_name(self):
        # A .dsc that lists a path, or a name that starts with a dot, writes nothing.
        for bad in ("../evil.tar.xz", ".hidden.tar.xz", "sub/dir.tar.xz"):
            web, pin = self.dsc_web(["linux_6.1.195.orig.tar.xz", bad])
            code, files, err, got = self.run_fetch(web, "src", "linux", "6.1.195-1", pin, show="")
            self.assertEqual((code, files), (1, {}), bad)
            self.assertIn("no usable Checksums-Sha256 field", err)
            self.assertFalse(any(bad in u for u in got), bad)

    def test_source_from_snapshot(self):
        names = ["linux_6.1.195.orig.tar.xz", "linux_6.1.195-1.debian.tar.xz"]
        pool, pin = self.dsc_web(names)
        listing, web = {"result": [], "fileinfo": {}}, {}
        for url, body in pool.items():
            h = hashlib.sha1(body).hexdigest()
            listing["result"].append({"hash": h})
            listing["fileinfo"][h] = [{"name": url.rsplit("/", 1)[1], "size": len(body)}]
            web[f"https://snapshot.debian.org/file/{h}"] = body
        web["https://snapshot.debian.org/mr/package/linux/6.1.195-1/srcfiles?fileinfo=1"] = json.dumps(listing).encode()
        code, files, _, got = self.run_fetch(web, "src", "linux", "6.1.195-1", pin, show="")
        self.assertEqual(code, 0)
        self.assertEqual(sorted(files), sorted(["linux_6.1.195-1.dsc", *names]))
        self.assertTrue(all(files[n] == n.encode() for n in names))
        self.assertTrue(any(u.startswith("https://deb.debian.org/") for u in got))   # the pool was tried first

    def test_source(self):
        orig, debian = b"orig", b"debian"
        dsc = ("Format: 3.0 (quilt)\nSource: linux\nChecksums-Sha256:\n"
               f" {hashlib.sha256(orig).hexdigest()} 4 linux_6.1.195.orig.tar.xz\n"
               f" {hashlib.sha256(debian).hexdigest()} 6 linux_6.1.195-1.debian.tar.xz\n").encode()
        base = "https://deb.debian.org/debian-security/pool/updates/main/l/linux/"
        web = {base + "linux_6.1.195-1.dsc": dsc, base + "linux_6.1.195.orig.tar.xz": orig,
               base + "linux_6.1.195-1.debian.tar.xz": debian}
        pin = hashlib.sha256(dsc).hexdigest()
        code, files, _, _ = self.run_fetch(web, "src", "linux", "6.1.195-1", pin, show="")
        self.assertEqual(code, 0)
        self.assertEqual(sorted(files), ["linux_6.1.195-1.debian.tar.xz", "linux_6.1.195-1.dsc", "linux_6.1.195.orig.tar.xz"])
        # A file that differs from what the .dsc lists stops it, and the .dsc is not written.
        code, files, err, _ = self.run_fetch({**web, base + "linux_6.1.195.orig.tar.xz": b"changed"},
                                             "src", "linux", "6.1.195-1", pin, show="")
        self.assertEqual(code, 1)
        self.assertNotIn("linux_6.1.195-1.dsc", files)
        self.assertIn("with the SHA-256 its .dsc lists", err)


class DocstringSources(unittest.TestCase):
    """Where a docstring's text is looked up (review finding 2)."""

    def test_c_literals_and_templates(self):
        c = render.DocstringSource('static char doc[] = "sc.__array__(dtype) return 0-dim array from "\n'
                                   '    "scalar with specified dtype";\n'
                                   'PyDoc_STRVAR(x, "First line.\\nSecond line, long enough.");\n', "scalars.c.src")
        self.assertTrue(c.has("sc.__array__(dtype) return 0-dim array from scalar with specified dtype"))
        self.assertTrue(c.has("Second line, long enough."))
        self.assertFalse(c.has("Helper for pickle."))
        py = render.DocstringSource('T = """\n    Scalar {} identical to the corresponding array attribute.\n"""\n'
                                    'U = "Alias on this platform (%s %s)."\nV = "{}"\n', "_docs.py")
        self.assertTrue(py.has("Scalar attribute identical to the corresponding array attribute."))
        self.assertTrue(py.has("Alias on this platform (Linux x86_64)."))
        self.assertFalse(py.has("Scalar attribute differs from the corresponding array attribute."))
        # a template line with almost no text of its own matches nothing
        self.assertFalse(py.has("any text at all"))
        # nor does one whose placeholder would fill most of the line
        loose = render.DocstringSource('X = "Return {}."\n', "_docs.py")
        self.assertFalse(loose.has("Return a greeting assembled from text that lives somewhere else entirely."))


class CheckFailures(unittest.TestCase):
    """Each change to a good set makes check.py fail with the rule it breaks."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.m, cls.o = render_set(cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def broken(self, change):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        o = os.path.join(d, "o")
        shutil.copytree(self.o, o, ignore=shutil.ignore_patterns("work"))
        m = os.path.join(d, "m")
        shutil.copytree(self.m, m)
        change(o, m)
        errors, _, _, _ = check.check(o, m)
        return "\n".join(errors)

    def edit(self, path, old, new):
        s = open(path, encoding="utf-8").read()
        self.assertIn(old, s)
        open(path, "w", encoding="utf-8").write(s.replace(old, new, 1))

    def test_no_notice(self):
        def change(o, m):
            p = os.path.join(o, "pages", "demo.1.html")
            s = open(p).read()
            open(p, "w").write(re.sub(r"<footer.*</footer>\n", "", s, flags=re.S))
        self.assertIn("demo.1: no licence notice block", self.broken(change))

    def test_no_dated_note(self):
        self.assertIn("book-basics: notice block has no dated modification notice", self.broken(
            lambda o, m: self.edit(os.path.join(o, "pages", "book-basics.html"), "on 2026-12-28:", "today:")))

    def test_licence_text_missing(self):
        out = self.broken(lambda o, m: os.remove(os.path.join(o, "licences", "CC-BY-4.0.txt")))
        self.assertIn("book-basics: licence text ../licences/CC-BY-4.0.txt missing or empty", out)

    def test_debian_copyright_missing(self):
        out = self.broken(lambda o, m: os.remove(os.path.join(o, "licences", "debian", "demo-tools_1.0-1.copyright.txt")))
        self.assertIn("demo.1: Debian copyright file for demo-tools missing or empty", out)

    def test_source_missing(self):
        out = self.broken(lambda o, m: os.remove(os.path.join(o, "source", "proj-cccccccccccc", "kernel", "sample.c")))
        self.assertIn("proj-sample.c: source file ../source/proj-cccccccccccc/kernel/sample.c missing", out)

    def test_source_changed(self):
        out = self.broken(lambda o, m: self.edit(
            os.path.join(o, "source", "book-bbbbbbbbbbbb", "src", "chapter.adoc"), "Basics", "Basic"))
        self.assertIn("src/chapter.adoc: differs from the SHA-256 in packages.lock", out)

    def test_code_changed(self):
        out = self.broken(lambda o, m: self.edit(os.path.join(o, "pages", "proj-sample.c.html"), "++counter", "counter++"))
        self.assertIn("proj-sample.c: the code shown is not exactly", out)

    def test_inline_licence_changed(self):
        out = self.broken(lambda o, m: self.edit(os.path.join(o, "pages", "proj-sample.c.html"),
                                                 "Permission is hereby granted", "Permission is granted"))
        self.assertIn("proj-sample.c: the licence is not reproduced verbatim", out)

    def test_not_in_lists(self):
        def change(o, m):
            self.edit(os.path.join(o, "LICENCES.md"), "pages/proj-sample.c.html", "pages/x.html")
            self.edit(os.path.join(o, "NOTICE.md"), "| kernel/sample.c |", "| x |")
        out = self.broken(change)
        self.assertIn("proj-sample.c: not listed in LICENCES.md", out)
        self.assertIn("proj-sample.c: not listed in NOTICE.md", out)

    def test_gfdl_without_approval(self):
        # a GFDL page in a built set fails the check unless pages.json records the owner's approval
        def change(o, m):
            path = os.path.join(o, "index.json")
            index = json.load(open(path))
            next(p for p in index["pages"] if p["id"] == "book-basics")["licence"] = "GFDL-1.3-or-later"
            json.dump(index, open(path, "w"))
        out = self.broken(change)
        self.assertIn("book-basics: GFDL-1.3-or-later without licence.gfdl_approved in pages.json", out)

    def gfdl_set(self, approval=None, marker=False):
        def change(o, m):
            path = os.path.join(o, "index.json")
            index = json.load(open(path))
            page = next(p for p in index["pages"] if p["id"] == "book-basics")
            if marker:
                with open(os.path.join(o, page["source_files"][0]), "a", encoding="utf-8") as f:
                    f.write("\nPermission is granted under the GNU Free Documentation License.\n")
            else:
                page["licence"] = "GFDL-1.3-or-later"
            json.dump(index, open(path, "w"))
            if approval is not None:
                conf_path = os.path.join(m, "pages.json")
                conf = json.load(open(conf_path))
                next(p for p in conf["pages"] if p.get("id") == "book-basics")["licence"]["gfdl_approved"] = approval
                json.dump(conf, open(conf_path, "w"))
        return self.broken(change)

    def test_gfdl_approval_needs_who_when_and_where(self):
        # LC-11: true, "x" or a partial record is not the owner's recorded approval
        for bad in (True, "x", {}, {"by": "the owner", "date": "2026-12-28"},
                    {"by": "x", "date": "2026-12-28", "kept": "notes/gfdl.md for this page"},
                    {"by": "the owner", "date": "28/12/2026", "kept": "notes/gfdl.md for this page"},
                    {"by": "the owner", "date": "2026-12-28", "kept": "x"}):
            with self.subTest(approval=bad):
                self.assertIn("book-basics: licence.gfdl_approved", self.gfdl_set(bad))
        good = {"by": "the owner", "date": "2026-12-28", "kept": "notes/gfdl.md, which lists its invariant sections"}
        self.assertNotIn("gfdl_approved", self.gfdl_set(good))

    def test_gfdl_marker_in_committed_source(self):
        # LC-11: the check finds the GFDL in a committed source, not only in the index's licence
        out = self.gfdl_set(marker=True)
        self.assertIn('book-basics: source/book-bbbbbbbbbbbb/src/chapter.adoc mentions "GNU Free Documentation License" '
                      "(the GFDL), and there is no licence.gfdl_approved in pages.json", out)

    def psf_set(self, edit_page=None, edit_conf=None):
        def change(o, m):
            path = os.path.join(o, "index.json")
            index = json.load(open(path))
            next(p for p in index["pages"] if p["id"] == "proj-sample.c")["licence"] = "PSF-2.0"
            json.dump(index, open(path, "w"))
            if edit_page:
                page = os.path.join(o, "pages", "proj-sample.c.html")
                text = open(page, encoding="utf-8").read()
                open(page, "w", encoding="utf-8").write(edit_page(text))
            if edit_conf:
                conf_path = os.path.join(m, "pages.json")
                conf = json.load(open(conf_path))
                edit_conf(next(p for p in conf["pages"] if p.get("id") == "proj-sample.c"))
                json.dump(conf, open(conf_path, "w"))
        return self.broken(change)

    def test_psf_without_copyright_line(self):
        # LC-13: the fixture's only "Copyright" is inside its inline licence text, which does not count
        out = self.psf_set()
        self.assertIn("proj-sample.c: PSF-2.0 asks that its copyright notice be kept, and the notice block has none "
                      "outside the licence text", out)
        # with a copyright line in the notice itself, the check passes it
        out = self.psf_set(lambda t: t.replace('<pre class="notice-licence">',
                                               '<p>Copyright 2001 Python Software Foundation.</p><pre class="notice-licence">', 1))
        self.assertNotIn("PSF-2.0 asks", out)

    def test_psf_licence_inline_without_the_flag(self):
        # LC-13: a PSF-2.0 page needs its licence verbatim even when pages.json does not ask for it
        out = self.psf_set(lambda t: re.sub(r'<pre class="notice-licence">.*?</pre>', "", t, flags=re.S),
                           lambda p: p.setdefault("copyright", {}).update(inline_licence=False))
        self.assertIn("proj-sample.c: the licence is not reproduced verbatim", out)

    def reconverted(self, change):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        o, m = os.path.join(d, "o"), os.path.join(d, "m")
        shutil.copytree(self.o, o, ignore=shutil.ignore_patterns("work"))
        shutil.copytree(self.m, m)
        change(o, m)
        return "\n".join(check.check(o, m, reconvert=True)[0])

    def test_header_not_verbatim(self):
        out = self.broken(lambda o, m: self.edit(os.path.join(o, "pages", "other.7.html"), "FIXTURE_ONE_PARA",
                                                 "FIXTURE_ONE_PARAGRAPH"))
        self.assertIn("other.7: the header in the notice is not the committed page's header, verbatim", out)

    def test_edited_debian_source(self):
        # review finding 6: a committed Debian source changed after the build
        def change(o, m):
            src = os.path.join(o, self.demo_source())
            with open(src, "a") as f:
                f.write(".\\\" a line added after the build\n")
        out = self.reconverted(change)
        self.assertIn(self.demo_source() + ": its SHA-256 is not the one in checksums.json", out)

    def demo_source(self):
        index = json.load(open(os.path.join(self.o, "index.json")))
        return next(p for p in index["pages"] if p["id"] == "demo.1")["source_files"][0]

    def test_checksums_missing(self):
        out = self.reconverted(lambda o, m: os.remove(os.path.join(o, "checksums.json")))
        self.assertIn("checksums.json is missing", out)

    def test_course_inputs_required(self):
        # review finding 15: without the course's inputs, check.py fails rather than skipping
        for name in ("pages.json", "packages.lock"):
            with self.subTest(name=name):
                out = self.broken(lambda o, m: os.remove(os.path.join(m, name)))
                self.assertIn(f"no {name} in ", out)

    def test_reordered_man_text(self):
        # review finding 4: the same characters in another order are not the same text
        out = self.reconverted(lambda o, m: self.edit(os.path.join(o, "pages", "demo.1.html"), "Written", "nettirW"))
        self.assertIn("demo.1: the page's text is not what mandoc makes of", out)

    def test_left_out_shipped(self):
        def change(o, m):
            cfg = json.load(open(os.path.join(m, "pages.json")))
            cfg["left_out"].append({"name": "demo(1)", "reason": "Licence unclear: under review."})
            json.dump(cfg, open(os.path.join(m, "pages.json"), "w"))
            self.edit(os.path.join(o, "LICENCES.md"), "| secret(1) |",
                      "| demo(1) | Licence unclear: under review. |\n| secret(1) |")
        self.assertIn("left out demo(1): but it is in the set (demo.1)", self.broken(change))

    def test_left_out_not_listed(self):
        out = self.broken(lambda o, m: self.edit(os.path.join(o, "LICENCES.md"), "| secret(1) |", "| other |"))
        self.assertIn("left out secret(1): not listed with its reason in LICENCES.md", out)

    def test_document_attribution(self):
        def change(o, m):
            self.edit(os.path.join(o, "pages", "book-basics.html"), "<cite>", "<i>")
            self.edit(os.path.join(o, "pages", "book-basics.html"), "Taken: ", "From: ")
            self.edit(os.path.join(o, "pages", "book-basics.html"), "Disclaimer of Warranties", "warranties")
        out = self.broken(change)
        self.assertIn("book-basics: notice block does not name the work", out)
        self.assertIn("book-basics: notice block does not say what was taken", out)
        self.assertIn("book-basics: notice block does not refer to the disclaimer", out)

    def test_markup_the_regex_missed(self):
        # review finding 10: markup that a browser reads as refused, written so that a regular
        # expression misses it
        for markup, what in (('<p/style="color:red">x</p>', "a style attribute"),
                             ("<img/onerror=alert(1) src=x>", "an event handler attribute"),
                             ("<a href=javascript:alert(1)>x</a>", "a javascript:, vbscript: or data:text/html address"),
                             ('<a href="java&#115;cript:alert(1)">x</a>',
                              "a javascript:, vbscript: or data:text/html address")):
            with self.subTest(markup=markup):
                self.assertEqual(render.unsafe_markup(markup), what)
                out = self.broken(lambda o, m: self.edit(os.path.join(o, "pages", "demo.1.html"), "</h2>",
                                                         "</h2>" + markup))
                self.assertIn(f"demo.1: {what}", out)
                with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                    render.remove_refused("<p>a</p>" + markup, "demo.1", [])
                self.assertIn("in a form the tool does not remove", err.getvalue())

    def test_what_the_reader_refuses(self):
        # the list the shared reader refuses (platform/shell/src/manual-reader.mjs, readFragment)
        cases = {"<script>x</script>": "a <script> element",
                 "<svg><style>text{}</style><text>t</text></svg>": "a <style> element",
                 '<link rel="stylesheet" href="x.css">': "a <link> element", '<meta charset="utf-8">': "a <meta> element",
                 '<base href="/">': "a <base> element", '<iframe src="x.html"></iframe>': "an <iframe> element",
                 "<frameset></frameset>": "a <frameset> element", '<object data="x"></object>': "an <object> element",
                 '<embed src="x">': "an <embed> element", "<applet></applet>": "an <applet> element",
                 "<noscript>t</noscript>": "a <noscript> element", "<template>t</template>": "a <template> element",
                 '<svg><animate attributeName="x"/></svg>': "an <animate> element",
                 '<svg><set attributeName="x" to="1"/></svg>': "a <set> element",
                 '<p style="color:red">t</p>': "a style attribute", '<p onclick="x()">t</p>': "an event handler attribute",
                 '<a href="javascript:x()">t</a>': "a javascript:, vbscript: or data:text/html address",
                 '<a href=" JavaScript:x()">t</a>': "a javascript:, vbscript: or data:text/html address"}
        for markup, why in cases.items():
            with self.subTest(markup=markup):
                out = self.broken(lambda o, m: self.edit(os.path.join(o, "pages", "other.7.html"), "</h1>", "</h1>" + markup))
                self.assertIn(f"other.7: {why}, which the manual reader refuses or removes", out)
        # elements with similar names are not refused
        out = self.broken(lambda o, m: self.edit(os.path.join(o, "pages", "other.7.html"), "</h1>",
                                                 "</h1><settings></settings><section></section>"))
        self.assertNotIn("reader refuses", out)

    def test_removal_by_the_converter(self):
        notes = []
        frag = render.remove_refused('<p>a</p><svg><style>text{fill:red}</style><text>bit</text>'
                                     '<animate attributeName="x"/><set to="1"/></svg>'
                                     '<a href="javascript:x()" onclick="y()">link</a><meta charset="utf-8">', "t", notes)
        self.assertEqual(frag, "<p>a</p><svg><text>bit</text></svg><a>link</a>")
        self.assertIsNone(render.unsafe_markup(frag))
        self.assertEqual(notes, ["removed what the reader does not allow, which holds no text: 1 <animate>, "
                                 "1 event handler attribute, 1 <meta>, 1 script address, 1 <set>, 1 <style>"])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            render.remove_refused('<iframe src="x"></iframe>', "t", [])

    def test_broken_link(self):
        out = self.broken(lambda o, m: self.edit(os.path.join(o, "pages", "demo.1.html"), 'href="other.7.html"', 'href="gone.7.html"'))
        self.assertIn("demo.1: link gone.7.html is not a page in the set", out)


@needs_tools
class RenderStops(unittest.TestCase):
    """render.py stops, and ships nothing, when a licence rule cannot be met."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def pages(self, change):
        p = copy.deepcopy(PAGES)
        change(p)
        return p

    def page(self, p, pid):
        return next(x for x in p["pages"] if x.get("id") == pid)

    def test_docutils_reads_no_files_and_reports_nothing(self):
        # review finding 11: no file insertion, no raw content, and a system message stops the build
        for rst, what in ((".. include:: /etc/hostname\n", '"include" directive disabled'),
                          ('.. raw:: html\n   :url: https://example.org/\n', '"raw" directive disabled'),
                          ("A `broken link_\n", "docutils reported a problem")):
            def edit(git, rst=rst):
                path = os.path.join(os.path.dirname(git), "src", "demo-docs", "doc", "settings.rst")
                with open(path, "a") as f:
                    f.write("\n" + rst)
            with self.subTest(rst=rst), tempfile.TemporaryDirectory() as tmp:
                out = render_fails(tmp, PAGES, edit=edit)
                self.assertIn("settings: docutils reported a problem, which would go into the page", out)
                self.assertIn(what, out)

    def test_symlink_out_of_the_repository(self):
        # review finding 12: a symbolic link in a pinned repository cannot bring in a file from
        # outside it
        def edit(git):
            outside = os.path.join(os.path.dirname(git), "outside.adoc")
            with open(outside, "w") as f:
                f.write("TEXT FROM OUTSIDE THE REPOSITORY\n")
            os.symlink(outside, os.path.join(git, "book", "src", "leak.adoc"))
            with open(os.path.join(git, "book", "src", "chapter.adoc"), "a") as f:
                f.write("\ninclude::leak.adoc[]\n")
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, PAGES, edit=edit)
        self.assertIn("include outside the repository: leak.adoc", out)
        self.assertNotIn("TEXT FROM OUTSIDE", out)

        def edit_page(git):
            outside = os.path.join(os.path.dirname(git), "outside.c")
            with open(outside, "w") as f:
                f.write("int outside;\n")
            os.remove(os.path.join(git, "proj", "kernel", "sample.c"))
            os.symlink(outside, os.path.join(git, "proj", "kernel", "sample.c"))
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, PAGES, edit=edit_page)
        self.assertIn("proj/kernel/sample.c is a symbolic link to a file outside the repository", out)

    def test_paths_and_urls_are_checked(self):
        # review finding 13: paths from pages.json and packages.lock stay inside their folders,
        # and a git URL is https://
        cases = (
            (lambda p: self.page(p, "book-basics").update(path="../../etc/passwd"), "book-basics: path"),
            (lambda p: self.page(p, "proj-sample.c")["licence"].update(file="/tmp/x.txt"), "proj-sample.c: licence.file"),
            (lambda p: p["pages"][0]["upstream"].append("../x"), "upstream"),
            (lambda p: p.setdefault("licence_files", {}).update({"../escape.txt": "git:book:LICENSE"}),
             "licence_files ../escape.txt"),
        )
        for change, what in cases:
            with self.subTest(what=what), tempfile.TemporaryDirectory() as tmp:
                out = render_fails(tmp, self.pages(change))
                self.assertIn(what, out)
                self.assertIn("must be a relative path inside its folder, without '..'", out)
        for line, what in (("git evil " + "a" * 40 + " --upload-pack=touch", "a git line's URL must be https://"),
                           ("git evil " + "a" * 40 + " file:///etc", "a git line's URL must be https://"),
                           ("file book/../../x " + "a" * 40 + " " + "b" * 64, "must be a relative path"),
                           ("bin -x 1 " + "c" * 64, "must be a plain name")):
            with self.subTest(line=line), contextlib.redirect_stderr(io.StringIO()) as err, \
                    self.assertRaises(SystemExit):
                render.read_lock(line + "\n")
            self.assertIn(what, err.getvalue())

    def test_reproducible_inputs(self):
        # review finding 14: the image is pinned by digest, UPDATE_LOCK pins every converter, and a
        # cached source package is checked against its .dsc again
        build = open(os.path.join(TOOL, "build.sh")).read()
        self.assertRegex(build, r"IMAGE_PIN=debian:bookworm@sha256:[0-9a-f]{64}\n")
        with tempfile.TemporaryDirectory() as tmp:
            m, o = make_inputs(tmp, PAGES)
            render.init(m, o)
            self.assertEqual(render.converter_tools(render.normalise_pages()),
                             ["ruby-asciidoctor", "mandoc", "python3-docutils"])
            orig = os.path.join(tmp, "demo_1.0.orig.tar.xz")
            with open(orig, "wb") as f:
                f.write(b"the upstream tarball")
            dsc = os.path.join(tmp, "demo_1.0-1.dsc")
            with open(dsc, "w") as f:
                f.write("Format: 3.0 (quilt)\nSource: demo\nChecksums-Sha256:\n "
                        + hashlib.sha256(b"the upstream tarball").hexdigest() + " 20 demo_1.0.orig.tar.xz\n")
            render.verify_dsc(dsc)
            with open(orig, "ab") as f:
                f.write(b" changed in the cache")
            with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                render.verify_dsc(dsc)
            self.assertIn("demo_1.0.orig.tar.xz does not match its SHA-256 in the .dsc", err.getvalue())

    def test_gfdl_refused(self):
        # review finding 9: the GFDL is refused unless a page records an approval
        def gfdl(p):
            p.setdefault("licences", {})["GFDL-1.3-or-later"] = {"name": "GNU Free Documentation License v1.3"}
            self.page(p, "book-basics")["licence"].update(spdx="GFDL-1.3-or-later", file="book-LICENSE.txt")
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, self.pages(gfdl))
        self.assertIn("book-basics: GFDL-1.3-or-later: the tool does not keep the GFDL's rules", out)

    def test_gfdl_approval_record(self):
        # LC-11: the build refuses an approval that does not say who, when and where
        for bad in (True, "x", {"by": "the owner", "date": "2026-13-01", "kept": "notes/gfdl.md for it"}):
            def gfdl(p, bad=bad):
                p.setdefault("licences", {})["GFDL-1.3-or-later"] = {"name": "GNU Free Documentation License v1.3"}
                self.page(p, "book-basics")["licence"].update(spdx="GFDL-1.3-or-later", file="book-LICENSE.txt",
                                                              gfdl_approved=bad)
            with self.subTest(approval=bad), tempfile.TemporaryDirectory() as tmp:
                self.assertIn("book-basics: licence.gfdl_approved", render_fails(tmp, self.pages(gfdl)))
        self.assertIsNone(render.gfdl_approval_problem(
            {"by": "the owner", "date": "2026-12-28", "kept": "notes/gfdl.md for this page"}))

    def test_gfdl_marker_in_source(self):
        def edit(git):
            with open(os.path.join(git, "book", "src", "chapter.adoc"), "a") as f:
                f.write("\nPermission is granted under the GNU Free Documentation License, with no Invariant Sections.\n")
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, PAGES, edit=edit)
        self.assertIn('book-basics: its source mentions "GNU Free Documentation License" (the GFDL)', out)

    def test_inline_licences(self):
        def no_inline(p):
            self.page(p, "proj-sample.c")["copyright"]["inline_licence"] = False
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, self.pages(no_inline))
        self.assertIn("proj-sample.c: MIT must go with every copy: set copyright.inline_licence", out)

        def psf(p):
            page = self.page(p, "proj-sample.c")
            page["licence"]["spdx"] = "PSF-2.0"
            page["copyright"] = {"inline_licence": True}
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, self.pages(psf))
        self.assertIn("proj-sample.c: PSF-2.0 asks that its copyright notice be kept", out)

    def test_evidence_not_found(self):
        out = render_fails(self.tmp, self.pages(lambda p: p["pages"][0]["licence"]["evidence"].append(["page", "GPL"])))
        self.assertIn("demo.1: licence evidence not found", out)

    def test_no_evidence(self):
        out = render_fails(self.tmp, self.pages(lambda p: p["pages"][4]["licence"].pop("evidence")))
        self.assertIn("proj-sample.c: no licence evidence", out)

    def test_unknown_licence(self):
        out = render_fails(self.tmp, self.pages(lambda p: p["pages"][4]["licence"].update(spdx="LicenseRef-unclear")))
        self.assertIn("licence LicenseRef-unclear is not known", out)
        self.assertIn("left_out", out)

    def test_no_licence(self):
        out = render_fails(self.tmp, self.pages(lambda p: p["pages"][4].pop("licence")))
        self.assertIn("proj-sample.c: no licence", out)

    def test_left_out_and_shipped(self):
        out = render_fails(self.tmp, self.pages(lambda p: p["left_out"].append({"name": "settings", "reason": "x"})))
        self.assertIn("settings is both in the set (settings) and left out", out)

    def test_left_out_names_a_shipped_page(self):
        # a man page named as name(section) or name.section, and a Git page named by its path
        for name in ("demo(1)", "demo.1", "DEMO (1)", "demo", "man/demo.1", "usr/share/man/man1/demo.1.gz",
                     "The Fixture Book", "Fixture Book src/chapter.adoc (the chapter)",
                     "book/src/chapter.adoc"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                out = render_fails(tmp, self.pages(lambda p: p["left_out"].append({"name": name, "reason": "x"})))
                self.assertIn(f"{name} is both in the set", out)

    def test_man_page_without_copyright(self):
        # review finding 5: a man page's notice must name its copyright holders or authors
        out = render_fails(self.tmp, self.pages(
            lambda p: next(x for x in p["pages"] if x.get("name") == "other").update(copyright={})))
        self.assertIn("other.7: the notice must name the copyright holders or authors", out)

    def test_header_licence_needs_header(self):
        def change(p):
            page = next(x for x in p["pages"] if x.get("name") == "other")
            page["copyright"] = {"debian_stanza": "*"}
        out = render_fails(self.tmp, self.pages(change))
        self.assertIn("is stated in the page's header: set copyright.header", out)

    def test_left_out_without_reason(self):
        out = render_fails(self.tmp, self.pages(lambda p: p["left_out"].append({"name": "x", "reason": " "})))
        self.assertIn("every left_out entry needs a name and a reason", out)

    def test_unpinned_include(self):
        out = render_fails(self.tmp, drop_file="book/src/inc/table.adoc")
        self.assertIn("book/src/inc/table.adoc is read but has no file line", out)

    def test_changed_repository_file(self):
        m, o = make_inputs(self.tmp)
        with open(os.path.join(o, "work", "git", "proj", "kernel", "sample.c"), "a") as f:
            f.write("// added\n")
        render.init(m, o)
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            render.main()
        self.assertIn("proj/kernel/sample.c: SHA-256 differs from packages.lock", err.getvalue())

    def test_document_without_attribution(self):
        out = render_fails(self.tmp, self.pages(lambda p: p["pages"][3].pop("attribution")))
        self.assertIn("book-basics: a document needs attribution", out)

    def test_asciidoctor_not_pinned(self):
        m, o = make_inputs(self.tmp)
        lock = open(os.path.join(m, "packages.lock")).read()
        open(os.path.join(m, "packages.lock"), "w").write(re.sub(r"^tool .*\n", "", lock, flags=re.M))
        render.init(m, o)
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            render.main()
        self.assertIn("needs a pinned Asciidoctor", err.getvalue())


def sphinx_page(pid, path, title, **sphinx):
    return {"kind": "document", "converter": "sphinx", "id": pid, "repository": "pydoc", "path": path,
            "title": title, "description": title, "taken": f"the page \"{title}\", whole",
            "attribution": {"title": "Fixture Docs", "copyright": "Copyright 2026 Christopher Snow."},
            "licence": {"spdx": "BSD-2-Clause", "read_from": "LICENSE", "file": "pydoc-LICENSE.txt",
                        "evidence": [["LICENSE", "BSD 2-Clause License"]]},
            "copyright": {"inline_licence": True}, "sphinx": sphinx}


SPHINX_BUILD = {"repository": "pydoc", "docs_dir": "docs/source", "python_path": ["."],
                "packages": {"sphinx": "7.4.7"}, "must_not_install": ["numba-cuda"]}
SPHINX_PAGES = {
    "converted_on": "2026-12-28",
    "course": {"name": "Test", "url": "https://example.org/test-course"},
    "licence_files": {"pydoc-LICENSE.txt": "git:pydoc:LICENSE"},
    "sphinx_builds": {"pydoc": SPHINX_BUILD,
                      "pydoc-course": dict(SPHINX_BUILD, conf_file="sphinx/pydoc-conf.py")},
    "pages": [
        sphinx_page("pydoc-start", "docs/source/guide/start.rst", "Getting started"),
        sphinx_page("pydoc-api", "docs/source/api.rst", "API", autodoc_files=["fixpkg/__init__.py"]),
        sphinx_page("fixpkg.greet", "fixpkg/__init__.py", "fixpkg.greet", conf="pydoc-course",
                    autosummary="fixpkg.greet", template="docs/source/_templates/autosummary/base.rst",
                    autodoc_files=["fixpkg/__init__.py"], uses=["docs/source/conf.py (the course conf runs it)"]),
        sphinx_page("pydoc-platform", "docs/source/platform.rst", "Platform", autodoc_files=["fixpkg/plat.py"],
                    platform_text="the docstring of alias names the machine (fixpkg/plat.py)."),
    ],
}


def needs_sphinx(test):
    if SPHINX_PY or REQUIRE:
        return test
    return unittest.skip("Sphinx is needed (MANUALS_SPHINX_PYTHON; MANUALS_REQUIRE_TOOLS=1 fails instead)")(test)


def sphinx_variant(change):
    pages = json.loads(json.dumps(SPHINX_PAGES))
    change(pages)
    return pages


@needs_sphinx
class SphinxDocument(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["MANUALS_SPHINX_PYTHON"] = SPHINX_PY or "python3"
        render.SPHINX_RUNS.clear()
        cls.tmp = tempfile.mkdtemp()
        cls.m, cls.o = render_set(cls.tmp, SPHINX_PAGES)
        cls.index = json.load(open(os.path.join(cls.o, "index.json")))
        cls.by_id = {p["id"]: p for p in cls.index["pages"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)
        render.SPHINX_RUNS.clear()

    def setUp(self):
        render.SPHINX_RUNS.clear()

    def page(self, pid):
        return open(os.path.join(self.o, "pages", pid + ".html"), encoding="utf-8").read()

    def fails(self, pages):
        with tempfile.TemporaryDirectory() as tmp:
            return render_fails(tmp, pages)

    def test_check_passes(self):
        self.assertEqual(check.check(self.o, self.m)[0], [])

    def test_reconvert_skips_sphinx(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(check.check(self.o, self.m, reconvert=True)[0], [])
        self.assertIn("--reconvert cannot run Sphinx for pydoc-start: its text is checked against the build's digest", err.getvalue())

    def test_page(self):
        h = self.page("pydoc-start")
        self.assertNotIn("¶", h)                                   # Sphinx's own heading links are gone
        self.assertIn('href="pydoc-api.html#api"', h)              # a link to a page in the set
        self.assertNotIn("index.html", h)
        # references to pages outside the set show their titles, as upstream does, without links
        self.assertIn("Fixture Docs</span>, which is not in the set", h)
        self.assertIn("Other things</span>, also outside", h)
        self.assertIn("2 reference(s) to sections outside this set show the section", h)
        self.assertIn("as here</span>", h)
        self.assertIn("1 link(s) to pages of the manual that are not in this set", h)
        self.assertIn('src="../source/pydoc-dddddddddddd/docs/source/_static/dot.svg"', h)
        self.assertIn("An included note, from note.txt.", h)
        self.assertRegex(h, r"to HTML with Sphinx [0-9.]+ on 2026-12-28: anchors and links added; text unchanged\.")
        self.assertIn('<pre class="notice-licence">', h)
        files = self.by_id["pydoc-start"]["source_files"]
        for f in ("docs/source/guide/start.rst", "docs/source/guide/note.txt", "docs/source/_static/dot.svg",
                  "docs/source/guide/other.rst", "docs/source/index.rst"):
            self.assertIn(f"source/pydoc-dddddddddddd/{f}", files)
            self.assertTrue(os.path.exists(os.path.join(self.o, "source", "pydoc-dddddddddddd", f)), f)
        ids = [a["id"] for a in self.by_id["pydoc-start"]["anchors"]]
        self.assertEqual(ids[:2], ["getting-started", "options"])

    def test_autodoc(self):
        h = self.page("pydoc-api")
        self.assertIn("Return <em>text</em> in capitals", h)
        self.assertIn('href="pydoc-start.html#start"', h)
        self.assertIn("Other things", h)                           # a docstring's reference outside the set
        self.assertIn({"id": "fixpkg.shout", "label": "fixpkg.shout(text)", "kind": "term"},
                      self.by_id["pydoc-api"]["anchors"])
        self.assertIn("source/pydoc-dddddddddddd/fixpkg/__init__.py", self.by_id["pydoc-api"]["source_files"])
        self.assertEqual(self.by_id["pydoc-api"]["links_to"], ["pydoc-start"])

    def test_autosummary_with_course_conf(self):
        h = self.page("fixpkg.greet")
        self.assertIn("Return a greeting for", h)
        self.assertIn("Converted from the original Python docstrings (through Sphinx&#x27;s autosummary)", h)
        conf = sha(os.path.join(FIX, "course-conf.py"))
        self.assertIn(f"built with the course&#x27;s Sphinx configuration sphinx/pydoc-conf.py (SHA-256 {conf})", h)
        files = self.by_id["fixpkg.greet"]["source_files"]
        for f in ("fixpkg/__init__.py", "docs/source/_templates/autosummary/base.rst", "docs/source/conf.py"):
            self.assertIn(f"source/pydoc-dddddddddddd/{f}", files)

    def test_platform_text(self):
        h = self.page("pydoc-platform")
        machine = f"{platform.system()} {platform.machine()}"
        self.assertIn(f"Alias on this platform ({machine})", h)
        self.assertIn(f"this page was built on {machine}", h)

    def test_platform_text_must_be_described(self):
        def change(p):
            del p["pages"][3]["sphinx"]["platform_text"]
        self.assertIn("describe that text in sphinx.platform_text", self.fails(sphinx_variant(change)))

    def test_undeclared_docstring_file(self):
        def change(p):
            p["pages"][1]["sphinx"]["autodoc_files"] = []
        self.assertIn("add it to sphinx.autodoc_files", self.fails(sphinx_variant(change)))

    def test_forbidden_package(self):
        def change(p):
            p["sphinx_builds"]["pydoc"]["must_not_install"] = ["sphinx"]
        self.assertIn("must_not_install", self.fails(sphinx_variant(change)))

    def test_no_intersphinx(self):
        # review finding 1: a reference that only another project's inventory resolves must not
        # take that inventory's title and link (they are not pinned)
        def edit(git):
            src = os.path.join(git, "pydoc", "docs", "source")
            with open(os.path.join(src, "conf.py"), "a") as f:
                f.write('extensions.append("sphinx.ext.intersphinx")\n'
                        'intersphinx_mapping = {"ext": ("https://third-party.example/docs", "ext.inv")}\n')
            body = b"ext-label std:label -1 page.html#ext-label Third Party Section Title From Inventory\n"
            with open(os.path.join(src, "ext.inv"), "wb") as f:
                f.write(b"# Sphinx inventory version 2\n# Project: Ext\n# Version: 1\n"
                        b"# The remainder of this file is compressed using zlib.\n" + zlib.compress(body))
            with open(os.path.join(src, "api.rst"), "a") as f:
                f.write("\nSee also :ref:`ext-label`.\n")
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, SPHINX_PAGES, edit=edit)
        self.assertIn("undefined label: 'ext-label'", out)
        self.assertNotIn("Third Party Section Title", out)

    def test_docstring_set_from_another_file(self):
        # review finding 2: text that another file sets as an object's docstring (NumPy's
        # add_newdoc) must come from a file the page lists, which is then pinned and committed
        def edit(git):
            pkg = os.path.join(git, "pydoc", "fixpkg")
            with open(os.path.join(pkg, "__init__.py"), "a") as f:
                f.write("\n\ndef compiled_like():\n    pass\n\n\nfrom fixpkg import _docs  # noqa: E402,F401\n")
            with open(os.path.join(pkg, "_docs.py"), "w") as f:
                f.write('import fixpkg\n\nfixpkg.compiled_like.__doc__ = "TEXT SET FROM _docs.py, which no page lists."\n')
            with open(os.path.join(git, "pydoc", "docs", "source", "api.rst"), "a") as f:
                f.write("\n.. autofunction:: fixpkg.compiled_like\n")
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, SPHINX_PAGES, edit=edit)
        self.assertIn("pydoc-api: the docstring of function fixpkg.compiled_like is in none of the files the page lists "
                      "(it is defined in fixpkg/__init__.py, but its text is not there)", out)
        # listed, it is committed with the page
        pages = sphinx_variant(lambda p: p["pages"][1]["sphinx"]["autodoc_files"].append("fixpkg/_docs.py"))
        with tempfile.TemporaryDirectory() as tmp:
            render.SPHINX_RUNS.clear()
            m, o = make_inputs(tmp, pages, edit=edit)
            render.init(m, o)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                render.main()
            entry = next(e for e in json.load(open(os.path.join(o, "index.json")))["pages"] if e["id"] == "pydoc-api")
            self.assertIn("source/pydoc-dddddddddddd/fixpkg/_docs.py", entry["source_files"])
            self.assertIn("TEXT SET FROM _docs.py", open(os.path.join(o, "pages", "pydoc-api.html")).read())

    def test_sphinx_text_digest(self):
        # review finding 4: a Sphinx page edited after the build is caught without Sphinx
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        o = os.path.join(d, "o")
        shutil.copytree(self.o, o, ignore=shutil.ignore_patterns("work"))
        path = os.path.join(o, "pages", "pydoc-api.html")
        h = open(path, encoding="utf-8").read()
        open(path, "w", encoding="utf-8").write(h.replace("in capitals", "in lower case"))
        self.assertIn("pydoc-api: the page's text is not the text the build made (text_sha256 in index.json)",
                      check.check(o, self.m)[0])
        self.assertTrue(self.by_id["pydoc-api"]["text_sha256"])

    def test_conf_is_committed(self):
        # review finding 7: the configuration that ran is committed and linked with every page
        start = self.by_id["pydoc-start"]
        self.assertIn("source/pydoc-dddddddddddd/docs/source/conf.py", start["source_files"])
        greet = self.by_id["fixpkg.greet"]
        self.assertIn("source/course/sphinx/pydoc-conf.py", greet["source_files"])
        # the course's conf.py reads the project's, so that is committed too
        self.assertIn("source/pydoc-dddddddddddd/docs/source/conf.py", greet["source_files"])
        h = open(os.path.join(self.o, "pages", "fixpkg.greet.html")).read()
        self.assertIn('<a class="source" href="../source/course/sphinx/pydoc-conf.py">sphinx/pydoc-conf.py</a>', h)
        for f in greet["source_files"]:
            self.assertTrue(os.path.isfile(os.path.join(self.o, f)), f)

    def test_numba_cuda_forbidden_by_default(self):
        # review finding 8: a build that installs numba never installs numba-cuda, even when
        # pages.json does not say so
        def change(p):
            b = p["sphinx_builds"]["pydoc"]
            del b["must_not_install"]
            b["packages"]["numba"] = "0.61.2"
        pages = sphinx_variant(change)
        with tempfile.TemporaryDirectory() as tmp:
            m, o = make_inputs(tmp, pages)
            with open(os.path.join(m, "packages.lock"), "a") as f:
                f.write("pip pydoc/numba-cuda 0.15.0 " + "8" * 64 + "\n")
            render.init(m, o)
            self.assertEqual(render.must_not_install("pydoc"), ["numba-cuda"])
            with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                render.pip_requirements("pydoc")
            self.assertIn("packages.lock pins numba-cuda, which must_not_install forbids", err.getvalue())

    def test_numba_cuda_forbidden_however_numba_comes(self):
        # re-review N4: Numba as a dependency (a pip line, not in packages) ...
        with tempfile.TemporaryDirectory() as tmp:
            m, o = make_inputs(tmp, SPHINX_PAGES)
            with open(os.path.join(m, "packages.lock"), "a") as f:
                f.write("pip pydoc/numba 0.61.2 " + "8" * 64 + "\n")
            render.init(m, o)
            self.assertIn("numba-cuda", render.must_not_install("pydoc"))
        # ... or a directory on python_path, with numba-cuda installed beside it
        pages = sphinx_variant(lambda p: p["sphinx_builds"]["pydoc"].pop("must_not_install"))

        def edit(git):
            root = os.path.join(git, "pydoc")
            os.makedirs(os.path.join(root, "numba"))
            open(os.path.join(root, "numba", "__init__.py"), "w").close()
            os.makedirs(os.path.join(root, "numba_cuda-0.15.0.dist-info"))
            with open(os.path.join(root, "numba_cuda-0.15.0.dist-info", "METADATA"), "w") as f:
                f.write("Metadata-Version: 2.1\nName: numba-cuda\nVersion: 0.15.0\n")
        with tempfile.TemporaryDirectory() as tmp:
            render.SPHINX_RUNS.clear()
            out = render_fails(tmp, pages, edit=edit)
        self.assertIn("numba-cuda is installed in the build environment, and the build forbids it", out)

    def test_conf_text_ships_with_its_source(self):
        def edit(git):
            with open(os.path.join(git, "pydoc", "docs", "source", "conf.py"), "a") as f:
                f.write('rst_epilog = "\\n.. note:: TEXT FROM THE PROJECT CONF.\\n"\n')
        with tempfile.TemporaryDirectory() as tmp:
            render.SPHINX_RUNS.clear()
            m, o = make_inputs(tmp, SPHINX_PAGES, edit=edit)
            render.init(m, o)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                render.main()
            entry = next(e for e in json.load(open(os.path.join(o, "index.json")))["pages"] if e["id"] == "pydoc-start")
            self.assertIn("TEXT FROM THE PROJECT CONF", open(os.path.join(o, "pages", "pydoc-start.html")).read())
            conf = os.path.join(o, "source", "pydoc-dddddddddddd", "docs", "source", "conf.py")
            self.assertIn("source/pydoc-dddddddddddd/docs/source/conf.py", entry["source_files"])
            self.assertIn("TEXT FROM THE PROJECT CONF", open(conf).read())
            self.assertEqual(check.check(o, m)[0], [])

    def test_project_extension_must_be_listed(self):
        def edit(git):
            src = os.path.join(git, "pydoc", "docs", "source")
            os.makedirs(os.path.join(src, "_ext"))
            with open(os.path.join(src, "_ext", "fixext.py"), "w") as f:
                f.write("def setup(app):\n    return {}\n")
            with open(os.path.join(src, "conf.py"), "a") as f:
                f.write('sys.path.insert(0, os.path.abspath("_ext"))\nextensions.append("fixext")\n')
        with tempfile.TemporaryDirectory() as tmp:
            out = render_fails(tmp, SPHINX_PAGES, edit=edit)
        self.assertIn("the build loaded the project's extension docs/source/_ext/fixext.py, which can add text: "
                      "add it to sphinx.uses", out)

    def test_conf_not_linked(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        o = os.path.join(d, "o")
        shutil.copytree(self.o, o, ignore=shutil.ignore_patterns("work"))
        path = os.path.join(o, "pages", "pydoc-start.html")
        h = open(path, encoding="utf-8").read()
        h = re.sub(r'; <a class="source" href="[^"]*conf\.py">[^<]*</a>|<a class="source" href="[^"]*conf\.py">[^<]*</a>; ',
                   "", h)
        open(path, "w", encoding="utf-8").write(h)
        self.assertIn("pydoc-start: the notice does not link the Sphinx configuration (conf.py) the page was built with",
                      check.check(o, self.m)[0])

    def test_docstring_partly_from_an_unlisted_file(self):
        # re-review R1: a docstring whose first line is in a listed file, and the rest only in a
        # file the page does not list, must stop the build
        def edit(git):
            pkg = os.path.join(git, "pydoc", "fixpkg")
            with open(os.path.join(pkg, "__init__.py"), "a") as f:
                f.write("\n\ndef compiled_like():\n    pass\n\n\nfrom fixpkg import _docs  # noqa: E402,F401\n")
            with open(os.path.join(pkg, "_docs.py"), "w") as f:
                f.write('import fixpkg\n\nfixpkg.compiled_like.__doc__ = ("Return a greeting for *name*, repeated *times* times."\n'
                        '    "\\n\\nA WHOLE PARAGRAPH OF TEXT THAT IS ONLY IN THE UNDECLARED FILE _docs.py."\n'
                        '    "\\nAND A SECOND LINE OF IT, ALSO ONLY IN _docs.py.")\n')
            with open(os.path.join(git, "pydoc", "docs", "source", "api.rst"), "a") as f:
                f.write("\n.. autofunction:: fixpkg.compiled_like\n")
        with tempfile.TemporaryDirectory() as tmp:
            render.SPHINX_RUNS.clear()
            out = render_fails(tmp, SPHINX_PAGES, edit=edit)
        self.assertIn("pydoc-api: the docstring of function fixpkg.compiled_like is in part in no file the page lists", out)
        self.assertIn("the first line not found: 'A WHOLE PARAGRAPH OF TEXT THAT IS ONLY IN THE UNDECLARED FILE _docs.py.'",
                      out)

    def test_docstring_from_a_template(self):
        # NumPy writes some docstrings from a template ("Scalar {} identical to ...".format(...)):
        # a line that fills a template line of a listed file counts as coming from it
        def edit(git):
            pkg = os.path.join(git, "pydoc", "fixpkg")
            with open(os.path.join(pkg, "__init__.py"), "a") as f:
                f.write("\n\ndef compiled_like():\n    pass\n\n\nfrom fixpkg import _docs  # noqa: E402,F401\n")
            with open(os.path.join(pkg, "_docs.py"), "w") as f:
                f.write('import fixpkg\n\nTEMPLATE = """\n    Scalar {} identical to the corresponding array attribute.\n"""\n'
                        'fixpkg.compiled_like.__doc__ = TEMPLATE.format("attribute")\n')
            with open(os.path.join(git, "pydoc", "docs", "source", "api.rst"), "a") as f:
                f.write("\n.. autofunction:: fixpkg.compiled_like\n")
        pages = sphinx_variant(lambda p: p["pages"][1]["sphinx"]["autodoc_files"].append("fixpkg/_docs.py"))
        with tempfile.TemporaryDirectory() as tmp:
            render.SPHINX_RUNS.clear()
            m, o = make_inputs(tmp, pages, edit=edit)
            render.init(m, o)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                render.main()
            self.assertIn("Scalar attribute identical to the corresponding array attribute",
                          open(os.path.join(o, "pages", "pydoc-api.html")).read())
        with tempfile.TemporaryDirectory() as tmp:
            render.SPHINX_RUNS.clear()
            out = render_fails(tmp, SPHINX_PAGES, edit=edit)
        self.assertIn("the docstring of function fixpkg.compiled_like is in none of the files the page lists", out)

    def test_format_sphinx_is_refused(self):
        def change(p):
            p["pages"][0]["format"] = "sphinx"
        self.assertIn("Sphinx is a converter, not a format", self.fails(sphinx_variant(change)))

    def test_installed_module_must_match(self):
        res = {"repo": "pydoc", "build": "pydoc", "src": os.path.join(self.tmp, "nowhere")}
        site = os.path.join(self.tmp, "venv", "lib", "site-packages", "fixpkg")
        os.makedirs(site, exist_ok=True)
        shutil.copy(os.path.join(FIX, "git", "pydoc", "fixpkg", "__init__.py"), site)
        render.init(self.m, self.o)
        self.assertEqual(render.repo_path_for(res, os.path.join(site, "__init__.py")), "fixpkg/__init__.py")
        with open(os.path.join(site, "__init__.py"), "a") as f:
            f.write("# changed\n")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            render.repo_path_for(res, os.path.join(site, "__init__.py"))

    def test_lock_refuses_forbidden_pin(self):
        render.init(self.m, self.o)
        render.LOCK[("pip", "pydoc/numba-cuda")] = ("0.1", "8" * 64)
        try:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                render.pip_requirements("pydoc")
        finally:
            del render.LOCK[("pip", "pydoc/numba-cuda")]


def diagram_pages(change=None):
    """The fixture set with one more page: a chapter with a register diagram (WaveDrom), a
    bytefield diagram and citations from the book's BibTeX file."""
    p = copy.deepcopy(PAGES)
    basics = next(x for x in p["pages"] if x.get("id") == "book-basics")
    page = copy.deepcopy(basics)
    page.update({"id": "book-registers", "path": "src/registers.adoc", "title": "Fixture Machine Registers",
                 "description": "Diagrams and citations", "taken": "the chapter \"Registers\", whole",
                 "draw": ["wavedrom", "bytefield"], "bibliography": "src/refs.bib",
                 "extensions": ["src/lib/macros.rb"]})
    p["pages"].append(page)
    if change:
        change(page)
    return p


# The fixture book's macros.rb, approved for these tests only, as render.py's
# APPROVED_EXTENSIONS approves the RISC-V manual's (the owner's approval of 2026-12-28).
FIXTURE_EXTENSION = {"repository": "https://github.com/example/book", "path": "src/lib/macros.rb",
                     "sha256": sha(os.path.join(FIX, "git", "book", "src", "lib", "macros.rb")),
                     "approved": "test fixture"}


def approve_fixture_extension(cls):
    """Approve the fixture's extension for a test class (setUpClass)."""
    patch = unittest.mock.patch.object(render, "APPROVED_EXTENSIONS", render.APPROVED_EXTENSIONS + [FIXTURE_EXTENSION])
    patch.start()
    cls.addClassCleanup(patch.stop)


@needs_tools
@needs_draw
class Diagrams(unittest.TestCase):
    """Diagrams drawn at build time as static SVG, and citations formatted from the work's own
    BibTeX file: the page passes the check and the reader's rules, and nothing of a tool ships."""

    @classmethod
    def setUpClass(cls):
        approve_fixture_extension(cls)
        cls.tmp = tempfile.mkdtemp()
        cls.m, cls.o = render_set(cls.tmp, diagram_pages())
        cls.index = json.load(open(os.path.join(cls.o, "index.json")))
        cls.entry = next(p for p in cls.index["pages"] if p["id"] == "book-registers")
        cls.h = open(os.path.join(cls.o, "pages", "book-registers.html"), encoding="utf-8").read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_check_passes(self):
        errors, n, _, _ = check.check(self.o, self.m)
        self.assertEqual(errors, [])
        self.assertEqual(n, 6)

    def test_check_reconvert_passes(self):
        errors, _, _, _ = check.check(self.o, self.m, reconvert=True)
        self.assertEqual(errors, [])

    def test_reconvert_without_the_tools(self):
        # check.py --reconvert run by hand, outside a build: a clear error, not a traceback.
        env = dict(os.environ)
        env.pop("MANUALS_NODE_MODULES", None)
        with unittest.mock.patch.dict(os.environ, env, clear=True), unittest.mock.patch.object(render, "W", None):
            errors = "\n".join(check.check(self.o, self.m, reconvert=True)[0])
        self.assertIn("book-registers: --reconvert: the diagram tools are not installed (MANUALS_NODE_MODULES is not set)", errors)
        empty = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, empty)
        with unittest.mock.patch.dict(os.environ, {"MANUALS_NODE_MODULES": empty}):
            errors = "\n".join(check.check(self.o, self.m, reconvert=True)[0])
        self.assertIn(f"({empty} has no wavedrom, bit-field", errors)

    def test_diagrams_are_drawn(self):
        h = self.h
        self.assertEqual(re.findall(r'data-drawn="(\w+)"', h), ["wavedrom", "bytefield"])
        self.assertIsNone(render.unsafe_markup(h))     # what the reader refuses: nothing
        self.assertNotIn("{reg:", h)
        self.assertNotIn("(draw-box", h)
        self.assertNotIn(" style=", h)
        self.assertNotIn("WaveDrom", re.sub(r'<footer.*', "", h, flags=re.S))
        self.assertIn('<div id="add-format" class="imageblock diagram" data-drawn="wavedrom">', h)
        self.assertIn('<div class="title">Figure 1. The ADD instruction</div>', h)
        self.assertIn('<div class="title">Figure 2. The register file</div>', h)
        # a cross-reference to a diagram reads as one to an image does
        self.assertIn('<a href="#add-format">The ADD instruction</a> shows its encoding', h)
        svg = re.search(r'data-drawn="wavedrom">\n<div class="content">(<svg.*?</svg>)', h, re.S).group(1)
        self.assertIn(">funct3<", svg)
        # bit-field's style="fill-opacity:...;fill:..." on a typed field becomes attributes
        self.assertRegex(svg, r'<rect [^>]*fill-opacity="0.1"[^>]*fill="#')
        self.assertIn(">r1<", h)

    def test_notes_name_the_tools(self):
        h = self.h
        self.assertIn("1 register diagram(s) drawn as SVG at build time with WaveDrom 3.11.1 (MIT)", h)
        self.assertIn("1 bytefield diagram(s) drawn as SVG at build time with bytefield-svg 1.12.0 (EPL-2.0)", h)
        self.assertIn("nothing of bytefield-svg is in the page", h)
        self.assertNotIn("shown as their source text", h)
        self.assertNotIn("shown as the cite macro", h)
        self.assertEqual([(r["tool"], r["drew"], r["licence"]) for r in self.entry["renderers"]],
                         [("wavedrom", 1, "MIT"), ("bytefield", 1, "EPL-2.0")])
        self.assertIn("source/book-bbbbbbbbbbbb/src/images/add.edn", self.entry["source_files"])
        self.assertIn({"kind": "npm", "package": "bytefield-svg", "version": "1.12.0",
                       "sha256": render.RENDERERS["bytefield"]["packages"][0][3]}, self.index["packages"])

    def test_citations(self):
        h = self.h
        self.assertIn('<span class="citation">(<a href="#bib-snow-2026">Snow, 2026</a>)</span>', h)
        self.assertIn('<a href="#bib-fixture-group-2025b">Fixture Working Group, 2025b, ch. 2</a>', h)
        self.assertIn('<span class="citation"><a href="#bib-lee-crossref">Lee et al., 2024</a></span>', h)
        self.assertIn('<h2 id="bibliography">Bibliography</h2>', h)
        # LaTeX accents, a @string and #, a crossref, month macros, the en and em dashes
        self.assertIn('<li id="bib-lee-crossref">Ana Lee, Jørn Müller and Kim Ng (2024). Small Register Files. '
                      'In <em>Proceedings of the Fixture Workshop</em>, pp. 1–10. Fixture Press.</li>', h)
        self.assertIn('<li id="bib-snow-2026">Christopher Snow (December 2026). The Fixture Machine—Its Registers. '
                      'Fixture Press, Second Office.</li>', h)
        self.assertNotIn("not cite", h)
        self.assertIn("4 citation(s) formatted by this tool (not by asciidoctor-bibtex) from src/refs.bib", h)
        self.assertEqual(self.entry["bibliography"], "source/book-bbbbbbbbbbbb/src/refs.bib")
        self.assertIn("source/book-bbbbbbbbbbbb/src/refs.bib", self.entry["source_files"])

    def test_project_extension(self):
        # The project's own macros (as the RISC-V manual's src/lib/macros.rb) run when listed.
        h = self.h
        self.assertIn("The <code>ADD rd, rs1, rs2</code> instruction adds two registers;", h)
        self.assertNotIn("insn:add[", h)
        self.assertIn("the project&#x27;s own Asciidoctor extension src/lib/macros.rb ran", h)
        self.assertIn('href="../source/book-bbbbbbbbbbbb/src/lib/macros.rb"', h)
        self.assertEqual(self.entry["extensions"], ["source/book-bbbbbbbbbbbb/src/lib/macros.rb"])

    def test_extension_must_be_committed(self):
        def drop(o, m):
            p = os.path.join(o, "index.json")
            idx = json.load(open(p))
            next(e for e in idx["pages"] if e["id"] == "book-registers")["extensions"] = []
            json.dump(idx, open(p, "w"))
        self.assertIn("the project extension src/lib/macros.rb ran, and is not committed and listed with the page",
                      self.broken(drop))

    def test_bibliography_must_be_committed_and_noted(self):
        def drop(o, m):
            p = os.path.join(o, "index.json")
            idx = json.load(open(p))
            e = next(e for e in idx["pages"] if e["id"] == "book-registers")
            e["source_files"].remove("source/book-bbbbbbbbbbbb/src/refs.bib")
            json.dump(idx, open(p, "w"))
        self.assertIn("its citations were formatted from src/refs.bib, which is not committed and listed with the page",
                      self.broken(drop))
        out = self.broken(lambda o, m: self.edit_page(o, "formatted by this tool (not by asciidoctor-bibtex) from src/refs.bib",
                                                      "formatted from src/refs.bib"))
        self.assertIn("the notes do not say that this tool formatted the citations from src/refs.bib", out)

        def unlisted(o, m):
            p = os.path.join(m, "pages.json")
            cfg = json.load(open(p))
            del next(x for x in cfg["pages"] if x.get("id") == "book-registers")["bibliography"]
            json.dump(cfg, open(p, "w"))
        self.assertIn("index.json lists a bibliography, and pages.json does not", self.broken(unlisted))

    def test_bibliography_fields_shown(self):
        # The notes say which fields the list shows, and name the cited entries' other fields.
        self.assertIn("It shows each work&#x27;s authors or editors, date, title", self.h)
        self.assertIn("these fields of the cited entries are not shown: abstract, keywords</li>", self.h)
        self.assertIn("Register Files, Part B. Fixture Institute, Fixture City. "
                      '<a href="https://example.org/fixture/b">', self.h)

    def test_extension_must_be_approved(self):
        # Only an extension in APPROVED_EXTENSIONS (repository, path and SHA-256) may have run.
        with unittest.mock.patch.object(render, "APPROVED_EXTENSIONS", []):
            errors = "\n".join(check.check(self.o, self.m)[0])
        self.assertIn("the project extension source/book-bbbbbbbbbbbb/src/lib/macros.rb is not an approved one", errors)
        self.assertEqual(render.approved_extension("https://github.com/riscv/riscv-isa-manual.git/", "src/lib/macros.rb",
                                                   "f15ac2c37b22f3373dec0af74bf80473897fd651a261e8c12ed755f9abb09993"),
                         render.APPROVED_EXTENSIONS[0])
        for url, path, digest in (("https://github.com/example/fork", "src/lib/macros.rb", FIXTURE_EXTENSION["sha256"]),
                                  ("https://github.com/example/book", "src/lib/other.rb", FIXTURE_EXTENSION["sha256"]),
                                  ("https://github.com/example/book", "src/lib/macros.rb", "0" * 64)):
            self.assertIsNone(render.approved_extension(url, path, digest))

    def test_licences_and_notice_name_the_tools(self):
        lic = open(os.path.join(self.o, "LICENCES.md")).read()
        notice = open(os.path.join(self.o, "NOTICE.md")).read()
        self.assertIn("## Tools that drew diagrams", lic)
        self.assertIn("| WaveDrom 3.11.1 (`MIT`) | https://github.com/wavedrom/wavedrom | wavedrom 3.11.1 (`MIT`), "
                      "bit-field 1.12.0 (`MIT`)", lic)
        self.assertIn("sax 1.8.1 (`BlueOak-1.0.0`)", lic)
        self.assertIn("| bytefield-svg 1.12.0 (`EPL-2.0`) |", lic)
        self.assertIn("## Citations", lic)
        self.assertIn("with bytefield-svg 1.12.0 (`EPL-2.0`), WaveDrom 3.11.1 (`MIT`). Nothing of these tools", notice)

    def test_other_sets_unchanged(self):
        # A set that draws nothing has none of the new sections or fields (Network Lab's bytes).
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        _, o = render_set(tmp)
        self.assertNotIn("Tools that drew", open(os.path.join(o, "LICENCES.md")).read())
        self.assertNotIn("renderers", open(os.path.join(o, "index.json")).read())

    def test_deterministic(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        _, o2 = render_set(tmp, diagram_pages())
        for f in ("pages/book-registers.html", "index.json", "LICENCES.md", "NOTICE.md", "checksums.json"):
            self.assertEqual(open(os.path.join(self.o, f), "rb").read(), open(os.path.join(o2, f), "rb").read(), f)

    # check.py: nothing of a tool ships, and every tool is listed with its licence

    def broken(self, change):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        o, m = os.path.join(d, "o"), os.path.join(d, "m")
        shutil.copytree(self.o, o, ignore=shutil.ignore_patterns("work"))
        shutil.copytree(self.m, m)
        change(o, m)
        return "\n".join(check.check(o, m)[0])

    def edit_page(self, o, old, new):
        path = os.path.join(o, "pages", "book-registers.html")
        s = open(path, encoding="utf-8").read()
        self.assertIn(old, s)
        open(path, "w", encoding="utf-8").write(s.replace(old, new, 1))

    def test_tool_text_in_a_diagram(self):
        out = self.broken(lambda o, m: self.edit_page(o, ">funct3<", ">Generated by bytefield-svg<"))
        self.assertIn("names a tool or a licence: none of a tool's text may ship", out)
        out = self.broken(lambda o, m: self.edit_page(o, ">funct3<", ">Zap<"))
        self.assertIn("its text 'Zap' is not in the page's source files", out)

    def test_not_drawing_in_a_diagram(self):
        out = self.broken(lambda o, m: self.edit_page(o, ">funct3</tspan></text>", ">funct3</tspan></text><title>x</title><!-- c -->"))
        self.assertIn("has a <title> element, which a drawn diagram may not hold", out)
        self.assertIn("has a comment, which a drawn diagram may not hold", out)
        out = self.broken(lambda o, m: self.edit_page(o, '<rect ', '<rect onclick="x" '))
        self.assertIn("has a onclick attribute", out)

    def test_check_holds_without_draw_js(self):
        # What draw.js never writes, check.py still refuses in a set: a CDATA section, a value
        # that is not of its attribute's kind (svg-rules.json), and a tool's name in an attribute
        # on a page whose source names the tool ([wavedrom], [bytefield]).
        out = self.broken(lambda o, m: self.edit_page(
            o, ">funct3</tspan></text>", '>funct3</tspan></text><![CDATA[function tool(){return "EPL"}]]>'))
        self.assertIn("has a CDATA section, which a drawn diagram may not hold", out)
        for attr, why in (('fill="url(https://example.org/x)"', "fill='url(https://example.org/x)'"),
                          ('fill="javascript:alert(1)"', "fill='javascript:alert(1)'"),
                          ('transform="translate(1) url(x)"', "transform='translate(1) url(x)'"),
                          ('d="M0 0 /* EPL code here */"', "d='M0 0 /* EPL code here */'"),
                          ('font-family="function(){return 1}"', "font-family='function(){return 1}'"),
                          ('width="1e3e3"', "width='1e3e3'"),
                          ('stroke="#12"', "stroke='#12'")):
            out = self.broken(lambda o, m, attr=attr: self.edit_page(o, "<rect ", f"<rect {attr} "))
            self.assertIn(f"has {why}, a value svg-rules.json does not allow", out)
        self.assertIn("[wavedrom", open(os.path.join(FIX, "git", "book", "src", "images", "add.edn")).read())
        self.assertIn("[bytefield", open(os.path.join(FIX, "git", "book", "src", "registers.adoc")).read())
        for name in ("WaveDrom", "bytefield"):
            out = self.broken(lambda o, m, name=name: self.edit_page(o, "<rect ", f'<rect font-family="{name}" '))
            self.assertIn(f"has {name!r}, which names a tool or a licence", out)

    def test_value_rules(self):
        ok = render.svg_value_ok
        for attr, value in (("width", "1480"), ("dy", "0.5ex"), ("x", "1 2.5,3"), ("viewBox", "0 0 840 76"),
                            ("transform", "translate(0.5,0.5)"), ("fill", "#a3c4ff"), ("fill", "none"),
                            ("stroke", "rgb(0, 10%, 2)"), ("d", "M 0 0 L 10 -2.5e1 z"), ("font-family", "M+ 1p Fallback"),
                            ("font-family", "Courier New, monospace"), ("font-family", "sans-serif"),
                            ("font-family", "Palatino, Georgia, Times New Roman, serif"), ("font-weight", "700"),
                            ("xmlns", "http://www.w3.org/2000/svg")):
            self.assertTrue(ok(attr, value), (attr, value))
        for attr, value in (("width", "10 20"), ("x", "1;2"), ("fill", "url(#a)"), ("fill", "u r l"), ("onload", "x"),
                            ("stroke", "javascript"), ("transform", "translate(1)scale(x)"), ("d", "M0 0 <"),
                            ("font-family", ""), ("font-family", "a{b}"), ("font-family", "Arial"),
                            ("font-family", "Permission is hereby granted free of charge to any person"),
                            ("font-family", "sans-serif, x"), ("xmlns", "http://example.org/"),
                            ("text-anchor", "expression")):
            self.assertFalse(ok(attr, value), (attr, value))

    def test_check_diagram_rules(self):
        # Each rule of check_drawn on its own (the review's surviving mutations).
        def notes(o, m):
            self.edit_page(o, "the project&#x27;s own Asciidoctor extension src/lib/macros.rb ran",
                           "the project&#x27;s own Asciidoctor extension src/lib/macros.rb was listed")
        self.assertIn("the notes do not say that the project extension src/lib/macros.rb ran", self.broken(notes))

        def undeclared(o, m):
            p = os.path.join(m, "pages.json")
            cfg = json.load(open(p))
            next(x for x in cfg["pages"] if x.get("id") == "book-registers")["draw"] = ["wavedrom"]
            json.dump(cfg, open(p, "w"))
        self.assertIn("has bytefield diagrams, but pages.json's draw does not name bytefield", self.broken(undeclared))

        for key, value in (("version", "3.11.2"), ("licence", "Apache-2.0")):
            def pin(o, m, key=key, value=value):
                p = os.path.join(o, "index.json")
                idx = json.load(open(p))
                r = next(e for e in idx["pages"] if e["id"] == "book-registers")["renderers"]
                next(x for x in r if x["tool"] == "wavedrom")[key] = value
                json.dump(idx, open(p, "w"))
            self.assertIn("index.json names wavedrom", self.broken(pin))
            self.assertIn("not the tool's pin 3.11.1", self.broken(pin))
        self.assertIn("wavedrom diagram 1: is not one SVG",
                      self.broken(lambda o, m: self.edit_page(o, "</svg></div>", "</svg> 1</div>")))
        self.assertIn("a diagram drawn by graphviz, which is not a diagram tool of this tool",
                      self.broken(lambda o, m: self.edit_page(o, 'data-drawn="bytefield"', 'data-drawn="graphviz"')))
        out = self.broken(lambda o, m: self.edit_page(o, ">funct3</tspan></text>", ">funct3</tspan></text><?tool x?>"))
        self.assertIn("has a processing instruction, which a drawn diagram may not hold", out)

    def test_undeclared_or_unlisted_tool(self):
        def drop(o, m):
            p = os.path.join(o, "index.json")
            idx = json.load(open(p))
            next(e for e in idx["pages"] if e["id"] == "book-registers")["renderers"].pop()
            json.dump(idx, open(p, "w"))
        self.assertIn("1 bytefield diagram(s) in the page, but index.json lists 0", self.broken(drop))

        def unlist(o, m):
            p = os.path.join(o, "LICENCES.md")
            s = open(p).read()
            open(p, "w").write(s.replace("| bytefield-svg 1.12.0 (`EPL-2.0`) |", "| bytefield-svg |"))
            p = os.path.join(o, "NOTICE.md")
            s = open(p).read()
            open(p, "w").write(s.replace("bytefield-svg 1.12.0 (`EPL-2.0`)", "bytefield-svg"))
        out = self.broken(unlist)
        self.assertIn("bytefield-svg drew its diagrams, and LICENCES.md does not list it with its licence", out)
        self.assertIn("bytefield-svg drew its diagrams, and NOTICE.md does not name it with its licence", out)

    def test_no_style_sheet_or_font_ships(self):
        out = self.broken(lambda o, m: open(os.path.join(o, "pages", "katex.css"), "w").write("x{}"))
        self.assertIn("pages/katex.css: pages/ holds only the pages", out)


@needs_tools
@needs_draw
class DiagramStops(unittest.TestCase):
    """render.py stops when a diagram tool is not the pinned one, draws what the reader would
    refuse, or a citation cannot be read."""

    @classmethod
    def setUpClass(cls):
        approve_fixture_extension(cls)

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def fails(self, change=None, edit=None, lock=None, drop_file=None):
        m, o = make_inputs(tempfile.mkdtemp(dir=self.tmp), diagram_pages(change), drop_file=drop_file, edit=edit)
        if lock:
            p = os.path.join(m, "packages.lock")
            text = lock(open(p).read())
            open(p, "w").write(text)
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                render.init(m, o)
                render.main()
            except SystemExit:
                return err.getvalue()
        self.fail("render.py did not stop")

    def edit_file(self, rel, old, new):
        def edit(git):
            path = os.path.join(git, "book", rel)
            s = open(path, encoding="utf-8").read()
            self.assertIn(old, s)
            open(path, "w", encoding="utf-8").write(s.replace(old, new, 1))
        return edit

    def test_extension_pinned_and_inside(self):
        self.assertIn("book/src/lib/macros.rb is read but has no file line in packages.lock",
                      self.fails(drop_file="book/src/lib/macros.rb"))
        outside = os.path.join(self.tmp, "outside.rb")
        open(outside, "w").write("raise 'ran'\n")

        def link(git):
            os.remove(os.path.join(git, "book", "src", "lib", "macros.rb"))
            os.symlink(outside, os.path.join(git, "book", "src", "lib", "macros.rb"))
        self.assertIn("symbolic link to a file outside the repository", self.fails(edit=link))

    def test_unapproved_extension_refused(self):
        # Any other Ruby file, or the approved one changed, is refused before Asciidoctor runs it.
        def other(git):
            shutil.copy(os.path.join(git, "book", "src", "lib", "macros.rb"), os.path.join(git, "book", "src", "lib", "other.rb"))
        out = self.fails(lambda p: p.update(extensions=["src/lib/other.rb"]), edit=other)
        self.assertIn("the extension src/lib/other.rb of https://github.com/example/book", out)
        self.assertIn("is not an approved project extension", out)
        out = self.fails(edit=self.edit_file("src/lib/macros.rb", "\n", "\nFile.read('/etc/hostname')\n"))
        self.assertIn("the extension src/lib/macros.rb of https://github.com/example/book", out)

    def test_bibliography_pinned(self):
        self.assertIn("book/src/refs.bib is read but has no file line in packages.lock",
                      self.fails(drop_file="book/src/refs.bib"))

    def test_unknown_citation(self):
        self.assertIn("bibliography: no entry nobody-1999 in the BibTeX file",
                      self.fails(edit=self.edit_file("src/registers.adoc", "cite:[snow-2026]", "cite:[nobody-1999]")))

    def test_unknown_latex(self):
        out = self.fails(edit=self.edit_file("src/refs.bib", "Small Register Files", r"Small \foo{Register} Files"))
        self.assertIn(r"entry lee-crossref: the LaTeX command \foo is not one the tool reads", out)

    def test_timing_diagram_refused(self):
        out = self.fails(edit=self.edit_file("src/images/add.edn", "{reg: [", "{signal: [{name: 'clk', wave: 'p.'}], x: ["))
        self.assertIn("only WaveDrom register diagrams ({reg: [...]}) are drawn", out)

    def test_tool_not_named(self):
        self.assertIn("draw names 'graphviz'", self.fails(lambda p: p["draw"].append("graphviz")))
        out = self.fails(edit=self.edit_file("src/registers.adoc", "[bytefield]", "[listing]"))
        self.assertIn("draw names bytefield, but the page has no bytefield block", out)

    def test_pins_must_be_the_tools(self):
        out = self.fails(lock=lambda t: re.sub(r"^npm sax .*\n", "", t, flags=re.M))
        self.assertIn("packages.lock must pin npm sax 1.8.1", out)
        out = self.fails(lock=lambda t: t.replace("npm wavedrom 3.11.1", "npm wavedrom 3.11.2"))
        self.assertIn("packages.lock must pin npm wavedrom 3.11.1", out)
        out = self.fails(lock=lambda t: re.sub(r"^tool nodejs .*\n", "", t, flags=re.M))
        self.assertIn("needs a pinned Node: add a tool nodejs line", out)
        out = self.fails(lock=lambda t: re.sub(r"^tool libnode108 .*\n", "", t, flags=re.M))
        self.assertIn("packages.lock must have a tool libnode108 line at nodejs's version", out)
        out = self.fails(lock=lambda t: re.sub(r"^(tool libnode108 \S+)", r"\1~1", t, flags=re.M))
        self.assertIn("packages.lock must have a tool libnode108 line at nodejs's version", out)
        # no npm line but the tools' pins: an extra package would be fetched where draw.js loads from
        out = self.fails(lock=lambda t: t + "npm acorn 8.14.0 " + "a" * 64 + "\n")
        self.assertIn("npm acorn 8.14.0 " + "a" * 64 + " is not a pin of a diagram tool", out)
        out = self.fails(lambda p: p.update(draw=["wavedrom"]),
                         edit=self.edit_file("src/registers.adoc", "[bytefield]", "[listing]"))
        self.assertIn("npm bytefield-svg 1.12.0", out)
        self.assertIn("is not a pin of a diagram tool the set's pages draw with", out)
        render.init(*make_inputs(tempfile.mkdtemp(dir=self.tmp), diagram_pages()))
        render.LOCK[("npm", "sax")] = ("1.8.1", "0" * 64)
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            render.npm_lock_pins()
        self.assertIn("npm sax 1.8.1 " + "0" * 64 + " is not a pin", err.getvalue())

    def fake_modules(self, change):
        mods = tempfile.mkdtemp(dir=self.tmp)
        shutil.rmtree(mods)
        shutil.copytree(NODE_MODULES, mods)
        change(mods)
        old = os.environ.get("MANUALS_NODE_MODULES")
        os.environ["MANUALS_NODE_MODULES"] = mods
        self.addCleanup(lambda: os.environ.__setitem__("MANUALS_NODE_MODULES", old) if old else os.environ.pop("MANUALS_NODE_MODULES"))

    def test_installed_version_and_node_are_checked(self):
        def change(mods):
            p = os.path.join(mods, "onml", "package.json")
            d = json.load(open(p))
            d["version"] = "2.5.1"
            json.dump(d, open(p, "w"))
        self.fake_modules(change)
        self.assertIn("WaveDrom: onml 2.5.1 is installed, but the tool pins 2.5.0", self.fails())
        old = os.environ.pop("MANUALS_NODE_MODULES")
        os.environ["MANUALS_NODE_MODULES"] = NODE_MODULES
        self.addCleanup(lambda: os.environ.__setitem__("MANUALS_NODE_MODULES", old))
        out = self.fails(lock=lambda t: re.sub(r"^tool (nodejs|libnode108) \S+", r"tool \1 1.2.3+dfsg-1", t, flags=re.M))
        self.assertRegex(out, r"Node [0-9.]+ is installed, but packages.lock pins 1\.2\.3\+dfsg-1")

    def test_installed_licence_is_checked(self):
        def change(mods):
            p = os.path.join(mods, "sax", "package.json")
            d = json.load(open(p))
            d["license"] = "GPL-3.0-only"
            json.dump(d, open(p, "w"))
        self.fake_modules(change)
        self.assertIn("sax's package.json says its licence is 'GPL-3.0-only', not BlueOak-1.0.0: review it", self.fails())

    def test_only_pinned_modules_load(self):
        # A module a tool requires must be a file in the pinned folder, not one elsewhere (such
        # as Debian's /usr/share/nodejs), whether named by path or reached through a link.
        outside = tempfile.mkdtemp(dir=self.tmp)
        open(os.path.join(outside, "index.js"), "w").write("module.exports = () => '<svg></svg>';\n")
        ran = os.path.join(outside, "ran")
        open(os.path.join(outside, "index.mjs"), "w").write(
            f"import {{writeFileSync}} from 'node:fs'; writeFileSync({json.dumps(ran)}, 'ran');\n")
        for how in ("path", "link", "import", "import-link"):
            def change(mods, how=how):
                lib = os.path.join(mods, "bytefield-svg", "lib.js")
                if how == "path":
                    open(lib, "w").write(f"module.exports = require({json.dumps(os.path.join(outside, 'index.js'))});\n")
                elif how == "link":
                    os.symlink(outside, os.path.join(mods, "unpinned"))
                    open(lib, "w").write("module.exports = require('unpinned');\n")
                elif how == "import":
                    # an ES module import() is guarded too (draw-guard.mjs)
                    open(lib, "w").write(f"import({json.dumps(os.path.join(outside, 'index.mjs'))});\n"
                                         "module.exports = () => '<svg></svg>';\n")
                else:
                    os.symlink(os.path.join(outside, "index.mjs"), os.path.join(mods, "bytefield-svg", "in.mjs"))
                    open(lib, "w").write("import('./in.mjs');\nmodule.exports = () => '<svg></svg>';\n")
            self.fake_modules(change)
            out = self.fails()
            self.assertIn("which is not in the pinned packages", out, how)
            self.assertIn(os.path.realpath(outside), out, how)
            self.assertFalse(os.path.exists(ran), how)

    def test_what_a_tool_draws_is_rebuilt(self):
        # A tool whose SVG has a script, a style sheet or a link stops the build: draw.js keeps
        # only drawing elements and presentation attributes, each value of its kind.
        for svg, why in (('<svg><rect onclick="alert(1)"/></svg>', "a onclick attribute on <rect>"),
                         ('<svg><rect width="1;2"/></svg>', 'width="1;2"'),
                         ('<svg><text font-family="a{b}">r0</text></svg>', 'font-family="a{b}"'),
                         ('<svg><script>alert(1)</script></svg>', "a <script> element"),
                         ('<svg><style>text{}</style></svg>', "a <style> element"),
                         ('<svg><a href="https://example.org"><text>r0</text></a></svg>', "a <a> element"),
                         ('<svg><rect style="fill:url(#x)"/></svg>', 'fill="url(#x)"'),
                         ('<svg><rect style="behavior:x"/></svg>', "a style property behavior")):
            def change(mods, svg=svg):
                open(os.path.join(mods, "bytefield-svg", "lib.js"), "w").write(
                    "module.exports = () => " + json.dumps(svg) + ";\n")
            self.fake_modules(change)
            self.assertIn(why, self.fails())


class FetchNpm(unittest.TestCase):
    """render.py fetch_npm: the supply-chain gate for the diagram tools. A tarball must match its
    SHA-256, and hold only plain files and folders under package/."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def tarball(self, members):
        import tarfile
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name, kind, data in members:
                info = tarfile.TarInfo(name)
                if kind == "file":
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
                elif kind == "dir":
                    info.type = tarfile.DIRTYPE
                    tar.addfile(info)
                else:
                    info.type = tarfile.SYMTYPE if kind == "symlink" else tarfile.LNKTYPE
                    info.linkname = data
                    tar.addfile(info)
        return buf.getvalue()

    def fetch(self, data, digest=None):
        dest = os.path.join(self.tmp, "node_modules")
        urls = []

        class Reply(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def urlopen(url, timeout=None):
            urls.append(url)
            return Reply(data)
        err = io.StringIO()
        with unittest.mock.patch("urllib.request.urlopen", urlopen), contextlib.redirect_stderr(err):
            try:
                render.fetch_npm([("demo", "1.0.0", digest or hashlib.sha256(data).hexdigest())], dest)
            except SystemExit:
                return None, err.getvalue(), urls
        return dest, "", urls

    def test_good_tarball_unpacked(self):
        dest, _, urls = self.fetch(self.tarball([("package/lib", "dir", None), ("package/package.json", "file", b"{}"),
                                                 ("package/lib/a.js", "file", b"1")]))
        self.assertEqual(urls, ["https://registry.npmjs.org/demo/-/demo-1.0.0.tgz"])
        self.assertEqual(open(os.path.join(dest, "demo", "lib", "a.js")).read(), "1")

    def test_wrong_sha256(self):
        _, err, _ = self.fetch(self.tarball([("package/a.js", "file", b"1")]), digest="0" * 64)
        self.assertIn("npm demo 1.0.0: the download does not match its SHA-256 in packages.lock", err)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "node_modules", "demo")))

    def test_bad_members(self):
        for members, why in (([("package/link", "symlink", "/etc/passwd")], "package/link is not a plain file"),
                             ([("package/hard", "hardlink", "package/a.js")], "package/hard is not a plain file"),
                             ([("a.js", "file", b"1")], "a.js is not a plain file under package/"),
                             ([("package/../../x.js", "file", b"1")], "npm demo 1.0.0"),
                             ([("package//etc/x.js", "file", b"1")], "npm demo 1.0.0")):
            _, err, _ = self.fetch(self.tarball(members))
            self.assertIn(why, err, members)
            self.assertFalse(os.path.exists(os.path.join(self.tmp, "x.js")))

    def test_names_are_plain(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            render.fetch_npm([("../x", "1.0.0", "0" * 64)], os.path.join(self.tmp, "n"))
        self.assertIn("not a plain name and version", err.getvalue())


@needs_tools
class BibFields(unittest.TestCase):
    """bib.rb shows each field it lists in SHOWN for every kind of entry that has it, and the
    notes' list of fields not shown is worked out from what each entry's reference read."""

    def run_bib(self, bib, keys):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        path = os.path.join(d, "refs.bib")
        open(path, "w", encoding="utf-8").write(bib)
        script = ('require "json"; require "asciidoctor"; require "asciidoctor/extensions"; '
                  f'require {json.dumps(os.path.join(TOOL, "bib.rb"))}; '
                  'ManualsBib.register ARGV[0]; ManualsBib.cite ARGV[1], true; '
                  'print JSON.generate({"html" => ManualsBib.finish(""), "counts" => ManualsBib.counts})')
        r = subprocess.run([RUBY, "-e", script, path, ", ".join(keys)], capture_output=True, check=True)
        return json.loads(r.stdout)

    def test_every_kind_shows_its_fields(self):
        # The review's cases: these fields were dropped, and the notes named none of them.
        out = self.run_bib("""
@inproceedings{p, author = {A. Writer}, title = {Paper}, booktitle = {Proc. of X}, year = 2005,
  volume = {3}, number = {4}, series = {MICRO 38}, edition = {2nd}, pages = {43--54}}
@book{b, author = {B. Writer}, title = {Book}, publisher = {Pub}, year = 2001, volume = {2}, number = {7}}
@article{a, author = {C. Writer}, title = {Article}, journal = {J}, year = 1999, volume = {5}, number = {6},
  series = {Old series}, edition = {third}, pages = {1--2}}
@misc{m, author = {D. Writer}, title = {Misc}, year = 2020, type = {Data set}, abstract = {not shown}}
""", ["p", "b", "a", "m"])
        h = out["html"]
        self.assertIn("In <em>Proc. of X</em>, vol. 3, no. 4, MICRO 38, edition 2nd, pp. 43–54.", h)
        self.assertIn("Book. vol. 2, no. 7. Pub.", h)
        self.assertIn("<em>J</em>, 5(6), Old series, edition third, 1–2.", h)
        self.assertIn("Misc. Data set.", h)
        self.assertEqual(out["counts"]["unshown_fields"], ["abstract"])

    def test_unshown_from_what_was_read(self):
        # An address wins over location, and authors over editors: the other is named as not shown.
        out = self.run_bib("""
@book{b, author = {A. Writer}, editor = {E. Editor}, title = {Book}, publisher = {Pub}, address = {Here},
  location = {There}, year = 2001}
""", ["b"])
        self.assertIn("Pub, Here.", out["html"])
        self.assertNotIn("There", out["html"])
        self.assertEqual(out["counts"]["unshown_fields"], ["editor", "location"])


@needs_tools
class AdocPaths(unittest.TestCase):
    """adoc.rb refuses an extension or a bibliography outside the repository, even if render.py's
    pin check (which comes first) were passed by."""

    def run_adoc(self, **extra):
        root = os.path.join(FIX, "git", "book")
        args = {"file": os.path.join(root, "src", "chapter.adoc"), "base_dir": os.path.join(root, "src"),
                "root": root, "attributes": {}, **extra}
        return subprocess.run([RUBY, os.path.join(TOOL, "adoc.rb")], input=json.dumps(args).encode(), capture_output=True)

    def test_outside_the_repository(self):
        outside = os.path.join(FIX, "git", "proj", "LICENSE")
        for key, value in (("extensions", [outside]), ("bibliography", outside)):
            r = self.run_adoc(**{key: value})
            self.assertEqual(r.returncode, 1, key)
            self.assertIn(f"file outside the repository: {outside}", r.stderr.decode(), key)


if __name__ == "__main__":
    unittest.main()
