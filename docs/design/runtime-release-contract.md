# Runtime release contract

Status: the amendments in section 8 were made on 2026-12-20, with the
owner's decisions on source hosting, the GPL-2.0 "same place" question,
retention, deploy approval and retirement. This contract takes effect
when they merge. Nothing here is built. Step 2 of the order of work in
issue #37 asks for this contract and its review before any build work
starts. A second automated review checked the revised contract and these
amendments at 0c26ede on 2026-12-20 and found nothing blocking. Its
findings were applied in the same pull request. Neither review is a
legal opinion. Section 7 records the results of spike tests 1 to 5,
run on 2026-12-20. Section 9 records the owner's decisions on them.

The owner decided on 2026-12-20 to use one repository per runtime.
Courses become lessons only and pin a runtime version. This repository
becomes the platform. The owner also decided, in line with the FSF FAQ
on binaries and source on different sites, that a runtime's source is
offered only as files on its GitHub release, linked beside each hosted
binary. There is no source-only repository (second decision comment on
#37). Section 4 quotes the FAQ and maps the contract onto it.

This document says what a runtime release must contain, where it is
hosted, what each side checks, and in what order things go live and come
down. It is written for a licensing reviewer, who needs to know what a
learner receives and where its source is, and for an implementer, who
needs exact files, paths and checks.

The names `<runtime>` and `<course>` are placeholders. The Linux runtime
is `runtime-linux`, and its first release is `runtime-linux-v0.2.0-rc.1`.

## What exists today

Each claim cites a file in this repository at `8a191f0` or in C Foundry
at `5b98be0`.

- One pipeline builds a pair, an offline bundle and a source archive,
  holding the course and the Linux guest together
  ([platform/release/README.md](../../platform/release/README.md)). The
  RC.7 files are 1,096,826,880 and 792,381,440 bytes (release API,
  2026-12-20).
- C Foundry Pages hosts the guest, about 0.30 GB (owner comment on #37).
  Its notices page links to the RC.4 base source, a 0.79 GB gzip on
  shared Pages made by [pages/rc4.py](../../pages/rc4.py). RC.7 adds a
  supplement (C Foundry `experiments/rc6/static/README.md`).
- C Foundry verifies the release attestation with the exact certificate
  identity of shared's `release.yml` on `refs/heads/main`, orders
  releases by Semantic Versioning precedence and never moves to an older
  release on its own (C Foundry `release.py`, `RELEASE.md`).
- The fast-start snapshot is bound to one HTTPS directory. The loader
  restores only if that directory has the page's origin, equals the
  loader module's own directory and matches the profile's binding.
  Otherwise it boots normally
  ([loader.mjs](../../platform/experiments/rc5-profile/loader.mjs),
  lines 282 to 291). For RC.7 the directory is
  `https://snowch-labs.github.io/c-foundry/linux/site/`.
- The guest runs one core
  ([platform/c-dev/runtime.mjs](../../platform/c-dev/runtime.mjs)). v64
  runs without cross-origin isolation in cooperative mode
  ([spike-v64.md](../../platform/docs/spike-v64.md), section 4). No page
  registers a service worker for isolation.
- The decision record says "Offer the complete source beside Start on
  the same site" ([decisions.md](../licensing/decisions.md), lines 21
  and 22) and, for downstream courses, "The course and the complete
  source must be on the same public site under one responsible operator"
  (lines 27 and 28). This contract departs from both. Section 8 lists
  the amendments, made on 2026-12-20.

## 1. Roles

| Repository | Owns | Publishes | Hosts on Pages |
| --- | --- | --- | --- |
| Platform (this repository) | Reusable check workflows and scripts, page shell, templates, licensing policy, this contract | Nothing that learners download, once migration ends | Guides and the demo page, which becomes a consumer. The RC.4 runtime and base source stay until retired (section 8). |
| `<runtime>` | Build recipe, pinned inputs, notices, licence policy, `hosted.json`, `consumers.json` | Releases tagged `<runtime>-vX.Y.Z`: offline archive, every source file, inventory | `snowch-labs.github.io/<runtime>/<version>/` for each hosted version |
| `<course>` | Lessons, `course.sha256`, `runtime.json` | Nothing, or a Pages deploy | `snowch-labs.github.io/<course>/`, lessons only |

### One operator

All repositories stay public, under the one owner, on the
`snowch-labs.github.io` origin. The licensing review treats the runtime
site, the course sites and the releases as distribution points of one
operator, and that holds only while these stay true:

- no repository under `snowch-labs` has a custom Pages domain;
- no repository is made private, deleted or transferred while any of its
  binaries is served or it holds release source (section 4), which is
  always. The owner confirmed on 2026-12-20 that shared and each runtime
  repository stay public and are never made private, deleted or
  transferred.

Any change to these needs a new licensing assessment first.

### Who distributes

This is the project's working position, not a legal conclusion.

- The runtime's files are served only from the runtime repository's
  Pages site and its GitHub release. Their operator, `snowch-labs`,
  distributes them, whichever page caused the browser to fetch them.
  That is why the source links, notices and licence texts sit with the
  runtime (section 2, "Notices page").
- A course page does not hold or send runtime files. The learner's
  browser fetches them from the runtime site. Every course under this
  contract is also operated by `snowch-labs` ("One operator", above), so
  for these courses the question does not change who owes what.
- The contract does not rely on that answer. The course page still
  carries the warnings, the runtime name and exact version, and direct
  links to the runtime's notices page, source files and release page in
  static HTML (section 5, "Its own HTML"). So a course meets the access
  duties itself even if it were treated as a distributor.
- A third party's page that loads the runtime from the runtime site
  receives the same files from the same operator. The loader's header
  comment, the file in the guest and the notices page give that
  recipient the source links (section 2, "Directions for third
  parties"). The project has no control over such pages and does not
  list them as consumers (section 4, "Finding the pins").
- Anyone who copies the runtime files to their own host distributes them
  and takes on the licences' duties. The notices and licence texts
  shipped with the runtime set those duties out. The offline archive is
  self-contained for the same reason (section 2, "Files on the
  release").
- If a course is ever operated by someone else, or holds any runtime file
  or snapshot, that is a new arrangement and needs a new assessment
  ("One operator", above, and section 5, "What a course never ships").

Whether a page that causes a fetch could be treated as distributing is
a question for a qualified opinion (section 9). The design is built so
that the answer does not change what recipients receive.

### Protection and approval

Each repository protects `main` as this one does: pull request, required
checks, no force push, no bypass actors
([platform/release/README.md](../../platform/release/README.md), "How
`main` is protected"). The runtime repository has a tag ruleset on
`<runtime>-v*` that blocks update and deletion.

Merging the manifest change approves the release
([AGENTS.md](../../AGENTS.md)). On 2026-12-20 the owner decided that
merging a reviewed change to the protected `main` of a runtime or course
repository also approves the Pages deploy of that commit, lesson-only
edits included ([decisions.md](../licensing/decisions.md#runtime-releases)).
The deploy runs from the merged commit on `main` and only after its
checks pass. A deploy of a runtime's Pages site that only removes hosted
versions, such as a suspension, never waits for approval. Two kinds of
deploy are not approved by a merge alone:

- a deploy that removes source, or the RC.4 runtime or base source from
  shared Pages. That is a retirement under the decisions;
- a deploy that brings back a suspended version. It needs the pull
  request that clears the suspension and records the incident steps
  (section 4).

Shared's own Pages site and legacy workflows keep the separate owner
approval until its demo becomes a consumer (section 8, step 6). Until
the amendments in section 8 merge, every Pages deploy job waits on an
owner approval in the `github-pages` environment.

### Permissions

No token crosses repositories. Each reads the others anonymously or
through the public API with its own default token.

| Repository | Job | Permissions |
| --- | --- | --- |
| `<runtime>` | plan | `contents: read`, `actions: read` |
| `<runtime>` | build | `contents: read`. No `id-token`, so build code cannot attest. |
| `<runtime>` | publish | `contents: write`, `actions: read`, `id-token: write`, `attestations: write` |
| `<runtime>` | Pages check, weekly source check | `contents: read`, `attestations: read` |
| `<runtime>` | Pages deploy | `contents: read`, `pages: write`, `id-token: write`, environment `github-pages` on `main` |
| `<course>` | check, live check | `contents: read`, `attestations: read` |
| `<course>` | Pages deploy | as for `<runtime>` |
| Platform | its own CI | `contents: read` |

The verifier permissions match what C Foundry's `release.yml` uses today.

### Where the attest step lives

The attest and Pages deploy steps stay in each repository's own workflow
file. Reusable platform workflows, pinned by commit, only check. Spike
test 4 confirmed this on 2026-12-20. An attestation made inside a
reusable workflow called by commit names that reusable workflow at that
commit as its certificate identity, not the caller's workflow. It fails
`gh attestation verify` with the caller's identity and with `gh`'s
default check. The certificate names the caller only in other fields,
such as the build config and source repository, and `--cert-identity`
does not match those. The identity a consumer pins is
`https://github.com/snowch-labs/<runtime>/.github/workflows/release.yml@refs/heads/main`.

## 2. Runtime release outputs

A runtime release is a GitHub prerelease in `<runtime>`, not marked
latest, created by `github-actions[bot]` from the release workflow on
`main`. Its files are never changed, deleted or replaced, with two
exceptions for the offline archive: it is withdrawn after a definite
failure, as today, and when the version is retired (section 4). A
source file has one exception: the owner's recorded decision in an
incident, under "Contain" in the
[incident procedure](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check),
for example for a secret or material the project may not distribute. A
corrected, separately named source file is then published beside it,
and the binary is suspended if it no longer corresponds.

### Files on the release

| File | What it is |
| --- | --- |
| `inventory.json` | The inventory below. A course pins its SHA-256. |
| `SHA256SUMS` | One row per Pages file and per source file. |
| `<runtime>-<version>-offline.tar` | Runtime only and self-contained: the runtime files, every source file, the notices, build and relinking instructions, `inventory.json`, `SHA256SUMS` and `OFFLINE.md`. About 1.1 GB at RC.7 sizes. |
| Every source file | Each source row of the inventory as its own download, byte for byte the same as its copy in the offline archive. |
| Build and relinking instructions | Each supplement's README as a plain file, readable without unpacking. |

The release page must be complete by itself. It attaches every source
row the inventory lists, including files carried forward unchanged from
an earlier version, and the relinking materials for statically linked
LGPL code. The workflow attests every file before anything is public.

### Inventory

```json
{
  "runtime": "runtime-linux",
  "version": "v0.2.0-rc.1",
  "tag": "runtime-linux-v0.2.0-rc.1",
  "commit": "<40 hex digits: the commit the tag points at>",
  "files": [
    {"path": "runtime-linux/v0.2.0-rc.1/index.html", "size": 0, "sha256": "<64 hex>", "kind": "notice"},
    {"path": "runtime-linux/v0.2.0-rc.1/linux.bin", "size": 0, "sha256": "<64 hex>", "kind": "runtime"},
    {"path": "runtime-linux/v0.2.0-rc.1/licences/GPL-2.txt", "size": 0, "sha256": "<64 hex>", "kind": "licence"},
    {"url": "https://github.com/snowch-labs/runtime-linux/releases/download/runtime-linux-v0.2.0-rc.1/base-source.tar.gz",
     "size": 0, "sha256": "<64 hex>", "kind": "source"}
  ],
  "components": [
    {
      "name": "linux",
      "licences": ["GPL-2.0-only"],
      "files": ["runtime-linux/v0.2.0-rc.1/linux.bin"],
      "notices": ["runtime-linux/v0.2.0-rc.1/notices/linux.txt"],
      "source": ["https://github.com/snowch-labs/runtime-linux/releases/download/runtime-linux-v0.2.0-rc.1/base-source.tar.gz"]
    }
  ],
  "licences": {"GPL-2.0-only": "runtime-linux/v0.2.0-rc.1/licences/GPL-2.txt"}
}
```

Rules:

1. A Pages row has a `path` relative to `https://snowch-labs.github.io/`,
   under `<runtime>/<version>/`. It follows today's rule 8: relative, no
   `..`, `.` or empty part, no trailing slash, no repeats, and no path is
   also the folder of another.
2. A source row has a `url`:
   `https://github.com/snowch-labs/<runtime>/releases/download/<tag>/<file>`,
   with this release's tag. Each file name appears once.
3. Kinds: `runtime`, `notice` (notices pages and component notice files:
   Apache NOTICE files, BSD-4-Clause acknowledgements, file-level
   exceptions), `licence` and `source`.
4. Every `runtime` file belongs to at least one component.
5. Every component lists its licences, its notice files and at least one
   source row.
6. Every licence named by a component maps to a `licence` row.
7. A source file may be carried forward unchanged from an earlier version
   only if it has the same size and SHA-256 in that version's attested
   inventory, and every binary attributed to that component is byte for
   byte the earlier version's.
8. The file `SHA256SUMS` holds exactly the `files` rows: the Pages path
   for Pages rows and the file name for source rows, in today's row
   format.

### Snapshot

A snapshot is a `runtime` file with its own component. That component
names every component of the guest image and their licences. Its source
is every source row of those components, plus the capture scripts, the
harness and its configuration (review finding 4). A capture contains no
course files. A recipient may use a modified snapshot from their own
origin. The binding to the runtime path is a fast-start check, not a
restriction.

### Licence texts

The required list is generated from the inventory and checked for
completeness (review finding 8). Each runtime keeps
`release/licences.json`, which maps each identifier to its text. The
check fails on an unknown identifier or a missing text. Identifiers
record the licence route relied on, with the original grants kept.

Worked example for `runtime-linux`. It covers today's three texts
(rule 11) and adds entries from the registers
([rc3/obligations.json](../../platform/distribution/rc3/obligations.json),
[correspondence/obligations.json](../../platform/correspondence/obligations.json)),
the routes in [rc4-offline.md](../licensing/rc4-offline.md), lines 33 to
50, and the RC.7 supplement. It is a starting list. The generated list
is the authoritative one.

| Licence route | Components |
| --- | --- |
| GPL-2.0-only with file-level exceptions | Linux kernel and modules |
| GPL-2.0 | mawk |
| LGPL-2.0, LGPL-2.1, LGPL-3.0 as each package specifies | glibc (LGPL-2.1 and component exceptions), libacl1, libattr1 and other shared libraries |
| LGPL-2.1 | TinyCC (RC.7 supplement) |
| GPL-3.0, original GPL-2+ grant kept | kmod tools |
| LGPL-3.0, original LGPL-2.1+ grant kept, with Apache-2.0 for OpenSSL 3 | libkmod and shared helpers |
| GPL-3.0 with the Bash parser exception | Bash and bundled Readline |
| GPL-3.0 | coreutils, gzip, diffutils |
| GPL-3.0, GCC Runtime Library Exception notices kept | GCC, binutils and GCC runtime code, conveyed under ordinary GPLv3 |
| BSD-3-Clause and public domain | Dash |
| 0BSD | Toybox |
| MIT | musl 1.2.3 and project init files in the base, musl again in the RC.7 supplement |
| BSD-2-Clause and MIT, with SoftFloat and Zstandard notices | v64 emulator |
| LGPL-3.0 with component GPL terms | SeaBIOS |
| MIT and Apache-2.0 with LLVM exception | Rust standard library in the emulator |
| Apache-2.0 with LLVM exception | Clang and LLVM 14 |
| Python licence terms | Python 3.11 |
| Sleepycat | Berkeley DB |
| CMU BSD-4-Clause, with acknowledgement | Cyrus SASL |
| KTH BSD-4-Clause, RSA-MD, OpenSSL and SSLeay, original notices kept | Cyrus SASL optional files `include/makemd5.c` and `common/crypto-compat.c` |
| Bill Paul BSD-4-Clause, with its advertising statement | libtirpc header `crypt.x` |
| Berkeley and BSD clauses kept in source | TCP wrappers (`strcasecmp.c`), libbsd (`arc4random.3bsd`) |
| MIT | dynamic tini, as the rc.3 register records |
| MIT and component terms, with USC and Berkeley acknowledgements | Kerberos |
| ISC, X11, BSD and GPL terms | pkgconf |
| GFDL, Creative Commons and package grants | Manuals that ship |

A Python runtime has its own policy file. This list does not apply to it.

### Notices page

The notices page, `<runtime>/<version>/index.html`, is static HTML. It
works without scripts, before any boot and without signing in, and every
link is a plain `<a href>` usable by keyboard. It shows:

- the runtime name, exact version and tag;
- what runs, by component;
- one table row per component with its binary files, its licences and
  notice files, and in the same row a link to each of its source files
  at the exact release-asset URL, with size and SHA-256;
- the heading "Complete corresponding source for exactly this version"
  above the source links, and the label "requires base" beside a
  supplement;
- a link to the release page
  `https://github.com/snowch-labs/<runtime>/releases/tag/<tag>`;
- the reporting route in
  [licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md#report-a-concern);
- "Use trusted code only" and "Keep secrets out of the guest".

The page stands alone, because anyone can load the runtime path without
a course (review finding 5). It carries no written offer (section 4).

### Directions for third parties

A page that is not a known consumer may load the runtime. So the runtime
carries its directions in band:

- the loader module starts with a comment giving the notices page URL and
  the release page URL;
- the guest image holds a file, such as
  `/usr/share/doc/<runtime>/SOURCE.txt`, giving the same URLs.

### Tags and versions

- Tag: `<runtime>-vX.Y.Z` or `<runtime>-vX.Y.Z-rc.N`, ASCII digits, no
  leading zeros, at most 64 characters, new for each release. Tags are
  never moved, deleted or reused.
- Version: the tag without the `<runtime>-` prefix. It is the path
  segment on Pages.
- Order: Semantic Versioning precedence, as C Foundry's `version()` does.

### Manifest and hosted list

The manifest, `release/manifest.json`, keeps today's shape and rules
without the course fields: `version`, `title`, `notes` and `expect`, or
`null`. The file `release/hosted.json` lists the versions Pages must
serve, at most two:

```json
{"hosted": ["v0.2.0-rc.1"]}
```

The rules for re-runs, drafts, incidents and withdrawal in
[platform/release/README.md](../../platform/release/README.md) carry
over, with the runtime's files in place of the pair.

## 3. Hosting

```text
snowch-labs.github.io/<runtime>/
  index.html                      list of hosted versions
  v0.2.0-rc.1/index.html          notices page
  v0.2.0-rc.1/licences/, notices/
  v0.2.0-rc.1/...                 runtime files
```

- A version path is immutable while the version is hosted.
- Loaders fetch exact file URLs and refuse redirects, as
  `platform/c-dev/runtime.mjs` does. Pages answers a folder URL that
  lacks its trailing slash with a 301 redirect (spike test 1).
- A Pages deploy replaces the whole site, so each deploy includes every
  version in `hosted.json` and fails if one is missing (review
  finding 3).

GitHub documents 1 GB as the most a published Pages site may hold. The
code today allows 1 GiB (`SITE_LIMIT` in pipeline.py). The contract
uses 1,000,000,000 bytes, the stricter figure, as the project's own
limit. In spike test 3 Pages accepted and served sites of 1,050,000,000
and 1,100,000,000 bytes. It did not enforce the limit, and nothing
promises that it will accept a larger site. So the project's own size
check is the only guard. The code takes the contract's figure when the
contract takes effect.
At about 0.30 GB per version, two hosted versions take about 0.60 GB.
Source takes no Pages space.

The base source and the supplement become two source files of each
release. The base file for `runtime-linux-v0.2.0-rc.1` has the same
bytes and SHA-256 as the shared row in the RC.7 inventory. Copy it from
the RC.7 source archive rather than compress it again, so its earlier
review still applies.

## 4. Source availability and ordering

### The FSF FAQ and this contract

FSF FAQ, as read by the owner on 2026-12-20. The GPL-2.0 FAQ
([SourceAndBinaryOnDifferentSites](https://www.gnu.org/licenses/old-licenses/gpl-2.0-faq.html#SourceAndBinaryOnDifferentSites)),
"Can I put the binaries on my Internet server and put the source on a
different Internet site?":

> The GPL says you must offer access to copy the source code “from the same place”; that is, next to the binaries. However, if you make arrangements with another site to keep the necessary source code available, and put a link or cross-reference to the source code next to the binaries, we think that qualifies as “from the same place”.
>
> Note, however, that it is not enough to find some site that happens to have the appropriate source code today, and tell people to look there. Tomorrow that site may have deleted that source code, or simply replaced it with a newer version of the same program. Then you would no longer be complying with the GPL requirements. To make a reasonable effort to comply, you need to make a positive arrangement with the other site, and thus ensure that the source will be available there for as long as you keep the binaries available

The current GPL FAQ
([SourceAndBinaryOnDifferentSites](https://www.gnu.org/licenses/gpl-faq.html#SourceAndBinaryOnDifferentSites)),
same question:

> Yes. Section 6(d) allows this. However, you must provide clear instructions people can follow to obtain the source, and you must take care to make sure that the source remains available for as long as you distribute the object code

| What the FAQ asks | How the contract meets it |
| --- | --- |
| A link or cross-reference next to the binaries | Exact release-asset links, with size and SHA-256, in the same row as each binary on the notices page and beside every launch control (sections 2 and 5) |
| A positive arrangement with the other site | The same owner controls the Pages site and the release. The tag ruleset blocks moving or deleting tags, and the project's rule is that no source file is ever deleted or replaced (section 1, and below). |
| Source available for as long as the binaries are | Source is published and checked before any Pages deploy, checked weekly, and never deleted or replaced, except by the owner's recorded decision in an incident, with a corrected file beside it (section 2). A failed check suspends the binary. |
| Clear instructions | The heading and labels on the notices page, the build and relinking instructions on the release, and the in-band directions (section 2) |

No written offer is made. The owner decided on 2026-12-20 not to make a
GPLv2 §3(b) or LGPL-2.1 §6(c) written offer, because a GPLv2 §3(b)
offer must stay valid for at least three years for any third party, and
an LGPL-2.1 §6(c) offer for at least three years for the same user. The
contract relies on the release-download route with the conditions above:
equivalent access from the same place, under the final paragraph of
GPLv2 §3.

The FAQ is the FSF's view, not a licence term, and other copyright
holders may not share it. The decisions record asks the owner and a
qualified reviewer whether the network route satisfies every licence,
particularly GPLv2 §3
([decisions.md](../licensing/decisions.md#decisions-required-before-distribution)).
On 2026-12-20 the owner answered that question for runtime releases
alone, on the FAQ and the conditions above
([decisions.md](../licensing/decisions.md#runtime-releases)). No lawyer
reviewed it. The owner may seek a qualified opinion later.

### Going live

1. The publish job publishes the release with every source file and
   attestation.
2. Before anything goes to Pages, every source file is downloaded from a
   clean client without credentials, following GitHub's redirect, and
   its size and SHA-256 compared. The publish job does this today
   (`anonymous()` in pipeline.py).
3. The runtime's Pages deploy repeats step 2 for every source file of
   every hosted version, then deploys, then fetches every Pages row and
   compares the bytes.

A deploy can report success before Pages serves the new files. In spike
test 3 one deploy reported success 24 seconds before any new file was
served. Then old and new content alternated for about three minutes, so
one correct answer did not prove that the switch was complete. The check
after a deploy therefore waits and retries before it gives a verdict. It
must keep retrying for longer than the delays measured: about three and
a half minutes for a new or changed file, and at least 11 minutes for a
removed file (below). On 2026-12-20 the owner decided that it retries
for up to 15 minutes (section 9). A wrong answer seen inside the window
is transient, not definite (section 6).

### Weekly check and suspension

- Every week, and after any failure every hour, the runtime repository
  downloads every source file of every hosted or retained version and
  compares the bytes.
- On a definite failure (section 6) of a hosted version's source, the
  workflow starts a removal-only deploy at once to suspend that
  version's binary. On a transient failure it retries hourly and
  suspends after 24 hours. The incident procedure in
  [licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check)
  then applies.
- A removed file may still be served from cache for roughly 10 to 15
  minutes after the removal deploy. In spike test 3 a file removed by a
  removal-only deploy still answered 200 with its old bytes on about one
  request in three for at least 11 minutes. Pages responses carry
  `cache-control: max-age=600`. The check after the deploy confirms the
  removal with retries.
- A deploy that only removes versions never waits on source checks.
  Once the amendments in section 8 merge, it never waits on an owner
  approval either (section 1). Until then the owner must approve it at
  once.
- A failure on a retired version's source is an incident with no binary
  to suspend.
- A suspension is recorded in the runtime repository, for example in
  `release/suspended.json`. Every deploy leaves out a suspended version,
  and its check does not count it as missing. Only a reviewed pull
  request that clears the suspension and records the incident steps in
  the delivery policy's
  [Confirm rights before resuming](../licence-compliance-and-remediation.md#confirm-rights-before-resuming)
  brings it back.

### Coming down

1. A pull request removes the version from `hosted.json`. Its check
   fails if a known consumer still pins the version.
2. The runtime site deploys without it. The binary comes down first.
   Its files may still be served from cache for roughly 10 to 15
   minutes, so the check confirms the removal with retries ("Weekly
   check and suspension", above).
3. The offline archive is withdrawn from the release.
4. The release's source files stay. They are never deleted or replaced,
   also after no binary of that version is served anywhere, except under
   the incident exception in section 2. This is how
   the project keeps its releases. Keeping source after a binary is
   withdrawn adds no promise or offer beyond what the licences, the rc.1
   and rc.2 corrections and the rc.4 operator commitment already
   require. The owner also keeps a private copy.

The retirement policy of 2026-12-20
([decisions.md](../licensing/decisions.md#retiring-superseded-versions))
replaces PR #36, closed without merging, which would have withdrawn a
release's bundle and source together.

### Finding the pins

Consumer discovery only avoids breaking a course. Source retention never
depends on it.

- The runtime repository keeps `release/consumers.json`, listing each
  known consumer's repository and site. A course that pins the runtime
  is added there in a reviewed pull request.
- Each consumer's site serves `runtime.json` at its root.
- The retirement check reads `runtime.json` from each listed site and
  each consumer's `main`. An unreadable site is a transient failure, so
  retirement waits.

## 5. Course contract

A lessons-only course ships lessons. Nothing it ships runs in the guest
as code.

### Its own HTML

The home page, and every page with a control that starts a runtime,
carries the following as visible static HTML. Text inside `script`,
`style`, `template` or a `hidden` element does not count, as in today's
rule 5. Links are plain `<a href>`, usable by keyboard before any boot
and without signing in.

- "Use trusted code only" and "Keep secrets out of the guest", each in
  one run of text;
- the runtime name and exact version;
- beside each launch control: a link to
  `https://snowch-labs.github.io/<runtime>/<version>/index.html`, a link
  to each source file at its release-asset URL with size and SHA-256,
  under "Complete corresponding source for exactly this version", and a
  link to the release page;
- a link to the reporting route.

Links name the exact pinned version, never "latest". A course that loads
two runtimes shows both sets. Third-party code that the course site
serves, such as a service worker shim, has its notices on the course
site. CI parses the static HTML as pipeline.py's `Visible` class does and
checks that every runtime link matches `runtime.json`. People still
review what CSS can hide.

A course service worker passes runtime and source requests through to
the network unchanged and never stores them in Cache Storage.

### Pins

```json
{
  "runtimes": [
    {
      "repository": "snowch-labs/runtime-linux",
      "tag": "runtime-linux-v0.2.0-rc.1",
      "commit": "<40 hex digits>",
      "inventory_sha256": "<64 hex digits>"
    }
  ]
}
```

The course keeps this as `runtime.json` and its deploy copies it to the
site root. It changes only in a reviewed pull request, because a new pin
changes what the course distributes (review finding 9). No workflow
changes a pin.

### What the course checks

On every pull request, before every deploy and weekly:

1. The tag is a published prerelease pointing at `commit`.
2. The release's `inventory.json` has the pinned SHA-256.
3. Its attestation passes:

   ```sh
   gh attestation verify inventory.json --repo snowch-labs/<runtime> \
     --cert-identity https://github.com/snowch-labs/<runtime>/.github/workflows/release.yml@refs/heads/main \
     --source-ref refs/heads/main --source-digest <commit> --deny-self-hosted-runners
   ```

4. Pages serves every Pages row of that version with status 200, no
   redirect and the listed bytes. Every source file downloads anonymously
   with the listed bytes.
5. The static HTML rules hold.
6. The course's `site/` holds no forbidden file.

### What a course never ships

- Any file placed into, linked with or loaded by the guest as code:
  executables, libraries, objects, archives of them, disk images,
  firmware, the emulator or its WebAssembly.
- Any snapshot or saved machine state (review finding 4).
- Prebuilt programs for learners.
- Any file whose SHA-256 matches a row of a runtime inventory.

The check rejects these by name, by content signature (ELF,
WebAssembly, gzip, tar, cpio) and by digest. Lesson text and source that
the page writes into the guest are allowed. Whether that boundary is
right is for the licensing review.

## 6. Verification and failure

| Who | Checks |
| --- | --- |
| `<runtime>` publish | Inventory rules, licence completeness, offline archive equals the standalone files, every file attested before publication, anonymous downloads byte for byte |
| `<runtime>` Pages deploy | Every source file of every hosted version anonymously, every hosted version present, served bytes after deploy |
| `<runtime>` weekly | Every source file of every hosted or retained version |
| `<course>` | Steps 1 to 6 in section 5 |

A failure is definite when a check got a wrong answer: wrong bytes, size,
digest or metadata, a 404 or 410, or a definite attestation failure as
C Foundry's `RELEASE.md` defines it ("Verdicts"). Anything else is
transient: no answer, a timeout, another status, an unexpected redirect,
a rate limit or a cancelled run. Right after a Pages deploy, a 404 or
old bytes are also transient until the check has retried for longer
than the delays measured in spike test 3 (section 4, "Going live").

| When | Definite | Transient |
| --- | --- | --- |
| Before publication or deploy | Stop. Change nothing. | Stop. Change nothing. Try again later. |
| After publication | Withdraw the offline archive. Keep every source file. Owner decides. | Change nothing. Re-run to verify. |
| Weekly source check | Start the removal deploy at once to suspend the version's binary. Confirm the removal with retries. | Retry hourly. Suspend after 24 hours. |
| Course check | Fail. Keep the live site. A definite source failure starts the runtime's source check at once. | Retry later. |

Never backwards: the runtime site drops a version only through
`hosted.json` or a suspension, no source file is removed except under
the incident exception in section 2, and no course changes its pin by
itself.

## 7. Unknowns to prove first

Each test runs before build work, on throwaway public repositories under
`snowch-labs`, so all are on `snowch-labs.github.io`.

| # | Unknown | Test | Pass |
| --- | --- | --- | --- |
| 1 | Isolation from a sibling path | Serve the RC.7 runtime under `/<test-runtime>/v0/` and a course page under `/<test-course>/`. Boot. Record `crossOriginIsolated`, the execution mode, and the headers Pages sends for the page, `.wasm`, `.mjs`, disk files and a folder URL without its slash. Add a service worker shim setting COOP and COEP (`require-corp`, then `credentialless`), set two cores, repeat. | Without the shim it boots in cooperative mode. With it, isolation is true, every runtime fetch succeeds and parallel mode starts. |
| 2 | Snapshot bound to a runtime path | Capture for `/<test-runtime>/v0/`, load from the course page, then copy the files to `/v1/` and load again. | Restores the first time, boots normally the second, as `loader.mjs` predicts. |
| 3 | Pages size and atomicity | Deploy about 0.65 GB with the RC.7 file count, then about 1.05 GB. Poll a file during a deploy. | The first serves every file. The second is refused or its behaviour recorded. Any gap during a deploy is measured. |
| 4 | Attestation identity in a reusable workflow | Attest inside a reusable workflow called by commit. Read the certificate and try both identities with `gh attestation verify`. | Section 1 is confirmed or changed. |
| 5 | Anonymous release download | From a clean client with no GitHub credentials, download each RC.7 source file. Record the redirect chain, hosts and status. Try GitHub's immutable releases setting on a test release. | Bytes match. Whether immutable releases are available and block asset deletion is recorded. |
| 6 | Runtime offline archive | Unpack it, serve it on 127.0.0.1 with no network. | Boots, restores, and every notice and source file opens locally. |

### Results of 2026-12-20

Tests 1 to 5 ran on 2026-12-20 in two public sandbox repositories:
`snowch-labs/pipeline-sandbox-shared` played the runtime and
`snowch-labs/pipeline-sandbox-course` played the course. They served
the `web/c-foundry/linux/` tree of the RC.7 offline bundle, 1,209 files
and 303,468,665 bytes. Every check of a Pages site ran inside GitHub
Actions. The browser was headless Chrome 158 driven by Playwright 1.66,
on runners with 4 host threads. An automated agent ran the tests. They
are measurements, not a legal opinion.

| # | Result | What was measured |
| --- | --- | --- |
| 1 | Partly | Without a shim the runtime booted in cooperative mode from the sibling path: agent ready at 5.2 s, GCC build done at 11.3 s. A service worker shim written for the test gave `crossOriginIsolated` true with both `require-corp` and `credentialless`. Every runtime fetch answered 200, also under the course page's `default-src 'self'` CSP. Parallel mode never started, with or without the shim. |
| 2 | Pass, with a deviation | A restore from the course page at `v0` worked (first command at 3.2 s). From the `v1` copy the loader refused before fetching the snapshot and booted normally. A restore on an isolated page also worked. |
| 3 | Pass, with findings | Pages accepted and served sites of 0.61, 0.65, 1.05 and 1.10 GB. Full checks of the 1.05 and 1.10 GB sites found every file answering 200 and every runtime file byte for byte the same. Three of five deploys switched in one step within about one second. Two did not (below). |
| 4 | Pass | Section 1 is confirmed. An attestation made inside a reusable workflow called by commit names that workflow at that commit. `gh attestation verify` passes it only with that identity, and fails it with the caller's identity and with the default check. |
| 5 | Partly | All three RC.7 source files downloaded anonymously with matching size and SHA-256. Immutable releases were not tested. |
| 6 | Not tested | The runtime offline archive does not exist yet. |

Notes on tests 1 and 2:

- Parallel mode is unproven. The RC.7 runtime cannot start it: it ships
  no `v86-parallel.wasm` and no `vcpu-worker.js`, its loader pins one
  core and asks for no parallel mode, and its kernel is built with SMP
  off. With two emulated cores, a changed loader and the shim, the
  emulator reported "v86-parallel.wasm unavailable" and the guest saw
  one CPU. Two cores made boot about three times slower and a GCC build
  about six times slower. Proving parallel mode needs a new runtime
  build: an SMP kernel, the parallel WebAssembly, its worker and a
  loader that asks for them. Section 9 records the owner's decision.
- Test 2 did not capture a new snapshot. It rebound the existing RC.7
  capture by editing one string, the runtime directory URL in
  `profile-data.mjs`. This tests the loader's binding rule on Pages. The
  capture process for a runtime path is not yet proven.

Notes on test 3:

- One 1.05 GB deploy reported success 24 seconds before Pages served any
  new file. Then, for about three minutes, requests for a changed file
  alternated between old and new content. Every request answered 200.
- After a removal-only deploy, a removed runtime file still answered 200
  with its old bytes on 318 of 973 requests, alternating with 404, until
  observation ended 11 minutes after the deploy reported success. These
  were CDN cache hits. With `max-age=600`, such copies can last about 13
  minutes after the removal. In another deploy a removed file went to
  404 at once.
- A new file answered 404 until the switch. No request for a file
  present in both versions ever failed. A query string did not bypass
  the CDN cache.
- `actions/deploy-pages` caps its `timeout` input at 600,000 ms.
- Section 4 ("Going live", "Weekly check and suspension") and section 6
  now say what the checks do about these delays.

Facts observed for later use:

- Pages sends `access-control-allow-origin: *` and
  `cache-control: max-age=600` on every response. It sends no
  `Cross-Origin-Opener-Policy`, `Cross-Origin-Embedder-Policy` or
  `Cross-Origin-Resource-Policy`.
- Pages compresses `.wasm` and `.bin` files with gzip for a browser, so
  Content-Length is the compressed size. For example, `v86.wasm` is
  832,948 bytes on the wire and 3,457,068 bytes decoded. Files that are
  already gzip are sent as they are.
- A folder URL without its trailing slash answers 301 to the URL with
  the slash.
- A release asset download is one 302 from `github.com` to a signed URL
  on `release-assets.githubusercontent.com` that expires, then 200 with
  the full size and no compression. The bytes matched for every file.
- GitHub's immutable releases setting exists for these repositories and
  is off. The test could not turn it on, so it created no test release.
  Whether the setting blocks asset deletion is still open.

What is known about the limits:

- GitHub documents 1 GB as the most a published Pages site may hold.
  This repository already relies on it (pipeline.py, #37). Pages did not
  enforce it in spike test 3 (section 3).
- Pages gives a site no way to set response headers, so COOP and COEP
  need a service worker shim. The v64 spike says the same
  (spike-v64.md, "Safari/iOS"). Spike test 1 confirmed that Pages sends
  neither header. Not re-checked against GitHub's documentation, which
  could not be reached from the drafting session.
- A deploy is not always atomic. Test 3 found mixed old and new content
  and a removed file still served from cache (above).
- Unverified: per-file limits for Pages deployed from Actions, artifact
  size and deploy time limits, bandwidth, GitHub's per-asset release
  limit (believed to be 2 GiB; C Foundry allows 3 GiB), and whether
  GitHub's immutable releases block asset deletion. The contract does
  not depend on immutable releases. Source
  availability rests on the project's rule never to delete or replace a
  source file and on the weekly check, which detects a breach. The tag
  ruleset keeps the release URL fixed. Neither stops someone with write
  access from deleting an asset.

## 8. Migration and amendments

Nothing already published changes. RC.1, RC.2, RC.4, RC.6, RC.7 and RC.8,
their tags, assets and both live sites stay as they are.

1. RC.7 and RC.8 are finished. #39 was closed without merging. #43 sets
   the manifest back to `null`.
2. This contract and the amendments below are reviewed and merged. The
   amendments were made on 2026-12-20. A second automated review found
   nothing blocking, and its findings were applied.
3. Create `runtime-linux` with the protections in section 1. Move the
   Linux build there. Capture the snapshot for
   `snowch-labs.github.io/runtime-linux/v0.2.0-rc.1/`. It is a new binary
   and needs its own review.
4. Publish `runtime-linux-v0.2.0-rc.1`, check its source anonymously,
   then deploy its Pages site. Repeat spike test 1 on the real paths.
5. Make C Foundry lessons only, with `runtime.json` and the HTML in
   section 5. Its live RC.7 site lists the shared base row, so the shared
   copy stays while RC.7 is live (rule 14).
6. Make shared's demo page a consumer with its own `runtime.json`.
   Retire the RC.4 runtime on shared Pages only when no deployed page
   loads it, and the shared base source last.

What stays here: `platform/release/` for checking published releases,
the reusable check workflows and scripts, the page shell, templates,
guides, the licensing policy and decisions, and this contract.

### Amendments this contract needs before it takes effect

Each line was checked against the file at `8a191f0`. All were made on
2026-12-20, with the owner's decisions of that date. The last three rows
record decisions taken after this table was first drafted.

| Where | Said at 8a191f0 | Change | Done |
| --- | --- | --- | --- |
| decisions.md, lines 26 to 29 | "The course and the complete source must be on the same public site under one responsible operator." | Add the runtime-release rule: source as release files, linked beside each binary, under sections 2 and 4. | Yes. New section "Runtime releases" and a dated note in this section. |
| decisions.md, lines 35 to 37 | "It grants no blanket clearance for linking to a separate host alone. A different origin, operator, version, binary or licensing arrangement requires a new assessment." | Record this contract as that assessment, its review and the owner's decision. | Yes. Same dated note and "Runtime releases". |
| decisions.md, line 54 | Release-only source is a "Historical rc.3 proposal". | Mark it current for runtime releases. | Yes. |
| source-distribution.md, lines 16 to 21 | Asks for "an equivalent same-site download at no charge". | Say runtime releases use release-asset links instead. | Yes, at the top of the file. The rc.4 text is unchanged. |
| source-distribution.md, lines 40 to 43 | "Check the network route under GPLv2 section 3 ... A common domain alone cannot prove equivalent access." | Record the check made for runtime releases. | Yes. |
| AGENTS.md, lines 61 to 64, and decisions.md, line 67 | Owner approval for deploying a site is separate from merging. | Only if merging a reviewed change is also to approve the matching Pages deploys. Exempt removal-only deploys. | Yes. The owner decided merging approves the matching deploy. |
| decisions.md, line 65 | The owner and a qualified reviewer decide whether the network route satisfies every licence. | Record the owner's decision for runtime releases. | Yes. The owner decided without a qualified opinion. The line stays. |
| licence-compliance-and-remediation.md, line 57, and AGENTS.md, line 61 | "Preserve superseded versions." and "Keep published versions immutable." | Host current versions only. A retired version's binary comes down. Its source stays. | Yes. Replaces PR #36, closed without merging. |
| This contract, section 4 | Source kept "for at least three years after the version's last distribution". | Release source is never deleted or replaced. | Yes. |

The decisions amendment quotes both FAQ answers exactly as section 4
does, with their URLs and the date the owner read them. The row from
line 65 of decisions.md stays as the general rule. For runtime releases
the owner answered it alone (section 4).

### The 14 rules

| Rule today | New contract |
| --- | --- |
| 1. Prerelease, named files, 3 GiB, digest pins | Carries over, with the files in section 2. |
| 2. Tag form, manifest read at the tagged commit | Carries over, with the `<runtime>-` prefix. |
| 3. Attestation by `release.yml` on `main` | Carries over, with the runtime's identity. |
| 4. Course revision on the course's `main` | Goes to the course's own deploy. |
| 5. Home page warnings and launch link | Carries over to the course, with links to the versioned notices page, source files and release page. |
| 6. `site/` matches `course.sha256` | Goes to the course's own deploy. |
| 7. Plain tar, bundle holds the standalone source | Carries over for the offline archive and each source file. |
| 8. Row format and safe paths | Carries over for Pages rows. Source rows are release-asset URLs. |
| 9. One row under shared | Goes. Source rows are on the runtime's release. |
| 10. Every course row exists with its digest | Splits. Runtime rows exist in the offline archive and on Pages. Courses carry none. |
| 11. Listed notices, release module, supplement, licence texts | Splits. Notices, texts and source move to the runtime release. `runtime.json` replaces the release module. |
| 12. Only `linux/` and `review/` added | Goes. Replaced by "what a course never ships". |
| 13. Course files under 1 GiB | Splits. The runtime site, with both hosted versions, stays under 1 GB. |
| 14. Shared Pages serves the shared row | Becomes section 4: every source file published, attested and checked anonymously before any Pages deploy, and weekly. |

## 9. Open questions

### For the owner

None are open. On 2026-12-20 the owner decided two points from the
spike results of that date (section 7):

1. `runtime-linux-v0.2.0-rc.1` ships cooperative mode only, with no
   service worker shim. Parallel mode is a later change with its own
   build and test. Test 1 showed the RC.7 runtime working in
   cooperative mode from a sibling path, and that parallel mode needs a
   new runtime build before it can be tested.
2. The check after a Pages deploy retries for up to 15 minutes before a
   verdict (section 4, "Going live"). Test 3 measured delays of about
   three and a half minutes for new content and at least 11 minutes for
   a removed file.

The earlier points for the owner were decided. On 2026-12-20 the owner
decided that the rc.1 and rc.2 page also says "report missing source",
to match the rule that the project makes no written offer. The
correction itself does not change: both release pages keep the source
files and the private contact for missing source. Published release notes keep their words.

The owner decided the other points on 2026-12-20
([decisions.md](../licensing/decisions.md#release-source)): never
deleting source has a narrow incident exception (section 2); it covers
every published release, so shared and each runtime repository stay
public (section 1); merging approves the Pages deploy of every reviewed
change, with the limits in section 1; the offline bundle comes down
with the hosted copy on retirement (section 4); and the rc.4 copy on
shared Pages may come down later by a recorded retirement decision,
with the rc.4 release file kept as the source.

### For the licensing review and a qualified opinion

1. Whether release files on another host under the same operator meet
   "the same place" for the kernel (GPL-2.0-only), glibc and TinyCC
   (LGPL-2.1) (decisions.md, "Decisions required before
   distribution"). The FSF FAQ supports it. It is
   not a licence term. On 2026-12-20 the owner decided to rely on it for
   runtime releases without a qualified opinion
   ([decisions.md](../licensing/decisions.md#runtime-releases)). The
   question stays here in case the owner seeks one.
2. How long the earlier invitation binds the project for releases made
   while it stood.
3. Whether a page operated by a third party, which causes a runtime to
   be fetched from the runtime site, has duties of its own. Section 1,
   "Who distributes", states the project's working position for
   everything else.
4. Whether section 5's boundary, lesson text and source allowed and
   anything run as code forbidden, defines binaries correctly.
5. Whether the snapshot's source in section 2 is complete.
