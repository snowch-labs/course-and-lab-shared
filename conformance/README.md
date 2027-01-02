# Conformance rules

This folder lists every rule in shared's guidance that a course must
follow, each with a stable id. A course answers each rule that applies
to it in its own `CONFORMANCE.json`, and a validator checks the answers.
Shared's CI checks that the list still matches the guidance.

An audit of C Foundry on 2026-12-20 (C Foundry issue #10) found that a
migrated course had missed whole guidance documents. Its reviews had
been scoped to one document. A list with ids makes a review answer every
rule, whichever document it is in.

The folder sits at the top of the repository, not under `platform/`,
because its rules come from `docs/` and from platform READMEs alike, and
it ships nothing to learners.

| File | What it is |
| --- | --- |
| [`rules.json`](rules.json) | The rules, the conditions that select them and the classification of every guidance document |
| [`check.py`](check.py) | Shared's check that the rules still match the guidance. Runs in CI |
| [`validate.py`](validate.py) | The check a course runs on its `CONFORMANCE.json` |
| [`conformance.schema.json`](conformance.schema.json) | JSON Schema for `CONFORMANCE.json` |
| [`nvidia_text_shape.py`](#sorting-nvidia-text-runs) | Sorts runs for LC-28 |
| `test_*.py` | Unit tests of the three scripts |

The [reviewer brief](../docs/conformance-review-brief.md) is the standard
instruction for any review of a course or migration. Its list of
documents is generated from `rules.json`. The
[open questions](../docs/conformance-open-questions.md) record where the
guidance disagrees with itself.

## The rule list

Each rule has:

| Field | Meaning |
| --- | --- |
| `id` | The document's prefix and a number, such as `HC-3`. Never renumbered or reused |
| `document` | The guidance file, from the repository root |
| `section` | The heading the rule sits under. Subsections count as part of it |
| `quote` | A fragment of the rule's own words, at least 20 characters, as it appears in that section. Line breaks and repeated spaces are ignored |
| `text` | A short statement of the rule |
| `applies_when` | Conditions that must all hold for the rule to apply. An empty list means every course |
| `check` | `automated`, `browser` or `human`. A rule is `automated` only when, for every course its `applies_when` selects, a check runs in CI that the course cannot skip and that fails when the rule is broken. Otherwise it is `human` or `browser`, and in the licensing documents its `reason` names the gap and the issue that closes it, or why a machine cannot check it |
| `script` | For `automated` only: the script in this repository that checks it, or `course` when the course's own build must check it |
| `reason` | For `human` and `browser`: why a machine cannot check the rule, and the human step that covers it, in at least six words. Required in the licensing documents (LC-12) |
| `test` | For `automated`: the test that proves the check, as `path::Class.test_name`. Required in the licensing documents, whose automated rules also name a script in this repository that names the rule's id |

`documents` lists each normative document with its id prefix and when a
course follows it. `informative` lists every other file under `docs/`
with the reason it has no rules. `retired` lists ids that are no longer
rules, so they are never used again.

The list was seeded from the audit's 178 rows and checked against the
guidance at the time. Changes from the audit:

- SE-19 is retired. The audit gave it to the proposed arrival and
  idle-warning prompts, which the document calls a design proposal.
- The audit's REL-rest row is not an id. Rules 4, 12 and 13 of the
  release pipeline are now REL-4, REL-12 and REL-13 because a course can
  break them. Rules 1 to 3, 7 to 11 and 14 are shared's own release
  rules, which the pipeline enforces before any deploy. A course has
  nothing to answer for them.
- New rules: SE-28 (every later run reuses the environment, including
  other lessons), RRC-4 (what the course checks), RRC-5 (what a course
  never ships) and LA-10 (every review follows the brief and answers the
  rules in `CONFORMANCE.json`), added with this list.
- OU-8 to OU-13 and RRC-6 to RRC-9 record the owner's decisions of
  2026-12-20 on offline copies (shared issue #46) and the licensing
  review of that amendment, added in the same pull request.
- HC-35 to HC-38, RRC-10 to RRC-12 record the owner's placement of
  source links of 2026-12-20: one block per page, a link beside the
  control that starts the runtime and in full-screen views, the links
  in the first-start introduction, and fixing or turning off a course
  page that lacks them. SD-1, RRC-2 and RRC-8 were reworded with them.
- SD-4 and the reworded RRC-12 record the owner's decisions of
  2026-12-20 on the licensing recheck: a course page that lacks its
  links is fixed, or its launch turned off, within 24 hours, for rc.4
  course pages too.
- CDG-62 to CDG-67 and MIG-11 record the owner's decision of 2026-12-21
  on one lesson per page: one lesson on screen at a time at its own
  address, a chapter page that lists its lessons, where each lesson
  sits, lesson changes that keep the runtime and the learner's work,
  plain links, focus and announcement, and splitting chapter pages in a
  migration. SE-8's quote follows its reworded sentence, which now says
  a new HTML document for each lesson, not a page.
- OU-15 to OU-19 and RRC-13 to RRC-15 record the owner's keep as you go
  decision of 2026-12-21 (contract decision 46): the offer, Not now,
  the settings rows, the add-on guard, a new runtime version, keeping
  and its notices, and the source link beside every offer. OU-10 and
  OU-12 now name kept files.
- HC-39, RRC-16 and RRC-17 record the owner's decision of 2026-12-21 on
  a collapsed source block (contract decision 47): one line, closed by
  default, that opens without scripts, once its licensing recheck is
  done. The two warnings first sat beside Build and run, outside the
  block. The owner changed that on 2026-12-22: they are in the first-start
  introduction and at the start of the block's content, so HC-39, RRC-2,
  RRC-17 and CDG-72 were reworded.
  HC-36's quote moved to the new wording. HC-35, HC-38, RRC-2, RRC-10
  and SD-1 were reworded with them.
- RRC-18 records the licence text exception (contract decision
  48): a course file may match a runtime inventory row only if the row
  is a `licence` row and the course ships the file as a licence text.
  The licensing recheck found it safe and the owner confirmed it on
  2026-12-22. RRC-5 was reworded
  with it.
- The licensing recheck of decisions 47 and 48 asked that the header
  link and the full-screen link open the block, by script where the
  browser does not, and that a block the header link does not open
  counts as a missing link. HC-36, RRC-12, RRC-16, RRC-17, RRC-18 and
  SD-4 were reworded with it.
- RRC-4 now records the owner's decision of 2026-12-21 on the source
  file check (contract decision 49): size on a pull request, full
  download before every deploy and weekly.
- CDG-68 to CDG-75 record the owner's home page decision of 2026-12-21:
  orientation first, one Start or Continue link, the contents with done
  marks, where progress is kept, what a home page without a try-it
  exercise still carries, no decorative images, phone first, and when a
  lesson is done. HC-1, HC-2, HC-13, HC-14 and HC-22 were reworded with
  it: the header is one row from 320 px, controls may show icons only
  below 900 px, and the Source and licences link keeps its text.
- HC-13, HC-29, HC-35, HC-36, RRC-10, RRC-12, RRC-16, CDG-72, SD-1 and SD-4
  were reworded with the owner's decision of 2026-12-22: the Source and
  licences link stands beside the main Run button, not in the header.
- CDG-76 to CDG-86 record the owner's lesson form decision of
  2026-12-21: at most one prediction, chosen not typed, with real
  mistakes as wrong choices, optional, after the code, marked after the
  first run and collapsible, no earlier output before this visit's run,
  and a checked "Fix this code" step that marks the lesson done.
  CDG-3, CDG-10, CDG-33 and CDG-75 were reworded with it.
- HC-40 and the reworded HC-27 record the owner's request of 2026-12-22
  that the first-start introduction says, first and prominently, what the
  runner is doing. HC-37, RRC-11, RRC-16 and SD-1 were reworded with the
  owner's decision of the same day that the introduction's source links are
  one line, closed by default (contract decision 47, as amended). HC-32 and
  HC-35 follow the header's one row.
- HC-41 records the owner's decision of 2026-12-22 that the choice of compiler
  is one setting in Settings, with one offer after slow builds. RRC-8 was
  reworded the same day: the source items in the save panel are behind one
  closed line. RRC-8 and OU-17 then followed the owner's decision to put the
  add-ons behind a second closed line, and the licensing review's request that
  an older saved version links its own source.
- CDG-87 records the owner's exception of 2026-12-22 for a course that
  teaches another processor (contract decision 52). SE-1, CDG-38,
  CDG-39, RP-1, MIG-4 and PLT-2 were reworded with it.
- SE-31 records the owner's decision of 2026-12-22 that a course whose
  runtime starts fast on a phone may start a fresh machine on each lesson
  page. SE-8, SE-28, CDG-37 and CDG-66 were reworded with it. Slow
  runtimes keep the rule as it was.
- CDG-88 to CDG-107 are the rules for the lesson form in four steps, which
  the owner approved on 2026-12-23. CDG-88 to CDG-93 are the four steps: one
  main button, nothing locked, little to read before the choices, a program
  to fix that the example does not solve, and the reason of a failed build in
  view. CDG-94 to CDG-96 are for repeating a
  lesson. CDG-97 to CDG-107 are for programs that ask for input, under the
  new condition `typed-input`. CDG-11, CDG-75, CDG-80 to CDG-82 and CDG-84
  to CDG-86 were reworded with them.
- CDG-99 and OU-10 were reworded on 2026-12-23. On a screen too small for
  five lines of output and the field, the output is as tall as its text, so
  that the question stays in view. A course without Export work says that all
  work goes when the site's data is cleared, not only unexported work.
- OU-17 was reworded on 2026-12-23. Settings show no box for keeping files and
  no files of an older version that were only kept: those go by themselves.
- OU-1, OU-3, OU-4 and OU-5 were reworded on 2026-12-24 for the owner's
  decision on a course of small pages: a smaller way to save the lessons, with
  one button, no version folders and no restart. The larger way stays.
- RRC-8 was reworded on 2026-12-24 for the owner's decision: the runtime's
  name and exact version are the first line inside the save panel's closed line.
- CDG-178 to CDG-184 were added on 2026-12-26 for the owner's decision on
  practice after the lessons, stepping and hints: stepping through a picture
  after the run, the result of a check after Output, a project for each part,
  a Write it yourself page for each chapter, optional pages that do not count,
  using only what was shown, and hints that match the whole output.
- CDG-185 to CDG-188 were added on 2026-12-27 for programs of several files,
  under the new condition `several-files`.
- CDG-180 and CDG-181 apply only under the new conditions `part-projects` and
  `write-it-yourself` since 2026-12-27, for the owner's decision that a course
  chooses whether it has part projects and Write it yourself pages. Both were
  reworded with it; the form of a project and a page is unchanged.
- LC-11 to LC-13 record the owner's decisions of 2026-12-28: GFDL material
  ships only with the owner's recorded approval, licence compliance is
  enforced by automation, and a page of Python's documentation shows
  CPython's licence and the PSF copyright line. LC-14 records the owner's
  rule of the same day that a course builds its manual set with the shared
  tool. LC-15 to LC-25, LCR-4 to LCR-18 and SD-5 to SD-15 give the other
  items of the three licensing documents their own ids, with no new
  obligation. LC-1 to LC-10, LCR-1 to LCR-3 and SD-1 to SD-4 now give their
  reasons. LC-11 and LC-13 became human in the same change: the shared tool
  checks them only for the sets it builds.
- LC-27 records the owner's decision of 2026-12-30 that every course runs
  shared's licence check (`course-licence-check.yml`) in CI on every pull
  request and push to `main`, pinned to a commit on shared's `main`, with
  its deploy waiting for it. It is automated from shared:
  `platform/licence-check/courses.py` reads every course's workflows each
  day and on every change to shared, and fails when a course in
  `platform/licence-check/courses.json` does not call the check, unless it
  is pending with an open adoption issue. LCR-1's reason now names the
  check.
- LC-5 was reworded with the owner's approval of 2026-12-31 (shared #160,
  for load-balancing-lab#56): a page's copyright and authors come from its
  source or from its package's Debian copyright file, as the stanza that
  `pages.json` names when the file is machine-readable, and otherwise as the
  whole file, verbatim, marked as naming the package's holders. Its quote
  and section are unchanged.
- LC-27 and LC-1 were reworded on 2026-12-31, with the owner's approval
  after an independent wording check (shared #161, #162). LC-27 now says
  that the licence check fails on everything its README lists under "What
  fails", and names the main failures, the scan of the course's own files
  among them. LC-1's reason now says which claim of the inventory the check
  tests, and what it cannot find. The "What fails" list was added with this
  entry. Their quotes and sections are unchanged.
- CDG-203 records the owner's decision of 2026-12-31 that recorded output
  is an anti-pattern, and that a course does not use it as lesson content.
  An exception needs the owner's approval for that page. It applies to
  every course, and extends the two rules on real software, CDG-41 and
  CDG-42.
- LC-27, 2026-12-31: a run of others' text in which no word contains a
  letter (only digits 0 to 9, such as editor line numbers or a table of
  zeros) no longer fails (shared #169, for gpu-python-lab#68). The owner
  approved the change and its wording in "What fails" after two independent
  reviews. It approved the matching line in "What it cannot find" on
  2026-12-31, after an independent review of the pull request (#174). The
  same rule applies to runs in notices and under `embeds`. A run with at
  least one word that holds a letter is judged as before. An `others_text`
  exception that only excused a run in which no word contains a letter now
  fails as unneeded, until it is removed; no course has one. LC-27's text,
  LC-1's reason and the checklist are unchanged.
- LC-28 records the owner's rule of 2026-12-31 on NVIDIA text: text from NVIDIA's documentation, or
  text that matches it, ships only where NVIDIA publishes the same words under an open licence in a
  file of its own repositories, run by run, with NVIDIA's notice. It narrows the owner's earlier
  course policy that NVIDIA text is never copied (gpu-python-lab#48, #68), after an independent
  review. NVIDIA's documentation sites and PDFs stay linked only. LC-23 is unchanged.
- LC-28 and LC-23 were reworded on 2026-12-31, with the owner's approval
  after an independent review (shared #176). LC-28 now says which files can
  show that NVIDIA publishes a run: rst and Markdown pages, and the
  docstrings and comments of other files, such as Python, Cython `.pyx` and
  stub `.pyi` files, open copies of the CUDA interface such as numba-cuda's
  Python `cudadrv/enums.py` included. The code of those other files,
  headers (Cython `.pxd` files among them), C, C++ and CUDA source files
  (their comments included), generated files and binaries never count. A
  matching run of 6 or more words that is not found, however short, needs
  the owner's decision, recorded by the owner in a snowch-labs issue or pull
  request. A decision may cover several runs if it names each run's length,
  file and line, and does not carry over to another version of the copy.
  This replaces "judged as before". The text of a licence that LC-28 lists,
  or of one the owner has approved, is not NVIDIA text where it ships whole
  and unchanged, apart from its copyright lines, as the licence or notice of
  something the course ships. This covers no other text in the same file,
  and no NVIDIA licence, agreement or proprietary notice. The owner approved
  this sentence on 2026-12-31, after a second independent review of the pull
  request (#177) proposed it in place of a looser one. LC-28 now says "full
  commit", names "NVIDIA organisations" in `docs/licensing/decisions.md` as
  the owner's record of other NVIDIA organisations, and says that it is the
  owner's policy, not a legal judgement. LC-23 and the checklist's
  vendor-manual row point to LC-28. Their quotes and sections are unchanged.
- LC-29, 2027-01-02: LC-28 binds each runtime release tagged on or after
  2027-01-02 (UTC), as well as each course (#178). The owner approved
  drafting this on 2027-01-01, after two independent reviews found that the
  records did not say whether LC-28 binds a runtime release. The wording was
  approved by the owner on 2027-01-02, after an independent review of the
  draft. The runtime repository keeps a record for each release in
  `release/nvidia-text/<version>.json` at the tagged commit. It lists every
  run by length, file, line and matching NVIDIA page, with the covering file
  or a link to the owner's decision, and never the run's words. A course that
  pins the release cites that record and does not measure the runtime's text
  again. It applies under `pinned-runtime`, because `applies_when` selects
  courses only; the runtime's side is held by its release review. Earlier
  releases are not held by it; runtime-gpu v0.1.0-rc.6 to rc.8 follow the
  owner's interim decision in runtime-gpu issue #25. LC-28 was reworded with
  it: a decision names the copy by project, version and the SHA-256 of each
  file that holds a run, and covers those files unchanged in every course and
  runtime release; another project version or a changed file is decided
  again. Its licence-text sentence also covers what a runtime release ships.
  LCR-4 says that LC-28 binds each runtime release from LC-29's date, and
  LCR-12 that a missing or incomplete record is missing evidence that holds
  the release. Their quotes and sections are unchanged.
- LC-28 and LC-29, 2027-01-02: a deliberate exception that the owner approved
  on 2027-01-02, after an independent review proposed a mechanical test in
  place of a list of kinds of code string (#179). In a copy from a project
  outside snowch-labs, a number or letter list and an unbroken string need no
  covering file and no decision. An unbroken string has no space, tab, line
  break or slash, and no hyphen joins two words of three or more letters in
  it. The licence review, and a runtime release's record, give the count of
  each kind per file, with the SHA-256 of the file as it ships and the version
  of `conformance/nvidia_text_shape.py` that sorted them. Every other run,
  every run in a course's or runtime's own files, and every run in text that a
  snowch-labs build or patch adds to a copy, is found or decided as before.
  The draft's "declaration or argument list" is not in the rule. A change to
  how the tool sorts runs is a change to LC-28. Quotes and sections are
  unchanged.

## What the check does

`check.py` fails when:

- a rule's quote is no longer in its section, or its heading is gone;
- an id is repeated, malformed, retired, or has another document's
  prefix;
- a rule names an unknown condition or check, or an automated rule's
  script does not exist;
- in a licensing document, a rule checked by a person or in a browser
  gives no `reason`, or an automated rule has no `test` that exists, leaves
  its check to the course, or names a script that does not name it;
- a list item (`- `, `* ` or `1. `), table body row or bold-led paragraph
  of a licensing document has no rule, outside the level-2 sections that
  only record evidence (`COVERED` in check.py; each must be one heading,
  and a test pins its text by hash). Plain paragraphs are not read,
  because a check cannot tell an obligation there from an explanation;
  write a licensing obligation as a list item or a bold-led paragraph.
  Obligations already in plain paragraphs are
  [issue #135](https://github.com/snowch-labs/course-and-lab-shared/issues/135);
- a licensing rule is retired without naming the licensing rule that
  replaces it or linking the owner's decision: a snowch-labs issue or pull
  request, or a heading of the licensing decisions that exists;
- with `--base`, a licensing rule was retired and added to another
  document without its reason or test;
- a file under `docs/` is neither a listed document nor informative, or
  a listed document has no rules;
- the generated list in the reviewer brief is stale;
- with `--base <revision>`, an id that existed at that revision has gone
  without being retired, or has moved to another document.

CI runs it in the preflight job with the pull request's base, so a
change to a quoted sentence fails until the rule is updated.

```sh
python3 -B -m unittest discover -s conformance
python3 conformance/check.py --base origin/main
```

### Its limit

The check only knows the rules it has. A new sentence that a course must
follow, added to a document with no matching rule, passes. Only a review
catches it. The [reviewer brief](../docs/conformance-review-brief.md#reviewing-a-change-to-shareds-guidance)
asks every reviewer of a guidance change to look for this. A fragment
match also cannot tell whether a reworded sentence still means the
same: when a quote is updated, check the rule's `text` too.

## Sorting NVIDIA text runs

[`nvidia_text_shape.py`](nvidia_text_shape.py) sorts a run of 6 or more
words for LC-28's exception. It takes the run's span: the text from the
first character of its first word to the last character of its last word,
as it stands in the copy. A span is one whole run, not a window of a longer
one, and it is cut from the same text the measurement counted words in. It
returns `list`, `unbroken` or `other`. Its
notes say how it reads words, spaces, slashes and hyphens. It uses the
Python standard library only, prints no words, and gives the same answer
for the same span every time.

A runtime repository calls it at a full commit of shared's main, the same
way a course pins shared:

1. Fetch `conformance/nvidia_text_shape.py` at that commit, from a checkout
   of shared at the commit or from raw.githubusercontent.com under
   `snowch-labs/course-and-lab-shared/<commit>/`.
2. Check the file's SHA-256 against the value the runtime's release tools
   pin next to the commit, and stop if it differs.
3. Load it with `importlib.util.spec_from_file_location`, or run it as
   `python3 nvidia_text_shape.py < spans.json`, where `spans.json` is a JSON
   list of spans held in memory or in a private temporary file. It prints a
   JSON list of classes in the same order.
4. Write `VERSION`, the shared commit, the Python version and
   `unicodedata.unidata_version` into the release's record, with the counts
   per file. The Unicode database is the tool's one outside input.

Only runs in a copy from a project outside snowch-labs may be counted this
way. The record and the licence review still decide which files are the
course's or the runtime's own, and which text a snowch-labs build or patch
adds to a copy. Every run there is found or decided. A change to what
the tool returns for any span needs a new `VERSION`, a dated entry in the
list of changes above and in `docs/licensing/review-history.md`, an
independent review and the owner's approval, because it changes LC-28.

## When guidance changes

In the same pull request as the guidance change:

1. **A rule's wording changed.** Update its `quote`, `section` and, if
   the meaning changed, its `text`. Keep the id.
2. **A new rule.** Add it with the next unused number for its document's
   prefix. Do not reuse a retired number.
3. **A rule removed.** Move its id to `retired` with a reason. Do not
   delete it.
4. **A rule moved to another document.** Retire the old id and add a new
   one under the new document's prefix.
5. **A new document under `docs/`.** Add it to `documents` with a new
   prefix and its rules, or to `informative` with a reason.
6. Run `python3 conformance/check.py --write-brief` to regenerate the
   brief, then run the tests.
7. **The licence check's failures changed.** The "What fails" section of
   [`platform/licence-check/README.md`](../platform/licence-check/README.md#what-fails)
   is the list LC-27 points to, so a change to it is a change to LC-27. It
   needs the owner's approval and a dated entry naming LC-27 in the list of
   changes above. Each item of the list names the tests that prove it.
   `check.py --base` fails a pull request that changes the section unless
   every dated LC-27 entry of the base is still in the list of changes,
   unchanged, and a new one is added there, dated no earlier than the latest
   of them and no later than tomorrow (UTC). An entry is a top-level item of
   that list, its lines after the first indented 2 spaces. An entry anywhere
   else, nested, or one a reader cannot see (in an HTML comment or code),
   does not count.
   `check.py` fails a second "What fails" heading in any form; anything in
   the section after its introduction but `###` subheadings, list items and
   paragraphs; an item or paragraph that names no test or a test that does
   not exist; and an LC-27 whose text no longer names the list.

A course pins a shared revision, so its answers follow the rules at that
revision. When a course moves its pin, the validator lists the new ids
it must answer.

## Answer file

A course keeps `CONFORMANCE.json` at its root. The schema is
[`conformance.schema.json`](conformance.schema.json).

```json
{
  "schema": 1,
  "shared_revision": "<the 40-character shared commit the course pins>",
  "profile": {"managed-environment": true, "offline-copy": false, "...": false},
  "answers": {
    "HC-1": {"verdict": "meets", "evidence": "site/index.html:10, home link"},
    "HC-3": {"verdict": "does-not-meet", "evidence": "No Code runner control",
             "issue": "https://github.com/snowch-labs/<course>/issues/12",
             "waiver": {"decision": "https://github.com/snowch-labs/<course>/issues/12#issuecomment-1",
                        "date": "2026-12-20"}},
    "OU-2": {"verdict": "not-applicable", "evidence": "No offline copy yet"}
  }
}
```

- `profile` gives every condition in `rules.json` as true or false.
- Every rule whose conditions all hold needs an answer: `meets`,
  `partly`, `does-not-meet`, `not-applicable` (with the reason as
  evidence) or `needs-person`.
- `partly` and `does-not-meet` need a linked GitHub issue. A `waiver`,
  linking the owner's decision and its date, is optional and only for
  those two verdicts. A waiver does not remove the need for the issue.

The validator fails on a missing answer, an unknown or retired id, a
condition missing from the profile, or an unmet rule without an issue.
A course runs the copy from the shared revision it pins:

```sh
rev=$(cat SHARED_REVISION)
base=https://raw.githubusercontent.com/snowch-labs/course-and-lab-shared/$rev/conformance
curl -fsSLo /tmp/rules.json "$base/rules.json"
curl -fsSLo /tmp/validate.py "$base/validate.py"
python3 /tmp/validate.py CONFORMANCE.json --rules /tmp/rules.json
```

No course has an answer file yet. Adding one, and the CI step, is each
course's own pull request.

## Browser checks a course can run today

Shared's header check runs against a served course. It needs Node 22
or later, the `playwright` npm package (it imports `playwright/test`) and
Chrome or Chromium. Run it from a shared checkout at the course's pinned
revision, against one or more served addresses:

```sh
npm install --prefix /tmp/pw --no-audit --no-fund --ignore-scripts playwright@1.66.0
NODE_PATH=/tmp/pw/node_modules CHROMIUM=/usr/bin/google-chrome \
  node platform/shell/tests/header-controls.cjs http://127.0.0.1:8000/
```

It prints `PASS` and the address for each course that passes. This was
run against the shell demo on 2026-12-22 and passed.

It checks the Settings control with its theme choices and, if
present, the Code runner control: names, labels, 48 px targets, both
themes at 320, 390, 820 and 1440 px, no page overflow, keyboard use of
the runner panel and Settings dialog, and that the theme persists
across a reload. Its result is evidence for HC-34 and part of HC-3,
HC-5, HC-6, HC-12 to HC-15, HC-25, HC-33 and CDG-52. It does not prove
that an offline copy is complete.

Not yet built. Each would be a script here that a course runs against its
served site:

- **Two lessons, one environment.** Start the environment, build in
  lesson A, move to lesson B by the course's own navigation, build
  again, and assert that the environment started once. Evidence for
  CDG-37, SE-3 and SE-28.
- **Saved state survives navigation.** Enter a prediction, a quiz answer
  and a run, leave and return, and assert that all three are still
  there. Evidence for CDG-33, SE-7 and SE-25.
- **Source and licences link.** From a deep lesson link, activate the
  link beside the main Run button before the guest starts and again while a
  program runs. A course that has not moved its link yet has it in the header.
  Assert that the lesson and route stay the same and that the block is
  open, in view and focused. In each full-screen view that can start the
  guest, assert that the short link closes the view, moves to the block
  and opens it. With scripts off, assert that the summary line opens the
  block by keyboard. Evidence for HC-35, HC-36, HC-38, HC-39, RRC-10 and
  RRC-16.
