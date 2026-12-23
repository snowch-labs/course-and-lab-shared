# Conformance answers that a course cannot skip

Status: a proposal, 2026-12-23. Nothing here is in force until the owner
approves it. It would amend the [answer file](../../conformance/README.md#answer-file).

**The fault.** Shared has a list of rules, a validator and a rule that every
review answers the list (LA-10). No course runs the validator, so a review can
leave out answers and nobody sees it. That is one reason why the reviews of C
Foundry missed "Lesson 1.4 shows how to read them". The other is that
the rule about clear words stood for ten demands and got one answer.

**The gate.** The course's required `course` check runs the validator after the
build, from the shared checkout that the course already pins. It fails while an
answer is missing. No merge and no deploy passes a red check. An unmet rule
with a linked issue is an answer, so the gate asks for honesty, not perfection.

## What the first full review showed

On 2026-12-23 an agent answered every rule for C Foundry for the first time:
227 answers, of which 154 meet, 56 partly, 7 do not, and 10 do not apply or
need a person.

- **It found real faults.** Among them: lessons that do not open without a
  connection, about 50 unclear sentences, three texts that name something that
  is not there, 7 MB downloaded by opening Settings, and `int main(void)`
  without an explanation. No earlier review or test had answered 71 of the
  rules.
- **It took about 40 minutes,** read from its log afterwards. Writing the
  answers took 3 to 4 of them. Using the course in a browser, reading and
  waiting for tests took the rest. The reviewer knew the course already, so a
  first review takes longer. Nothing was measured for a person.
- **A complete file can be wrong.** Two first answers were wrong and were
  corrected before the review was handed in. One said "meets" for the
  download, until the reviewer logged the requests.
- **Packed rules hid faults.** Eleven answers of "partly" did not say which
  part was open. Eight of those rules are now split.
- **Some answers added nothing.** Many "meets" answers only repeat a test that
  runs in CI, most of all for the header and the runtime. Five "does not apply"
  answers could come from the profile.
- **Each lesson rule got one answer for all ten lessons.** The reviewer read
  every lesson, and expects that answers for each lesson would find a little
  more. That was not tried.

## The size of the answer follows the change

| What changed | What needs answers |
| --- | --- |
| A new lesson, or a lesson's program, steps, question or fix | Every lesson rule, 44 at most, for that lesson |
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

About 62 rules concern a lesson. Eighteen of them have the same answer in
every lesson, because the lesson form or the course decides them: CDG-3, 4, 5,
10, 12, 17, 18, 19, 23, 27, 29, 30, 35, 42, 44, 48, 77 and 129. The course answers
them once, with its other course rules. A script can count for two of them,
CDG-12 (length) and CDG-77 (number of choices). That leaves 44, with
three that are only proposed (CDG-137 to 139):

- **22 on teaching:** CDG-1, 7, 8, 9, 11, 13, 15, 25, 26, 28, 31, 43, 132, 133,
  134, 76, 78, 79, 84, 137, 138 and 139. A page without a question or a fix is
  not asked the last seven.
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
| "Lesson 1.4 shows how to read them" reworded | 1 of 78 sentences, core unchanged | 9: five rules, three "none here", the link rule | 62 |
| The new question in lesson 1.4 (`81243d3`) | Program and question changed, 24 of 86 sentences | 44 at most | 62 |
| Chapter 3 (pull request 31 at `2a2fd50`): eight lessons, a task, a chapter page | Nine new cores, and about 125 sentences on other pages and in scripts | 413 at most: 8 × 44, 40 for the task, 21 for the other text | 620, and 186 more for three changed pages |

The digests were tried with a rough script on these commits. The answers are
counted from the rule list, not written. As a fourth case, pull request 32 moves
the shared pin and changes styles and scripts. It changes no core and no
sentence, and needs 13 answers, for the 13 rules that shared added or reworded.

The last row is the size to doubt. The full review shows that a reviewer can
read ten lessons in one sitting and still give each rule one answer. If 413
answers for a chapter turn into copied text, ask for one answer to each rule
for the chapter, with the failing lessons named.

## A test can be the answer

A rule that a test decides needs no sentence from a reviewer. The answer names
the test, and the validator checks that the test exists and that CI runs it. A
rule whose condition is false in the course's profile needs no answer at all.

## How a review hands in its answers

1. A helper runs the check and writes one review file for the pull request, with
   what it covers and only the questions that are open. Empty answers fail.
2. A reviewer who did not write the change answers them. An agent's reviewer
   starts in a fresh context.
3. For a lesson rule, `meets` quotes words from the page, and the validator looks
   them up. For a change of text, the file shows the changed sentences.
4. A second reviewer checks a sample of the "meets" answers again: five, or all
   if there are fewer, and always the ones that rest on "nothing happens", such
   as "downloads nothing". Two wrong answers in the first full review were of
   the kind that no validator sees.
5. The file is committed with the change. The helper removes old reviews that
   cover nothing any more, and the check refuses them. A review that is only a
   comment does not count.

## Its limits

- The gate shows that each rule was answered for this text, not that the answer
  is right. Only the second look in step 4 finds a wrong answer.
- A new lesson rule is asked of every lesson when the course moves its pin. The
  21 text rules on this branch cost each lesson one round.
- Scripts and styles can make a lesson work worse without changing a core or a
  sentence. The course's browser tests have to catch that.
- A pull request can remove the step or change which parts count as the core.
  The diff shows it, and shared's weekly check should look for it.

## Order of work

1. Turn on today's validator in C Foundry with the answers of 2026-12-23. They
   follow the rule list of that day, so the new rules need answers first.
2. Build the digests, the two conditions and the helper here, with tests.
3. Move C Foundry's answers over, then ask the same of the RISC-V course.
