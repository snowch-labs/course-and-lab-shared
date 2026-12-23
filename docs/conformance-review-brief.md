# Conformance review brief

Use this brief for every review of a course or a migration, whether a
person or an agent does it. Give it to the reviewer as the instruction,
together with the course's shared revision.

## What the review must do

1. Read every document in the list below that applies to the course.
   Do not limit the review to one document, even when the change seems
   to touch only one area. Earlier reviews missed whole documents this
   way.
2. Decide which conditions hold for the course. The conditions are in
   the second table. Record them as the `profile` in the course's
   `CONFORMANCE.json`.
3. Answer every rule id in [`conformance/rules.json`](../conformance/rules.json)
   whose conditions hold. The course's answer file follows the rule list
   at its pinned shared revision. Then compare that list with the one on
   shared's `main`, and answer each rule that is new or reworded there in
   the review as well. A course that is behind would not see those rules
   otherwise. Each answer is one of meets, partly,
   does-not-meet, not-applicable or needs-person, with evidence. Link an
   issue for partly and does-not-meet.
4. Write the answers into `CONFORMANCE.json`, not into prose. The format
   is in the [conformance README](../conformance/README.md#answer-file).
   Run the validator. A review is not complete while it fails.
   - For a rule about lessons, read every lesson and task, and name each one
     in `lessons`, with the word `read`. Give each failing lesson its own
     line in `exceptions`. The validator with `--stamp` then replaces `read` by
     a digest of the lesson. When a lesson changes later, the validator names
     the rules to read it for again.
   - For CDG-159, list the sentences of each lesson that fail
     [Every sentence earns its place](course-design-guide.md#teach-specialist-concepts-and-tools-at-the-point-of-need).
   - Do not answer `meets` when your evidence names a gap or an exception.
   - Before you answer a rule, read the section of the guidance that the rule
     points to, not only its short text. If one demand there fails, the
     answer is `partly`.
   - A second reader, who did not write the answers, then checks some of the
     `meets` answers again. Start with the teaching rules, those with `reads`
     in the rule list. In the first such check, 12 of 20 chosen teaching and lesson
     answers did not hold in full, and 1 of 10 random others.

   Answer each rule from what you saw, not from memory. For "downloads
   nothing", log the requests. For a rule about sentences, read them all.
   For each fix and each task,
   try at least three likely wrong answers, as a learner who does not know
   the answer. Take one of them from the words of the goal, typed as they
   stand. Read each hint, and ask whether it tells you what to do next.
   Record the wrong answers and the hints as evidence.
5. Run the browser checks that exist for the course's served site
   (see the README) and record their results as evidence.
6. If you find a requirement in the guidance that has no rule id, report
   it. Do not answer it in prose only. Shared adds a rule for it.

A rule's `check` says how it is decided: `automated` by a script,
`browser` by using the served course in a real browser, and `human` by
a person's judgement. An agent may record evidence for a `human` rule
but must answer needs-person where the guidance asks for a person, such
as learner validation.

## Documents and rule ids

<!-- Generated from conformance/rules.json by conformance/check.py --write-brief. Do not edit by hand. -->

| Document | Follow it when | Rule ids | How each rule is checked |
| --- | --- | --- | --- |
| [Shared course and lab quality guide](course-design-guide.md) | Every course | CDG-1 to CDG-19, CDG-21 to CDG-69, CDG-71 to CDG-108, CDG-110 to CDG-120, CDG-122 to CDG-162 | 2 automated, 65 browser, 91 human |
| [Header and controls](header-and-controls.md) | Every course | HC-1 to HC-44 | 1 automated, 42 browser, 1 human |
| [Shared execution environment](shared-environment-design.md) | The course runs learner code in an environment it manages | SE-1 to SE-18, SE-20 to SE-37 | 29 browser, 7 human |
| [Offline copy and updates](offline-update-design.md) | Every course: offline support is required, and most rules apply once it offers an offline copy | OU-1 to OU-31 | 1 automated, 29 browser, 1 human |
| [Learning review worksheet](learning-review.md) | Every course review | LR-1 to LR-6 | 6 human |
| [Lab acceptance](lab-acceptance.md) | Before a course is declared ready | LA-1 to LA-10 | 1 automated, 9 human |
| [Choose the smallest environment that teaches the skill](runtime-profiles.md) | Every course | RP-1 to RP-5 | 2 browser, 3 human |
| [Migrate one lesson at a time](migrating-a-lab.md) | The course was migrated | MIG-1 to MIG-11 | 2 browser, 9 human |
| [Start a lab repository](creating-a-lab.md) | Every course: the last step, porting shared changes | CAL-1 | 1 human |
| [Licence review before import and distribution](licensing-checklist.md) | Every course | LC-1 to LC-3 | 3 human |
| [Licence compliance and remediation](licence-compliance-and-remediation.md) | Every course | LCR-1 to LCR-3 | 3 human |
| [Offering corresponding source](licensing/source-distribution.md) | The course launches the rc.4 guest or a release built on it | SD-1 to SD-4 | 1 browser, 3 human |
| [Runtime release contract](design/runtime-release-contract.md) | The course pins a runtime: section 5 and the course's side of section 3 | RRC-1 to RRC-20 | 5 automated, 11 browser, 4 human |
| [Release pipeline](../platform/release/README.md) | The course is released by shared's pipeline: "Contract with C Foundry" | REL-4 to REL-6, REL-12 to REL-13 | 5 automated |
| [Lab platform](../platform/README.md) | The course runs a browser guest: "Lab migration" | PLT-1 to PLT-4 | 2 browser, 2 human |

341 rules in 15 documents.

Rules whose answer names every lesson that was read (58): CDG-1, CDG-3 to CDG-4, CDG-7 to CDG-9, CDG-11 to CDG-13, CDG-15, CDG-18, CDG-21 to CDG-22, CDG-25 to CDG-26, CDG-28, CDG-31 to CDG-32, CDG-43, CDG-76 to CDG-79, CDG-81, CDG-84, CDG-91 to CDG-92, CDG-103 to CDG-104, CDG-106, CDG-108, CDG-110 to CDG-120, CDG-122 to CDG-129, CDG-132 to CDG-134, CDG-137 to CDG-139, CDG-141, CDG-159.

| Condition | A rule with this condition applies when |
| --- | --- |
| `managed-environment` | The course runs learner code in an execution environment it starts and manages: a worker or an emulated machine. |
| `browser-guest` | The course runs an emulated operating system in the browser. |
| `snapshot` | The course restores an emulated machine from a snapshot. |
| `multi-document` | Lessons live on more than one HTML page, so moving between some lessons loads a new document. |
| `offline-copy` | The course offers learners a saved offline copy of its lessons. |
| `runtime-save` | The learner can save the course's runtime on the device, or the runtime keeps the files it fetches. True also while the lessons themselves cannot be saved. |
| `tool-references` | The course offers a Manuals control that lists references for its tools. |
| `teaches-tool` | A lesson teaches a command-line tool, service or protocol. |
| `terminal` | The course has a terminal. |
| `typed-input` | A program in the course reads what the learner types while it runs. |
| `migration` | The course, or part of it, was moved from an earlier lab. |
| `pinned-runtime` | The course pins a runtime under the runtime release contract, in runtime.json. |
| `release-pipeline` | The course is released by shared's release pipeline in platform/release. |
| `rc4-guest` | The course launches Browser Linux v0.1.0-rc.4, or a later shared release built on its base, and links the rc.4 source. |

<!-- End of generated list. -->

## Reviewing a change to shared's guidance

When a pull request in shared adds or changes a sentence that a course
must follow, check that it has a rule in `conformance/rules.json`. The
automated check finds a rule whose quoted text has gone. It cannot find
a new requirement that has no rule. Only the reviewer can.
