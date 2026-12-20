# Runtime release contract

Status: draft for licensing review. Nothing here is built. Step 2 of the
order of work in issue #37 asks for this contract and its review before any
build work starts.

The owner decided on 2026-12-20 to use one repository per runtime and a
companion repository that hosts only that runtime's source. Courses become
lessons only and pin a runtime version. This repository becomes the
platform. This document says what a runtime release must contain, where it
is hosted, what each side checks, and in what order things go live and
come down. It is written for two readers: a licensing reviewer, who needs
to know what a learner receives and where its source is, and an
implementer, who needs exact files, paths and checks.

The repository names `<runtime>`, `<runtime>-source` and `<course>` are
placeholders. Version numbers in examples are illustrative.

## What exists today

Every claim in this section comes from a file in this repository or in
C Foundry at the commits checked out for this draft (shared `8a191f0`,
C Foundry `5b98be0`).

- One pipeline builds a pair: an offline bundle and a source archive. The
  pair holds the course and the Linux guest together
  ([platform/release/README.md](../../platform/release/README.md),
  [pipeline.py](../../platform/release/pipeline.py)). The RC.7 files are
  1,096,826,880 bytes (bundle) and 792,381,440 bytes (source), read from
  the GitHub release API on 2026-12-20.
- C Foundry Pages hosts the guest, about 0.30 GB for RC.7 (owner decision
  comment on #37). The guest's notices page links to the RC.4 base source,
  a 0.79 GB gzip on shared Pages at
  `course-and-lab-shared/linux/complete-corresponding-source.tar.gz`.
  The RC.7 source adds a supplement, `review/source-supplement.tar`
  (C Foundry `experiments/rc6/static/README.md`).
- The release is attested by `actions/attest-build-provenance` in the
  publish job of `.github/workflows/release.yml`. C Foundry verifies it
  with `gh attestation verify` and the exact certificate identity of that
  workflow on `refs/heads/main` (C Foundry `release.py`, `RELEASE.md`).
- C Foundry orders releases by Semantic Versioning precedence and never
  moves to an older release on its own. Only `release.pin` can do that
  (C Foundry `release.py`, function `version`, and `RELEASE.md`).
- The fast-start snapshot is bound to one HTTPS directory. The loader
  refuses a restore unless the runtime directory has the page's origin,
  equals the loader module's own directory, and matches the binding in the
  profile. It then falls back to a normal boot
  ([platform/experiments/rc5-profile/loader.mjs](../../platform/experiments/rc5-profile/loader.mjs),
  lines 282 to 291; [platform/experiments/rc6/README.md](../../platform/experiments/rc6/README.md),
  "Static delivery"). For RC.7 that directory is
  `https://snowch-labs.github.io/c-foundry/linux/site/`
  (`site()` in pipeline.py).
- The guest runs one CPU core
  ([platform/c-dev/runtime.mjs](../../platform/c-dev/runtime.mjs)
  sets `cpu_cores: 1`). The v64 spike found that v64 runs without
  cross-origin isolation in its cooperative mode
  ([platform/docs/spike-v64.md](../../platform/docs/spike-v64.md), section 4).
  No current page registers a service worker for isolation. C Foundry's
  browser tests block service workers.
- The delivery policy asks for a self-contained archive with its complete
  source, and the same source beside it on the same release page
  ([docs/licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md#source-and-binary-delivery)).
  The decision record requires complete source on the same site as a
  hosted runtime ([docs/licensing/decisions.md](../licensing/decisions.md)).

## 1. Roles

| Repository | Owns | Publishes | Hosts on Pages |
| --- | --- | --- | --- |
| Platform (this repository) | Reusable check workflows and scripts, the page shell, templates, licensing policy, this contract | Nothing that learners download, once migration ends | The guides and the shared demo. The RC.4 runtime and base source stay until retired (section 8). |
| `<runtime>` | Build recipe, pinned inputs, notices, licence policy for its components, the list of hosted versions, the list of known consumers | GitHub releases tagged `<runtime>-vX.Y.Z`, each with the offline archive, the source archives and the inventory | `snowch-labs.github.io/<runtime>/<version>/` for each hosted version |
| `<runtime>-source` | The deploy workflow for source, and a list of source it must keep after a version is retired | Nothing. It copies source from `<runtime>` releases. | `snowch-labs.github.io/<runtime>-source/<version>/`, source archives and an index page only |
| `<course>` | Lessons, `course.sha256`, `runtime.json` (its pins) | Nothing, or a Pages deploy | `snowch-labs.github.io/<course>/`, lessons only |

All four are public, under one owner, on the `snowch-labs.github.io`
origin. The licensing review treats the runtime site and the course site
as two distribution points of one operator, and that holds only while
this stays true (#37, review finding 5).

Each repository protects `main` the same way as this one: pull request
required, required checks, no force push, no bypass actors
([platform/release/README.md](../../platform/release/README.md), "How
`main` is protected"). The runtime repository also protects its release
tags with a ruleset on `<runtime>-v*` that blocks update and deletion.
Merging to protected `main` is the only human approval.

### Permissions

No token crosses repositories. Each repository reads the others
anonymously over HTTPS, or with its own default token through the public
API.

| Repository | Job | Permissions |
| --- | --- | --- |
| `<runtime>` | plan | `contents: read`, `actions: read` |
| `<runtime>` | build | `contents: read`. No `id-token`, so build code cannot attest. |
| `<runtime>` | publish | `contents: write`, `actions: read`, `id-token: write`, `attestations: write` |
| `<runtime>` | Pages check | `contents: read`, `attestations: read` |
| `<runtime>` | Pages deploy | `contents: read`, `pages: write`, `id-token: write`, environment `github-pages` limited to `main` |
| `<runtime>-source` | stage | `contents: read`, `attestations: read` |
| `<runtime>-source` | Pages deploy | as for `<runtime>` |
| `<course>` | check, live check | `contents: read`, `attestations: read` |
| `<course>` | Pages deploy | as for `<runtime>` |
| Platform | its own CI | `contents: read` |

The verifier permissions match what C Foundry's `release.yml` uses today
to verify shared's attestations.

### Where the attest step lives

The attest step and the Pages deploy step stay in each repository's own
workflow file. Reusable platform workflows, pinned by commit, do the
checks only.

The reason is the certificate identity. Today a consumer pins the exact
identity of `release.yml` on `refs/heads/main`. If the attest step ran
inside a reusable workflow, the certificate would probably name the
platform's workflow file and the commit it was called at, not the
runtime's workflow. That is not confirmed. Spike test 4 in section 7
checks it. Until then the contract assumes the attest step is in
`<runtime>/.github/workflows/release.yml`.

## 2. Runtime release outputs

A runtime release is a GitHub prerelease, not marked latest, in
`<runtime>`, created by `github-actions[bot]` from the release workflow
on `main`. Its files never change once published.

### Files

| File | What it is |
| --- | --- |
| `inventory.json` | The inventory below. Its SHA-256 is what a course pins. |
| `SHA256SUMS` | One row per file in the inventory, in the existing format. |
| `<runtime>-<version>-offline.tar` | Self-contained archive: the runtime files, every source archive, the notices, the licence texts, `inventory.json`, `SHA256SUMS` and `OFFLINE.md`. |
| One file per source archive | Each source archive as a standalone download, byte for byte the same as its copy inside the offline archive. |

The workflow attests every file in the table before anything is public,
as it does now. The offline archive keeps the delivery policy's
self-contained archive. At RC.7 sizes it is about 1.1 GB.

### Inventory

The inventory, `inventory.json`, lists every file the release puts on
either Pages site. Paths are relative to `https://snowch-labs.github.io/`,
so any checker can fetch a row by adding its path to that address, as
rule 14 does today.

```json
{
  "runtime": "<runtime>",
  "version": "v1.0.0",
  "tag": "<runtime>-v1.0.0",
  "commit": "<40 hex digits: the commit the tag points at>",
  "files": [
    {"path": "<runtime>/v1.0.0/index.html", "size": 0, "sha256": "<64 hex>", "kind": "notice"},
    {"path": "<runtime>/v1.0.0/v86.wasm", "size": 0, "sha256": "<64 hex>", "kind": "runtime"},
    {"path": "<runtime>/v1.0.0/licences/GPL-2.txt", "size": 0, "sha256": "<64 hex>", "kind": "licence"},
    {"path": "<runtime>-source/v1.0.0/base-source.tar.gz", "size": 0, "sha256": "<64 hex>", "kind": "source"}
  ],
  "components": [
    {
      "name": "linux",
      "licences": ["GPL-2.0-only"],
      "files": ["<runtime>/v1.0.0/linux.bin"],
      "source": ["<runtime>-source/v1.0.0/base-source.tar.gz"]
    }
  ],
  "licences": {"GPL-2.0-only": "<runtime>/v1.0.0/licences/GPL-2.txt"}
}
```

Rules:

1. Paths follow today's rule 8: relative, no `..`, `.` or empty part, no
   trailing slash, no repeats, and no path is also the folder of another.
2. Every `runtime` file belongs to at least one component.
3. Every component names at least one licence and at least one `source`
   row.
4. Every licence named by a component maps to a `licence` row.
5. Rows of kind `runtime`, `notice` and `licence` are under
   `<runtime>/<version>/`. A `source` row is under
   `<runtime>-source/<v>/`, where `<v>` is this version or an earlier
   one that introduced the same bytes (section 3).
6. A snapshot is a `runtime` file. Its component lists the capture scripts
   and every input present at capture as source (review finding 4).
7. The file `SHA256SUMS` holds exactly the `files` rows, in today's row
   format.

### Licence texts

The required list is generated from the components in the inventory and
checked for completeness. It is not kept by hand (review finding 8).
Each runtime keeps a policy file, `release/licences.json`, that maps each
licence identifier to its text and lists texts that must always ship. The
check fails if a component names an identifier the policy does not know,
or if a required text is missing.

Worked example for the Linux runtime. The first three rows are what
rule 11 requires today. The rest come from the obligations registers
([platform/distribution/rc3/obligations.json](../../platform/distribution/rc3/obligations.json)
and [platform/correspondence/obligations.json](../../platform/correspondence/obligations.json))
for components of the C development profile, and from the RC.7
supplement (C Foundry `experiments/rc6/static/README.md`). It is a
starting list for review. The generated list is the authoritative one.

| Text | Components that need it |
| --- | --- |
| GPL-2.0 | Linux kernel and modules, mawk, kmod tools |
| LGPL-2.0 | Shared libraries whose copyright files name it |
| LGPL-2.1 | glibc, libkmod, TinyCC (RC.7 supplement) |
| GPL-3.0 | GCC, binutils, Bash, coreutils, gzip, diffutils |
| GCC Runtime Library Exception | GCC runtime files it covers, and only those |
| LGPL-3.0 | SeaBIOS |
| BSD-2-Clause and MIT | v64 emulator |
| MIT | musl (RC.7 supplement), project init and build scripts |
| Apache-2.0 with LLVM exception, and MIT | Rust standard library compiled into the emulator |
| BSD-4-Clause variants, Sleepycat, ISC | Cyrus SASL, Berkeley DB, pkgconf, as the registers list them |
| GFDL and other documentation terms | Manuals that ship |

A Python runtime would have its own policy file. The Linux list does not
apply to it (#37, change 3).

### Notices page

The notices page, `<runtime>/<version>/index.html`, is static HTML. It
must work without scripts. It states:

- the runtime name and exact version, and the tag;
- what runs: the emulator, the guest and the tools, by component;
- for each component, its binary files, its licences with links to the
  texts, and a link to each of its source rows on the source site, with
  size and SHA-256. The source link sits in the same table row as the
  binary;
- links to the GitHub release page and to the reporting route in
  [docs/licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md#report-a-concern);
- the two warnings, "Use trusted code only" and "Keep secrets out of the
  guest".

The page stands alone. Anyone can load the runtime path without a course,
so it must carry everything a recipient needs (review finding 5).

### Tags and versions

- Tag: `<runtime>-vX.Y.Z` or `<runtime>-vX.Y.Z-rc.N`. Each number is
  ASCII digits with no leading zero. At most 64 characters. The tag must
  not exist before the release. Tags are never moved, deleted or reused.
- Version: the tag without the `<runtime>-` prefix. It is the path
  segment on both sites.
- Order: Semantic Versioning precedence on the version, as C Foundry's
  `version()` does today: `v1.0.0-rc.9` before `v1.0.0-rc.10` before
  `v1.0.0`.
- The prefix makes a tag name its runtime wherever it is copied, such as
  in a course pin, an offline archive or release notes.

### Manifest

The manifest, `release/manifest.json` in `<runtime>`, describes the next
release, or is `null`. It keeps the shape and rules of today's
manifest, without the course fields.

```json
{
  "version": "v1.0.0",
  "title": "<runtime> v1.0.0",
  "notes": "notes/v1.0.0.md",
  "expect": {}
}
```

The file `release/hosted.json` lists the versions both sites must
serve, in order. A version is added in the pull request that releases
it and removed in a later pull request that retires it.

```json
{"hosted": ["v1.0.0", "v1.1.0"]}
```

The rules for re-runs, drafts, incidents and withdrawal in
[platform/release/README.md](../../platform/release/README.md) carry
over unchanged, with the runtime's files in place of the pair.

## 3. Hosting layout

```text
snowch-labs.github.io/
  <runtime>/
    index.html                 list of hosted versions, links only
    v1.0.0/index.html          notices page
    v1.0.0/...                 runtime files, licences/
    v1.1.0/...
  <runtime>-source/
    index.html
    v1.0.0/index.html          source rows of v1.0.0, with sizes and digests
    v1.0.0/base-source.tar.gz
    v1.0.0/supplement.tar
    v1.1.0/index.html          may list rows under v1.0.0/ that it reuses
    v1.1.0/supplement.tar
```

- A version path is immutable. Once a file is served at a path, those
  bytes stay at that path until the version is retired.
- Loaders fetch exact file URLs and refuse redirects, as
  `platform/c-dev/runtime.mjs` does. No loader may fetch a folder URL.
  Pages answers a folder URL that lacks its trailing slash with a
  redirect.
- The notices page links to source with absolute URLs, so a check can
  find them in the page's bytes, as `offers_source` does today.

### How many versions fit

A Pages site holds 1 GB. The code today allows 1 GiB
(`SITE_LIMIT = 1024**3` in pipeline.py). The contract uses
1,000,000,000 bytes, the smaller reading.

| Site | Per version at RC.7 sizes | Fits |
| --- | --- | --- |
| `<runtime>` | about 0.30 GB of runtime files, plus small notices | 3 versions (about 0.90 GB) |
| `<runtime>-source` | 0.79 GB base, plus a small supplement | 1 base archive and the supplements of every version that shares it |

Three runtime versions is the minimum that lets one course stay on an
older version while another moves to the current one and a new one is
staged. The contract caps `hosted.json` at three.

The source site is the tighter limit. Two versions fit only if they share
the base archive. A version whose base changes cannot be hosted beside
the old one. Two ways out, for the owner to choose (section 9):

- Split the base into per-component archives. A later version then adds
  only the components that changed. Component sizes are not measured yet
  (spike test 5).
- Add a second source repository for that runtime.

### Base source and supplement

Today the base is the RC.4 archive on shared Pages and each release adds
a supplement. In the new layout both are source rows of the runtime. The
first runtime release carries the base as one row and the supplement as
another, both under `<runtime>-source/<first version>/`. The base row
has the same bytes and SHA-256 as the shared row in the RC.7 inventory:
the gzip that shared Pages serves today, which `pages/rc4.py` makes from
the RC.4 release's source tar. Copy it from the RC.7 source archive
rather than compress it again. Keeping those bytes unchanged keeps the
earlier review of them valid.
The copy on shared Pages stays where it is until section 8 retires it.

## 4. Source availability and ordering

The binary is never served without its source. The order is fixed.

### Going live

1. The runtime release is published with all files and attestations.
   Nothing is on Pages yet.
2. The source repository reads `release/hosted.json` at the head of
   `main` in `<runtime>`. For each hosted version it downloads the source
   files from that release anonymously, verifies their attestations, and
   checks each against the inventory's size and SHA-256. It deploys the
   whole site with the source rows of every hosted version and every
   version on its own keep list.
3. The runtime's Pages deploy fetches every `source` row of every hosted
   version from `https://snowch-labs.github.io/<path>`. Each must answer
   200 without a redirect and match its size and SHA-256. Only then does
   it deploy the runtime site.
4. After the deploy, it fetches every `runtime`, `notice` and `licence`
   row and compares the bytes.

Both sides run on push to `main` and on a schedule, like C Foundry's
`release.yml`. Neither starts the other. A Pages deploy replaces the
whole site, so each deploy must include every hosted version and fails
if one is missing (review finding 3).

### Coming down

1. A pull request removes the version from `hosted.json`. Its checks
   fail if any known consumer pins that version (below).
2. The runtime site deploys without that version. The binary is gone
   first.
3. The source site keeps the version's source until the runtime site no
   longer serves any of its files, no known consumer pins it, and the
   source repository's keep list does not name it. Rows that a hosted
   version still reuses stay.
4. The release assets on GitHub are not touched by this. Their retention
   is the delivery policy's decision (#36, still on hold).

Retirement also counts the shared demo, release notes that link to the
path, rollback targets and offline archives (review finding 2). Release
notes and offline archives link to release assets, not to Pages, so
Pages retirement does not break them.

### Finding the pins

No check can list every page that loads a runtime path. The contract
uses a registry and a live read.

- The runtime repository keeps `release/consumers.json`: one entry per
  known consumer with its repository and site address. A course that pins the
  runtime must be listed there. Adding it is a reviewed pull request in
  `<runtime>`.
- Each consumer's deployed site serves `runtime.json` at its root
  (section 5).
- The retirement check reads `runtime.json` from each listed site and
  from each consumer's `main`. A version named in either is in use. An
  unreadable site is a transient failure, so retirement waits.

Pages that load the runtime without being listed are not seen. Whether
that matters is a question for the licensing review (section 9).

## 5. Course contract

A lessons-only course ships lessons and nothing that runs in the guest
except text and source that the learner works on.

### What its own HTML must carry

The course home page, and every page with a control that starts a
runtime, carries the following in visible static HTML. Text inside
`script`, `style`, `template` or a `hidden` element does not count, as in
today's rule 5.

- "Use trusted code only" and "Keep secrets out of the guest", each in
  one run of text;
- what runs: the runtime name and exact version;
- beside each launch control, a link to the runtime's notices page,
  `https://snowch-labs.github.io/<runtime>/<version>/index.html`, and to
  its source page,
  `https://snowch-labs.github.io/<runtime>-source/<version>/index.html`.

Links name the exact pinned version, never "latest". A course that loads
two runtimes shows both sets. Third-party code that the course site
serves itself, such as a service worker shim, has its notices on the
course site (review finding 6). CI checks the static HTML with the same
parser as pipeline.py's `Visible` class. People still review what CSS
can hide.

### Pins

The course root holds `runtime.json`:

```json
{
  "runtimes": [
    {
      "repository": "snowch-labs/<runtime>",
      "tag": "<runtime>-v1.0.0",
      "commit": "<40 hex digits>",
      "inventory_sha256": "<64 hex digits>"
    }
  ]
}
```

The deploy copies it to the site root. It changes only in a reviewed pull
request, because a new pin changes what the course distributes (review
finding 9). No workflow changes a pin.

### What the course checks

On every pull request, before every deploy and in the weekly live check:

1. The tag exists as a published prerelease and points at `commit`.
2. The release's `inventory.json` has the SHA-256 in `inventory_sha256`.
3. Its attestation passes:

   ```sh
   gh attestation verify inventory.json --repo snowch-labs/<runtime> \
     --cert-identity https://github.com/snowch-labs/<runtime>/.github/workflows/release.yml@refs/heads/main \
     --source-ref refs/heads/main --source-digest <commit> --deny-self-hosted-runners
   ```

4. The runtime site serves every `runtime`, `notice` and `licence` row of
   that version, and the source site every `source` row, with status 200,
   no redirect and the listed bytes.
5. The static HTML rules above hold.
6. The course's `site/` holds none of the forbidden files below.

### What a course never ships

- Any file that is placed into, linked with or loaded by the guest as
  code: executables, libraries, object files, archives of them, disk
  images, firmware, the emulator or its WebAssembly.
- Any snapshot or saved machine state. A snapshot holds the guest's
  binaries, so shipping one is distribution (review finding 4).
- Prebuilt programs for learners.
- Any file whose SHA-256 matches a row of a runtime inventory.

The check rejects these by name and by content (ELF, WebAssembly, gzip,
tar and cpio signatures), and by digest. Lesson source and text that the
page writes into the guest for the learner are allowed. Whether that
boundary is right is for the licensing review.

## 6. Verification chain and failure behaviour

| Who | Checks | Against |
| --- | --- | --- |
| `<runtime>` publish | Inventory rules, licence completeness, offline archive equals the standalone files, every file attested before publication, public downloads byte for byte | Its own build and manifest |
| `<runtime>-source` | Attestation, size and SHA-256 of every source file it serves | The runtime release and its inventory |
| `<runtime>` Pages deploy | Every source row served before deploy. Every hosted version present. Served bytes after deploy. | Source site, inventory |
| `<course>` | Steps 1 to 6 in section 5 | Its own pin |

A failure is definite when a check got a wrong answer: wrong bytes,
wrong size, wrong digest, wrong metadata, or a definite attestation
failure as C Foundry's `RELEASE.md` defines it ("Verdicts"). Anything
else is transient: no answer, a timeout, a status other than 200, a
redirect, a rate limit or a cancelled run.

| When | Definite failure | Transient failure |
| --- | --- | --- |
| Before publication or deploy | Stop. Change nothing. | Stop. Change nothing. A later run tries again. |
| After the release is published | Withdraw the offline archive from the release. Keep the source. Owner decides next steps. | Change nothing. Re-run to verify. |
| Runtime site live check | Fail the run. Do not redeploy on its own. Owner decides. | Fail the run and change nothing. The next run tries again. |
| Course live check | Fail the run. Keep the live site. | Retry later. |

Never backwards:

- The runtime site never drops a hosted version except through
  `hosted.json`.
- The source site never drops a row that a hosted version, a known pin or
  its keep list names.
- A course never changes its pin by itself, in either direction.

Withdrawal: when source access fails or a binary must stop, the owner
removes the version from `hosted.json` and the runtime site redeploys
without it. That breaks every course pinned to it, which is the intent:
binary delivery stops, and source stays. The courses then fail their
live checks until a person changes their pins. The incident procedure in
[docs/licence-compliance-and-remediation.md](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check)
applies.

## 7. Unknowns to prove first

Each test runs before any build work, on two throwaway public
repositories under the same owner, so that both are on
`snowch-labs.github.io`. Record results in a spike report.

| # | Unknown | Test | Pass |
| --- | --- | --- | --- |
| 1 | Cross-origin isolation from a sibling path | Serve the RC.7 runtime files under `/<test-runtime>/v0/` and a course page under `/<test-course>/`. Boot to a shell. Record `crossOriginIsolated`, the emulator's execution mode, and the response headers Pages sends for the page, `.wasm`, `.mjs` and disk files. Then add a service worker shim that sets COOP and COEP (`require-corp`, then `credentialless`) on the course path, set two cores, and repeat. | Without the shim: boots, cooperative mode, no isolation needed. With the shim: `crossOriginIsolated` is true, every runtime fetch succeeds, parallel mode starts. |
| 2 | Snapshot bound to a runtime path | Capture a snapshot bound to `https://snowch-labs.github.io/<test-runtime>/v0/`. Load it from the course page on the sibling path. Then copy the files to `/v1/` unchanged and load again. | First load restores from the snapshot. Second falls back to a normal boot, as `loader.mjs` predicts. |
| 3 | Pages size and file limits | Deploy an artifact of about 0.95 GB with the RC.7 file count, then one of about 1.05 GB. Include the largest RC.7 file. Poll a file during a deploy. | The first serves every file. The second is refused or the behaviour is recorded. Old files keep serving until the switch, or the gap is measured. |
| 4 | Attestation identity of a reusable workflow | Attest a file inside a reusable workflow called by commit from another repository. Read the certificate. Try `gh attestation verify` with `--cert-identity` of the caller and of the reusable workflow. | The identity is recorded. Section 1 is confirmed or changed. |
| 5 | Source component sizes | Split the RC.4 base archive by component and record each size. | Shows how many base changes the source site can hold. |
| 6 | Offline archive | Unpack the runtime offline archive and a course into sibling folders. Serve them on 127.0.0.1 and run with no network. | Boots, restores, and every notice and source file opens locally. No online link is needed. |

What is known about the limits:

- A published Pages site may be at most 1 GB. This repository relies on
  it already (pipeline.py, #37).
- GitHub Pages gives a site no way to set response headers, so COOP and
  COEP need a service worker shim. The v64 spike says the same
  (spike-v64.md, "Safari/iOS"). Not re-checked against GitHub's
  documentation for this draft, which could not be reached.
- Pages redirects a folder URL that lacks its trailing slash. Spike test
  1 records the exact answer.
- Unverified: any per-file size limit for a Pages site deployed from an
  Actions artifact, any limit on artifact size or deploy time, the
  monthly bandwidth limit, and whether a deploy is atomic. The 100 MiB
  file limit applies to files pushed to Git, which this design does not
  do. Release assets: C Foundry allows up to 3 GiB each. GitHub's own
  per-asset limit is believed to be 2 GiB and is unverified. The RC.7
  offline archive is about 1.1 GB, under either.

## 8. Migration from RC.7

Nothing already published changes. RC.1, RC.2, RC.4, RC.6 and RC.7, their
tags, their assets and both live sites stay as they are until a reviewed
pull request retires something under the delivery policy.

Steps, following the order of work on #37:

1. RC.7 is finished (#39 sets the manifest back to `null`).
2. This contract is reviewed for licensing.
3. Create `<runtime>` and `<runtime>-source` with the protections in
   section 1. Move the Linux build there. Capture the snapshot for
   `snowch-labs.github.io/<runtime>/<version>/`. That is a new binary and
   needs its own review.
4. Publish the first runtime release. Deploy the source site, then the
   runtime site. Run spike test 1 again against the real paths.
5. Make C Foundry lessons only. It pins the runtime in `runtime.json` and
   carries the static HTML in section 5. Its live RC.7 site lists the
   shared base row, so the shared copy must stay while RC.7 is live
   (rule 14).
6. Point shared's demo page at the hosted runtime. Retire the RC.4
   runtime on shared Pages only when no deployed page loads it, and the
   shared base source last, once no live release lists it.

Assumption for step 6: shared Pages does not host an RC.7 or later
runtime itself. Its demo becomes a consumer, with its own `runtime.json`
and an entry in `consumers.json`, and loads the runtime from
`/<runtime>/<version>/`. The RC.7 files are bound to C Foundry's path
and cannot run from shared's path unchanged.

What stays in this repository: the release pipeline in
`platform/release/` for checking published releases until they retire,
the reusable check workflows and scripts (new), the page shell,
templates, the guides, the licensing policy and decisions, and this
contract.

### The 14 rules

| Rule today | New contract |
| --- | --- |
| 1. Published prerelease, two named files, 3 GiB, digest pins | Carries over for the runtime release, with the file list in section 2. |
| 2. Tag form, manifest read at the tagged commit | Carries over, with the `<runtime>-` prefix and the manifest in `<runtime>`. |
| 3. Attestation by `release.yml` on `main` | Carries over. The identity names `<runtime>`'s workflow. |
| 4. Course revision on the course's `main` | Goes to the course's own deploy. |
| 5. Home page warnings and launch link | Carries over to the course contract. The link targets become the runtime's versioned notices and source pages. |
| 6. `site/` matches `course.sha256` | Goes to the course's own deploy. |
| 7. Plain tar, bundle holds the standalone source | Carries over for the runtime offline archive and each source file. |
| 8. Inventory row format and safe paths | Carries over to `SHA256SUMS` and `inventory.json`. |
| 9. One row outside the course, under shared | Goes. Replaced by the runtime's `source` rows on the source site. |
| 10. Every course row exists with its digest | Splits. Runtime rows must exist in the offline archive and on Pages. Courses carry no runtime rows. |
| 11. Listed rows: notices page, release module, review notices, supplement, licence texts | Splits. Notices, licence texts and source move into the runtime release. The release module goes; `runtime.json` replaces it. |
| 12. Only `linux/` and `review/` may be added, no `release.json` | Goes. Replaced by "what a course never ships". |
| 13. Course files under 1 GiB | Splits. Each Pages site, with every hosted version, stays under 1 GB. |
| 14. Shared Pages serves the shared row | Becomes section 4: the source site serves every source row before the runtime deploys. |

## 9. Open questions

For the owner:

1. The runtime name and its first version number.
2. The cap of three hosted runtime versions.
3. When a base archive changes: split the base by component, or add a
   second source repository.
4. Whether to keep the per-release offline archive, which the delivery
   policy requires today, or amend the policy (review finding 7).
5. Whether a course plus runtime offline archive is still wanted. It
   would be a new distribution with its own review (finding 10).
6. Whether the shared demo becomes a consumer, as section 8 assumes.
7. The rules in `AGENTS.md` say every emulated guest requires v64. A
   non-v64 runtime needs an amendment first (finding 11).

For the licensing review:

1. Whether sibling paths of one origin, in two repositories under one
   owner, meet "the same place" for source. This needs a qualified
   opinion (decisions.md).
2. Who distributes when a course page on one path causes a runtime on
   another path to be fetched, including by unlisted third parties.
3. Whether the boundary in section 5, lesson text and source allowed and
   anything run as code forbidden, is the right definition of binaries.
4. What the complete source of a snapshot must contain.
5. Whether a generated licence list and the notices page in section 2
   are enough.
6. How long source must stay on the source site after its binary is
   retired, given the open-ended source request invitations and cached
   copies.
