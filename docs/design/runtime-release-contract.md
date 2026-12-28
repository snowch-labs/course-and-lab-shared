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

On 2026-12-20 the owner also decided how a learner saves a pinned
runtime for offline use (issue #46): the runtime saves itself, and a
course never stores runtime files. Section 3 ("The runtime's address"
and "Offline copies"), section 5 and section 7 ("Results of 2026-12-20:
offline tests") record it. An independent automated licensing review
of this amendment, at 8a877c7, found nothing that needs a design change.
It asked for five wording fixes and recommended seven more. All were
applied in the same pull request (see the
[review history](../licensing/review-history.md)). It is not a legal
opinion. The owner then decided the three points the amendment had left
open: ordinary retirement, what an update moves to, and the name of the
address setting (section 9, decisions 17 to 19).

Later on 2026-12-20 the owner approved answers to the gaps that section 9
listed as open, and three points from the runtime's release workflow
(section 9, decisions 20 to 36). Where a decision touches licensing, the
next independent licensing review of the runtime checks it. The owner
then decided where a course page shows the source links, what happens
when a course page lacks them, the source beside the capture artifact,
and a warm capture (decisions 37 to 40). Later the same day the owner
set a 24-hour limit for fixing a course page that lacks its links, gave
rc.4 course pages the same per-course scope, and fixed what the warm
capture's throwaway build compiles (decisions 41 to 43). On 2026-12-21
the owner decided to rely on the GCC Runtime Library Exception for
GCC's start-up code in the supplement (decision 44), and added the
Debian snapshot archive to the build host list as a fallback (decision
45). The capture run now puts its source list in `capture.json`.

Later on 2026-12-21 the owner decided that a runtime is kept as the
learner goes, and the rest is saved for offline use only when the
learner says yes (decision 46). This amends save rule 1 in section 3,
"Offline copies". It applies from the first runtime version built for
it. The next independent licensing review of the runtime checks it
before that version is released.

Later on 2026-12-21 the owner decided that the source block on a course
page is one line, closed by default, that opens to the full links
(decision 47). The licensing recheck of 2026-12-21 passed it (section
9, question 7). An exception
lets a course ship a licence text with the same bytes as a runtime's
`licence` row, such as its own MIT licence (decision 48). The same
recheck found it safe, and the owner confirmed it on 2026-12-22
(question 8). The owner also decided that
a course's pull requests check each source file's size, with the full
download before each deploy and weekly (decision 49).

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
| Platform (this repository) | Reusable check workflows and scripts, page shell, templates, licensing policy, this contract | Nothing that learners download, once migration ends | Guides and the demo page, a consumer with its own `runtime.json`. The RC.4 runtime and base source stay until retired (section 8). |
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
- A saved offline copy is the learner's own copy, kept in their browser
  at their request, of files the runtime site served to them. The
  runtime's own service worker makes and serves it (section 3, "Offline
  copies"). A course never holds runtime files, on its site or in the
  learner's browser.
- A kept copy is made the same way, without a request: the runtime's
  worker keeps the runtime files that the runtime site has already
  served to that browser during the learner's own visits, after
  checking each one. It downloads nothing else except the offline
  manifest and the notices and licence texts named in save rule 9
  (decision 46).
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

Shared's demo page is a consumer from the merge that adds its
`runtime.json` (section 8, step 6). From then on, merging to `main` also
approves the deploy of shared's own Pages site, with the same two
exceptions. That merge is itself the first such deploy, so the
owner's yes to it covers the deploy too. Shared's legacy workflows keep
the separate owner approval. Until 2026-12-22 this section also said that
every Pages deploy waits for an owner approval until the amendments in
section 8 merge. They have merged, so that no longer applies.

Every deploy of a consumer waits for the check of its pinned runtime. If
the runtime's source or site is down, that check fails, and it also
blocks an urgent deploy, such as one that turns the runtime off. The owner
then unpublishes the site instead
([incident procedure](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check)).

### Permissions

No token crosses repositories. Each reads the others anonymously or
through the public API with its own default token.

| Repository | Job | Permissions |
| --- | --- | --- |
| `<runtime>` | plan | `contents: read`, `actions: read` |
| `<runtime>` | build | `contents: read`. No `id-token`, so build code cannot attest. |
| `<runtime>` | publish | `contents: write`, `actions: read`, `id-token: write`, `attestations: write` |
| `<runtime>` | Pages plan | `contents: read`, `actions: read` |
| `<runtime>` | Pages site build | `contents: read`, `actions: read`, `attestations: read` |
| `<runtime>` | Pages deploy | `contents: read`, `actions: read`, `pages: write`, `id-token: write`, environment `github-pages` on `main` |
| `<runtime>` | Pages check, weekly source check | `contents: read`, `attestations: read` |
| `<runtime>` | Weekly check, whether to run | `contents: read`, `issues: read`, `actions: read` |
| `<runtime>` | Weekly check, report | `contents: read`, `issues: write`, `actions: write`, to open its issue and start a removal-only deploy |
| `<course>` | runtime pin check | `contents: read`, `attestations: read` |
| `<course>` | course check, site build, live check | `contents: read` |
| `<course>` | deploy plan | `contents: read`, `checks: read` |
| `<course>` | Pages deploy | `contents: read`, `checks: read`, `pages: write`, `id-token: write`, environment `github-pages` on `main` |
| `<course>` | tag | `contents: write`. It makes one tag after the live check and runs no course code. |
| Platform | its own CI | `contents: read` |

The rows for a course are the jobs of C Foundry's `verify.yml`, `runtime.yml`
and `deploy.yml`.

The Pages jobs of a runtime read the list of workflow runs (`actions: read`).
Each takedown names its versions there, so a later deploy does not bring one
back while the site still serves an old `status.json`. The weekly check
reads the list to see when the last check gave a result.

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
failure, as today, and when the version is retired (section 4). For one
version, `runtime-linux-v0.2.0-rc.1`, the owner set a later day
([decisions](../licensing/decisions.md#the-offline-archive-of-runtime-linux-v020-rc1)). A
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
| Every source file | Each source row of the inventory as its own download, byte for byte the same as its copy in the offline archive. An archive may have files taken out (decision 55). |
| Build and relinking instructions | Each supplement's README as a plain file, readable without unpacking. |

The release page must be complete by itself. It attaches every source
row the inventory lists, including files carried forward unchanged from
an earlier version, and the relinking materials for statically linked
LGPL code. The workflow attests every file before anything is public.

**Source files.** Each `runtime-linux` release carries three source files
(decision 25). A release with an add-on that is built elsewhere carries that
add-on's source files as well (decision 56). Another runtime may have a
different set (decision 53):

1. The base source. While every guest disk is the RC.4 one, this is
   `complete-corresponding-source.tar.gz`, with the RC.4 bytes (decision 11).
   Once a package on a disk is newer, it is `linux-base-source.tar`: that
   file unchanged, the source of each newer package, and a README with the
   steps to build that package and to put a changed one on the disk
   (decision 59).
2. The supplement source: the pinned TinyCC source as fetched, including
   its headers and the helper library's source, the musl source,
   `session.c`, the build scripts and pin lists, the licence texts and
   notices, and a README with build and relinking steps. It holds no
   course file.
3. The runtime repository source: the runtime repository at the release
   commit, as one archive. It holds the loader, the frame, the service
   worker, and the capture scripts and settings.

**Source with files taken out.** A source archive may leave out files
under the owner's rule
[Source with files taken out](../licensing/decisions.md#source-with-files-taken-out)
(decision 55). The name of such an archive ends in `-files-removed`
before the extension. The archive holds `FILES-REMOVED.txt`, which names
the original project's address and version, and each file that was taken
out with the reason. The build of the release starts from this archive,
not from the original, and gives the shipped bytes. A component whose
licence asks for the full source, such as the GPL, LGPL, AGPL or MPL,
never has such an archive as its source. `runtime-gpu` takes files out of
two archives, GPGPU-Sim and Numba. Both have BSD licences, which do not
ask for source. `runtime-linux` takes files out of one, zlib, for the
simulated GPU (decision 60). The zlib licence does not ask for source either.

**Build inputs.** Every input whose code ends up in a shipped file is
inside a source file on the release (decision 26), with the one
exception below. Release source is never deleted, so the releases are
the store. If an input disappears upstream, the next build takes it
from the previous release's source file, checked by SHA-256. Tools used
only to build, such as the Debian GCC image, are pinned by digest, with
the Debian snapshot archive as the fallback address. They need no
source on the release.

The exception is GCC's start-up code (decision 44). GCC 14 links the
supplement's two static programs, the TinyCC compiler and the session
helper, with musl. Two of GCC's start-up objects, `crtbeginS.o` and
`crtendS.o`, built from GCC's `libgcc/crtstuff.c`, are linked into each
program: about 185 bytes of code and a few bytes of data. That file is
under the GPL, version 3 or later, with the GCC Runtime Library
Exception, version 3.1. For those two objects the project relies on the
exception and does not ship GCC's source. Section 1 of the exception
says: "You may then convey such a combination under terms of your
choice, consistent with the licensing of the Independent Modules." It
asks that "all Target Code was generated by Eligible Compilation
Processes". TinyCC, the session helper and musl were compiled by GCC
alone, from the source in the supplement.

The supplement carries `GCC-RUNTIME-NOTICE.txt` and the exception's
full text, `GCC-exception-3.1.txt`. The notice names the exact GCC
version, the two objects with their SHA-256, quotes the exception and
says where that GCC source is published, both by Debian and by the GNU
project. The supplement's build relinks both programs with a link map
and checks that the results are the shipped bytes. Its `linkcheck.py`
fails the build if any other GCC file, any member of a GCC archive, or
any other file under `/usr/` is linked in, so the notice stays true.
No other GCC code is linked into a shipped file of `runtime-linux`.

`runtime-riscv` makes no exception to the source rule (decision 51). Its
programs also contain helper routines from `libgcc`. Each release carries
the source of GCC, with Ubuntu's changes, and `gcc-objects.txt`, which lists
the GCC objects inside each program. It carries the source of Emscripten
too, whose support code is in the emulator. The project does rely on the GCC
Runtime Library Exception, version 3.1, and on the linking permission in the
LGPL files, to combine GCC's objects with the programs. BusyBox needs this,
because it is under the GPL, version 2 only.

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

1. A Pages row has a `path` that starts with `<runtime>/<version>/`, for
   example `runtime-linux/v0.2.0-rc.1/linux.bin` (decision 61). Its address
   is `runtime_url` (section 5) followed by the part after that folder. Today
   that puts the file at `https://snowch-labs.github.io/<path>`. The path
   follows today's rule 8: relative, no `..`, `.` or empty part, no
   trailing slash, no repeats, and no path is also the folder of
   another.
2. A source row has a `url`:
   `https://github.com/snowch-labs/<runtime>/releases/download/<tag>/<file>`,
   with this release's tag. Each file name appears once.
3. Kinds: `runtime`, `notice` (notices pages and component notice files:
   Apache NOTICE files, BSD-4-Clause acknowledgements, file-level
   exceptions), `licence` and `source`.
4. Every `runtime` file belongs to at least one component.
5. Every component lists its licences, its notice files and at least one
   source row. The snapshot's component lists the base, supplement and
   runtime repository source files. The check fails if any guest
   component has a source row that the snapshot's component lacks
   (decision 31).
6. Every licence named by a component maps to a `licence` row.
7. A source file may be carried forward unchanged from an earlier version
   only if it has the same size and SHA-256 in that version's attested
   inventory, and every binary attributed to that component is byte for
   byte the earlier version's. For a component that only the snapshot
   holds, the binaries are its programs inside the snapshot, not the
   snapshot itself (decision 62).
8. The file `SHA256SUMS` holds exactly the `files` rows: the path for
   Pages rows and the file name for source rows, in today's row format.
   The offline manifest lists the same files, without `<runtime>/<version>/`.
9. Every row is a plain file. A hard link in a build input becomes a
   separate copy on Pages and in the offline archive. Two rows may share
   a SHA-256 (decision 23).
10. The source row of an archive with files taken out has the field
    `removed`: the file name of the list. The list is on the release as a
    source row of its own, too. No component with a licence that asks for
    the full source names such a row (decision 55).

### Snapshot

A snapshot is a `runtime` file with its own component. That component
names every component of the guest image and their licences. Its source
is every source row of those components, plus the capture scripts, the
harness and its configuration (review finding 4). In the inventory these
are the base, supplement and runtime repository source files (rule 5).
A capture contains no course files. A recipient may use a modified
snapshot from their own origin. The binding to the runtime path is a
fast-start check, not a restriction.

The loader restores only when the page that runs it shares the runtime's
origin (decision 27). A course always starts the runtime in the
runtime's own frame, so this holds. A page anywhere else boots normally:
slower, but complete. This is reasoned from the code, not tested in the
frame. A later move to other addresses must test it again. On a loopback
address such as 127.0.0.1, the loader restores from any folder. This is
intended (decision 28): it lets the offline archive run from any local
folder, and lets a recipient run a modified copy.

The runtime tree serves the disk blocks that a restore needs as single
files as well as inside packs. Both are runtime files and rows of the
inventory. A snapshot is captured once: a workflow keeps the capture as
an artifact, the licensing review checks those exact bytes, and the
release workflow accepts only a snapshot with the reviewed SHA-256. Two
captures of `runtime-linux` never give the same bytes, so a new capture is
a new snapshot that needs its own review. A runtime whose snapshot comes
out the same each time needs no kept artifact. Its release workflow makes
the snapshot again and stops unless the SHA-256 is the reviewed one
(decision 54). Copies of supplement files in the guest's
host folder are removed before the state is saved.

A capture run on `main` keeps the snapshot artifact for 89 days and
the supplement source artifact for 90 days, the most GitHub allows, so
the source always outlives the snapshot (decision 34). Any signed-in
GitHub user can download them in that time, so the snapshot artifact
holds, beside the snapshot, a list of the three source files with their
SHA-256, or links to them. The list is in the capture report,
`capture.json`, under `digest.sources`. The run uploads the supplement
source file first, checked against its pin, and the snapshot only if
every later step passes. The list links that artifact, the rc.4 base
source asset and the runtime repository archive at the capture commit,
and the run checks that each link answers (decision 39). The source of a
guest package that is newer than the rc.4 base source is in the supplement
artifact and in the list too (decision 59). A release made
after the snapshot artifact expires needs a new capture and a new review
(decision 35). A release should follow its
review within weeks.

While GCC is the default compiler, the capture is warm (decision 40): it
is taken after one throwaway GCC build, so GCC is already in the
snapshot's memory. The throwaway build compiles a file from the runtime
repository, never a course file, so a capture contains no course files
by construction (decision 43). Its source rows are the same as a normal
capture's. If TinyCC becomes the default, a normal capture may replace it. That is
a new snapshot with its own review.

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
| LGPL-2.1 or later, with `varargs.h` in the public domain | TinyCC's own headers (decision 21) |
| GPL-2.0 or later with a runtime linking exception | TinyCC's helper library `libtcc1.c` (decision 21) |
| LGPL-2.1 or later | `va_list.c` and the alloca files in TinyCC's helper library (decision 21) |
| GPL-3.0, original GPL-2+ grant kept | kmod tools |
| LGPL-3.0, original LGPL-2.1+ grant kept, with Apache-2.0 for OpenSSL 3 | libkmod and shared helpers |
| GPL-3.0 with the Bash parser exception | Bash and bundled Readline |
| GPL-3.0 | coreutils, gzip, diffutils |
| GPL-3.0, GCC Runtime Library Exception notices kept | GCC, binutils and GCC runtime code in the base guest, conveyed under ordinary GPLv3 with their source in the base source file |
| GPL-3.0-or-later with the GCC Runtime Library Exception 3.1, relied on | GCC's start-up objects `crtbeginS.o` and `crtendS.o`, linked into the supplement's static TinyCC and session helper. GCC's source is not shipped; `GCC-RUNTIME-NOTICE.txt` says where it is published (decision 44) |
| BSD-3-Clause and public domain | Dash |
| 0BSD | Toybox |
| MIT | musl 1.2.3 and project init files in the base, musl again in the RC.7 supplement, and the session helper in the supplement |
| MIT | the project's own web files: loader, runtime module, service worker, frame page and module, offline manifest |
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

`runtime-riscv` has its own policy file. Its starting list:

| Licence route | Components |
| --- | --- |
| MIT | TinyEMU, the project's patches, page code, boot loader and helper program; musl 1.2.4 |
| MIT, NCSA, Apache-2.0 with LLVM exception, and public domain | Emscripten's support code in the emulator |
| GPL-2.0-only, with the Linux syscall note | Linux kernel |
| GPL-2.0-only, with BSD-3-Clause parts | BusyBox |
| GPL-3.0-or-later, with LGPL-2.0-or-later, LGPL-2.1-or-later, BSD-3-Clause and Zlib parts | GNU binutils |
| GPL-3.0-or-later with the GCC Runtime Library Exception 3.1; parts LGPL-2.1-or-later | GCC's start-up code and helper routines, with their source on the release. The exception is relied on to combine them with the programs (decision 51) |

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

The base tree from RC.4 has its own `index.html` and `terms.html`. The
runtime's generated notices page replaces that `index.html` in the
version folder (decision 22). The RC.4 pages are kept under
`notices/rc4/`, with their text unchanged except that each source link
points to the source file on the release. The release check fails if
any served page links to a path in the version folder that is not an
inventory row.

### Directions for third parties

A page that is not a known consumer may load the runtime. So the runtime
carries its directions in band:

- every module that a page or the frame loads to start the runtime
  starts with a comment giving the notices page URL and the release page
  URL. Today that is `runtime.mjs`, `loader.mjs` and the frame's module.
  The release check fails if one lacks it (decision 29);
- the guest image holds a file, such as
  `/usr/share/doc/<runtime>/SOURCE.txt`, giving the same URLs. For
  `runtime-linux-v0.2.0-rc.1` the RC.4 disk is unchanged, so this file
  is added the first time the base is rebuilt (section 9, decision 9).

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
  status.json                     hosted, retired and suspended versions
  v0.2.0-rc.1/index.html          notices page
  v0.2.0-rc.1/licences/, notices/
  v0.2.0-rc.1/sw.js               the runtime's service worker
  v0.2.0-rc.1/frame.html          the page a course starts the runtime in
  v0.2.0-rc.1/offline-manifest.json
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

### The runtime's address

On 2026-12-20 the owner decided that a runtime's address is a single
setting, not an assumed sibling path (#46), and named it `runtime_url`
(section 9, decision 19). A course reads the runtime's address from one
place, `runtime_url` in its `runtime.json` (section 5). Nothing else in
a course, the runtime, the release checks or the browser tests may build
a runtime or source address from a fixed path, such as a sibling folder
on the same host. The runtime's own files refer to each other by
relative address inside the runtime site. The snapshot binding in
`profile-data.mjs` is written from the same address when the snapshot is
captured.

Today `runtime_url` is `https://snowch-labs.github.io/<runtime>/<version>/`.
A later move to one subdomain per course is a separate decision. With
one setting it is a configuration change and a new snapshot capture,
not a redesign. The owner's comment on #46 lists the expected effects of
a move. They are reasoned, not tested: each course gets its own storage;
the runtime is then on another origin from the course, so the frame,
any worker the runtime starts and the snapshot binding need rework; data
saved under the old address is lost; notices that name addresses change.
The snapshot restores only on the runtime's own origin (section 2,
"Snapshot"), so a move must test the restore again.

### Offline copies

On 2026-12-20 the owner chose option C of #46, with the archive as a
plain link: the runtime saves itself. Option B, where a course's service
worker saves the runtime, is not used. Option D, where a course copies
the runtime onto its own site, is rejected. The tests behind this choice
are in section 7, "Results of 2026-12-20: offline tests".

Each hosted version serves these files beside its runtime files. They
are runtime files like any other: rows of the inventory, covered by the
version's licensing review.

| File | What it does |
| --- | --- |
| `sw.js` | The runtime's service worker. Its scope is the version folder. It keeps each file that a start in the frame fetches, once the file passes its check, unless the learner turned keeping off (save rules 1 and 9). On the learner's explicit request it saves the rest of the offline manifest, or one of its sets, into the same cache for that version. It serves every kept or saved file from that cache, including the notices page, notices and licence texts, also offline. |
| `frame.html` and its module | The page a course loads in a same-origin frame to start the runtime. The loader runs in this page, because it needs a document. The frame talks to the course page by `postMessage`. The frame page shows, as static HTML, the runtime name and version and a link to the notices page. A save request it receives runs only after a user action in the frame or in a course page under this contract. |
| `offline-manifest.json` | Path, size and SHA-256 of every file in the version folder except itself. It is a Pages row of the inventory, so a course's pin covers it. Its other rows equal the inventory's Pages rows. It may group the rows into sets: a core set, saved first, and add-on sets. Every `notice` and `licence` row is in the core set. A row may be in more than one set, and is saved once (save rule 10). Each row also carries its inventory `kind`, so the worker can find the `notice` and `licence` rows (save rule 9). The manifest of v0.2.0-rc.1 has no `kind`, so the first runtime version that keeps files adds it. |

The runtime site also serves `status.json` at its root, outside every
version folder, so a removal deploy keeps it. It lists each version as
hosted, retired or suspended, and marks a version withdrawn for a rights
reason, with a short notice. Each deploy of the runtime site writes it
from the repository's records of hosted, retired and suspended versions.
Only the owner's recorded decision in an incident sets the rights mark
(section 2). `status.json` is project data, not part of any version. It
is in no inventory and carries no code. Its notice texts are reviewed in
the deploy's pull request. The runtime's worker never stores
`status.json`. The frame reads it with `cache: 'no-store'`. Its format
only ever gains fields. A version once listed is never removed from it.

The save follows these rules:

1. The runtime's worker may keep, without asking, each file that a
   start in the frame has fetched, once it passes the check in rule 2.
   This is keeping. Keeping downloads nothing else, except the files in
   rule 9. A learner who turned keeping off keeps that choice, and can turn it
   on again (decision 46, note of 2026-12-23). Any
   other download for offline use starts only on the learner's explicit
   request: a yes to the course's offer, or the save button in its
   settings. This is saving. Nothing saves the runtime in advance
   (decision 46). No start is made, and no file is fetched, only so that
   it can be kept.
2. Each file is checked for size and SHA-256 of its decoded bytes
   against the manifest, and stored as a new response of those bytes.
   Content-Length is never trusted: Pages compresses `.wasm` and `.bin`,
   so Content-Length is the compressed size.
3. The manifest is kept with the saved copy, so the copy can be verified
   offline. A repair fetches only files that fail and reuses the rest.
4. A file that answers 503 is retried. A 429 makes the save back off.
   Pages returned both during the tests.
5. The page asks for persistent storage when the learner saves. No test
   browser granted it, so nothing relies on it.
6. No source file is saved in the browser. A page cannot read a release
   asset, because the release host sends no CORS headers. The source
   files and the offline archive are offered as plain download links
   beside the save control (section 5).
7. Repair and Update never fetch a retired or suspended version, from
   the runtime site or from anywhere else, and never fall back to a
   course site.
8. The manifest lists every `notice` and `licence` row of the version.
   The release check fails if one is missing. The notices page says, in
   text that does not need a connection, that its source links need
   one, that the project keeps these files at these addresses, that the
   runtime's offline archive on the release holds the source, and how
   to report missing source.
9. Before keeping keeps any other file of a version, it keeps that
   version's `offline-manifest.json` and every row of it whose kind is
   `notice` or `licence` (rule 8), including the notices page and
   `terms.html`, each checked as in rule 2. If one of them cannot be
   kept, keeping keeps nothing more of that version until it can. So no
   kept binary is in the browser without its notices. These are the only
   files keeping fetches that a start did not. Online, the notices page
   also stays one link away from every course page, as before.
10. A save may cover the whole manifest or one set. The core set comes
    first. An add-on set is offered when a lesson first needs it. A row
    shared by two sets is saved once.
11. A kept copy is never reported as saved. The frame reports kept and
    saved files separately. Only a save that verifies every file of the
    core set, or of the whole manifest, makes the version ready offline.
12. Offline, a request for a file that is neither kept nor saved fails,
    and the runtime stops. There is no error inside the guest. So a
    course does not offer a command offline until the set that holds
    its files is saved (section 5).
13. When a course pins a new version, keeping starts again in that
    version's cache. Nothing is downloaded for the new version until the
    learner says yes to the update. The course offers the update after a
    successful build, until the learner answers. "Not now" ends the
    offer for that version. If a yes could not be carried out, the
    course may offer again. A saved copy of the old version stays
    until the learner saves the new one or removes the old one, and as long
    as another course on the site counts on it. Files of the old version
    that were only kept go once a program has run with the new version
    (decision 46, note of 2026-12-23).

A course starts the runtime through the frame. Only a start in the frame
reaches the runtime's worker: a page that imports the runtime directly
sends the runtime's requests through the course's own worker, which
passes them to the network, so that start fails offline (section 5).

**Withdrawn versions.** In this part a saved copy includes a kept copy
(save rule 1). When the page is online, the frame reads
`status.json` before it starts a saved copy. If the version was
withdrawn for a rights reason, it does not start the saved copy. The
course page says why. An update always moves to the version the course
pins, because a learner only runs a runtime the course was tested with.
If the course now pins another version, the page offers that update. If
the course still pins the withdrawn version, nothing may be fetched, and
the page explains that no update is available until the course is
updated. Offline, the page cannot read `status.json`, so the saved copy
keeps working until the next online visit.

The block covers rights withdrawals only. A saved copy of a version
retired or suspended for another reason is not stopped. When a saved
version is retired only because a newer one exists, the page offers the
update and the saved copy keeps running. The update is not forced.

When a saved version was suspended, or retired for another reason that
is not rights, the page warns when online and the saved copy keeps
running (decision 20). The warning gives the reason, the reporting link
and the update offer. The update moves to the version the course pins.
If the course still pins that version, the warning says no update is
available until the course is updated. For a version suspended after a
source check failed, the warning also shows the correction notice and
the corrected source link, when `status.json` has one. Offline nothing
changes. `status.json` carries a reason text for each suspended or
retired version.

The block, and every hash check before a start, are choices of the
project's own frame and worker, which are MIT files and not part of any
covered work. They decide only what the project's page starts. They
never delete or alter the saved files. A saved copy is removed only when
the learner asks, or saves a newer version. A course may remove an older
version's files that were only kept from visits (decision 46, note of
2026-12-23). A recipient may run, study, modify and relink the
covered works by other means, from their own origin or from the offline
archive (section 2), as for a modified snapshot.

Limits that the tests measured:

- The loader reads `document`, so the emulator cannot run in a worker
  without loader changes. The frame is the place it runs.
- A worker in a version folder cannot take a wider scope. Pages sends no
  `Service-Worker-Allowed` header.
- Every page on `snowch-labs.github.io` shares one Cache Storage and one
  quota. Any page there can list and delete another's caches.

Reasoned, not tested:

- Clearing site data, or eviction under storage pressure, removes every
  course's saved copy, the runtime's copy and saved learner work at
  once, because storage belongs to the origin. The
  [offline design](../offline-update-design.md) gives a course's duties
  that follow from this.

## 4. Source availability and ordering

### The FSF FAQ and this contract

FSF FAQ, as read by the owner on 2026-12-20. The GPL-2.0 FAQ
([SourceAndBinaryOnDifferentSites](https://www.gnu.org/licenses/old-licenses/gpl-2.0-faq.html#SourceAndBinaryOnDifferentSites)),
"Can I put the binaries on my Internet server and put the source on a
different Internet site?":

> The GPL says you must offer access to copy the source code “from the same place”; that is, next to the binaries. However, if you make arrangements with another site to keep the necessary source code available, and put a link or cross-reference to the source code next to the binaries, we think that qualifies as “from the same place”.
>
> Note, however, that it is not enough to find some site that happens to have the appropriate source code today, and tell people to look there. Tomorrow that site may have deleted that source code, or simply replaced it with a newer version of the same program. Then you would no longer be complying with the GPL requirements. To make a reasonable effort to comply, you need to make a positive arrangement with the other site, and thus ensure that the source will be available there for as long as you keep the binaries available.

The current GPL FAQ
([SourceAndBinaryOnDifferentSites](https://www.gnu.org/licenses/gpl-faq.html#SourceAndBinaryOnDifferentSites)),
same question:

> Yes. Section 6(d) allows this. However, you must provide clear instructions people can follow to obtain the source, and you must take care to make sure that the source remains available for as long as you distribute the object code.

| What the FAQ asks | How the contract meets it |
| --- | --- |
| A link or cross-reference next to the binaries | Exact release-asset links, with size and SHA-256, in the same row as each binary on the notices page (section 2). On every course page that can start the runtime, the same links once in the source block, one line that opens to them (decision 47), with a "Source and licences" link to it beside the control that starts the runtime, one short link in a full-screen view that can start it, and the same links in one line, closed by default, in the first-start introduction (section 5) |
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

Redirects (decision 24):

- Build tools that fetch inputs accept only these hosts: `github.com`,
  `objects.githubusercontent.com`, `release-assets.githubusercontent.com`,
  and `deb.debian.org` for Debian inputs. `snapshot.debian.org`, the
  Debian snapshot archive, is a fallback for a Debian input that is no
  longer on `deb.debian.org`. Every Debian input is still checked by its
  pinned SHA-256, from either host (decision 45). Adding a host is a
  reviewed change. `runtime-riscv` has its own list (decision 53).
- The source checks follow any HTTPS redirect, as a learner's browser
  does, and pass when the size and SHA-256 match. A redirect to a host
  not on the list opens a warning issue. It is not a failure. A redirect
  to plain HTTP is transient.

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

- Every week, and after any failure in each hourly run, the runtime repository
  downloads every source file of every hosted or retained version and
  compares the bytes.
- On a definite failure (section 6) of a hosted version's source, the
  workflow starts a removal-only deploy at once to suspend that
  version's binary. On a transient failure it checks again in the next
  hourly run, and suspends the version after 24 hours of failed checks of
  that version, one after the other (decision 36). The incident procedure in
  [licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check)
  then applies.
- The 24 hours count for each hosted version by itself, from the first
  failed check in the row, not from the opening of the issue. The first
  failed check that comes 24 hours or more later starts the removal. A check
  that the version passes ends the row, also while the issue stays open for
  another version. A check that breaks off counts as failed for every hosted
  version, but a run that somebody cancels does not count.
- A check that cannot read the live `status.json` keeps the times that are
  there and adds none. It removes nothing, also when it finds a definite
  failure. The next check that can read the file starts that removal. Until
  then only the owner can take the version down, by hand.
- The issue's text keeps these times in a hidden last line. If that line is
  missing or cannot be read, the hours start again. They also start again in
  a new issue. Nobody should close the issue by hand while a version fails:
  the hourly runs then end too, and the next check can be a week away.
- GitHub starts hourly runs late or leaves some out, so there are fewer
  checks than hours.
- On 2026-12-23 the check in `runtime-riscv` does three things that the one
  in `runtime-linux` does not do yet:
  - It asks for the removal before it writes the issue. `runtime-linux`
    writes the issue first. If GitHub refuses that, the run asks for no
    removal, also after a definite failure.
  - It starts the hours again when more than 12 hours lie between two
    checks, because nobody knows what happened in between.
  - It deletes the hidden line when a check closes the issue. In
    `runtime-linux` an issue that is opened again counts from the old times.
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
  to suspend. `runtime-linux-v0.2.0-rc.1` is different while its offline
  archive stays on its release: the owner then removes that archive.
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
rule 5. Text inside a closed `details` counts only for the source block,
as described below. Links are plain `<a href>`, usable by keyboard
before any boot and without signing in.

- "Use trusted code only" and "Keep secrets out of the guest", each in
  one run of text, once, at the start of the source block's content. The
  first-start introduction shows both too, in plain sight ("The two safety
  warnings" below);
- one source block, described below;
- a "Source and licences" link to that block beside the control that
  starts the runtime, described below.

The owner decided this placement on 2026-12-20, after an independent
licensing review whose fixes were applied (section 9, decision 37, and
the [decisions](../licensing/decisions.md#source-link-placement)). It
replaces the earlier rule of full links beside each launch control.
The same reviewer rechecked the fixes at ef8ea2d on 2026-12-20 and found nothing blocking.

**The source block.** Each page carries it once, headed "Source and
licences". It holds:

- the runtime name and exact version;
- a link to the notices page, `index.html` at the runtime's
  `runtime_url` (today
  `https://snowch-labs.github.io/<runtime>/<version>/index.html`);
- a link to each source file at its release-asset URL with size and
  SHA-256, under "Complete corresponding source for exactly this
  version";
- a link to the release page;
- a link to the reporting route.

**The block is one line.** The owner decided on 2026-12-21 that the
block is collapsed to one line, closed by default (decision 47). This
applies once its licensing recheck is done. Until then the block is
never inside a closed `details`, a dialog, a popover or any other panel
that the learner must open.

- The block is a `details` element. Its `summary` reads "Source and
  licences". The summary line is visible static HTML on every page that
  can start or save the runtime. It is never inside another closed
  `details`, a dialog, a popover, a menu or any other panel that the
  learner must open.
- It opens without scripts, as any `details` does. It opens by keyboard,
  and a screen reader announces it as a control that is collapsed or
  expanded.
- It is closed by default. The link beside Run and each full-screen view's
  short link open it, by a small script where the browser does not. It
  also opens when the page is printed, and when another link leads into
  it, where the browser or a small script can do so.
- Its content stays complete: every item listed above, as plain
  `<a href>` links in the page's static HTML. A closed `details` hides
  them from view, not from the page.
- The `details` wraps the block from outside. An element that a course
  build fills inside the block, such as a release source element, stays
  inside it unchanged, so a check of that element does not change. The
  `details` itself has no `hidden` attribute, `hidden="until-found"`
  included. Text in a `hidden` element inside it still does not count.
- An offline or archive copy of a page carries the block in the same
  way.
- The course release that collapses the block is approved only once
  the course's check refuses a block inside another closed panel, and
  refuses a page whose block does not start with the two warnings.

**The two safety warnings.** "Use trusted code only" and "Keep secrets
out of the guest" are safety notes for the learner. They are not licence
terms. They appear in three places:

- In the first-start introduction, outside every closed panel and in view
  when the dialog opens. With very large text on a small phone they come
  before the status line, so that they are still in view. The introduction opens at the first start in a browser, while
  Linux is still starting and before the learner's first program runs. It
  counts as seen only when the learner closes it. If a failed start replaces
  it with another dialog, it opens again at the next start.
- As static text at the start of the "Source and licences" block's content,
  on every page that can start the runtime. No script puts them there.
- On the runtime's own notices page (section 2, "Notices page").

A page that can start the runtime and never opens that introduction, for
example because it does not use the shared Code runner control, shows both
warnings in plain sight beside the control that starts it.

On other pages they no longer sit beside Build and run, and a page does not
repeat them elsewhere. Note, 2026-12-22: the owner changed this. Text that repeats on
every page is not read, so one clear showing is worth more. The automated
licensing review of 2026-12-22 found this enough, on four conditions
(question 9 below):

- The course raises its introduction version in the release that moves the
  warnings, so that a learner who closed the old introduction sees them once.
- The course passes its source links to the introduction (`sources` in the
  shared shell). Without them the shell leaves the warnings out.
- Every page that can start the runtime has them as static text at the start
  of the block, and the course's check refuses a page without them.
- A page that can start the runtime without the introduction shows both beside
  its start control.

In a course that is one document, the block sits outside any element
that a lesson change hides or replaces, for example in the footer. Text
inside a `hidden` element does not count. If the block is not in the
footer, the footer links to it.

**Where the runtime starts.** A link with the visible text "Source and
licences" sits beside the control that starts the runtime and leads to
the block on the same page, which opens as above. That control is the
page's main Run (or Build and run) button
([header and controls](../header-and-controls.md#source-and-licences)).
The owner decided this on 2026-12-22 (decision 37, as amended).

- The link is plain static HTML in the button's own row, and shows
  whenever the button shows, at every width, without opening a menu. In a
  lesson in steps it moves with the button.
- Following it never changes the course's lesson or route, even while a
  program runs and before the runtime starts.
- With several Run buttons, only the main one has the link.
- A page with a separate button that only starts the runtime has the link
  near that button too, for example at the end of the sentence below it.
- The Code runner panel in the header can start the runtime too. It
  carries the link beside its own Start. This serves a home page that has
  no Run button.
- A page that starts the runtime without a button shows the link without
  one.
- A course that still has the link in its header after Code runner, the
  older place, keeps it there until the release that adds the new one. No
  page is ever without both.

A modal or full-screen view
that can start or use the runtime carries one short "Source and
licences" link, because the page is inert behind it. The first-start
introduction appears at the first start in a browser, from the header
or from a lesson's run control. It carries the block's links too, in one
line that opens to them, so the dialog names the source the first time a
browser fetches the runtime. The owner decided on 2026-12-22 that this line
is closed by default (decision 47, as amended).

- The line is a `details` element. Its `summary` reads "Source and
  licences". The summary is in the dialog without opening anything. With
  large text the reader may need to scroll to it. It is never hidden and
  never inside another closed panel.
- It opens without scripts, by keyboard and by screen reader.
- Its content is complete and in the page while the line is closed: every
  link of the page's block, with the same addresses. A link to a file reads
  as a plain label with the file name after it.
- These links are a copy. The block on the page stays the full set, with
  the sizes and SHA-256 values.

If a course page lacks its block or its link, that course is fixed or
its launch is turned off. The runtime's binary stays up for every other
course. It comes down only if its notices page or a source file fails
(decision 38). The fix comes within 24 hours of the gap being found, by
a check or a report. If the page is not fixed by then, that course's
launch is turned off until it is (decision 41). A block that the link
beside Run does not open, with scripts on, counts as a missing link.

Links name the exact pinned version, never "latest". A course that loads
two runtimes shows both sets. Third-party code that the course site
serves, such as a service worker shim, has its notices on the course
site. CI parses the static HTML as pipeline.py's `Visible` class does and
checks that every runtime link matches `runtime.json`. `Visible` counts
text inside a closed `details`, so it finds the block's links. It does
not check where in the page the warnings sit: the course's own check
does. People still review what CSS can hide.

A course service worker passes runtime and source requests through to
the network unchanged and never stores them in Cache Storage.

The course's worker and the runtime's worker divide the requests by
scope. The course's worker controls the course's pages and stores only
the course's own files. The runtime's worker controls the runtime's
frame, so it sees every request the runtime makes there (section 3,
"Offline copies"). In the tests of 2026-12-20, with both workers
installed, a start in the frame used only the runtime's worker. A start
by importing the runtime into the course page went only through the
course's worker to the network, and failed offline. So a course must
start the runtime through its frame whenever a saved copy may exist.
Under the owner's decision a course always starts it there.

The panel that holds the control to save the runtime for offline use
carries the same items as the source block: the runtime name and exact
version, a link to the notices page, a link to each source file at its
release-asset URL with size and SHA-256 under "Complete corresponding
source for exactly this version", a link to the release page, and the
reporting route. It also links the runtime's offline archive. They are
plain `<a href>` links. A page cannot fetch release assets, so these are
links, not saves. The panel's text counts as static HTML for this rule
when the panel is open. The source block on the same page still applies.

Since 2026-12-22, by the owner's decision, these items sit behind one line
in the panel that is closed by default, as in the first-start introduction:

- The line is a `details` element directly under the save button. Its
  `summary` reads "Source and licences". When the save button is in view, no
  other content stands between it and the line. The line is never inside
  another closed element. While a save runs or is paused, the pause or resume
  button stands in the save button's place. With a complete copy there is no
  button there, and the line stays where it is.
- It opens in place, by keyboard and by screen reader.
- All the items are in the page while the line is closed, with sizes and
  SHA-256 values. The file links use the same labels as the introduction.
- The runtime's name and exact version are the first line inside the box, next
  to the source files that they belong to. The rest of the panel does not name
  them, because a learner cannot do anything with them (the owner decided this
  on 2026-12-24). Only the row of an older saved version names a version, so
  that the learner can tell the two apart.
- These stay in plain sight, outside every closed element: what saving the
  runtime downloads, and, wherever Remove is offered, that it affects other
  courses on the same site. While a save runs
  or stalls, its size and its file count stay too. Where the runtime has
  add-ons, the panel says that the main save does not include them.
- The line stands above any add-on's own save button, so that it covers those
  too.
- The add-ons sit behind one more closed line, below this one. It is one
  `details` with a clear `summary`, in no other closed element, and it holds no
  second one. It opens by keyboard. The line says which add-ons there are, and
  which are saved or being saved. What an add-on's save downloads, missing core
  files included, stands beside its button, inside the add-ons line, with a
  "Source and licences" link. So no save button ever shows without them.
- What a running add-on save shows stays outside the add-ons line: pause,
  resume, progress, size and failures. So do Remove, its effect on other
  courses, and older versions.
- An older saved version of the runtime links its own release page, which has
  that version's source files. Where the saved copy has a notices page, the
  row links that too. The source line covers only the version the course pins.

Each offer to save for offline use, the first and each add-on set's, is
also a control that saves the runtime (decision 46). Each is a short
notice, so it carries a
"Source and licences" link to the page's source block beside its save
button, as the control that starts the runtime does. The full items
stay in the settings panel that holds the save button. Neither the
offer nor the panel saves a source file: the source files and the
offline archive stay plain links.

Offline, a lesson does not offer a command whose files are in an add-on
set that is not saved (save rule 12). It says which set the command
needs and offers to save it when online.

### Pins

```json
{
  "runtimes": [
    {
      "repository": "snowch-labs/runtime-linux",
      "tag": "runtime-linux-v0.2.0-rc.1",
      "commit": "<40 hex digits>",
      "inventory_sha256": "<64 hex digits>",
      "runtime_url": "https://snowch-labs.github.io/runtime-linux/v0.2.0-rc.1/"
    }
  ]
}
```

The course keeps this as `runtime.json` and its deploy copies it to the
site root. `runtime_url` is the runtime's address, ending in `/`, the
single setting in section 3. A course reads the runtime's address only
from `runtime_url`. The file changes only in a reviewed pull request,
because a new pin changes what the course distributes (review
finding 9). No workflow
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

4. Pages serves every Pages row of that version at `runtime_url`
   followed by the row's path, with status 200, no redirect and the
   listed bytes. Every source file is reachable anonymously. On a pull
   request, its size equals the listed size, read from a HEAD request
   or, where the release host refuses HEAD, a one-byte range request.
   Before every deploy and weekly, it downloads in full with the listed
   bytes (decision 49).
5. The static HTML rules hold.
6. The course's `site/` holds no forbidden file.

### What a course never ships

- Any file placed into, linked with or loaded by the guest as code:
  executables, libraries, objects, archives of them, disk images,
  firmware, the emulator or its WebAssembly.
- Any snapshot or saved machine state (review finding 4).
- Prebuilt programs for learners.
- Any file whose SHA-256 matches a row of a runtime inventory, with one
  exception: a match on a `licence` row is allowed when the course ships
  that file as a licence text, its own or one that covers third-party
  code the course site serves, for example its MIT `LICENSE.txt`. The
  check allows the match only on a `licence` row, and prints the course
  path and the row. A person confirms that the course serves the file
  as a licence text. A match on any other row fails,
  `notice` rows included. One exception: a file that matches the named `licence`
  row may also match `notice` rows with the same bytes (decision 63). The licensing recheck of 2026-12-21 found this
  exception safe, and the owner confirmed it on 2026-12-22 (decision 48).

These rules also cover the course's Cache Storage and every file its
build or retention step places on the course site, including retained
releases.

The check rejects these by name, by content signature (ELF,
WebAssembly, gzip, tar, cpio) and by digest. Lesson text and source that
the page writes into the guest are allowed. Whether that boundary is
right is for the licensing review.

## 6. Verification and failure

| Who | Checks |
| --- | --- |
| `<runtime>` publish | Inventory rules, licence completeness, no listed file in an archive with files taken out, offline archive equals the standalone files, every file attested before publication, anonymous downloads byte for byte |
| `<runtime>` Pages deploy | Every source file of every hosted version anonymously, every hosted version present, served bytes after deploy |
| `<runtime>` weekly | Every source file of every hosted or retained version |
| `<course>` | Steps 1 to 6 in section 5 |

A failure is definite when a check got a wrong answer: wrong bytes, size,
digest or metadata, a 404 or 410, or a definite attestation failure as
C Foundry's `RELEASE.md` defines it ("Verdicts"). Anything else is
transient: no answer, a timeout, another status, a redirect to plain HTTP,
a rate limit or a cancelled run. Right after a Pages deploy, a 404 or
old bytes are also transient until the check has retried for longer
than the delays measured in spike test 3 (section 4, "Going live").

| When | Definite | Transient |
| --- | --- | --- |
| Before publication or deploy | Stop. Change nothing. | Stop. Change nothing. Try again later. |
| After publication | Withdraw the offline archive. Keep every source file. Owner decides. | Change nothing. Re-run to verify. |
| Weekly source check | Start the removal deploy at once to suspend the version's binary. Confirm the removal with retries. | Check again in each hourly run. Suspend after 24 hours of failed checks of that version, one after the other. |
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
| 7 | Offline copy of a pinned runtime | Save the runtime through its own worker in a frame, and through a course's worker. Block the host. Start, restore and build. Remove the version and mark it retired. | Records which option works offline in each engine, storage per engine, and what a removed version's saved copy does. |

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
| 6 | Not tested | The runtime offline archive does not exist yet. A sandbox archive booted from 127.0.0.1 in test 7. |
| 7 | Measured | See "Results of 2026-12-20: offline tests" below. |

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
  On 2026-12-20 the owner decided not to use it (decision 33). It would
  block taking down a retired version's offline archive and removing a
  source file in an incident, which the project's rules require to be
  possible.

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
  limit (believed to be 2 GiB; C Foundry allows 3 GiB). The project does
  not use immutable releases (decision 33). Source
  availability rests on the project's rule never to delete or replace a
  source file and on the weekly check, which detects a breach. The tag
  ruleset keeps the release URL fixed. Neither stops someone with write
  access from deleting an asset.

### Results of 2026-12-20: offline tests

These tests ran on 2026-12-20 for issue #46, in the same two sandbox
repositories. The full record, with run links, is the
[test comment on #46](https://github.com/snowch-labs/course-and-lab-shared/issues/46#issuecomment-7892949957).
The runtime site served a tree built from `runtime-linux` at `541918a`
with the snapshot binding moved to the sandbox path, plus a test
service worker, frame and offline manifest: 1,210 files and 303,455,158
bytes. A small course was served at three paths, each with its own
worker. Every start restored the snapshot and ran GCC. Engines: Google
Chrome 158, Firefox 162 and WebKit through Playwright 1.66 on Linux, and
Safari 27.2 on macOS 15.8 through `safaridriver`. "Offline" means every
request went to a dead proxy, or, for Safari, packet filter rules
dropped traffic to Pages. An automated agent ran the tests. They are
measurements, not a legal opinion.

| Fact | Result |
| --- | --- |
| Runtime in a same-origin frame at its own path, with its own worker (option C) | Works offline end to end in all four engines. The snapshot restored in the frame. Ready in 0.86 to 1.27 s, start and GCC in 5.9 to 13.3 s. The runtime's worker served every request from its copy. |
| Course page imports the runtime directly after a C save | Fails offline in all engines: the requests went through the course's worker to the network and never reached the runtime's worker. |
| Worker and SharedWorker started from the runtime path | Their fetches were served from the runtime's copy, also offline. The loader reads `document`, so the emulator itself was not run in a worker. |
| Course worker saves the runtime (option B) | Works offline in all four engines. Each course keeps its own copy: two courses use about 0.6 GB. |
| Both workers installed | A direct start used only the course's worker. A frame start used only the runtime's worker. `crossOriginIsolated` was false everywhere: cooperative mode, one core. |
| Integrity | A tampered block was found and repaired by fetching one file. A save interrupted at about 420 files resumed and reused what it had. |
| Removal | In Chrome, Firefox and WebKit, with the version folder removed and `status.json` saying retired, saved copies of both options still started online and offline. Online, `status.json` was readable from the course page and from the frame. Offline it was not. A fresh browser could not start the removed version. The runtime's worker stayed in control although its `sw.js` then answered 404. |
| Offline archive on 127.0.0.1 | A sandbox archive, the version folder and a small start page, booted, restored and ran GCC from `http://127.0.0.1` with every other host blocked, in Chrome, Firefox and WebKit. A Pages page reaching 127.0.0.1 is blocked by default in all three; WebKit has no permission to allow it. |
| Release assets from a page | Not readable. The release download answers without `Access-Control-Allow-Origin`, so a page gets a CORS error or an opaque response. |

Storage measured per engine:

| Engine | Quota reported | One copy | `persist()` | Save time | Over quota |
| --- | --- | --- | --- | --- | --- |
| Chrome 158 | about 10.7 GB, growing with use | 304 MB | false | 15 to 22 s | Not reached with three copies |
| Firefox 162 | about 10.7 GB | 294 MB | no answer in 10 s (a prompt) | 9 to 19 s | Not reached with three copies |
| WebKit on Linux | about 1.05 GB | 303 MB | false | 8 to 32 s | The fourth copy failed with a quota error |
| Safari 27.2, macOS | about 82 GB | 303 MB | false | 10 s | Not reached with two copies |

Other findings:

- Stored usage is close to the decoded size (303 MB), not the transfer
  size (253 MB). A gzip response stored as received keeps the
  compressed Content-Length but reads back decoded bytes.
- Pages answered 503 for up to 7 of 1,210 files on a first save, and
  five retries fixed them all. A fourth 0.3 GB save from one runner
  within about a minute got 429 for 104 to 202 files, and then the
  frame itself failed to load.
- A version-folder worker cannot take a wider scope. Pages sends no
  `Service-Worker-Allowed` header.
- Every page on `snowch-labs.github.io` shares one Cache Storage. The
  course page could list and delete the runtime's cache.
- Firefox and WebKit ran a redeployed course worker within 14 to 19 s.
  Chrome still ran the old worker about 25 s after two navigations.

Not tested:

- Phones and tablets: iOS, iPadOS and Android.
- Whether Safari keeps a saved copy across restarts, and when it evicts
  unused site data. Safari's test sessions keep no data.
- A 0.3 GB save over a slow link, and how it fares against the worker's
  lifetime. Background Fetch.
- Many learners saving at once from one address, such as a classroom
  behind one network address, against Pages' rate limits.
- A course embedded by another site (storage partitioning).
- A deployed `suspended` state. It would use the same file and code
  path as `retired`.
- The rights-withdrawal block. Only a retired state with a notice was
  deployed. No saved copy was refused.
- Which browser "clear" actions remove saved copies, and how each engine
  evicts. The real offline archive, which does not exist yet: the
  sandbox archive's notices and source were not opened locally.

## 8. Migration and amendments

Nothing already published changes. RC.1, RC.2, RC.4, RC.6, RC.7, RC.8
and RC.9, their tags, assets and both live sites stay as they are.

1. RC.7 and RC.8 are finished. #39 was closed without merging. #43 sets
   the manifest back to `null`. RC.9 was published on 2026-12-20. Pull
   request #48 sets the manifest back to `null` after it.
2. This contract and the amendments below are reviewed and merged. The
   amendments were made on 2026-12-20. A second automated review found
   nothing blocking, and its findings were applied.
3. Create `runtime-linux` with the protections in section 1. Move the
   Linux build there. Capture the snapshot for
   `snowch-labs.github.io/runtime-linux/v0.2.0-rc.1/`. It is a new binary
   and needs its own review. Add the files in section 3, "Offline
   copies": the runtime's service worker, the frame page and its module,
   the offline manifest, and `status.json` at the runtime site's root.
   The loader needs a document, so the runtime runs in the frame, not in
   a worker. Read the runtime's address from one setting (section 3).
4. Publish `runtime-linux-v0.2.0-rc.1`, check its source anonymously,
   then deploy its Pages site. Repeat spike tests 1 and 2 on the real
   paths with the reviewed capture: restore from the real version path,
   in the frame and from a saved offline copy, and refusal from a moved
   copy (decision 30).
5. Make C Foundry lessons only, with `runtime.json` and the HTML in
   section 5. Its live RC.7 site lists the shared base row, so the shared
   copy stays while RC.7 is live (rule 14).
6. Make shared's demo page a consumer with its own `runtime.json`
   ([record](../licensing/decisions.md#linux-demo-on-a-pinned-runtime)).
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

#### Decided

On 2026-12-20 the owner decided two points from the spike results of
that date (section 7):

1. `runtime-linux-v0.2.0-rc.1` ships cooperative mode only, with no
   service worker shim. Parallel mode is a later change with its own
   build and test. Test 1 showed the RC.7 runtime working in
   cooperative mode from a sibling path, and that parallel mode needs a
   new runtime build before it can be tested.
2. The check after a Pages deploy retries for up to 15 minutes before a
   verdict (section 4, "Going live"). Test 3 measured delays of about
   three and a half minutes for new content and at least 11 minutes for
   a removed file.

On 2026-12-20 the owner decided these points on offline copies, in
issue #46:

3. A course must offer offline support. A copy of the lessons only, with
   honest text that Linux needs a connection, is an interim state, not
   an end state.
4. Option C, with the archive as a plain link. The runtime saves itself
   through its own service worker at its version path. A course starts
   Linux through the runtime's frame and never stores runtime files.
   The save panel links the runtime's offline archive as an ordinary
   download. Option B is not used. Option D is rejected (section 3,
   "Offline copies").
5. If the page is online and sees that the saved version was withdrawn
   for a rights reason, it does not start the saved copy. It explains
   why and offers to update to the version the course pins (decision
   18). Offline, the saved copy keeps working until the next online
   visit.
6. A save asks for persistent storage. A course offers export and import
   of learner work and progress as a file. The offline panel says what
   clearing site data removes ([offline design](../offline-update-design.md)).
7. The runtime's address is a single setting, not an assumed sibling
   path (section 3, "The runtime's address"). A custom domain with one
   subdomain per course is a later decision.

On 2026-12-20 the owner decided four points for the first runtime
build, in `runtime-linux` pull request #2:

8. The supplement is part of the runtime. TinyCC, musl and the session
   helper ship with it, as in RC.7 and RC.8.
9. The RC.4 disk stays unchanged for `runtime-linux-v0.2.0-rc.1`. The
   in-guest `SOURCE.txt` (section 2, "Directions for third parties") is
   added the first time the base is rebuilt. Until then the RC.4 base
   source meets rule 7, because every base binary is byte for byte the
   earlier version's.
10. The runtime repository keeps pinned copies of shared's code, compared
    with their sources in its CI, rather than calling reusable checks
    from shared.
11. The base source file keeps the RC.7 name,
    `complete-corresponding-source.tar.gz`. Same bytes, same name. Decision
    59 says what happens when a guest package is newer.

On 2026-12-20 the owner decided five of the six points in `runtime-linux`
pull request #3, in a comment there. The sixth is decision 21, below. The five:

12. Course logic stays out of the runtime. The runtime offers the
    compilers. Each course decides when to use which, so files such as
    C Foundry's `eligibility.mjs` and `start.mjs` belong to the course.
13. Writing back the 140 disk blocks that the packs also hold is
    accepted. The tree serves these blocks as single files as well as in
    packs (section 2, "Snapshot"). The tree grows to about 303.5 MB.
14. `compiler-channel.mjs` is dropped. It can return with a test when a
    course needs it.
15. Capture once, carry by digest. A workflow captures the snapshot and
    keeps it as an artifact. The licensing review checks those exact
    bytes. The release workflow accepts only a snapshot with the
    reviewed SHA-256 (section 2, "Snapshot").
16. The copies of `tcc`, `stdio.h` and `session` in the guest's host
    folder are removed before the state is saved.

On 2026-12-20 the owner decided the three points the amendment had left
open, in issue #46:

17. Ordinary retirement. When a saved version is retired only because a
    newer one exists, the page offers the update and the saved copy
    keeps running. The update is not forced.
18. An update moves to the version the course pins. A learner only runs
    a runtime the course was tested with. If a version is withdrawn for
    a rights reason and the course still pins it, the page explains that
    no update is available until the course is updated.
19. The address setting is named `runtime_url`, not `base`. It stays in
    the course's `runtime.json` (section 5).

The earlier points for the owner were decided. On 2026-12-20 the owner
decided that the rc.1 and rc.2 page also says "report missing source",
to match the rule that the project makes no written offer. The
correction itself does not change: both release pages keep the source
files and the private contact for missing source. Published release
notes keep their words.

The owner decided the other points on 2026-12-20
([decisions.md](../licensing/decisions.md#release-source)): never
deleting source has a narrow incident exception (section 2); it covers
every published release, so shared and each runtime repository stay
public (section 1); merging approves the Pages deploy of every reviewed
change, with the limits in section 1; the offline bundle comes down
with the hosted copy on retirement (section 4); and the rc.4 copy on
shared Pages may come down later by a recorded retirement decision,
with the rc.4 release file kept as the source.

Gaps closed by decisions 12, 13 and 15: capture-side files are course
files; the tree serves disk blocks both ways; a snapshot is one capture,
carried by digest.

On 2026-12-20 the owner approved answers to the points this section
listed as open, and to three points from the runtime's release workflow:

20. A saved copy of a version suspended, or retired for another reason
    that is not rights, keeps running. When online, the page warns with
    the reason, the reporting link and the update offer, and after a
    failed source check with any correction notice (section 3,
    "Withdrawn versions").
21. The TinyCC header, from `runtime-linux` pull request #3. The runtime
    ships TinyCC with real headers: the guest's C library headers,
    TinyCC's own headers and its helper library `libtcc1`. GCC stays the
    default. TinyCC is an opt-in fast build. A course marks the lessons
    that need GCC, and its tests build with both. Changed by the owner on
    2026-12-22: the choice is one setting in the header's Settings panel,
    and no longer a checkbox on every lesson. A lesson that needs GCC
    builds with GCC whatever the setting says. The output names the
    compiler when it is TinyCC. After three slow builds in a row the
    course may offer the switch once
    ([header and controls](../header-and-controls.md#settings-panel)). The pinned TinyCC
    version stays for the first release. The default may switch later
    if GCC proves too slow in use. A feasibility test built all 29
    runnable C Foundry lesson programs with TinyCC, with output identical
    to GCC's. The capture is redone once with the headers, then reviewed
    (decision 15). The licence rows are in section 2, "Licence texts".
22. The notices page replaces the RC.4 `index.html`. The RC.4 pages are
    kept under `notices/rc4/` with fixed source links (section 2,
    "Notices page").
23. Hard links become plain copies on Pages and in the offline archive
    (section 2, "Inventory", rule 9).
24. Build tools accept a fixed list of hosts. The source checks follow
    any HTTPS redirect and pass on matching bytes (section 4, "Going
    live", and section 6). Decision 45 adds the Debian snapshot archive
    as a fallback host.
25. Each release carries three source files: base, supplement with no
    course file, and the runtime repository (section 2, "Files on the
    release").
26. The releases are the store for build inputs. Build-only tools are
    pinned by digest with a fallback address (section 2, "Files on the
    release"). Decision 44 adds one exception for GCC's start-up code.
27. Restore is same-origin only, which always holds in the frame
    (section 2, "Snapshot").
28. Restore from any loopback folder is intended (section 2,
    "Snapshot").
29. Every module used to start the runtime carries the directions
    comment (section 2, "Directions for third parties").
30. Migration step 4 repeats spike tests 1 and 2 on the real paths with
    the reviewed capture (section 8).
31. The snapshot's source rows are the base, supplement and runtime
    repository source files, and the inventory check will enforce it
    (section 2, "Inventory", rule 5).
32. Pages row paths are relative to the version folder (section 2,
    "Inventory", rule 1). Decision 61 replaces this.
33. GitHub's immutable releases setting is not used (section 7).
34. The capture artifact is kept for 90 days, with a list of the source
    files beside the snapshot (section 2, "Snapshot"). As built, a run
    on `main` keeps the snapshot 89 days and the supplement source 90,
    GitHub's maximum, so the source outlives the snapshot. The list is
    `digest.sources` in `capture.json`.
35. A release after the artifact expires needs a new capture and a new
    review (section 2, "Snapshot").
36. A failing weekly source check is a definite fault 24 hours after its
    issue opens. The version's binary then comes down (section 4,
    "Weekly check and suspension").

    Amended on 2026-12-23. The owner decided that the 24 hours are 24
    hours of failed checks of that version, one after the other. This
    replaces "after its issue opens". An issue can stay open for days for
    another reason, and a version could then come down after one short
    fault. Section 4 says how the hours are counted.

Later on 2026-12-20 the owner decided four more points:

37. Source link placement (section 5, "Its own HTML"). Each course page
    that can start the runtime carries the full source links once, in a
    "Source and licences" block. A link to it sits beside the control
    that starts the runtime, and the first-start introduction carries
    the links. A modal or full-screen view that can start the runtime
    carries one short link. A lesson's Build and run needs none. This
    replaces "beside each launch control", also in the condition of the
    runtime releases decision. An independent licensing review found the
    placement meets the licence texts and asked for fixes first. They
    were applied before the decision. The same reviewer rechecked the
    fixes at ef8ea2d on 2026-12-20 and found nothing blocking. Decision
    47 amends it: the block becomes one line, closed by default, once
    its recheck is done.

    Amended on 2026-12-22. The owner decided that the link leaves the
    header and stands beside the main Run (or Build and run) button, at
    every width. As a text label between icons it looked out of place in
    the header of a phone. This replaces "A lesson's Build and run needs
    none", and the header as the place of the link in decisions 38 and 47.
    The conditions are in section 5, "Where the runtime starts". The
    automated licensing review of the same day found the idea safe on
    them. A header link stays allowed until each course has moved it.
38. A course page that lacks its block or its link is fixed, or its
    launch is turned off, for that course. A block that the link beside
    Run does not open, with scripts on, counts as a missing link. The
    runtime's binary does not
    come down for every course. It comes down only if its notices page
    or a source file fails (section 5).
39. The capture run uploads the supplement source file as an artifact
    of the same run, kept one day longer than the snapshot (decision
    34). The capture artifact's
    source list links it, the rc.4 base source asset and the runtime
    repository archive at the capture commit (section 2, "Snapshot").
40. The capture on `main` is warm while GCC is the default: it is taken
    after one throwaway GCC build. If TinyCC becomes the default, a
    normal capture may replace it, as a new snapshot with its own review
    (section 2, "Snapshot").

Later on 2026-12-20 the owner adopted the three optional points of the
licensing recheck:

41. A course page that lacks its source block or link is fixed, or its
    launch turned off, within 24 hours of the gap being found, the same
    limit as for a transient failure in decision 36. At 24 hours an
    unfixed page has its course's launch turned off until it is fixed
    (section 5).
42. rc.4 course pages get the same per-course scope as decision 38. A
    page that lacks its rc.4 links is fixed, or that course's launch
    turned off, within the same 24 hours. Other courses and the rc.4
    source are not affected
    ([source-distribution.md](../licensing/source-distribution.md#downstream-rc4-source-access)).
43. The warm capture's throwaway build compiles a file from the runtime
    repository, never a course file (section 2, "Snapshot").

On 2026-12-21 the owner decided:

44. For GCC's start-up objects `crtbeginS.o` and `crtendS.o`, linked
    into the supplement's static TinyCC and session helper, the project
    relies on the GCC Runtime Library Exception, version 3.1, and does
    not ship GCC's source. A notice in the supplement names the exact
    GCC version, quotes the exception and says where that GCC source is
    published. The supplement's build fails if any other GCC code is
    linked in (section 2, "Files on the release", and "Licence texts").
45. The Debian snapshot archive, `snapshot.debian.org`, joins the build
    host list in decision 24 as a fallback behind `deb.debian.org`. A
    build tries the normal mirror first. Every Debian input is still
    checked by its pinned SHA-256, whichever host served it (section 4,
    "Going live"). This settles open 1.

Later on 2026-12-21 the owner decided:

46. Keep as you go. The owner adopted these four steps:
    1. "Start at once, as now. No prompt."
    2. "Keep every runtime file the lesson fetches in the site's own
       storage, checked against its SHA-256. No extra download, so no
       consent needed."
    3. "After the first successful build, offer the rest: 'Save the
       whole course for offline use? About 290 MB more.' If yes, it
       downloads in the background while they keep working, with
       progress in the header."
    4. "Remember the answer in course settings, and show there how much
       is saved and a button to remove it."

    With it the owner decided:
    - the offer is not shown again after "Not now", and the settings
      button stays;
    - on a runtime version change the update is offered once, with no
      silent download;
    - a learner may turn keeping off, with a settings checkbox that is
      on by default;
    - kept files carry every notice and licence file of the version,
      with the offline manifest, kept first and checked. This is the one
      extra download keeping makes (save rule 9). The owner first named
      the notices page, the terms and the licence texts, then chose
      every notice and licence file on the licensing recheck's advice;
    - the offline save is split into sets, core first, with add-on sets
      offered when a lesson first needs them, and a lesson does not
      offer an add-on's commands offline until its set is saved.

    Later the same day the owner accepted the offer wording "Save this
    course for offline use? About N MB more.", with N worked out from
    what is missing, and that Remove also removes the runtime version's
    kept and saved files, after a warning that other courses will
    download them again.

    This amends save rule 1 and adds rules 9 to 13. Decisions 5 and 20
    apply to a kept copy as to a saved copy (section 3, "Offline
    copies"). It also adds the offer and the add-on guard to section 5.
    It applies from the first runtime version built for it. Courses keep
    their own visited pages already, under the
    [offline design](../offline-update-design.md). An independent
    licensing recheck of this amendment on 2026-12-21 found that keeping
    is not a new act of conveying and that sets do not affect equivalent
    access to the source. Its wording fixes are applied. The next
    independent licensing review of the runtime checks the version that
    implements it before that version is released (question 6 below).

    Note, 2026-12-22: the owner accepted a change to "once" above. The
    course offers the update after a successful build until the learner
    answers. Save rule 13 has the current wording.

    Note, 2026-12-22: the owner changed step 3. When the runtime already
    keeps the files it fetches (runtime-linux v0.2.0-rc.2 and later), a
    lesson makes no offer to save the rest to a new learner. Saving stays
    in Settings. A learner who saved an earlier version still gets an offer
    of the new one. A course may still make the offer for a runtime that does
    not keep its files. The automated licensing review of C Foundry on the
    same day found that no licence asks for the offer.

    Note, 2026-12-23: the owner changed two parts of what Settings shows.
    Files are kept without a checkbox. The checkbox shows only to a learner
    who turned keeping off before, so that the learner can turn it on again.
    Files of an older version that were only kept are removed by the course
    once a program has run with the version it pins now, or once the learner
    has saved that version. A copy that the learner saved, whole or paused,
    stays until the new version is saved, or the learner removes it. A copy that
    another course on the site still counts on stays as well.

47. The source block is one line, closed by default (section 5, "Its
    own HTML"). Decided by the owner on 2026-12-21. It passed its
    licensing recheck the same day.
    - The block becomes a `details` element whose `summary` reads
      "Source and licences". The summary line stays visible on every
      page that can start or save the runtime. It opens without
      scripts, by keyboard and by screen reader.
    - It is closed by default. The link beside Run (until 2026-12-22 the
      header link) and each full-screen
      view's short link open it, by a small script where the browser
      does not. It also opens when printed, and when another link leads
      into it, where the browser or a small script can do so.
    - Its content stays complete, and stays in the offline copy.
    - The warnings "Use trusted code only" and "Keep secrets out of the
      guest" move out of the block, beside the lesson's Build and run,
      in the same course release that collapses the block. A page whose
      block is still open may keep them in it.
    - The `details` wraps the block from outside, so an element a course
      build fills inside it does not change.
    - The course release that collapses the block is approved only once
      the course's check refuses the warnings inside any `details`, and
      refuses a block inside another closed panel.
    - Basis, a careful reading and not legal advice. GPLv3 section 6(d)
      asks for "clear directions next to the object code". GPLv2
      section 3 and LGPL-2.1 sections 4 and 6(d) accept equivalent
      access to the source from the same place. The header link is the
      pointer beside the control that starts the runtime, and the
      summary line names the source on every such page. With scripts
      on, which the runtime needs to start, the header link moves to
      the block and opens it, so the full links are one step from that
      control, as before. The first-start introduction still shows them
      in full at the first download. The open block on
      every page, and the sizes and SHA-256 beside each link, were the
      project's own rules, not licence terms.
    - This amends decision 37 and the "never in a closed panel"
      condition in its basis
      ([decisions](../licensing/decisions.md#collapsed-source-block)).
      The questions for the recheck are question 7 below. The recheck
      of 2026-12-21 asked for three wording fixes, applied in the same
      pull request. It reaches learners with the next course release
      after the recheck.

    Amended on 2026-12-22. The owner decided that the links in the
    first-start introduction are one line too, closed by default, for the
    same reason: eleven links pushed a message of three sentences off the
    screen of a tablet.
    - The line is a `details` element whose `summary` reads "Source and
      licences". The summary is in the dialog without opening anything. With
      large text the reader may need to scroll to it. It opens without
      scripts, by keyboard and by screen reader, and is never hidden and
      never inside another closed panel. The complete list stays in the page
      while it is closed. The owner agreed to this wording on 2026-12-22. It
      replaces "always visible in the dialog", which was not true at 200%
      text on a phone.
    - This replaces "The first-start introduction still shows them in full
      at the first download" in the basis above. The summary names the
      source in the dialog at that moment, and one step opens the links. The
      header link and the block on the page do not change, and they are
      what the basis rests on.
    - The licensing review of 2026-12-22 found the closed line enough for
      the licences and asked for the wording above (question 7 below).
    - The owner chose to change the words, not to move the line. The shared
      shell now also moves it: with large text it comes right after the
      status, the warnings and the two buttons. The wording above stands,
      because the reader may still need to scroll to it.

    Amended again on 2026-12-22. The owner decided that the warnings "Use
    trusted code only" and "Keep secrets out of the guest" no longer sit
    beside Build and run on every lesson. The reason: text that repeats on
    every page is not read. They are safety notes and not licence terms.
    - They show in the first-start introduction, in plain sight, before the
      learner's first program runs. They are also static text at the start
      of the block's content on every page that can start the runtime. The
      runtime's notices page keeps them.
    - This replaces the point above that moved them out of the block, and
      the check that refused them inside any `details`. The course's check
      now refuses a page whose block does not start with them.
    - A page of an earlier course release may keep the old place until the
      course takes this change.
    - The automated licensing review of 2026-12-22 found this enough, with
      conditions: question 9 below.

    On the same day the owner decided that the panel that saves the runtime
    keeps its full set behind one closed line under the save button
    (section 5). Question 10 below records the review's answer.
48. Licence texts may match a runtime inventory row (section 5, "What
    a course never ships"). Proposed on 2026-12-21. The licensing
    recheck of that day found it safe. The owner confirmed it on
    2026-12-22.
    - The course check refuses any course file whose SHA-256 matches a
      row of a runtime inventory. A course's own MIT `LICENSE.txt` has
      the same bytes as the runtime's `LICENSE` row, kind `licence`, so
      the rule as written refuses it.
    - The proposal: a match on a `licence` row is allowed when the course
      ships that file as a licence text, its own or one that covers
      third-party code the course site serves. The check allows the
      match only on a `licence` row, and prints the course path and the
      row. A person confirms that the course serves the file as a
      licence text. Any other match fails, `notice` rows included.
    - Why `licence` only. A licence text is not code, and the licences
      ask that it travel with the work it covers. A `notice` row is the
      runtime's own notices page, terms or a package's copyright notice.
      A course needs none of these as its own file. It links to them on
      the runtime site. Shipping one would put runtime material on the
      course site.
    - The questions for the recheck are question 8 below. The recheck
      of 2026-12-21 found it safe. It confirmed that C Foundry's
      `LICENSE.txt` has the same SHA-256 as the runtime's `LICENSE` row.
49. A pull request checks each source file's size; the full download
    runs before each deploy and weekly (section 5, "What the course
    checks", item 4). The owner decided this on 2026-12-21, answering
    migration question 4: "Pull requests check each source file exists
    with the right size. Full download before each deploy and weekly."
    - The accepted risk: a source file with the right size but wrong
      bytes passes a pull request. It is caught before the next deploy,
      which downloads it in full, or by the weekly run.
    - Nothing is deployed on a size check alone, so no course page that
      can start the runtime goes out unless every source file was
      downloaded in full with the listed bytes.
    - This was added after the licensing recheck of decisions 47 and 48.
50. The runtime in this repository is frozen, and `runtime-linux` is
    the runtime. This repository stays the platform: the shell, the
    rules and the tools. The owner decided this on 2026-12-21.
    - No more runtime releases (`v0.1.0-rc.N`) are made from this
      repository once the first course has switched to `runtime-linux`.
      Before the switch, one is made only to fix a fault in the live
      release.
    - The offline bundles of RC.12 and of RC.6 to RC.8 come down as soon
      as the owner confirms that the switched course works on a tablet
      and a phone. Each bundle holds the binaries and a copy of their
      source, so both leave with it. The separate `c-foundry-source.tar`
      stays on each release, under the
      [decision of 2026-12-20](../licensing/decisions.md#retiring-superseded-versions)
      and the
      [delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery).
      The releases are then marked retired. There is no waiting period.
      The owner accepts the risk that someone else is using a hosted
      copy.
    - Correction of 2026-12-22: this said "binaries and source together".
      The rule that release source stays has not changed. The owner
      confirmed on 2026-12-22 that the source files stay.
    - Added on 2026-12-22: the owner decided that the offline bundles of
      RC.9, RC.10 and RC.11 come down in the same step. Their
      `c-foundry-source.tar` files stay.
    - The switched course went live on 2026-12-22 on
      `runtime-linux-v0.2.0-rc.1`. The owner confirmed the same day that
      it works on a tablet and a phone, so the condition above is met.
      This takes nothing down by itself.
    - A licensing check and the list of what comes down were owed before
      anything was taken down. Both were done on 2026-12-22.
    - Done on 2026-12-22: the owner removed the seven offline bundles of
      RC.6 to RC.12 and marked the releases retired. The source files
      stay, and so does RC.4.
    - The runtime build, capture and release code stays here until
      `runtime-linux` no longer depends on this repository. Today it
      downloads its base source from the RC.4 release here, and it
      records one component from RC.7. So the RC.4 release stays until
      `runtime-linux` builds its base disk from its own inputs.
      Correction of 2026-12-22: it also downloads the RC.7 release's
      `c-foundry-source.tar` each time it builds its base, so that file
      stays for the same time at least.
    - The list of what came down, and what stays, is in the
      [decisions](../licensing/decisions.md#retirement-of-rc6-to-rc12).
    - Still to decide: what this repository's Pages site serves now that
      the hosted copies are down. Today it serves RC.4.

On 2026-12-22 the owner decided, for `runtime-riscv`:

51. Each release carries the source of GCC and of Emscripten. No exception
    is made to the source rule for them. The project does rely on the GCC
    Runtime Library Exception, version 3.1, and on the linking permission in
    the LGPL files, to combine GCC's objects with the programs. BusyBox
    needs this, because it is GPL version 2 only. Decision 44, which also
    leaves GCC's source out, stays for `runtime-linux` only (section 2,
    "Files on the release", and "Licence texts").
52. A course that teaches a processor v64 cannot run may use one other
    emulator, under the conditions in the
    [course design guide](../course-design-guide.md#exception-a-course-that-teaches-another-processor).
    The first use is TinyEMU for the RISC-V assembly course. The project
    owns the faults of its TinyEMU. A comparison with QEMU is a required
    check in `runtime-riscv`. The owner accepted three changes to the first
    wording: the source of the guest system is covered, not only the
    emulator's; the owner of faults may be a role or team; and the groups of
    instructions that must be tested are named.
53. Each runtime has its own list of source files and its own list of build
    hosts, both kept in its repository and reviewed. This widens decisions
    24, 25 and 45. `runtime-riscv` carries each publisher's archive
    unchanged, its own repository, `BUILD.md` and `gcc-objects.txt`. Its
    hosts are `archive.ubuntu.com`, `launchpad.net` and
    `launchpadlibrarian.net`, to which it sends downloads on, `ftp.gnu.org`,
    `busybox.net`, `cdn.kernel.org`, `www.kernel.org`, `musl.libc.org` and
    `bellard.org`. Every file is checked by its pinned SHA-256.
54. A runtime whose snapshot comes out the same each time does not keep a
    capture artifact. The licensing review checks the bytes with a stated
    SHA-256. The release workflow makes them again from source, compares,
    and stops before anything is attested or published if one differs.
    Decisions 34, 35, 39 and 40 then have nothing to act on.

On 2026-12-23 the owner decided:

55. A source archive may have files taken out, under the rule
    [Source with files taken out](../licensing/decisions.md#source-with-files-taken-out).
    The first use is `runtime-gpu`. In the other runtimes nothing changes.
    Decision 60 adds one archive in `runtime-linux`.

On 2026-12-27 the owner decided, for a simulated GPU in `runtime-linux`:

56. An add-on set may hold files beside the runtime, not only blocks of the
    disk. The frame copies them into Linux when a course asks. The release
    then carries the add-on's source files besides the three of decision 25:
    for the simulated GPU, the archive of GPGPU-Sim with files taken out and
    its list, zlib (decision 60), and the source of `runtime-gpu` at the commit of the
    build, with the generated parsers and the lists of the link. The same
    files are also served beside the add-on. Its notices are in the core set,
    and its rows are in the inventory. One setting turns the add-on off in a
    deploy, for a fault in it. Then Linux and the other sets stay. The switch
    does not end distribution, because the offline archive still holds the
    files: for a rights problem or missing source, the version is suspended and
    its archive withdrawn, as the
    [incident procedure](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check)
    says.
57. The project relies on the GCC Runtime Library Exception for this add-on,
    under the conditions in the
    [decisions](../licensing/decisions.md#simulated-gpu-for-c-programs). This
    is wider than decision 44. It does not leave the source of GCC or glibc
    out: the base source holds both. A release of `runtime-gpu` that carries the
    same library carries both too.
58. The four fixed points of 2026-12-20 for a qualified opinion no longer
    apply
    ([decisions](../licensing/decisions.md#runtime-releases)). The questions
    below stay on record.

For a security update of one guest package, decided by the merge of the
pull request that added this point:

59. A guest disk may take a security update of a Debian package without a
    rebuild of the whole guest. The disk then changes, so rule 7 does not let
    the old base source file stand for it. The release carries a new file
    instead, `linux-base-source.tar`. It holds the RC.4 base source byte for
    byte, the full source of each newer package, and a README with the steps
    to build that package and to put a changed one on the disk. If a package's
    notices or licence texts changed, the version's notices change with them.
    A capture keeps the new package's source beside its snapshot. The first
    is expat in `runtime-linux-v0.2.0-rc.4`. Only the rebuilt disk gets the in-guest
    `SOURCE.txt` of decision 9. It names the first version that has that disk,
    and a later version that keeps the disk keeps the file. Its release page
    link stays good after that version leaves Pages.

For the source of the simulated GPU in `runtime-linux`, decided by the merge of
the pull request that added this point:

60. The zlib source of decision 56 may have files taken out, under decision 55.
    `runtime-linux` makes the archive itself, from the one on the release of
    `runtime-gpu`. It keeps the files at the top of zlib's folder, which are all
    that the build uses, and the list names the others. The library is built in
    `runtime-gpu`, from the whole archive. A build from the shortened archive
    must give the same bytes, and this is checked before a release first carries
    that archive.

For the words of the inventory rules, decided by the merge of the pull request
that added these points:

61. A Pages row's path starts with the runtime's name and the version. Every
    release so far, of each runtime, has it so, and the courses check it. This
    replaces decision 32. No file and no address changes.
62. Rule 7 compares the programs inside the snapshot, for a component that only
    the snapshot holds: TinyCC, its helper library and the session helper. Two
    captures never give the same bytes, so the snapshot itself cannot be
    compared. The capture
    report gives the SHA-256 of these programs. They must be the ones that the
    supplement source pins, so a supplement source with the same bytes stands
    for the same programs. The guest's own files count for the terminal helper,
    which takes start-up code of glibc from them.

For the Linux demo on v0.2.0-rc.5, decided by the merge of the pull request that
added this point:

63. The licence text of decision 48 may also match a `notice` row, if the
    runtime serves the same bytes a second time there.
    - Why: v0.2.0-rc.5 serves our MIT licence as its `licence` row
      `LICENSE`, and again beside the add-on's notices, as
      `licences/gpu/MIT.txt`, kind `notice`. A course's own MIT licence
      then matches both, and the check refused it.
    - The match on the `licence` row that the check names is still needed. A
      file that matches only a `notice` row fails, and so does a match on
      a `runtime` or `source` row. The check prints every matching row.

#### Open

Nothing is open. Two points about decision 50 were closed by the owner on
2026-12-22:

1. The release source stays, as section 4 ("Coming down") and the
   [retirement policy](../licensing/decisions.md#retiring-superseded-versions)
   say.
2. RC.9, RC.10 and RC.11 are retired in the same step as the others.

Decision 47 passed its licensing recheck on
2026-12-21 (question 7 below). Decision 48, the licence text exception,
passed the same recheck and the owner confirmed it on 2026-12-22
(question 8 below). The Debian snapshot host was settled by decision 45.

The licensing recheck of 2026-12-20 asked where the capture run puts
its source list, and advised uploading the supplement source before the
snapshot. Both are settled as built: the list is `digest.sources` in
`capture.json`, inside the snapshot artifact, and the run uploads the
supplement source first (section 2, "Snapshot").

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
6. Whether a copy that a learner's browser keeps at the learner's
   request, from files the runtime site served, is a further
   distribution, and whether it matters whose code makes and serves it.
   If it is, whether the source links offered beside the save control
   and on the notices page at the moment of saving are enough. After a
   version is no longer served, whether the project owes those
   recipients anything beyond keeping the release source. The project
   removes release source only by the owner's recorded decision in an
   incident (section 2). Whether it owes holders of saved copies
   anything when that happens, given that it can reach them only through
   `status.json` when they are online. Whether the project's page may
   refuse to start a saved copy withdrawn for a rights reason, as
   decided in section 9. This is the "cached copies" question from the
   review of #37, raised again in the review on #46. One opinion could
   cover it with questions 1 and 3. Decision 46 adds kept copies: files
   the runtime worker keeps from a learner's visits without a request.
   Whether keeping them changes who conveys what, whether the notices
   kept with them (save rule 9) meet the notice duties, and whether
   splitting the save into sets affects "equivalent access" under the
   GPL and LGPL.
7. The collapsed source block (decision 47). Needs licensing recheck.
   - Is a closed disclosure, whose visible line reads "Source and
     licences" and opens to the full links, "clear directions next to
     the object code" under GPLv3 section 6(d)? Is it still equivalent
     access from the same place under GPLv2 section 3 and LGPL-2.1?
   - Added on 2026-12-22: in the first-start
     introduction the links are now one closed line as well. Is a visible
     line that reads "Source and licences" and opens to the links enough at
     the first download, given the header link and the block on the page?
     With large text on a phone, or on a low screen, that line starts below
     the fold and the learner scrolls to it. Is that enough too?
   - Does it meet the notice duties for the course's own MIT and Apache
     notices, which today sit visibly after the block? The rule does not
     move them. May they move inside the block?
   - Does anything in earlier decisions need the open block? Decision
     37's basis says the block meets the FAQ's ease test "only because
     it is one step away, on the same page and never in a closed panel".
     The project's
     [source link placement](../licensing/decisions.md#source-link-placement)
     named that as a condition of the ease test.
   - The automated review of 2026-12-22 (a comment on pull request 67)
     answered the point on the first-start introduction: no licence text it
     found asks for an open list, so the closed line is enough for the
     licences. The words "always visible in the dialog" in section 5 are the
     project's own rule and are not met to the letter at 200% text. The
     owner changed those words the same day.
   - The recheck of 2026-12-21 answered: yes, if the header link opens
     the block whenever scripts run; the course's own notices may stay
     outside or move inside; and source link placement's basis needed
     amending, which is done
     ([decisions](../licensing/decisions.md#collapsed-source-block)).
   - The licensing review of 2026-12-22, made for shared's demo page, answered
     the added question: yes. No licence text it found asks for an open
     list. The support comes from the notices page beside the runtime
     files, the header link and the block on the page. The line in the
     dialog is extra. At 100% text the line was on screen when the dialog
     opened. At 200% on a phone it was two to four screens further down,
     so "always visible" was too strong. The owner chose to change the
     words, not to move the line (decision 47, as amended). The review is
     automated careful reading, not a legal opinion. The shell has since moved
     the line up at large text as well. It can still start below the first
     screen.
8. The licence text exception (decision 48). Needs licensing recheck.
   - May a course ship a licence text with the same bytes as a
     runtime's `licence` row, as its own licence text or for
     third-party code it serves, without that counting as shipping
     runtime files?
   - Should a course ever ship a file that matches a `notice` row? The
     proposal says no.
   - The recheck of 2026-12-21 found the exception safe and narrow
     enough, and agreed that `notice` rows stay refused.
9. The place of the two safety warnings (decision 47, amended again on
   2026-12-22). Answered on 2026-12-22 by the automated review of pull
   request 68, which is careful reading and not a legal opinion.
   - Is a closed block that starts with the warnings, plus the first-start
     introduction, enough?
   - Is it enough for a learner who does not see the introduction again? It
     shows once in each browser, until the learner closes it. Someone else
     who uses the same browser later does not see it. A learner who closed
     it before this change saw it without the warnings, unless the course
     raises its introduction version.
   - Is it enough without scripts? The introduction needs scripts, and so
     does the runtime. Without them the warnings are one step away, in the
     block, which opens without scripts.
   - Do any terms of the runtime's components ask for a notice of this kind
     beside the control that starts it? The project's position is that none
     do and that these are safety notes.
   - The answer: enough for the licences. The review found no term in the
     runtime's licences that asks for a notice of this kind on any page. The
     warnings are not copyright notices, warranty disclaimers or directions to
     the source. For the project's own rules it is enough on the four
     conditions in section 5, "The two safety warnings".
   - What this gives up: after the first visit nothing in plain sight repeats
     the warnings, and a second person who uses the same browser does not see
     them. The introduction opens before the first program runs, but it does
     not hold the program back. The review found that acceptable for a guest
     that runs the learner's own code.
10. The source items in the panel that saves the runtime (section 5, changed
    by the owner on 2026-12-22). Answered on 2026-12-22 by the automated
    review on pull request 67, and again by the review of pull request 68,
    which looked at the panel itself. Both are careful reading and not a legal
    opinion. Saving is a download point, like the first start. The items were open under the save button. Now one
    closed line, "Source and licences", stands there and opens to all of
    them. Is that line "clear directions next to the object code" under GPLv3
    section 6(d), and equivalent access under GPLv2 section 3 and LGPL-2.1,
    at this point too? On a small screen or with large text, the learner may
    scroll a little from the button to the line. Is that enough?
    - The answer: the licences do not require the list to be open. The save
      fetches the same files from the same place as the first start, so the
      same reasoning applies.
    - The second review drove the panel through its states, on three phone
      sizes and with doubled text, and found the conditions met. The size went
      missing while a save stalled. That is fixed.
    - Later the same day the owner put the add-ons behind a closed line of
      their own. The second review found this acceptable before it was built:
      an add-on is part of the same version, covered by the same source files,
      and its button and its source link open together. Its conditions are in
      section 5. Its recheck of the same day drove the built line through 17
      states and found every condition met.
    - An older saved version keeps its own notices, and its release keeps its
      source. The review thought that no licence requires a link to them,
      because the course no longer offers that version. It asked for one all
      the same, and the panel has it.
    - The conditions it set are in section 5, "Its own HTML": the name and
      exact version, the size of the main save and the effect of Remove on other
      courses stay in plain sight, and an add-on's size is beside its button,
      inside the add-ons line; the line is by the save button, above any
      add-on's button and in no other closed element; the list is complete
      and works by keyboard; each short offer keeps its own link; and the
      saved copy keeps its notices and licence texts. Only the line's place
      and the list are licence matters. The rest are the project's rules.
    - On 2026-12-24 the owner moved the name and exact version from plain sight
      to the first line inside "Source and licences", because a learner
      cannot do anything with them. The other conditions stay.
