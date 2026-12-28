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
| `debian/demo-tools/` | A source package with one manual page, `demo(1)`, and its `debian/copyright` |
| `debian/demo-docs/` | A source package with a reStructuredText document and a manual page whose header carries its licence |
| `git/book/` | A project manual in AsciiDoc: a chapter that includes a file, shows an image and sets attributes |
| `git/proj/` | A project with an MIT `LICENSE` and a C file |
| `git/pydoc/` | A Sphinx project: two pages, an include, an image, and autodoc reading a docstring from `fixpkg` |
