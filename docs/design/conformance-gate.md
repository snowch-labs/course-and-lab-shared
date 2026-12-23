# Conformance answers that a course cannot skip

Status: the owner approved this on 2026-12-23, with fewer rules for each
sentence. The scripts are ready. No course runs them yet, and "Order of work" at
the end says what comes next.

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

This was tried on a copy of C Foundry at `2b1bec5`, with 12 lessons and tasks.
54 lesson rules apply there. An answer "to look at again" means one rule and one
lesson. The other lessons in that answer stay as they are.

| What changed | Answers to look at again |
| --- | --- |
| One sentence in lesson 1.2 | 8 |
| One instruction in lesson 1.2 | 13 |
| One hint in lesson 1.2 | 14 |
| The program of lesson 1.2 | 27 |
| A new lesson | 52 for the lesson. 15 of these also for the chapter page, which now lists it |
| One message in a script that all lessons share | 7, for the script |
| Runtime version, shared shell version, styles and page structure without words | 0 |

Then each of 373 sentences was changed on its own. Half of the sentences asked
for 13 answers or fewer, three quarters for 14 or fewer, and the most was 25, for
a sentence in the feedback to a question.

All of these numbers are from before CDG-159, "Every sentence earns its place",
which the owner approved later that day. It asks for one answer more for each
lesson with a changed sentence, and one more for a new lesson.

**Seven rules were asked for every sentence:** CDG-108, CDG-110, CDG-117 to 120
and CDG-122. There were nine. The owner made CDG-121 a part of CDG-120, because
both are about evidence, and dropped CDG-109, which CDG-122 nearly covers. Each
number above was two higher before, except for the program. A reviewer can often
answer four of the seven with "nothing of that kind here". They stay, because no
word list finds a claim or a needless sentence.

Real changes in C Foundry give the same picture:

- Of the 34 commits from `2b1bec5` to `839e07a`, 18 ask nothing. Among them
  are the moves to another runtime and another version of the shell.
- The new question in lesson 1.4 (`81243d3`) asked 40 rules for that lesson and
  8 for a script.
- `bb43440` rewords sentences in every lesson. It asked 48 rules, each for many
  lessons, 500 looks in all. That is a lot of reading, and the change needs it.
- Chapter 3 (pull request 31 at `2a2fd50`), with eight lessons, a task and a
  chapter page, asked 54 rules and 581 looks. It still adds no answers: each
  answer names the new lessons.

## How the validator tells the changes apart

Nobody states the kind of change. [`lessons.py`](../../conformance/lessons.py)
reads the built site and takes 14 parts from each lesson, each with its own
digest. Some are kinds of content: the programs, the question with its right
answer, the program to fix, the goal and hints with their conditions, and the
order of the page. Others are kinds of sentences: all sentences, instructions,
comparisons, sentences with inline code, and sentences with "it" or "them".
Headings and links have their own parts too.

Each lesson rule in `rules.json` names the parts that it reads. The rule about
links reads the links, so a changed sentence without a link does not ask it. The
rules about hints read the hints. The digest in an answer covers only the parts
of its rule in one lesson.

Not read, so never asked for: styles, the page's header and footer, versions,
the shared shell, and the code in scripts apart from its sentences.

## One answer names every lesson

In 57 rules a single lesson can break the rule. `rules.json` marks them with
`reads`. Each still has one answer. The answer lists the lessons and
tasks that were read, and each lesson where the rule fails has its own line:

- **37 on teaching.** Three of them apply only to a course with programs that
  ask for input, so C Foundry has 34 today.
- **20 on words:** CDG-21 and those from CDG-108 to CDG-128 that are left. All
  but CDG-108, which is about reading the whole lesson, are about the text.

The validator checks the list against the lessons in the built site. For a new
or changed lesson it names the rules. The reviewer reads the lesson for those
rules, writes `read` beside its name in each answer, and adds an exception
where the rule fails. `--stamp` turns `read` into the digest. It never
writes a digest where a reviewer did not write `read`.

The validator refuses "meets" with an exception. It also refuses "meets" when
the evidence says, for example, "one weak place". Those words were chosen from
the three answers above, so other words get past it.

Rules that the lesson form or the course decides, such as the four steps, are
answered once and do not list lessons. A [new lesson](../../conformance/README.md#answer-file)
does not reopen them.

## A test can be the answer

Not built yet. A rule that a test decides would need no sentence from a
reviewer. The answer would name the test, and the validator would check that the
test exists and that CI runs it.

Built already: a rule whose condition is false in the course's profile needs no answer at all.

## How a review hands in its answers

1. The validator lists the open rules, lesson by lesson.
2. A reviewer who did not write the change answers them. An agent's reviewer
   starts in a fresh context.
3. The reviewer changes the evidence where it no longer fits, and writes `read`
   beside the lesson.
4. A second reviewer checks some of the "meets" answers again. The teaching rules
   come first: ten of them, or all if there are fewer. Then three others, and
   always the ones that rest on "nothing happens", such as "downloads nothing".
5. The answer file is committed with the change. A review that is only a comment
   does not count.

## Its limits

- The gate shows that each rule was answered for this text, not that the answer
  is right. Only the second look in step 4 finds a wrong answer.
- A new lesson rule is asked of every lesson when the course moves its pin, in
  one answer. A reworded rule is not asked again yet: the answers do not record
  the wording of their rule.
- A reviewer can write `read` without reading the lesson. The second look in
  step 4 is the only check on that.
- One changed sentence does not ask the teaching rules, unless it holds an
  instruction, inline code or a link, or belongs to the question or the hints.
  A sentence can make a lesson teach two ideas, and only a reader notices.
- The kinds of sentences come from word lists. An instruction with an unusual
  verb is not taken for one. The seven rules for every sentence are still asked.
- A sentence that stands in every lesson asks for every lesson when it changes.
- The parts are found by the marks of the lesson form: `data-lesson`,
  `lesson-predict`, `data-fix` and `data-output`. `lessons.py` names each lesson
  where a part is not found. It also ran on an older build of the RISC-V course.
  A course that keeps its lessons in JSON files is not covered.
- Two pull requests can each pass and together leave an old answer. The check
  has to run again on the merged commit.
- Scripts and styles can make a lesson work worse without changing a part or a
  sentence. The course's browser tests have to catch that.
- A pull request can remove the step or change which parts a rule reads.
  The diff shows it. A weekly check in shared should look for it, and does not
  exist yet.

## Order of work

1. Turn on today's validator in C Foundry with the answers of 2026-12-23. They
   follow the rule list of that day. 54 lesson rules need `read` for each lesson
   that the review did read, and the new rules need answers.
2. Ask the same of the RISC-V course.
