# Notices for the manual set used in the shell's tests

This folder is a test fixture of `@lab-platform/shell`. Three of its pages, with their licence texts, Debian copyright
files and unmodified sources, are copied unchanged from Network Lab's manual set (`manuals/` in
[snowch-labs/network-lab](https://github.com/snowch-labs/network-lab) at `ec7d5b8`), whose notices follow. The pages
were converted to HTML there on 2026-12-27: anchors and links were added; the text is unchanged. Each page's notice
block gives its copyright lines, its licence and links to its unmodified source.

| Page | Package | Licence | Licence text | Source |
|---|---|---|---|---|
| ip(8) | iproute2 6.1.0-3 | `GPL-2.0-only` | [GPL-2.0.txt](licences/GPL-2.0.txt) | [iproute2-6.1.0-3/installed/usr/share/man/man8/ip.8](source/iproute2-6.1.0-3/installed/usr/share/man/man8/ip.8) |
| ip-route(8) | iproute2 6.1.0-3 | `GPL-2.0-only` | [GPL-2.0.txt](licences/GPL-2.0.txt) | [iproute2-6.1.0-3/installed/usr/share/man/man8/ip-route.8](source/iproute2-6.1.0-3/installed/usr/share/man/man8/ip-route.8), [iproute2-6.1.0-3/upstream/man/man8/ip-route.8.in](source/iproute2-6.1.0-3/upstream/man/man8/ip-route.8.in) |
| ping(8) | iputils-ping 3:20221126-1+deb12u1 | `BSD-3-Clause` | [iputils-LICENSE.BSD3.txt](licences/iputils-LICENSE.BSD3.txt) | [iputils-20221126-1+deb12u1/installed/usr/share/man/man8/ping.8](source/iputils-20221126-1+deb12u1/installed/usr/share/man/man8/ping.8), [iputils-20221126-1+deb12u1/upstream/doc/ping.xml](source/iputils-20221126-1+deb12u1/upstream/doc/ping.xml) |

[`LICENCES.md`](LICENCES.md) has network-lab's licence review rows for these three pages: where each licence was
read. The pages link to some pages that the fixture does not have (`ip-address.8`, `ip-link.8`, `ip-rule.8`,
`ip-neighbour.8`, `ip-netns.8`, `ss.8`); those links are left as they are, unchanged, and lead nowhere in the tests.

The other pages were written for the shell's tests and are under the MIT licence of this repository:
`demo-guide.html` (a chapter of a project's manual), `figures.html` (a chapter with a figure, whose two images are
`source/demo-figures/figure.svg` and `figure-2x.svg`), `src-count.c.html` (a source file), `rules.1.html` (tbl's rules, and a licence text in the notice), and pages that the reader
must refuse or must clean, which are never shown to a learner: `lost.1.html` (no notice), `trailing.1.html` (text
after the notice), `hidden.1.html` and `tiny.1.html` (a notice that is not shown), `styled.1.html` (a style sheet),
`scripted.1.html` (a script) and `handlers.1.html` (event handlers and a `javascript:` link, which the reader removes).
