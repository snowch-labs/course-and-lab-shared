# Licences and notices

What this component contains, who holds the rights, and the licence text that
covers it. This file reports what the source files say; it grants nothing.

## Code extracted from cuda-python-lab

The [manifest](../manifest.json) identifies the private source as
`snowch/cuda-python-lab` at `3ced65a` and records the original file hashes.
The source files that carry a header say
"Copyright © 2026 Christopher Snow."; those headers are kept. The sources
`src/runtime-recovery.mjs`, `src/runtime-recovery.css`, `src/experiment-state.mjs`
(now `src/restart-participant.mjs`), `scripts/retain-releases.mjs` and
`tests/offline.test.mjs` have no header at the top; none was added to their copies.

The original cuda-python-lab snapshots at `3ced65a` and `445a594` had no
root licence file. Christopher Snow's project code in this shared repository
is now covered by its [MIT licence](../../../LICENSE). Third-party materials
retain their own terms, including the Material Symbols terms below.

The [extraction report](../../docs/extraction-shell.md) identifies
`snowch/cuda-cpp-lab` at `ed30ac7` as a design reference. Its licence
at that revision read "All rights reserved". No file was copied from it.

## New code

`src/backends.mjs`, `src/config.mjs`, `src/manuals.mjs`, `src/manuals.css`,
`presets/`, `demo/`, `scripts/manifest.mjs` and the new tests were written for
this component. The new modules in `src/` and the preset carry the same
copyright line as the extracted code; the demo, the manifest script and some
tests carry none. The repository's MIT licence covers these additions.

## The manual reader

`src/manual-reader.mjs` and `src/manual-reader.css` are generalised from Network
Lab's `site/manuals.mjs` and `site/network-lab.css` at network-lab `ec7d5b8`
([snowch-labs/network-lab](https://github.com/snowch-labs/network-lab)). That code
is under the MIT licence, with this copyright line in network-lab's `LICENSE`:

> Copyright (c) 2026 Snowch Labs

As the MIT licence asks, its copyright and permission notice is kept with the
portions derived from it: network-lab's `LICENSE` at `ec7d5b8` is copied
unchanged to [`network-lab.LICENSE.txt`](network-lab.LICENSE.txt), and the
headers of both files name it. The changes made here, and the rest of the two
files, are under this repository's MIT licence.

## Test fixture: a manual set

`tests/fixtures/manual-set/` is a small manual set for the reader's tests. Three of
its pages, `ip.8.html`, `ip-route.8.html` and `ping.8.html`, are copied unchanged
from Network Lab's `manuals/` at `ec7d5b8`, with their licence texts
(`licences/GPL-2.0.txt`, `licences/iputils-LICENSE.BSD3.txt`), the Debian copyright
files of their packages (`licences/debian/`) and their unmodified sources
(`source/`). They are third-party text under their own licences: GPL-2.0-only for
the iproute2 pages, BSD-3-Clause for ping(8). Each page ends with its notice, kept
whole, and the fixture's `NOTICE.md` lists each page with its licence and source.
Its `LICENCES.md` keeps network-lab's licence review rows for the three pages.
Their entries in `index.json` and `search.json` are network-lab's, unchanged. The
other pages (`demo-guide.html`, `figures.html` with its images in
`source/demo-figures/`, `src-count.c.html`, `rules.1.html`, and the pages that the reader
must refuse or clean: `lost.1.html`, `trailing.1.html`, `hidden.1.html`,
`tiny.1.html`, `styled.1.html`, `scripted.1.html`, `handlers.1.html`) were written
for the tests and are under the repository's MIT licence.

## Material Symbols

`src/header-controls.mjs` embeds the path data of official Material Symbols
Rounded icons (`terminal`, `check`, for the Manuals control `menu_book`, for a
course's Source and licences link `license`, for the Calculator control `calculate`
and, for the Settings control, `settings`). The icons are
© Google, Apache License 2.0. The licence text is `src/header-controls.LICENSE.txt`,
copied unchanged from cuda-python-lab, where it is byte-identical to
`src/icons/material/LICENSE.txt`. That directory's README records the origin:
"Material Symbols Rounded, outlined, weight 400, grade 0. Google
material-design-icons revision 10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7."
The `menu_book` path matches the course's `src/icons/material/menu_book.svg`.
The `license`, `settings` and `calculate` paths are
`symbols/web/license/materialsymbolsrounded/license_24px.svg`,
`symbols/web/settings/materialsymbolsrounded/settings_24px.svg` and
`symbols/web/calculate/materialsymbolsrounded/calculate_24px.svg` at the same
material-design-icons revision.

A course that serves `header-controls.mjs` must serve
`header-controls.LICENSE.txt` beside it; `demo/build.mjs` does, and the demo
footer links to it.

## Not included

No third-party runtime, font or package is bundled. The tests use the
Playwright package already installed on the machine; it is not a dependency.
