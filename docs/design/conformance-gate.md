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
- **A second reader found 13 of 30 "meets" answers not right in full.** One was
  wrong and 12 held only partly. Among 20 teaching and lesson answers, chosen
  because a learner would notice them, 12 failed. Among 10 random others, 1 did.
  The most common reason was one answer for ten lessons, where the rule held
  in most and failed in one to four. In three answers the evidence itself named
  the gap.
- **Some answers added nothing.** Many "meets" answers only repeat a test that
  runs in CI, most of all for the header and the runtime. Five "does not apply"
  answers could come from the profile.

## The size of the answer follows the change

| What changed | What needs answers |
| --- | --- |
| A new lesson, or a lesson's program, steps, question or fix | Every lesson rule, 58 at most. One answer for each rule, however many lessons changed |
| Other words that a learner reads | The text rules, 21 at most, one answer each for all changed sentences of the pull request |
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

## One answer names every lesson

In 58 rules a single lesson can break the rule. `rules.json` marks them with
`scope`. Each still has one answer. The answer lists the lessons and
tasks that were read, and each lesson where the rule fails has its own line:

- **36 on teaching.** Three of them apply only to a course with programs that
  ask for input, so C Foundry has 33 today. Three others are only proposed
  (CDG-137 to CDG-139).
- **22 on words:** CDG-21 and CDG-108 to CDG-128. All but CDG-108, which is
  about reading the whole lesson, are the 21 text rules.

The validator on this branch already checks the list against the lessons that
the course's build finds. A new lesson makes the 58 answers old. The reviewer
reads the new lesson, adds its name to each answer, and adds an exception
where the rule fails. The validator refuses "meets" with an exception. It also
refuses "meets" when the evidence says, for example, "one weak place". Those
words were chosen from the three answers above, so other words get past it.

Rules that the lesson form or the course decides, such as the four steps, are
answered once and do not list lessons. A [new lesson](../../conformance/README.md#answer-file)
does not reopen them.

For a change of text, two things make the 21 smaller:

- Five rules are asked only when the validator finds what they are about: a
  heading or label (CDG-123), "it" or "this" (CDG-124), "helps" or "better"
  (CDG-126), a link (CDG-127), "them" or "they" (CDG-128).
- One answer, such as "no comparison in the changed text", closes a group:
  instructions (CDG-21, 111, 112, 113, 125), comparisons (CDG-114 to 116) or
  claims about how something behaves (CDG-119 to 121).

## Three real changes in C Foundry, on paper

| Change | What the validator sees | Answers | With one answer for each lesson |
| --- | --- | --- | --- |
| "Lesson 1.4 shows how to read them" reworded | 1 of 78 sentences, core unchanged | 9: five rules, three "none here", the link rule | 9 |
| The new question in lesson 1.4 (`81243d3`) | Program and question changed, 24 of 86 sentences | 55 at most | 55 |
| Chapter 3 (pull request 31 at `2a2fd50`): eight lessons, a task, a chapter page | Nine new cores, and about 125 sentences on other pages and in scripts | 58 at most, each naming the nine new pages | up to 522 |

The digests were tried with a rough script on these commits. The answers are
counted from the rule list, not written. As a fourth case, pull request 32 moves
the shared pin and changes styles and scripts. It changes no core and no
sentence, and needs 13 answers, for the 13 rules that shared added or reworded.

The last row shows what the list saves in writing. The reading stays the same:
the reviewer checks nine pages against each rule. The list shows which pages a reviewer claims to
have read. It does not prove it.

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
4. A second reviewer checks some of the "meets" answers again. The teaching rules
   come first: ten of them, or all if there are fewer. Then three others, and
   always the ones that rest on "nothing happens", such as "downloads nothing".
5. The file is committed with the change. The helper removes old reviews that
   cover nothing any more, and the check refuses them. A review that is only a
   comment does not count.

## Its limits

- The gate shows that each rule was answered for this text, not that the answer
  is right. Only the second look in step 4 finds a wrong answer.
- A new lesson rule is asked of every lesson when the course moves its pin, in
  one answer.
- A reviewer can add a lesson's name without reading the lesson. The second
  look in step 4 is the only check on that.
- Scripts and styles can make a lesson work worse without changing a core or a
  sentence. The course's browser tests have to catch that.
- A pull request can remove the step or change which parts count as the core.
  The diff shows it, and shared's weekly check should look for it.

## Order of work

1. Turn on today's validator in C Foundry with the answers of 2026-12-23. They
   follow the rule list of that day. 55 lesson rules need their list of lessons,
   and the new rules need answers.
2. Build the digests, the two conditions and the helper here, with tests.
3. Move C Foundry's answers over, then ask the same of the RISC-V course.
