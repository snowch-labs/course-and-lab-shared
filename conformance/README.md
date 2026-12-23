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
| [`wording.py`](wording.py) | A check a course runs on its built site. It lists sentences with a word that may point outside its sentence |
| `test_check.py`, `test_validate.py`, `test_wording.py` | Unit tests |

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
| `check` | `automated`, `browser` or `human` |
| `reads` | Optional. The parts of a lesson that can change the answer, from the list in `lessons.py`. A single lesson can break such a rule, so its answer names every lesson that was read |
| `script` | For `automated` only: the script in this repository that checks it, or `course` when the course's own build must check it |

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
- CDG-108 to CDG-128 replace CDG-20, "Apply the clear wording rules". One
  id stood for about twenty demands, and every review of a lesson missed
  "Lesson 1.4 shows how to read them". The guide now also asks that a
  sentence with "them", "they" or "these" names the things itself
  (CDG-128), and that the words of a link make sense when read alone
  (CDG-127). CDG-21 stays as it was.
- The first review that answered every rule, of C Foundry on 2026-12-23,
  found eight rules in which one part was open while the rest was met. They
  are split. Each id stays for its first demand: HC-29 (new: HC-42 to HC-44),
  CDG-33 (CDG-130, CDG-131), CDG-25 (CDG-132 to CDG-134), CDG-16 (CDG-135,
  CDG-136), SE-30 (SE-32 to SE-34), SE-15 (SE-35 to SE-37), OU-17 (OU-22 to
  OU-31) and RRC-13 (RRC-19, RRC-20).
- The same review found gaps. The new condition `runtime-save` brings RRC-8,
  RRC-9 and OU-12 to OU-14 to a course whose runtime can be saved while its
  lessons cannot, and OU-20 is that course's part of OU-10. OU-21 (the
  course's worker keeps visited pages) and CDG-129 (going back to a simpler
  form) had no rule. SE-35 and SE-37 let a machine end the program alone.
  CDG-36 now agrees with HC-41 on when a result names the compiler.
- CDG-137 to CDG-139 ask that a fix shows its wanted output as a block, that
  the second hint says where the change goes, and that the general hint repeats
  the wanted output. The owner got stuck in a live lesson. CDG-84 asked only
  for a one-line goal and a hint, so the lesson could meet that rule. The
  review brief asks for three wrong answers to each fix. CDG-140 to CDG-144 are
  for the answer that a learner can ask for after three wrong tries, and CDG-84
  now allows it.
- A second reader looked again at 30 "meets" answers for C Foundry and found 13
  that did not hold in full. So an answer names every lesson that was read, and
  the validator refuses "meets" with a gap. CDG-18, CDG-29 and CDG-80 were
  reworded for lessons in four steps.
- The owner approved all changes above that are dated 2026-12-23, or that
  came from the review of that day, on 2026-12-23. HC-42 stays strict: opening
  Settings downloads nothing.
- Later on 2026-12-23 the owner also approved `reads` and the digests, which ask
  again about a changed lesson, with fewer rules for each sentence: CDG-121 is
  now part of CDG-120, and CDG-109 is dropped. 58 rules have the field `reads`.
  Approved with them: two steps of the review brief (read the guidance behind a
  rule, and a second reader for some "meets" answers), and CDG-145, the shown
  answer in playground challenges and practice pages.
- The owner approved three more rules on 2026-12-23: "Phones with little memory"
  (CDG-146 to CDG-150), "The lesson moves forward, never back" (CDG-151 to
  CDG-155) and "Every sentence earns its place" (CDG-156 to CDG-160). Each of their sentences has one id. CDG-150 is answered
  `needs-person` with "not measured yet" until somebody has measured it on real
  phones.
- "The home page lists chapters, not lessons" (CDG-161 and CDG-162) takes the
  place of CDG-70, which asked for every lesson on the home page. The owner
  decided it on 2026-12-23. CDG-69, CDG-74 and CDG-75 were reworded with it.
- CDG-99 and OU-10 were reworded on 2026-12-23. On a screen too small for
  five lines of output and the field, the output is as tall as its text, so
  that the question stays in view. A course without Export work says that all
  work goes when the site's data is cleared, not only unexported work.

### Rules that still stand for several demands

CDG-20 stood for about twenty demands, and a review could answer it
without looking at each. These rules have the same fault. They are listed
here and not yet split. A new rule names one demand.

**Split next: CDG-22, CDG-29, CDG-32, CDG-75, CDG-82, CDG-84 and CDG-86.**
Two readings of C Foundry on 2026-12-23 found that one answer to each of them
hid an open part. For the lesson rules among them, naming the exception for
each lesson may be enough.

**The rule points to a section, table or list of steps, and does not say
what it asks for.** Split these after that:

- CDG-14 and CDG-27: a whole section of the quality guide
- HC-26, HC-30, HC-31 and HC-32: a panel, a table or a list of checks
- SE-9 and SE-27: a table, or ten checks
- OU-4, OU-5 and OU-7: whole sections, or nine checks
- LR-2 and LR-3: a walk with four perspectives, a score for each dimension
- LA-2, LA-3, LA-5, LA-7 and LA-8: a whole row of the acceptance table

**The rule names its demands, but one answer covers several.** A page can
meet one and break another. The review found all parts of HC-35 to HC-37,
HC-40, HC-41, CDG-66, CDG-72, RRC-8, RRC-10 and RRC-16 met, so those can wait
longest:

- CDG-10, CDG-48, CDG-52, CDG-53, CDG-58, CDG-63, CDG-65, CDG-66,
  CDG-68, CDG-72, CDG-74, CDG-77, CDG-81, CDG-87, CDG-88 to CDG-90,
  CDG-96, CDG-98 to CDG-102, CDG-104, CDG-105 and CDG-107
- HC-1, HC-6, HC-13 to HC-17, HC-22, HC-24, HC-27 and HC-35 to HC-41
- SE-13, SE-17, SE-18, SE-24 to SE-26, SE-29 and SE-31
- OU-3, OU-9, OU-11, OU-12, OU-14 to OU-16, OU-18 and OU-19
- MIG-1 to MIG-3, SD-1, SD-4, LC-1, LC-3, PLT-1 and PLT-3
- RRC-2, RRC-4, RRC-5, RRC-8, RRC-10, RRC-14 and RRC-16 to RRC-18

## What the check does

`check.py` fails when:

- a rule's quote is no longer in its section, or its heading is gone;
- an id is repeated, malformed, retired, or has another document's
  prefix;
- a rule names an unknown condition or check, or an automated rule's
  script does not exist;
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
    "CDG-9": {"verdict": "partly", "evidence": "Read all words that are new in each lesson",
              "lessons": {"values/lesson-1": "5b1c09e2f7a4", "values/lesson-2": "read"},
              "exceptions": {"values/lesson-2": "Uses \"header\" and does not explain the word"},
              "issue": "https://github.com/snowch-labs/<course>/issues/13"},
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
- A rule with `reads` still gets one answer. `lessons` names every lesson and
  task that was read for the answer, and every other page and script with sentences that the rule reads. Write
  `read` beside each name. `--stamp` replaces `read` by the digest of what the
  rule reads there. `exceptions` names each lesson where the rule fails, and
  what fails there. `partly` and `does-not-meet` need at least one.
- `meets` has no exceptions. The validator also refuses `meets` when the
  evidence has words such as "one weak place", "except for", "comes early" or
  "is for a person". It cannot find a gap that the evidence says in other
  words.

The validator fails on a missing answer, an unknown or retired id, a
condition missing from the profile, or an unmet rule without an issue.
It also fails when a lesson is new, changed or gone since it was read for a
rule, and it lists the rules under the name of the lesson:

```text
error: values/lesson-2 changed. Read it again for CDG-108, CDG-110, CDG-119
```

Read `values/lesson-2` for those three rules, correct the answers where needed,
write `read` beside its name in the three answers, and run `--stamp`. The other
lessons in the answers keep their digests. The digests come from
[`lessons.py`](lessons.py), which reads the built site. It finds the lessons
itself, so nobody keeps a list.

A course runs the scripts from the shared checkout that it pins, after its
build:

```sh
python3 .work/shared/conformance/lessons.py --skip .work/site/shell .work/site > .work/lessons.json
python3 .work/shared/conformance/validate.py CONFORMANCE.json --lessons .work/lessons.json
```

No course has an answer file in its repository yet. Adding one, and the CI step, is each
course's own pull request.
The [design page](../docs/design/conformance-gate.md) says how each course's
required check demands the answers, and what was measured.

## Wording check

[`wording.py`](wording.py) lists the sentences of a built site where "them",
"they", "their", "these" or "those" stands and the script finds nothing in
the plural before the word. It also lists links whose words mean nothing
alone, such as "here" or "shows how to read them". It reads pages,
templates, labels, data blocks and the text strings in scripts, so hints and
results count too.

```sh
python3 wording.py --accepted wording-accepted.json --skip site/shell site
```

It fails until somebody has looked at each sentence and has either reworded
it or accepted it in a file in the course:

```json
{
  "schema": 1,
  "accepted": [
    {"sentence": "Keep them.", "before": "There are two bits.", "means": "the two bits"}
  ]
}
```

`before` is the sentence just before, or empty. `means` says what the word
stands for. When either sentence changes, the entry no longer matches and
the sentence is listed again. An entry that matches nothing fails, so the
file does not collect old sentences. `--new` prints the missing entries with
`means` left empty, and an empty `means` fails.

**It cannot judge wording.** It makes sure that somebody looked. A pass says
nothing about the sentences it does not list, and it misses some: for
"Lessons 1.6 and 1.7 explain them" it takes "Lessons" for the things. It
does not list "it", "this" or "that" inside a sentence. A review still reads
every sentence (CDG-108).

Tried on 2026-12-23, without the shared shell's files:

| Course | Sentences read, with repeats | Listed | Things named in the sentence after all | Hard to follow even with the sentence before |
| --- | --- | --- | --- | --- |
| C Foundry, `2b1bec5` | 1,862 | 8 | 0 | 3 |
| RISC-V Assembly, `a31fb48` | 5,280 | 49 | 1 | 12 |

The last two columns are one reader's judgement. The other sentences listed
break CDG-128, though most learners would follow them. A first version also
listed "it", "its", "this" and "that". It gave 131 and 342 sentences, and
most were clear, such as "It has one fault" after a sentence about the
program. A list like that would be accepted without reading, so those words
stay with the reviewer (CDG-124).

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
