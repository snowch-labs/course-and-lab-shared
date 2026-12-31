# Manual sets

Shared tool that builds a course's offline manual set: other people's reference
material, converted to HTML fragments that the shared reader shows beside the
lessons. It follows the rules in
[Reference material shipped with a course](../../docs/licensing-checklist.md#reference-material-shipped-with-a-course)
(LC-4 to LC-10), and its check enforces them on every build.

Network Lab's `manuals/` was the first set. This tool is that code, generalised.
With the same inputs it writes the same bytes (see [Network Lab](#network-lab)).

A set can hold three kinds of document:

| Kind | What it is | Pinned by | Converted with |
| --- | --- | --- | --- |
| `man` (default) | A Debian 12 manual page | `bin` and `src` lines: package version and SHA-256 | mandoc |
| `document` | A chapter or section of a project's manual: AsciiDoc or a Sphinx project from a Git repository, or reStructuredText from a Debian source package | `git` and `file` lines: commit and the SHA-256 of each file used; `pip` lines for Sphinx | Asciidoctor (pinned Debian package), Sphinx (pinned Python packages), or docutils |
| `source` | A source file, shown as code with an anchor on every line | `git` and `file` lines | Nothing: it is escaped, line by line |

## How a course uses it

A course keeps only its inputs and the committed output:

```text
manuals/
  pages.json       what to ship, and the licence evidence for each page   (input)
  packages.lock    pinned versions and SHA-256 of every input             (input)
  licence-texts/   licence texts the course supplies itself, if any       (input, optional)
  pages/  licences/  source/  index.json  search.json  NOTICE.md  LICENCES.md
  checksums.json                                                          (output, committed)
```

With a checkout of this repository at a pinned revision:

```sh
SHARED=../course-and-lab-shared          # a checkout of this repository
$SHARED/platform/manuals/build.sh manuals               # build, check and copy into manuals/
UPDATE_LOCK=1 $SHARED/platform/manuals/build.sh manuals # re-pin packages.lock first
$SHARED/platform/manuals/build.sh manuals --out /tmp/set  # build elsewhere; manuals/ is not changed
python3 $SHARED/platform/manuals/check.py manuals        # check the committed set (CI, no Docker)
python3 $SHARED/platform/manuals/check.py manuals --reconvert  # and convert every source again
$SHARED/platform/manuals/build.sh manuals --verify       # rebuild and compare with the committed set
```

`build.sh` always runs `check.py --reconvert` inside the render container, with the
pinned converters: the text of every man and document page must be exactly what its
committed source converts to. Sphinx cannot run outside its build, so a Sphinx page's
entry in `index.json` stores `text_sha256`, the SHA-256 of its text, which `check.py`
compares every time; `build.sh --verify` rebuilds the whole set, Sphinx pages included,
and compares it file by file with the committed one. A course's CI should run
`check.py` on every change and `build.sh --verify` when it can run Docker.

`build.sh` needs Docker. It runs `stage.sh fetch` in a `debian:bookworm` container (pinned
by the digest of its multi-platform index, `IMAGE_PIN` in `build.sh`), which
downloads the pinned inputs and checks every SHA-256, and then `stage.sh render` in a
second container made from the first, with no network, which checks the pinned files
again and runs `render.py`. Then
`check.py` checks the output before anything is copied. A course's CI runs
`check.py` on the committed set. It needs Python 3 only.

The container's platform is `linux/amd64` unless `pages.json` says otherwise.
Network Lab uses `linux/386`, because its pages describe the programs in its i386
guest and must come from the same `.deb` files. Manual pages are text and do not
depend on the processor: `manpages` and `manpages-dev` are `Architecture: all`,
so their `.deb` files and SHA-256 are the same on every platform. amd64 is the
default because it runs natively on CI runners and on most machines, with no
emulation, and the v64 guests are x86-64.

## Inputs

### `packages.lock`

One pin per line, four fields, `#` for comments:

| Line | Fields | Checked |
| --- | --- | --- |
| `bin <package> <version> <sha256>` | A Debian binary package and the SHA-256 of its `.deb` | The download's SHA-256 |
| `src <package> <version> <sha256>` | A Debian source package and the SHA-256 of its `.dsc` | The `.dsc`; apt checks the rest against the signed index (or, when `fetch_pinned.py` fetched them, against the `.dsc`), and a package kept in the cache (`partial_sources`) is checked against its `.dsc` on every build |
| `tool <package> <version> <sha256>` | A converter installed in the container: `ruby-asciidoctor` (required for AsciiDoc), `mandoc`, `python3-docutils`, `nodejs` and `libnode108`, Node's engine (both required for diagrams). `UPDATE_LOCK=1` pins each one the set uses; a build without a tool line uses the archive's current version and says so | Installed at exactly that version; the `.deb`'s SHA-256. Asciidoctor's own version must match |
| `git <name> <commit> <url>` | A Git repository at a full 40-character commit | The fetched commit id |
| `pip <build>/<package> <version> <sha256>` | One wheel of a Sphinx build's environment (`<build>` is its name in `sphinx_builds`; `_uv` is the uv that installs a pinned Python) | pip installs exactly these files, `--no-deps --require-hashes`; Sphinx's own version must match |
| `file <name>/<path> <commit> <sha256>` | One file used from that repository | Its SHA-256 at that commit |
| `npm <package> <version> <sha256>` | One npm package of a [diagram tool](#diagrams-and-citations): its tarball's SHA-256. They must be the tool's own pins, which `UPDATE_LOCK=1` writes | The download's SHA-256; unpacked without npm, so no install script runs. The unpacked package's version and the licence its `package.json` states must be the tool's |

apt fetches `bin`, `src` and `tool` lines by version from Debian's index, which lists only the
newest version of a package in each suite. When it no longer lists a pinned version,
`stage.sh` runs `fetch_pinned.py`, which takes the same file from Debian's pool on
deb.debian.org (`debian` and `debian-security`) or else from snapshot.debian.org, and keeps
it only if it has the pinned SHA-256 (from snapshot, also the size it lists). A `.dsc`'s other
files must have the SHA-256 the `.dsc` lists. When no place has those bytes, the build stops
and names the pin. Nothing is fetched without a pin.

`UPDATE_LOCK=1` rewrites `bin`, `src` and `tool` lines to the archive's current
versions, `pip` lines from each Sphinx build's `packages` (with everything they
depend on), and `file` lines for the `git` commits already in the lock. It never
changes a commit: choose the commit by hand and review what changed. Never
refresh a hash to make a check pass.

### `pages.json`

Top level:

| Field | Required | Meaning |
| --- | --- | --- |
| `converted_on` | yes | The date in every page's note of changes, `YYYY-MM-DD` |
| `distribution` | for `man` | Shown in `index.json`, for example `Debian 12 (bookworm), amd64` |
| `platform` | no | The container's platform: `linux/amd64` (default) or `linux/386` |
| `course` | yes | `{"name", "url", "converter"}`: who converted the pages, named in every note of changes. `converter` defaults to `course-and-lab-shared platform/manuals/render.py` |
| `pages` | yes | The pages, in the order the reader lists them |
| `left_out` | no | `[{"name", "reason"}]`: documents considered and left out, each with its reason (LC-9). Listed in `LICENCES.md`. A name that is a page of the set stops the build: its id, a man page's name with or without its section (`demo`, `demo(1)`, `demo.1`), its `deb_path` or `upstream` path, a Git path, or a document's work title |
| `licences` | no | `{SPDX id: {...}}`, added to the [built-in licences](#licences) or replacing one |
| `licence_files` | no | `{file name: from}`: more files to copy into `licences/` |
| `repositories` | for `git` | `{name: {"title", "version"}}`: the project's name and the version label to show, such as a release tag |
| `sphinx_builds` | for Sphinx pages | `{build: {"repository", "docs_dir", "packages", "python", "conf_file", "must_not_install", "overrides", "python_path", "package_root"}}`: see [Sphinx](#sphinx) |
| `guest_packages` | no | A `packages.txt` of the course's guest, relative to `manuals/`. Every page with `command` and without `not_in_guest` must come from the guest's version |
| `limits` | no | Size limits in bytes: `page`, `pages_total`, `search`, `index` |
| `notice_md`, `licences_md` | no | Course wording for `NOTICE.md` and `LICENCES.md`: `{"intro", "footer"}` and `{"requirements"}`. `{converted_on}` is replaced by the date |
| `partial_sources` | no | Debian source packages too large to unpack whole: only the files the set reads are taken from them (a document's path, a man page's `upstream` files, licence evidence and licence files), and the build stops if a Debian patch touches one. Default `["linux"]` |
| `kernel` | no | Network Lab's form of one `document` from a Debian source package. New sets use a `document` page instead |

A `from` names where a file comes from: `src:<source package>:<path>`,
`git:<name>:<path>`, `common:<name>` (Debian's `/usr/share/common-licenses`),
`course:<path>` (relative to `manuals/`) or `shared:<name>` (this folder's
`licence-texts/`).

Every page has `licence`:

```json
{"spdx": "CC-BY-4.0", "read_from": "LICENSE and src/license.adoc",
 "note": "why this licence applies", "url": "https://creativecommons.org/licenses/by/4.0/",
 "evidence": [["LICENSE", "Attribution 4.0 International"]], "file": "optional, a name in licences/",
 "extra_files": ["optional: more licence files the notice links to"]}
```

Each `evidence` pair is a place and a string that must be found there, or the build
stops and asks for a review. The place is `page` (the page's own source), a path
in the Debian source package or Git repository, or `upstream:<path>`.

Every page has `copyright`, which says what the notice block shows:

| Field | Kinds | Shows |
| --- | --- | --- |
| `header` | `man`, `source` | The source's leading comment block, verbatim |
| `debian_stanza` | `man`, Debian `document` | The Copyright field of that `Files:` stanza of `debian/copyright`, which must be machine-readable (DEP-5) |
| `debian_file` | `man`, Debian `document` | `debian/copyright` whole and verbatim, for a package whose file is not machine-readable |
| `sections` | `man` | Links to the page's own sections, such as `AUTHORS` and `COPYRIGHT` |
| `inline_licence` | any | The page's licence file, verbatim (required for MIT, BSD and PSF-2.0 Git pages, whose notice must go with every copy) |

A `man` page needs at least one of `header`, `sections`, `debian_stanza` and `debian_file`,
so that its notice names the copyright holders or authors (LC-5). Nothing else names them:
the tool never writes a name of its own. A page whose licence is stated in
its own header (the Linux man-pages licences, and any licence with `header_marker` or
`per_page: header`) needs `header`. `check.py` compares the header in the notice with
the committed page's, verbatim.

What each one must hold, or the build stops and `check.py` fails:

- `header`: a copyright line (the word "copyright", in any case, as a whole word) or an
  author line, a comment line that starts `Author:` or `Authors:` and names someone
  (ipvsadm(8)). Prose such as "Written by" is not enough. An author line counts only when
  its value starts with a letter, has a word of two or more letters, and holds no
  placeholder: FIXME, TODO, TBD, TBA, TBC, XXX, unknown (also inconnu, desconocido,
  unbekannt), none, N/A, anonymous, nobody, placeholder, "your name", John or Jane Doe, "see"
  or the word author itself, and is not just name, various, somebody, someone, maintainer,
  root, NN or XX (so DocBook's `Author: [FIXME: author] …` and `[see the "AUTHORS" section]`,
  `$Author$`, `-` and `TBD` do not). No author line counts in a generator's header (a
  `Generator:` line, "DO NOT EDIT", "Generated from" or "Generated by"), whose author line is
  the generator's template. This check is a floor: the header is shown verbatim, and the
  reviewer of the set confirms that it names real people. A header that names nobody is
  shown only when it carries the licence; name the authors another way.
- `debian_stanza`: Debian's copyright file must be machine-readable, and must have that
  `Files:` stanza. The notice shows its Copyright field, which `check.py` compares with
  the committed copy of the file.
- `debian_file`: Debian's copyright file must not be machine-readable (a DEP-5 file says which
  stanza covers the page: use `debian_stanza`). A file is machine-readable when its first field
  is `Format:` or the older `Format-Specification:`, in any case, after any byte order mark.
  It must have a copyright line for the package itself: the word "copyright" and a year on one
  line, which is not the FSF's line of a licence text pasted into the file, and is not the
  Debian packaging's (the line, or the heading it is indented under, names Debian or
  packaging, as in "The Debian packaging is:"). The notice says, in a fixed sentence, that the
  file is not machine-readable, so that the holders it lists are the package's, not this
  page's alone, and then shows the whole file verbatim. `check.py` requires that sentence
  right before the file, compares the file with the committed copy, and requires the same
  note in the page's row in `LICENCES.md`. Use it when the package's file is the record of
  who holds the copyright, as for nfs-utils' exports(5) and nfs(5) in Debian 12, which name
  no one. It may also go with `sections` (keepalived.conf(5), socat(1)). The check is a floor:
  the reviewer of the set confirms that the lines it found name the upstream holders.
  `debian_stanza` and `debian_file` cannot both be set.

When none of these names anyone, the page cannot ship: leave it out with the reason
(`left_out`).

`man` page (as in Network Lab):

```json
{"name": "write", "section": "2", "binary": "manpages-dev", "source": "manpages",
 "deb_path": "usr/share/man/man2/write.2.gz", "upstream": ["man2/write.2"],
 "licence": {"spdx": "Linux-man-pages-copyleft", "read_from": "the page's SPDX header line; the text is LICENSES/Linux-man-pages-copyleft.txt",
             "evidence": [["page", "SPDX-License-Identifier: Linux-man-pages-copyleft"],
                          ["LICENSES/Linux-man-pages-copyleft.txt", "Permission is granted to make and distribute verbatim copies"]]},
 "copyright": {"header": true}}
```

In Debian 12 (man-pages 6.03) most section 2 and 3 pages carry an SPDX line in their header
and no licence text: the text is in the source package's `LICENSES/` directory. A few older
pages still carry it between `%%%LICENSE_START(...)` and `%%%LICENSE_END`, as Network Lab's
section 7 pages do. Read each page's header: libc pages are under several licences
(`Linux-man-pages-copyleft`, `GPL-2.0-or-later`, `BSD-4-Clause-UC` and others).

Optional: `command` (the tool the page is for), `not_in_guest`, `aliases`, and
`converted_on`, the date in this page's note of changes when it was converted later than
the rest of the set (`YYYY-MM-DD`; a man page only, not Network Lab's `kernel` document).
The id is `<name>.<section>`.

`document` page from Git, in AsciiDoc:

```json
{"kind": "document", "id": "riscv-rv32i", "repository": "riscv-isa-manual", "path": "src/unpriv/rv32.adoc",
 "format": "asciidoc", "title": "RV32I Base Integer Instruction Set", "description": "…",
 "taken": "the chapter \"RV32I Base Integer Instruction Set\", whole, from Volume I (Unprivileged)",
 "attribution": {"title": "The RISC-V Instruction Set Manual, Volume I: Unprivileged Architecture",
                 "authors": "Editors Andrew Waterman and Krste Asanović, RISC-V International",
                 "copyright": "the copyright lines as the manual states them"},
 "attribute_files": ["src/symbols.adoc"], "attributes": {"sectnums": ""},
 "licence": {"spdx": "CC-BY-4.0", "read_from": "…", "evidence": [["LICENSE", "Attribution 4.0 International"]]},
 "copyright": {}}
```

`attribute_files` are read for their `:name: value` lines only (a chapter often uses
attributes that the manual's main file sets); their text is not shipped as page
text, but they are committed with the source. Includes resolve from the chapter's
own directory, as they do when the main file includes it, or from `base_dir`.
Images resolve from `images_base` (default: the chapter's directory) and are shown
from the committed copy in `source/`. Every file the chapter includes, and every
image it shows, is a used file: pin it with a `file` line (`UPDATE_LOCK=1` finds
them). Asciidoctor runs none of the project's extensions, except the files a page
lists in `extensions`, such as the RISC-V manual's `src/lib/macros.rb`, whose macros
(`insn:add[]`, `csr:mstatus[]`) write instruction and register names; without it they
show as source text. Asciidoctor runs a listed file in-process, so only an
extension the owner has reviewed and approved may run: each is recorded, by
repository, path and SHA-256, in `render.py`'s `APPROVED_EXTENSIONS` and in
`docs/licensing/review-history.md`. The only one is the RISC-V ISA manual's
`src/lib/macros.rb` at `2c955229`, approved on 2026-12-28; a new extension, or a
new pin that changes one, needs the owner's approval first. Each listed file must
be approved and in the repository, is pinned with a `file` line, committed with the
page's source and linked from its notice, and the notes say it ran; `render.py`
refuses an unapproved one and `check.py` checks all four. It runs in the render container with no network, as a
Sphinx project's own extension does. Register and bytefield
diagrams and citations can be drawn and formatted by this tool (see
[Diagrams and citations](#diagrams-and-citations)); formulas, and the diagrams of
other tools, show as their source text, and the page's rendering notes say so.
A cross-reference to a part of the work that is not in the set becomes plain text.
A `document` from a Debian source package has `source`, `binary` and `path` in
place of `repository` and `path`, and `"format": "rst"`. docutils converts it with file
insertion and raw content turned off (`.. include::` and `.. raw::` stop the build), and
any message docutils reports stops the build too, so none goes into the page.

### Diagrams and citations

A `document` in AsciiDoc may add:

| Field | Meaning |
| --- | --- |
| `draw` | `["wavedrom", "bytefield"]`: the page's blocks of those tools (`[wavedrom, , svg]` register diagrams, `[bytefield]`) are drawn at build time as inline SVG. A tool named here with no block in the page stops the build |
| `bibliography` | A BibTeX file in the repository, such as `src/resources/riscv-spec.bib`: `cite:[key]`, `cite:[a, b]`, `cite:[key(p. 4)]` and `citenp:[key]` become author-year citations linked to a list of the works the page cites, written where the page has `bibliography::[]`, or else at its end under the heading "Bibliography". The file is pinned and committed with the page's source |

The tools (in `render.py`'s `RENDERERS`) are npm packages that `draw.js` runs with
Node, in the render container with no network. `packages.lock` may pin no npm package
but the tools' own, and `draw.js` lets a module load only from the folder they were
unpacked into (or Node's built-in modules), whether a tool reaches it with `require()`
or `import()` (`draw-guard.mjs`), so no unpinned module loads, such as the `node-*`
packages that Debian's Node installs:

| Tool | Draws | Packages, as pinned | Licences |
| --- | --- | --- | --- |
| WaveDrom 3.11.1 | Register diagrams only (`{reg: [...]}`); a timing diagram stops the build | wavedrom 3.11.1, bit-field 1.12.0, onml 2.5.0, json5 2.2.3, tspan 0.4.0, logidrom 1.3.0, estraverse 5.3.0, sax 1.8.1 | MIT; estraverse BSD-2-Clause; sax BlueOak-1.0.0 |
| bytefield-svg 1.12.0 | bytefield diagrams | bytefield-svg 1.12.0 (its two dependencies are for its command line, which is not used) | EPL-2.0, with bundled EPL-1.0 code; run at build time only, as the owner approved on 2026-12-28 |

Nothing of a tool is in the set. `draw.js` parses the tool's SVG and writes it again
with only drawing elements (`svg`, `g`, `line`, `rect`, `path`, `polyline`, `polygon`,
`circle`, `ellipse`, `text`, `tspan`) and presentation attributes, each value of the
kind `svg-rules.json` gives it, the rules `check.py` checks the set against too. A `style` attribute
(bit-field writes one for a field's fill) becomes the same attributes, and anything else
stops the build: a style sheet, script, link, comment, `title`, `desc` or class name of
the tool's never reaches the page. The diagram's title becomes its caption, "Figure N.",
numbered as Asciidoctor numbers images. Each page's notes name the tool, its version and
licence, and `LICENCES.md` and `NOTICE.md` list every tool with its packages.

Citations are formatted by `bib.rb`, this tool's own BibTeX reader, not by
asciidoctor-bibtex (the owner's decision of 2026-12-28): no third-party code runs to
format them. It reads `@string`, `#`, `crossref` and the usual LaTeX accents and
escapes; a LaTeX command it does not know, or a key the file does not have, stops the
build. An entry shows its authors as written, the date, title, where it appeared,
publisher, address (or `location`), note, DOI and URL (`bib.rb`'s `SHOWN`). Two entries
with the same author-year label get a, b, ... in the order of their titles. The notes
say the citations were formatted by this tool from the committed file, which fields the
list shows, and any other field of a cited entry, which it does not show (such as
`abstract`). `check.py` checks that the file is committed and listed with the page and
that the notes say so.

### Sphinx

A `document` with `"converter": "sphinx"` is one page of a Sphinx project, such as
Numba's, NumPy's or Python's documentation. (`"converter": "asciidoctor"` is the
default for a document from Git. Sphinx is a converter, not a `format`: `"format":
"sphinx"` is refused.) Each page names the build it belongs to, and each build is an
entry in the top-level `sphinx_builds`:

```json
"sphinx_builds": {
  "numba": {"repository": "numba", "docs_dir": "docs/source", "conf_file": "sphinx/numba_conf.py",
            "python": "3.12.7",
            "packages": {"numba": "0.68.1", "numpy": "2.0.2", "sphinx": "5.3.0", "docutils": "0.16", "numpydoc": "1.5.0"},
            "must_not_install": ["numba-cuda"]}
}
```

| Field | Meaning |
| --- | --- |
| `repository` | The `git` repository (default: the build's name) |
| `docs_dir` | The directory with the project's `conf.py` |
| `packages` | `{name: version}`: what the build installs, at exact versions: Sphinx, every extension the configuration loads, and the documented package when autodoc imports it. `UPDATE_LOCK=1` pins them and everything they depend on as `pip` lines (wheels only) |
| `python` | Optional exact Python version, such as `3.12.7`. uv, pinned by a `pip _uv/uv` line, installs it; uv checks the download against the SHA-256 its release carries. Without it the build uses the container's Python (Debian 12: 3.11) |
| `conf_file` | Optional: the course's own `conf.py`, a path in the course's `manuals/` folder, used in place of the project's when that cannot run as it is (Numba's needs a Git checkout with history). It can run parts of the project's file, which is at `$MANUALS_UPSTREAM_CONF`; `$MANUALS_DOCS_DIR` is the pinned `docs_dir` and `$MANUALS_REPOSITORY` the checkout. Each page's notes name the file and its SHA-256. It is committed at `source/course/<conf_file>` and linked from every page of the build |
| `must_not_install` | Distributions that must not be in the build, such as `numba-cuda`, which is released separately and would replace `numba.cuda` and its docstrings with its own, so the pages would document numba-cuda's version, not the pinned Numba's. The lock and the build both refuse them. A build with Numba (in `packages`, pinned as a dependency, or importable through `python_path`) refuses `numba-cuda` even when this does not list it |
| `overrides` | Sphinx settings, as `-D` would set them |
| `python_path` | Repository directories put on `sys.path`, when the documented package is imported from the checkout rather than installed |
| `package_root` | Where the installed package's files are in the repository (default the top) |

Other keys (for example `upstream_pins` or `extensions`, to record what upstream uses)
are kept for readers and ignored by the tool.

A page:

```json
{"kind": "document", "converter": "sphinx", "id": "numba-cuda-memory", "repository": "numba",
 "path": "docs/source/cuda-reference/memory.rst", "title": "Memory Management", "description": "…",
 "taken": "…", "attribution": {…}, "licence": {…}, "copyright": {…},
 "sphinx": {"conf": "numba", "autodoc_files": ["numba/cuda/api.py", "numba/cuda/cudadrv/devicearray.py"],
            "uses": ["docs/source/conf.py (the text of the cuda-deprecated directive)"]}}
```

| `sphinx` field | Meaning |
| --- | --- |
| `conf` | The build in `sphinx_builds` (default: the page's repository) |
| `autodoc_files` | Every repository file whose docstrings the page shows. Each is pinned and committed, and an installed copy must have the same bytes as the file at the pinned commit |
| `uses` | Other repository files the page's text comes from, each `"path (why)"`: a configuration that holds text, a project extension |
| `autosummary` | For a page that autosummary writes for one object, such as `numpy.ones`: the object's full name. `path` is then the file that holds its docstring |
| `template` | With `autosummary`: the template file the page is written from |
| `platform_text` | What on the page depends on the machine that builds it, such as NumPy's "Alias on this platform (Linux x86_64)". Required when the page names the build machine, refused when it does not |

The build makes a copy of `docs_dir`, puts the course's `conf.py` in it if there is one,
and builds only the listed pages (Sphinx's `include_patterns`, and a page of its own that
lists them and the autosummary objects). Pages that a listed page's autosummary writes
are built too, but not shipped. It uses Sphinx's plain `basic` theme, so the page body is
found the same way in every project, and runs with `PYTHONHASHSEED=0`, `LC_ALL=C.UTF-8`
and `SOURCE_DATE_EPOCH` from `converted_on`, in the container on `linux/amd64`, so the
output is the same on every run.

The configuration that ran is committed and linked with every page, since it can add
text (`rst_prolog`, `rst_epilog`, substitutions, docstring handlers). That means the
project's `conf.py` whenever it runs: always without `conf_file`, and when the course's
file reads `$MANUALS_UPSTREAM_CONF`. A project's own Sphinx extension (a file of the
repository) must be in the page's `sphinx.uses`, or the build stops.

Intersphinx is off: the build sets `intersphinx_mapping` to `{}` and disables its roles,
and the whole render step runs in a container with no network (`build.sh` fetches the
pinned inputs in one container, then renders in a second one made from it, with
`--network none`). A reference that only another project's inventory would resolve gets
its title from the pinned source, or stops the build; a page with a link that an
inventory made stops the build too.

What the build changes, and what it checks:

- A reference (`:ref:` or `:doc:`) to a section or page outside the set gets the title
  Sphinx gives it in the whole project, read from the target's source, so the text is
  the same as upstream. It is shown as text, the note counts them, and the files the
  titles come from are committed. A reference whose title cannot be found stops the
  build.
- Links to listed pages point to them; other links into the manual become plain text.
  Sphinx's heading links (`¶`) are removed. Images are shown from the committed source;
  an image the build generates (a plot) is left out and noted.
- Every file a page was made from is pinned and committed: its source, the files it
  includes, its images, the template, `autodoc_files` and `uses`. Every object the page
  documents (autodoc and autosummary) must have its docstring's text in the files the
  page lists: every line of 16 or more characters must be found in one of them (lines
  may come from different files). That is the file that defines it, or the file that sets its docstring
  (NumPy's `add_newdoc`), or, for a compiled object, the C file its docstring is written
  in (`.c`, `.h`, `.c.src`; adjacent string literals are joined). A line may fill a
  template line of the file (`"Scalar {} identical to ...".format(...)` or `%s`) when
  the template's fixed text is at least half of the line. If a line is in none of
  them, the build stops, lists every such object, and names the first line not found.
  NumPy's decorators add text from other files too: `numpy.ones` needs
  `numpy/_core/overrides.py` for its `like` parameter. A
  docstring an object inherits from another project (NumPy's `generic.__reduce__` has
  none of its own, so Python shows CPython's "Helper for pickle.") is in none of the
  page's files, so it stops the build too.
- After the build, the page's text must not change.
- `check.py --reconvert` cannot run Sphinx outside the build's pinned environment. It
  compares a Sphinx page's text with the `text_sha256` the build stored; `build.sh
  manuals --verify` builds the set again and compares it with the committed one.

What a project's build needs is the course's to find and pin. Numba's and NumPy's
documentation import the package (autodoc and their own extensions): its wheel goes in
`packages`, and no GPU is needed. A build that needs a program outside Python, such as
Graphviz or LaTeX, needs it added to `stage.sh`.

`source` page:

```json
{"kind": "source", "id": "xv6-kernel-proc.c", "repository": "xv6-riscv", "path": "kernel/proc.c",
 "description": "Processes: allocation, fork, exit, wait and the scheduler",
 "licence": {"spdx": "MIT", "read_from": "LICENSE", "file": "xv6-riscv-LICENSE.txt",
             "evidence": [["LICENSE", "Permission is hereby granted, free of charge"]]},
 "copyright": {"inline_licence": true}}
```

Ids are `[A-Za-z0-9_][A-Za-z0-9._-]*` and unique in the set. A man page's id is
`<name>.<section>`, such as `_exit.2`.

### Licences

Built in, by SPDX id. A course adds others in `licences`:

| SPDX id | Text shipped as | From |
| --- | --- | --- |
| `GPL-1.0-or-later` | `GPL-1.0.txt` | Debian's `common-licenses/GPL-1` |
| `GPL-2.0-only`, `GPL-2.0-or-later` | `GPL-2.0.txt` | Debian's `common-licenses/GPL-2` |
| `CC-BY-SA-4.0` | `CC-BY-SA-4.0.txt` | `licence-texts/` here (SPDX License List data) |
| `CC-BY-4.0` | `CC-BY-4.0.txt` | `licence-texts/` here (SPDX License List data) |
| `Linux-man-pages-1-para` | `Linux-man-pages-1-para.txt` | The `VERBATIM_ONE_PARA` block of the pages' headers; must be the same in every page |
| `Linux-man-pages-copyleft` | `Linux-man-pages-copyleft.txt` | `LICENSES/Linux-man-pages-copyleft.txt` in the `manpages` source package |
| `BSD-4-Clause-UC` | `BSD-4-Clause-UC.txt` | `LICENSES/BSD-4-Clause-UC.txt` in the `manpages` source package |
| `BSD-4-Clause-Shortened` | `BSD-4-Clause-Shortened-<source package>.txt` | The page's whole header |
| `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `PSF-2.0`, anything else | the page's `licence.file` | Required: the project's own file, through `licence_files` |

`MIT`, `BSD-2-Clause`, `BSD-3-Clause` and `PSF-2.0` must go with every copy: a Git
page under one needs `copyright.inline_licence`. (A Debian page's text is in its
package's `debian/copyright`, which ships with it.) `PSF-2.0` also asks that its
copyright notice be kept: the page needs `attribution.copyright` or `copyright.header`.

The tool does not keep the GNU Free Documentation License's rules (invariant
sections, cover texts, the history section). A page under `GFDL-*`, or whose source
mentions "GNU Free Documentation License", "Invariant Sections" or "Front-Cover
Texts", stops the build unless its `licence.gfdl_approved` records the owner's
approval as `{"by": who approved it, "date": "YYYY-MM-DD", "kept": where the course
keeps those rules for the page}`. Anything else there, `true` included, stops the
build too. The check fails on a page of a built set under `GFDL-*`, or whose
committed source mentions those markers, without such a record. See rule LC-11 in
[the licensing checklist](../../docs/licensing-checklist.md).

A licence entry is `{"name", "file", "from", "header_marker", "title", "per_page", "share_alike", "adaptation", "url", "inline", "copyright_line"}`:
`adaptation` is a sentence the notice adds about the HTML version's terms;
`file` may contain `{source}` or `{id}`; `header_marker` takes one text from the
pages' headers (`title` heads the file); `"per_page": "header"` takes each page's
whole header.
A page whose licence is not built in and has no entry stops the build. Do not
guess a licence: move the page to `left_out` with the reason.

### Paths and names

Every path in `pages.json` and `packages.lock` (`path`, `deb_path`, `upstream`,
`licence.file`, `extra_files`, `licence_files` and their sources, the `sphinx` and
`sphinx_builds` paths, and the lock's `file` lines) must be relative, with no `..`:
anything else stops the build. Ids, repositories and package names are plain names
(letters, digits, `.`, `_`, `+`, `-`), and a `git` line's URL must be `https://`. The
build also refuses to write any file outside its output folder.

## Output

The format is shared with the reader in [`platform/shell`](../shell/README.md).
A reader ignores fields it does not know.

| File | What it is |
| --- | --- |
| `pages/<id>.html` | One HTML fragment per page (no `<html>` or `<head>`) |
| `index.json` | The list of pages, their anchors and their licences |
| `search.json` | Compact search data |
| `licences/` | Every licence text, and `licences/debian/<source>_<version>.copyright.txt` for each Debian source package |
| `source/` | The unmodified source of every page: `<package>-<version>/…` for Debian, `<repository>-<commit 12>/…` for Git |
| `NOTICE.md` | Every page with its licence, licence text and source; any acknowledgement a licence asks for |
| `LICENCES.md` | The licence review: one row per page, where its licence was read, and the documents left out |
| `checksums.json` | The SHA-256 of every other committed file, as the build wrote it. `check.py` requires it and checks each file, so a source, licence or page changed after the build (or a file added) is caught |

### A page

```html
<article class="man-page" data-page="ip.8" lang="en">
  …the converted text, with an id on every heading and option…
  <footer class="man-notice" id="licence-notice">…</footer>
</article>
```

The article's class adds `kernel-doc` for Network Lab's kernel document,
`doc-page` for a `document` and `source-page` for a `source`. A `source` page is

```html
<h1 class="source-title" id="top">kernel/proc.c</h1>
<pre class="source-code"><code><span class="line" id="L1">#include "types.h"</span>
<span class="line" id="L2"></span>
…</code></pre>
```

with no line numbers in the text: the reader draws them from the ids. A function
definition also gets `<span class="sym" id="<function>"></span>` at the start of
its line. Links between pages are relative (`<a class="xr" href="tcp.7.html">`),
and the notice block links to `../licences/` and `../source/`. A `document` may show
images from `../source/`. These paths stay relative: the reader makes `img`, `srcset`,
`source`, `poster` and SVG `href` addresses whole against the page's own address.

A page holds nothing the shared reader (`platform/shell/src/manual-reader.mjs`) refuses:
no `script`, `style`, `link`, `meta`, `base`, `iframe`, `frame`, `frameset`, `object`,
`embed`, `applet`, `noscript` or `template` element, no SVG `animate`,
`animateMotion`, `animateTransform` or `set`, no `style` attribute, no event handler
attribute (`on…`), and no `javascript:`, `vbscript:` or `data:text/html` address.
`check.py` refuses each of them. When a converter's output has one that holds no
text (a style sheet in an inline SVG, SVG animation, a script, `link`/`meta`/`base`,
an event handler or a script address), `render.py` removes it and lists it in the
page's notes. An element that can hold text (`iframe`, `object`, `noscript`,
`template` and the like) stops the build: leave that page out. An SVG that AsciiDoc
puts inline (`opts=inline`) is pinned and committed like an included file.

A drawn diagram is

```html
<div id="…" class="imageblock diagram" data-drawn="wavedrom">
<div class="content"><svg xmlns="http://www.w3.org/2000/svg" …>…</svg></div>
<div class="title">Figure 1. …</div>
</div>
```

and its index entry has `renderers`: `[{"tool", "name", "version", "licence", "drew"}]`.
A page with citations has `bibliography`, the committed BibTeX file.

The notice block always ends the article. It holds the copyright and authors, the
licence linked to its text, the package or repository and exact version, links to
the unmodified source and to the same file online, and a dated note:
"Converted from the original … to HTML [with <converter and version>] on YYYY-MM-DD: … added; text unchanged."
naming the course that converted it. A `document` adds what was taken and the
attribution its licence asks for.

### `index.json`

```json
{"format": 1, "converted_on": "2026-12-27", "distribution": "…",
 "packages": [{"kind": "bin", "package": "…", "version": "…", "sha256": "…"}, …],
 "pages": [ … ]}
```

`kernel` is present only for Network Lab's kernel document. `packages` has one
entry per lock line: `git` lines give `url` in place of `sha256`.

Every page entry has:

| Field | Meaning |
| --- | --- |
| `id`, `file` | The page id and `pages/<id>.html` |
| `kind` | `document` or `source`. Absent means `man` |
| `title` | What the reader shows: `ip(8)`, a chapter title, or a file's path |
| `name`, `section` | For `man`, the name and section. Otherwise the id and `""`; Network Lab's kernel document has `kernel` |
| `description` | One line |
| `aliases`, `command`, `in_guest` | `man` only; `[]`, `null` and `null` otherwise |
| `anchors` | `[{"id", "label", "kind"}]`: `kind` is `section`, `term` (an option or a defined term) or `symbol` (a function in a `source` page). Every id is in the page. Line ids (`L1`…) are not listed |
| `links_to` | Ids of the pages this page links to |
| `licence`, `licence_file`, `licence_read_from` | The SPDX id, its text in `licences/`, and where it was read |
| `source_url`, `source_files` | The source online, and the committed unmodified copies |
| `package`, `version` | The Debian binary package and version, or the repository name and its version label |
| `deb_sha256`, `source_package`, `source_version`, `debian_copyright_licence` | Debian pages only |
| `repository`, `commit`, `path`, `sha256` | Git pages only: the repository URL, the full commit, the file's path and its SHA-256 |
| `text_sha256` | Sphinx pages only: the SHA-256 of the page's text as the build made it, which `check.py` compares |

### `search.json`

`{"format": 1, "pages": [{"id", "t", "d", "h", "o", "c"}]}`: title, description,
headings `[[label, id]]`, options and terms (and a `source` page's functions)
`[[label, id]]`, and one short text chunk per anchor `[[id, text]]`.

## What the check enforces

`check.py` fails when any of these is not so (the rule each one keeps):

- Every page ends with its notice block, with a licence link whose file exists,
  a link to a committed source file that exists, an online source link, and the
  dated note of changes naming the converter, dated with the page's own `converted_on`
  or else the set's (LC-5).
- A man page whose notice shows its header has that header verbatim, and the header
  has a copyright line (the word "copyright", in any case, as a whole word) or an
  `Author:` or `Authors:` line. `render.py` stops on such a page too (LC-5).
- A Debian page's copyright lines from `debian_stanza` are that stanza's, in a
  machine-readable file. A page with `debian_file` shows the whole file, verbatim, after the
  sentence that says it names the package's holders, and its row in `LICENCES.md` says the
  same; the file is not machine-readable and has a copyright line for the package itself. A
  notice shows the whole file only when `pages.json` asks for it. `render.py` stops on these
  too (LC-5). `check.py` compares these with the committed copy of Debian's copyright file in
  `licences/debian/`, not with the source package: a rebuild (`build.sh --verify`) is what
  catches a committed copy that was changed.
- A `document` notice names the work's title, its authors or copyright, what was
  taken, and the licence URL and disclaimer for a CC licence (LC-5).
- An `inline_licence` notice holds the licence file verbatim. A Git page under MIT
  or a BSD licence must have one: those licences ask for their notice in every copy (LC-5).
- Every licence file and every Debian copyright file a page uses exists and is
  not empty (LC-8).
- Every page is listed in `NOTICE.md` and `LICENCES.md`, and every left-out
  document is listed with its reason in `LICENCES.md` and is not in the set (LC-8, LC-9).
- A `source` page's text is exactly its committed source file, and every Git file
  committed under `source/` matches the SHA-256 in `packages.lock` (LC-6, LC-7).
- Links and anchors resolve, ids are unique, sizes are under the limits, and
  pages marked as in the guest match the guest's package versions.
- Every drawn diagram is from a tool the page's entry and `draw` name, as many as the
  entry says, and each tool is listed with its version and licence in `LICENCES.md` and
  `NOTICE.md`. A diagram holds only the drawing elements and attributes above, each
  value of its kind in `svg-rules.json` (numbers, colours, path data and so on; no
  `url(` or `javascript` anywhere), no comment, processing instruction or CDATA
  section, and no text but numbers and text found in the page's committed source
  files; no word that names a tool, its makers or a licence, in its text or its
  attributes, even where the page's source names the tool. `pages/` holds only the
  pages, so no tool's style sheet, font or script ships.

`render.py` stops the build when the licence evidence is not found (LC-4), when
a licence is not known (LC-9), or when adding ids and links changes the visible
text (LC-6). With `--reconvert`, `check.py` also converts the committed sources
again and compares the text, when mandoc or Asciidoctor is installed.

## Network Lab

Network Lab's set rebuilds with this tool. Its `pages.json` needs
these fields added, which hold its own wording, licence names and files, and size
budgets; nothing else changes: `platform`, `course`, `licences` (the names of the
licences that are not built in, and the per-page header of `BSD-4.3TAHOE`),
`licence_files`, `guest_packages`, `notice_md`, `licences_md`, `limits`, and the
kernel document's `description`. [`tests/network-lab.json`](tests/network-lab.json)
has them, and [`tests/network_lab_rebuild.sh`](tests/network_lab_rebuild.sh)
rebuilds a checkout of network-lab into a temporary folder and compares it, byte for
byte. Network Lab's own build differed from this tool in two ways, which its set
built with this tool has: it ended some search excerpts in a scrap of markup (such as
`<h1 class="Sh"`), and it dropped tbl's rule under a table's first row, which this
tool keeps as `<tr class="tr-rule">` (keepalived(8)). The script accepts an excerpt
that is the committed one without its scrap, and checks that nothing else in
`search.json` differs.

## Files here

| File | What it is |
| --- | --- |
| `build.sh` | Runs the container build, the check, and copies the output |
| `stage.sh` | Runs in the container: downloads and checks the pinned inputs, then `render.py` |
| `render.py` | Converts the pages and writes the set |
| `check.py` | Checks a built or committed set |
| `adoc.rb` | Runs Asciidoctor for `render.py` and lists the files a chapter includes |
| `draw.js` | Draws one diagram with a pinned tool, as static SVG with only drawing in it |
| `draw-guard.mjs` | `draw.js`'s guard for `import()` and ES modules: only the pinned packages load |
| `bib.rb` | Reads a BibTeX file and writes a page's citations and its list of works cited |
| `svg-rules.json` | What a drawn diagram may hold: its elements, attributes and each attribute's kind of value, for `draw.js` and `check.py` |
| `sphinx_build.py` | Runs Sphinx for `render.py`, in the build's environment: titles for references outside the set, and the files each page was made from |
| `licence-texts/` | Licence texts the tool ships: CC BY 4.0 and CC BY-SA 4.0 |
| `tests/` | Unit tests with small fixtures, and the Network Lab rebuild |
