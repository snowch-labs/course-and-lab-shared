# Conformance answers that a course cannot skip

Status: a proposal, 2026-12-23. Nothing here is in force until the owner
approves it. It would amend the [answer file](../../conformance/README.md#answer-file).

**The fault.** Shared has a list of rules, a validator and a rule that every
review answers the list (LA-10). No course runs the validator, so a review can
leave out answers and nobody sees it. That is one reason why the reviews of C
Foundry missed "Lesson 1.4 shows how to read them".

**The gate.** The course's required `course` check runs the validator after the
build, from the shared checkout that the course already pins. It fails while an
answer is missing. No merge and no deploy passes a red check. An unmet rule
with a linked issue is an answer, so the gate asks for honesty, not perfection.

## The size of the answer follows the change

| What changed | What needs answers |
| --- | --- |
| A new lesson, or a lesson's program, steps, question or fix | Every lesson rule, 38 at most, for that lesson |
| Other words that a learner reads | The text rules, 21 at most, once for all changed sentences of the pull request |
| Neither: styles, tests, pins | Only rules that shared added or reworded, once the course moves its pin |

## How the validator tells the changes apart

Nobody states the kind of change. The validator reads the built site and takes
two things from it:

- **The core of each lesson:** its code blocks, the order of its steps, its
  question with the choices and the right answer, and its fix with the goal and
  the conditions of the hints. The course names these parts of its pages once.
  A lesson where one is not found fails, unless the course lists it as a page
  without a question or a fix.
- **The sentences**, each with the one before it, from each page's `main`
  element and from the scripts, as the [wording check](../../conformance/README.md#wording-check)
  reads them. Page navigation, code and the shared shell are left out.

Each review file records a digest of what it covers. The check has two
conditions:

1. The core of each lesson, as it is now, is covered by a review with an answer
   to each lesson rule.
2. Each sentence, as it is now, is covered by a review with an answer to each
   text rule.

A changed style changes neither digest. A changed sentence breaks only the
second condition. A changed program breaks the first. A sentence that is
removed changes the one after it, which then needs a look. Each answer also
keeps a digest of its rule's text, so a reworded rule has no answer any more.

## Fewer rules for each lesson

About 55 rules concern a lesson. Seventeen of them have the same answer in
every lesson, because the lesson form or the course decides them: CDG-3, 4, 5,
10, 12, 17, 18, 19, 23, 27, 29, 30, 35, 42, 44, 48 and 77. The course answers
them once, with its other course rules. A script can count for two of them,
CDG-12 (length) and CDG-77 (number of choices). That leaves 38:

- **16 on teaching:** CDG-1, 7, 8, 9, 11, 13, 15, 25, 26, 28, 31, 43, 76, 78,
  79 and 84. A page without a question or a fix is not asked the last four.
- **22 on words:** CDG-21 and CDG-108 to CDG-128. All but CDG-108, which is
  about reading the whole lesson, are the 21 text rules.

For a change of text, two things make the 21 smaller:

- Five rules are asked only when the validator finds what they are about: a
  heading or label (CDG-123), "it" or "this" (CDG-124), "helps" or "better"
  (CDG-126), a link (CDG-127), "them" or "they" (CDG-128).
- One answer, such as "no comparison in the changed text", closes a group:
  instructions (CDG-21, 111, 112, 113, 125), comparisons (CDG-114 to 116) or
  claims about how something behaves (CDG-119 to 121).

## Three real changes in C Foundry, on paper

| Change | What the validator sees | Answers | With a full file for each page |
| --- | --- | --- | --- |
| "Lesson 1.4 shows how to read them" reworded | 1 of 78 sentences, core unchanged | 9: five rules, three "none here", the link rule | 55 |
| The new question in lesson 1.4 (`81243d3`) | Program and question changed, 24 of 86 sentences | 38 at most | 55 |
| Chapter 3 (pull request 31 at `2a2fd50`): eight lessons, a task, a chapter page | Nine new cores, and about 125 sentences on other pages and in scripts | 359 at most: 8 × 38, 34 for the task, 21 for the other text | 550, and 165 more for three changed pages |

The digests were tried with a rough script on these commits. The answers are
counted from the rule list, not written. As a fourth case, pull request 32 moves
the shared pin and changes styles and scripts. It changes no core and no
sentence, and needs 13 answers, for the 13 rules that shared added or reworded.

## How a review hands in its answers

1. A helper runs the check and writes one review file for the pull request, with
   what it covers and only the questions that are open. Empty answers fail.
2. A reviewer who did not write the change answers them. An agent's reviewer
   starts in a fresh context.
3. For a lesson rule, `meets` quotes words from the page, and the validator looks
   them up. For a change of text, the file shows the changed sentences.
4. The file is committed with the change. The helper removes old reviews that
   cover nothing any more, and the check refuses them. A review that is only a
   comment does not count.

## Its limits

- The gate shows that each rule was answered for this text, not that the answer
  is right.
- A new lesson rule is asked of every lesson when the course moves its pin. The
  21 text rules on this branch cost each lesson one round.
- Scripts and styles can make a lesson work worse without changing a core or a
  sentence. The course's browser tests have to catch that.
- A pull request can remove the step or change which parts count as the core.
  The diff shows it, and shared's weekly check should look for it.

## Order of work

1. Turn on today's validator in C Foundry with the answers now being written.
2. Build the digests, the two conditions and the helper here, with tests.
3. Move C Foundry's answers over, then ask the same of the RISC-V course.
