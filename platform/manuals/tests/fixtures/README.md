# Test fixtures

Every file here was written for these tests, as part of this repository, under its MIT
licence (see `LICENSE` at the top of the repository). None is third-party text. The
fixtures stand in for a Debian package, a Debian source package and three Git repositories,
so the tests can run `render.py` and `check.py` without Docker or a network.

Some fixtures say they are under another licence (CC BY 4.0, BSD 2-Clause, or a one-paragraph
licence in a page header). That is test data for the licence checks: the claim is made by this
repository's owner about this repository's own test text, and nothing here is shipped
to learners.

| Fixture | Stands in for |
| --- | --- |
| `debian/demo-tools/` | A source package with two manual pages, `demo(1)` and `_exit(2)`, and its `debian/copyright` |
| `debian/demo-docs/` | A source package with a reStructuredText document and a manual page whose header carries its licence |
| `git/book/` | A project manual in AsciiDoc: a chapter that includes a file, shows an image and sets attributes, and a chapter with a register diagram (WaveDrom, in an included `.edn` file as the RISC-V manual has them), a bytefield diagram and citations from its own BibTeX file (`src/refs.bib`) |
| `git/proj/` | A project with an MIT `LICENSE` and a C file |
| `git/pydoc/` | A Sphinx project: pages with an include, an image, references to a page outside the set, autodoc and autosummary reading docstrings from `fixpkg`, and a docstring that names the machine |
| `course-conf.py` | A course's own Sphinx configuration for `git/pydoc/` |
