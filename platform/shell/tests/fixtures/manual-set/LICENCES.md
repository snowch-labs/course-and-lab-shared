# Manual pages: licence review (the fixture's three copied pages)

The three rows of Network Lab's `manuals/LICENCES.md` at `ec7d5b8` for the pages that this fixture copies, unchanged.
They say where each licence was read. The rest of that file is about pages that the fixture does not have.
Where the page's own licence and Debian's copyright file differ, the page's own licence governs.

| Page | Binary package | Version | Source package | Licence (SPDX) | Where it was read | debian/copyright says | Notes |
|---|---|---|---|---|---|---|---|
| [ip(8)](pages/ip.8.html) | iproute2 | 6.1.0-3 | iproute2 6.1.0-3 | `GPL-2.0-only` | debian/copyright, 'Files: *' stanza; upstream COPYING | GPL-2 | The page has no licence header. iproute2's debian/copyright covers it with its 'Files: *' stanza (GPL-2), and upstream's COPYING is GPL version 2. |
| [ip-route(8)](pages/ip-route.8.html) | iproute2 | 6.1.0-3 | iproute2 6.1.0-3 | `GPL-2.0-only` | debian/copyright, 'Files: *' stanza; upstream COPYING | GPL-2 | The page has no licence header. iproute2's debian/copyright covers it with its 'Files: *' stanza (GPL-2), and upstream's COPYING is GPL version 2. |
| [ping(8)](pages/ping.8.html) | iputils-ping | 3:20221126-1+deb12u1 | iputils 3:20221126-1+deb12u1 | `BSD-3-Clause` | upstream LICENSE ('ping: BSD-3-Clause'); debian/copyright 'Files: *' stanza (BSD-3-clause) | BSD-3-clause | The page is generated from doc/ping.xml, which has no licence header. Upstream's LICENSE file and Debian's copyright file agree on BSD-3-Clause. |
