# Course licence check

Every course runs this check in CI on every pull request and every push to
`main`, and its deploy waits for it ([LC-27](../../docs/licensing-checklist.md)).
It checks the site as Pages will serve it:

- every served file is in the course's inventory, with its licence and origin;
- every copyleft file or part names its source, and that source is pinned;
  so does every file or part whose licence the check does not know needs no
  source;
- every page outside a manual set links to the course's notices and can reach the reporting route
  of the [licence policy](../../docs/licence-compliance-and-remediation.md#report-a-concern),
  and every bundle of others' work has a notice beside it that gives the route;
- every manual set is one shared's manual-set tool built and checks, served
  with the bytes the course commits;
- no file the inventory calls the course's own carries another work's
  licence or copyright mark, or a long run of others' text that the course
  also ships ([below](#others-marks-and-text-in-the-courses-own-files));
- `CONFORMANCE.json` passes shared's validator, with the rules of the shared
  revision it pins, which must be on shared's `main`;
- the course's workflows call this check as LC-27 asks.

A pass is technical evidence, not a legal opinion. The check cannot tell
whether a licence was read correctly, whether a source builds the binary it is
listed for, or whether a file marked as the course's own really is: it finds
others' marks, and others' text that the course also ships, but not text
copied from elsewhere with its marks taken out. Those stay
with the licence review in each pull request (LC-1 to LC-3, LC-25) and, for a
release, the independent licensing review.

| File | What it is |
| --- | --- |
| [`check.py`](check.py) | The check. Python standard library only |
| [`others.py`](others.py) | The part of it that reads the course's own files for others' marks and text |
| [`callers.py`](callers.py) | The LC-27 part: how the course's workflows call the check |
| [`../../.github/workflows/course-licence-check.yml`](../../.github/workflows/course-licence-check.yml) | The reusable workflow a course calls |
| [`courses.py`](courses.py), [`courses.json`](courses.json) | LC-27 from shared: every course calls the check, or is pending with an open issue |
| `test_check.py`, `test_others.py`, `test_callers.py`, `test_courses.py` | Unit tests: a passing course and each way it fails |

## The inventory: `served-files.json`

One file at the course's root. Network Lab's `sources.json` and C Foundry's
manual set already hold much of it, and the inventory points to them rather
than copying them:

- a manual set built with [`platform/manuals`](../manuals/README.md) is
  covered by its own `checksums.json`. Its licences and notices are that
  tool's check (LC-14), which this check runs on the set's folder;
- a copyleft file's source is named by an asset, or a group of assets, of
  the course's [source release inventory](../source-release/README.md#course-source-releases)
  (`sources.json`).

```json
{
  "schema": 1,
  "notices": ["LICENSE.txt", "lessons/machine/NOTICE.txt"],
  "manual_sets": {"manuals": "manuals/checksums.json"},
  "exempt_pages": {"go/*.html": "Each is only a redirect to a lesson, with no text of its own"},
  "files": {
    "LICENSE.txt": {"licence": "MIT", "origin": "course"},
    "**/*.html": {"licence": "MIT", "origin": "generated", "inputs": ["build.py", "contents.py"]},
    "shell/": {"licence": "MIT", "origin": "upstream",
               "upstream": {"name": "course-and-lab-shared shell", "url": "https://github.com/snowch-labs/course-and-lab-shared/tree/<commit>/platform/shell"}},
    "lessons/machine/LICENSE-v86.txt": {"licence": "BSD-2-Clause", "origin": "licence-text"},
    "lessons/machine/v86.wasm": {
      "origin": "upstream", "sha256": "<64 hex>", "notice": "lessons/machine/NOTICE.txt",
      "upstream": {"name": "v86", "revision": "<commit>", "url": "https://github.com/copy/v86"},
      "parts": [{"name": "v86", "licence": "BSD-2-Clause"}]},
    "c-tools/c-tools.tar.gz": {
      "origin": "upstream", "sha256": "<64 hex>", "notice": "c-tools/NOTICE.txt",
      "upstream": {"name": "Debian 12 packages", "url": "https://deb.debian.org/debian/"},
      "parts": [{"name": "tcc 0.9.27+git20200814.62c30a4a-1", "licence": "LGPL-2.1+",
                 "source": ["release:debian:tcc 0.9.27+git20200814.62c30a4a-1"]}]}
  }
}
```

**`files`** maps a path, or a pattern, to an entry. Every served file needs
exactly one: its own path, or else exactly one pattern. In a pattern `*` and
`?` stay within one folder name, `**/` stands for any number of folders, and a
trailing `/` means everything under the folder. Hidden files count. A pattern
or path that matches no served file fails, so the inventory cannot go stale.

An entry has:

| Field | Meaning |
| --- | --- |
| `licence` | An SPDX licence expression (`MIT`, `GPL-2.0-or-later WITH Linux-syscall-note`, `(MIT OR Apache-2.0)`). `NOASSERTION` fails: leave the file out until its licence is known (LC-9). A file with no `source` must have only ids in `PERMISSIVE`, the licences the check knows ask for no source; any other id, a `LicenseRef-` included, needs a source. Optional when `parts` gives each part's licence |
| `origin` | `course` (written for the course), `generated` (made by the course's build), `upstream` (someone else's), `licence-text` (the text of a licence, shipped as the licence asks) or `source` (a source file that the site serves for another served file) |
| `inputs` | For `generated`: the course files it is made from. Each must exist |
| `upstream` | For `upstream`: `url` (https, where its source is), and `name`, `version`, `revision` as known |
| `sha256` | The reviewed bytes. Required for `source`, for a copyleft file and for a bundle of others' work; then the entry must name one file |
| `parts` | For a bundle or program made of several works: each with `name`, `licence` (as its upstream states it) and `source`. A part may go without `source` (or with an empty list) only when its licence is an SPDX expression of `PERMISSIVE` ids; free text such as Debian's "not machine-readable: see the copyright file", `NOASSERTION` and any id the check does not know need a source |
| `source` | Where the source is: `release:<asset or group>` in the source release inventory, `site:<path>` for a file the site serves (it needs its own entry with `sha256`, usually `origin: source`), or `self` for a served text file that people wrote and edit as it is. `self` is refused for a pattern, a generated file, minified code (`.min.` in the name, or a line over 2000 characters) and anything that is not text; the course's reviewer confirms the rest |
| `notice` | For a bundle of others' work: the served text file in the same folder with its licences and the reporting route. For a file that a page `embeds`: one of the course's `notices`, which each such page links |
| `embeds` | For a file of the course's own (origin `course` or `generated`) that holds others' text: the served files it holds text from. Each needs an exact entry of origin `upstream` with a `notice`, under a licence in `PERMISSIVE` that the file's own licence names. See [below](#others-marks-and-text-in-the-courses-own-files) |
| `note` | Free text for the reviewer |

A **bundle** is an archive or program (`.gz`, `.tar`, `.wasm`, `.bin`, `.so`
and the others in `BUNDLE_SUFFIXES`), or any entry with `parts`.

**Patterns** are for many files of one kind. A pattern that takes any file at
the top of the site (`**`, `*`, `*.*`) fails. A pattern of origin `course` or
`upstream` may cover text files and pictures (`.png`, `.jpg`, `.gif`, `.webp`,
`.avif`, `.ico`, whose first bytes must match the suffix) only: a bundle, other binary data or minified code under it
fails and needs an entry of its own. A pattern of origin `generated`, whose
inputs the build makes it from, may cover them, so the course's own archives,
such as Network Lab's compiled networks, may share one and need no notice of
their own. No pattern covers a file pinned by `sha256`, a source file, a
copyleft file or a file whose licence needs a source.

**Copyleft** is the GPL family (GPL, LGPL, AGPL), GFDL, MPL, EPL, CPL, CPAL,
CDDL, EUPL, OSL, NPOSL, CECILL, SSPL, Parity, copyleft-next, CERN-OHL-S and -W,
SPL, SISSL, LiLiQ-R, eCos and similar licences (`COPYLEFT` in `check.py`). A
choice that offers one of them counts, which errs on the side of shipping
source. Share-alike licences for content (CC-BY-SA, ODbL) ask for no source
and are in `PERMISSIVE`. A `licence-text` or `source` entry is not code, so it
needs no source.

**`notices`** lists the served files that are the course's licence notices.
Every served HTML page (`.html`, `.htm`, `.xhtml`) outside a manual set must link to one of them, and must reach the reporting
route: it links
`https://github.com/snowch-labs/course-and-lab-shared/blob/main/docs/licence-compliance-and-remediation.md#report-a-concern`
itself, or links a notice whose text has that address. A link from the root
(`/network-lab/LICENSE.txt`) counts when it starts with the site's path, which
the workflow passes as `--base-path`: `/<repository>/`, or `/` for an
`<owner>.github.io` repository. A course on a custom domain gives the
workflow `base-path: /`. Pages of a manual set
are left to the manual-set tool, which checks each page's own notice (LC-5);
they are reached through the course's own pages that link them.
**`exempt_pages`** maps a pattern to the reason a page needs neither, such as
a bare redirect; the reason has at least six words, a pattern that matches
nothing fails, and so do exemptions that together cover more than half the
pages.

**`manual_sets`** maps a folder of the site to the course path of the set's
`checksums.json`. Only a set the manual-set tool built counts: its folder in
the course must hold the tool's `pages.json` and `packages.lock` beside
`checksums.json`, and `platform/manuals/check.py` must pass on it, which ties
the three together. Every file `checksums.json` lists must be text, committed
in that folder with those bytes, and served with them. Any other file in the
served folder, such as the course's own reader page, needs an entry of its
own; a pattern does not cover it there.

## Others' marks and text in the course's own files

An entry of origin `course` or `generated` says the course wrote the file.
The check does not take that on trust
([#161](https://github.com/snowch-labs/course-and-lab-shared/issues/161)).
It reads every file that such an entry covers, by the file's own path or by
a pattern, and every licence text and notice (an exact entry of origin
`licence-text`, [below](#licence-texts-and-notices)). It reads them as a
reader sees them:

- HTML tags are taken out, but a comment's words stay, and so does the value
  of every attribute except those that hold addresses, sizes or drawing data
  (`NOT_TEXT`: `href`, `src`, `id`, `style`, `width` and the like). Event
  handlers and class names are read, and `srcdoc` is read as the page it
  holds;
- character references and script string escapes are read;
- Unicode is normalised (NFKC), so full-width letters read as plain ones,
  and invisible format characters (zero-width spaces, soft hyphens) and NUL
  characters are dropped, as browsers drop them.

A byte-order mark names the encoding (UTF-8, UTF-16, UTF-32). A file in which
NUL bytes are more than 2% of the bytes is read as UTF-16 or UTF-32 when its
bytes say so, and fails otherwise. A file that is not UTF-8 is read as
Latin-1 when its name says it is text (`TEXT_SUFFIXES`), and a stray NUL byte
is dropped. An archive or program is known by its first bytes
(`ARCHIVE_MAGIC` in `check.py`) or its name, and by not reading as text
(`is_archive`). Neither alone keeps text from being read: a file named
`.zip` that is text is read, and so is a page that starts with `PK` or `MZ`.
A course pattern cannot cover an archive either. A file of the course's own
that is not text, a picture or an archive fails.
A file fails when it holds either of these:

- **Another work's mark.** This is an `SPDX-License-Identifier` with an id
  the entry's licence does not name. It is also the name or the wording of
  another licence (the GNU licences, Apache, BSD, MIT, MPL, Creative Commons,
  EPL, CDDL and others), "licensed under" or "released under" a licence the
  entry does not name, "licence of this text" or "all rights reserved". So is
  a copyright line whose holder is not the course's: `Copyright 2001`,
  `(C) 2001`, `©`, `Copr.`, `Copyright Some Name` with no year, or
  `SPDX-FileCopyrightText`. A bare id is not a mark, such as `GPL-2.0.txt`
  in a list of files.
- **A run of others' text.** This is 20 words in a row (`RUN`) that the
  course also ships as others' work. That covers its manual sets' pages,
  rendered, with tags and the notice taken out, and their committed sources.
  It also covers every served text file with an exact entry of origin
  `upstream`, read as Latin-1 when it is not UTF-8. Shared's own MIT shell
  does not count, because course code reuses its words by design. A file of
  others' that the scan could not read (not text, or over 64 MB) is named in
  the report.

**The course's holders.** A copyright line passes when its holder is,
word for word, one of the course's: the whole name, followed by the end of
the line or a stop, not by more of a name. The holders are the names on the
first copyright line (and the lines right after it) of the licence file at
the root of the checkout (`LICENSE`, `LICENSE.txt` and the like). Another
name goes in the inventory's `holders` with a reason a reviewer can judge:

```json
"holders": [{"name": "Example Lab contributors",
             "reason": "The lab files name the contributors, as the course chose in 2026"}]
```

A holder must have two words or more, and cannot start with a well-known
holder of others' work (`OTHER_HOLDERS`: the Free Software Foundation, the
Regents of the University of California, the Apache Software Foundation and
the like, so "Free Software Foundation Inc" is refused too). A name that only
the inventory gives must not be a holder on a copyright line of others' work
the course ships: its manual sets, its `upstream` files, its licence texts
and notices.

**The run length** was measured on the six courses on 2026-12-31 (see the
[review history](../../docs/licensing/review-history.md)). Outside the copied
passages, no run was longer than 19 words. Configuration lines that a lesson
shares with a manual reached 17. Each copied passage ran to 150 words or more.
At 16 words, six files in three courses would need an exception for a list
of names or a configuration line; at 20, none do. The cost is that a copy
with a word changed in every 19 passes.

Each finding names the file, its entry, the words, and where else they are.
A course resolves it in one of three ways, each written in the inventory:

1. **Name the file as others' work.** Give it an exact entry of origin
   `upstream`, with its licence, `sha256` and source. It is then not read
   for marks, and its words join the text that others' runs are compared
   with. This is the only way for text under a licence that needs its source,
   such as the GPL, because a pattern cannot be copyleft.
2. **`embeds`, for permissive text a page holds.** An entry of origin
   `course` or `generated` may list served files it holds text from, such as
   a lesson page that shows kernel source the course serves. Each must have
   an exact `upstream` entry under licences in `PERMISSIVE` that the file's
   own licence names, and a `notice` that is one of the course's `notices`.
   Runs whose every source is embedded are then allowed. Each file that holds
   one must be a page, and must link that notice. A run that is also in
   copyleft text is never allowed this way. Marks are still read.
3. **An exception for one text.** Use this for a credit sentence, a short
   quote, or a program's output that prints a copyright line:

   ```json
   "others_text": {
     "lessons/1-4/index.html": [
       {"text": "They are copyright 2000-2021 Willy Tarreau, under the GNU GPL, version 2 or later.",
        "reason": "The credit for the HAProxy manual entries that the lesson puts on lb"}],
     "**/*.html": [
       {"text": "The header's icons are Material Symbols by Google, under the Apache License 2.0.",
        "reason": "The credit line for the header icons, which the build puts on every page"}]
   }
   ```

   The key is a served file, or a pattern of `files` for a sentence the build
   puts on many pages. The text is as a reader sees it, tags taken out. Its
   rules:

   - It is matched on word boundaries, with any spacing between its words,
     and only where it stands. A mark or a run is allowed only when it lies
     wholly inside it; the rest of the file is read as before, so an
     exception for a credit does not hide a second mark or a quote on the
     same page.
   - It may appear `count` times in a file (default 1), no more.
   - It holds at most 60 words (`EXCEPTION_WORDS`), and a file's exceptions
     together cover at most 60 (`FILE_EXCEPTION_WORDS`). For more, give the
     file an entry of its own.
   - A pattern's exception is a whole sentence of at least 8 words
     (`PATTERN_EXCEPTION_MIN`), never a bare licence name.
   - It cannot hold copyleft text: a copyleft licence's own wording ("This
     program is free software", "you can redistribute it and/or modify",
     "as published by the Free Software Foundation", "any later version"),
     a copyleft SPDX id, "licence of this text", or "licensed under" a
     copyleft licence. When it names a copyleft licence, it cannot hold a
     grant's wording either ("terms of", "subject to", "permission is
     granted", "copy, distribute", "modify", "a copy of"), which covers the
     MPL, EPL, GFDL and LGPL headers. It cannot overlap a run that is also in
     copyleft text. It may *name* a copyleft licence, as the credit above
     does: a credit says whose work it is and under which licence.
   - It must be in a file the key names, must hold a mark or a run, and its
     reason has at least six words.
   - A run must lie wholly inside one exception. Two exceptions that together
     hold one longer run still fail, even when each would pass on its own.
     This errs on the strict side: give such a file an entry of its own.

   Nothing turns the scan off for a whole file.

### Licence texts and notices

Origin `licence-text` is for the licence texts and notices a course serves:
its own licence, the licences of what it ships, Debian's copyright files, and
the notices it writes (a `NOTICE.txt` beside a bundle, the shell's
`README.txt`). Such an entry is valid only:

- as an exact entry: a pattern cannot be of origin `licence-text`;
- for a plain-text file (`.txt`, `.md`, or no suffix, as `COPYING`), or a
  notice page (`.html`) with no script, frame, form, event handler
  (`onload=`), refresh or `javascript:` link in it;
- for a file that is one of the course's `notices`, or that a notice links
  (a page) or names by its path (a text notice). A page must be one of the
  `notices` itself.

Every such file is read, in part. It names others' licences and holders by
design, so a licence's name and others' copyright lines pass. A licence's
own wording ("Permission is hereby granted", "Redistribution and use in
source and binary forms", "This program is free software; you can
redistribute it", "as published by the Free Software Foundation") and an
`SPDX-License-Identifier` fail when the entry's licence does not name that
licence. A file of Debian's copyright files therefore names the licences
whose texts it holds, such as
`LicenseRef-Debian-copyright-files AND GPL-2.0-or-later AND LGPL-2.1-or-later AND BSD-3-Clause AND MIT AND Zlib`.
Runs count, except a run that is licence text end to end: every word of it
stands in a run of the licence text the course ships. That is the files
named as licences, copying, notice or copyright files, and a manual set's
`licences/` folder (`LICENCE_FILE`); each manual page's notice; and a
manual page's own COPYRIGHT, LICENSE or COPYING section. The same licence
texts are in the manual sets' sources, so this is needed, and it is exact:
others' prose or code in a licence text fails, whatever words are added to
it. The course's other licence texts do not count, so two licence texts
cannot vouch for each other.

The other file read in part:

- The records the manual-set tool keeps beside a set's `checksums.json`
  (`pages.json`, `packages.lock`, `checksums.json`) quote others' licences
  as evidence. That tool checks them against the sources (LC-4). They are
  compared for runs, and not read for marks.

The scan fails closed. A site with no files fails, and so does a scan that
read no file of the course's own. A file of the course's own over 64 MB
fails, and so does one that cannot be read as text. When the check passes,
it prints how many files it read and how many words of others' text it
compared them with.

What it cannot find:

- text copied from somewhere the course does not ship (a web page, a book,
  a package outside the manual set) with its marks taken out;
- a copy with a word changed or added in every 19;
- text inside an archive the course builds, or encoded (base64 and the
  like), because it reads text files only;
- marks written with CSS escapes, split across script strings in the middle
  of a word, spelt with look-alike letters from other scripts, or in other
  languages, and "(c) Someone" with no year.

Those stay with the licence review (LC-1) and, for a release, the
independent licensing review.

The independent review of #162 accepted these limits of the approach:

- look-alike letters from other scripts, licence names in other languages,
  base64 and other encodings, CSS escapes, and strings split in the middle
  of a word;
- a word changed in every 19, which any method of runs of words has;
- a third-party holder accepted with a padded reason, since a person judges
  the reason;
- holders on the course's own `LICENSE`, which are trusted as they are;
- the `name` and `data` attributes, which are not read;
- `<noscript>` text on a notice page, which is read under the notice rules;
- text inside real archives.

## How a course adopts it

1. Write `served-files.json` and run the check locally on a build. If the
   course's own copyright lines name a holder that its root `LICENSE` does
   not, list it in `"holders"` by its full name, with a reason. Give each
   notice the course wrote an exact entry of origin `licence-text`, and make
   sure each licence text is one of the `notices` or named by one:

   ```sh
   python3 -B <shared>/platform/licence-check/check.py --site <built site> \
     --sources sources.json --conformance CONFORMANCE.json
   ```

2. Call the workflow from the course workflow that runs on pull requests and on
   pushes to `main`. Pin it to a full commit on shared's `main`, as the course
   pins shared elsewhere:

   ```yaml
     licence:
       permissions:
         contents: read
       uses: snowch-labs/course-and-lab-shared/.github/workflows/course-licence-check.yml@<full commit>
       with:
         build: python3 -B build.py     # or artifact: site, for a site an earlier job uploaded
         site: .work/web/<course>
         sources: sources.json          # only if the course publishes a source release
   ```

   `build` is Bash run in the course checkout in a job of its own, with
   `contents: read`; the check runs in another job and runs none of the course's
   code. Without `build`, give `artifact`, an artifact that an earlier job of the
   same run uploaded (add that job to the licence job's `needs`), or a committed
   `site`.

   The workflow must run on every pull request and every push to `main`: no
   `branches`, `paths` or `paths-ignore` filter on `pull_request`, `types` (if
   any) that include `opened`, `synchronize` and `reopened`, and a `push` whose
   `branches` include `main` with no `paths` filter. The licence job has no `if`
   and no `continue-on-error`.

3. Make the deploy wait. In the same workflow, add the job to the `needs` of the
   deploy job or of a job it needs. A job on that path whose `if` uses a status
   function (`always()`, `!cancelled()`, `failure()`, `success()`) must require
   `success()` or `needs.<job>.result == 'success'` for the job it needs, in
   every alternative of the condition. GitHub's `&&` binds tighter than `||`,
   so `x || always() && needs.licence.result == 'success'` does not wait, and
   `success() || …` does not count. An `if` with `${{ }}` around only part of
   it, such as `${{ always() }} && needs.licence.result == 'success'`, is read
   by GitHub as a string, which is always true, so it does not wait either:
   wrap the whole condition or none of it. A deploy in another workflow that starts
   on `workflow_run` must reach, through such a chain, a job whose `if`
   requires `github.event.workflow_run.conclusion == 'success'` in every
   alternative but `github.event_name != 'workflow_run'`. A deploy that also
   runs on a schedule or by hand must check the result itself; `callers.py`
   prints a note for it, and the course's reviewer answers LC-27 for those
   runs.

   A job deploys when it uses `actions/deploy-pages`, has an environment named
   `github-pages` in any case or given by an expression, has a token with
   `pages: write`, calls a local reusable workflow that deploys, or calls
   another repository's reusable workflow without permissions that keep it from
   `pages: write`. Jobs the licence job needs, directly or not, may have no
   `if`, so the check runs on every pull request and push.

4. Answer LC-27 in `CONFORMANCE.json` when the course moves its shared pin to a
   revision that has it.

5. In a shared pull request, change the course to `adopted` in
   [`courses.json`](courses.json), and close its adoption issue.

## Checked from shared: `courses.py`

The course's own run of the check cannot catch a course that never calls it.
[`courses.py`](courses.py) does, from shared. The workflow
[`licence-check-courses.yml`](../../.github/workflows/licence-check-courses.yml)
runs it on every pull request and push to shared's `main` and once a day, with
a read-only token (`contents: read`). It reads each course's workflows on its
default branch through GitHub's REST API and runs `callers.py` on them, with
shared's history, so a pin must be on shared's `main`.

[`courses.json`](courses.json) is the registry. Each course is `adopted` or
`pending`; a pending course names an open issue in its own repository that
says what it needs to adopt the check. The report shows a pending course as
"pending (issue <link>)" with what is left to fix, never as "ok". `not_courses` lists the organisation's
other repositories that serve Pages, each with the reason it is not a course.

The run fails, one line per course, when:

- an adopted course's workflows do not call the check as LC-27 asks;
- a pending course's issue is closed, missing or a pull request, or its
  `CONFORMANCE.json` answers LC-27 `meets` while its workflows fail it;
- a public repository of the organisation with GitHub Pages or a
  `CONFORMANCE.json`, or a course linked from the organisation's home page
  (`snowch-labs.github.io`), is in neither list;
- the registry is malformed, or any API call fails: the run fails rather than
  passes on an answer it cannot read.

A pending course whose workflows now pass gets a note to mark it adopted. A
failing daily run opens one issue in shared titled "Licence check: a course
does not meet LC-27", updates it on later failures and closes it when the run
passes. That job alone has `issues: write`, because a daily run belongs to no
pull request and its failure would otherwise go unseen. The token cannot see
private repositories; none serves Pages today.

## What it does not do

- It does not download the source release. The
  [course source release](../source-release/README.md#course-source-releases)
  workflow publishes exactly the pinned files and downloads them once without
  credentials. This check reads the pins.
- It reads workflows with a small reader of the YAML that workflows use, not a
  full YAML parser. It fails on what it does not read exactly as GitHub does
  (anchors, aliases, tags, quoted or repeated keys, merge keys, several
  documents, tabs used to indent, quoted values over several lines), naming
  the line. Write such a workflow plainly.
- It cannot prove its own pin. GitHub runs whatever commit the course pins,
  and a commit from a fork of shared would run that fork's code, which could
  skip the check. `courses.py` checks each course's pin from shared.
- It trusts the `build` command's output as the site. A build that served
  other files on Pages than in CI would get past it; the deploy should publish
  the same build, or the same artifact, that the check read, and the course's
  reviewer confirms that it does (LC-27).
- It does not check that a source archive holds the source of the binary it is
  named for, or that a `self` file is really in its preferred form. The
  course's licence review does.
- It does not prove that a file of the course's own is the course's. It finds
  others' marks, and runs of others' text that the course also ships. It does
  not find text copied from elsewhere with its marks taken out
  ([above](#others-marks-and-text-in-the-courses-own-files)).
