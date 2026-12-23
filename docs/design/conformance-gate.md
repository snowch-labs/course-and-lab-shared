# Conformance answers that a course cannot skip

Status: a proposal, 2026-12-23. Nothing here is in force until the owner
approves it. It would amend the [answer file](../../conformance/README.md#answer-file).

**The fault.** Shared has a list of rules, a validator and a rule that every
review answers the list (LA-10). No course runs the validator, so a review can
leave out answers and nobody sees it. That is one reason why the reviews of C
Foundry missed "Lesson 1.4 shows how to read them".

## The gate

The course's required `course` check runs one more step after the build. It
uses the shared checkout that the course already pins:

```sh
python3 -B .work/shared/conformance/validate.py conformance --site <built site>
```

It fails while an answer is missing or stale. A pull request with a red
`course` check cannot be merged, and nothing deploys without that check. No
other gate, label or form is needed.

An unmet rule does not fail the step. `does-not-meet` with a linked issue is
a valid answer. The step fails only when nobody answered.

## Two kinds of answers

Each rule in `rules.json` gets a `scope`:

- **`lesson`**, about 55 rules, such as the clear wording rules. Each lesson
  answers all of them in its own file, `conformance/<lesson>.json`.
- **`course`**, all the others. The course answers them once, in
  `conformance/course.json`.

A course page that is not a lesson, such as the home page, counts as a lesson.

## When an answer goes stale

| What changed | Which answers go stale | How the validator knows |
| --- | --- | --- |
| Shared adds a rule | That rule, in each file it belongs to, when the course moves its pin | The id has no answer |
| Shared rewords a rule | Every answer to that rule, when the course moves its pin | Each answer keeps a digest of the rule's text |
| A lesson's text or program | All answers of that lesson, and no other lesson | The file keeps a digest of what stands in the page's `main` element |
| A script, style or test | The course answers that name the file as evidence | Each such answer lists its files with their digests |

Source links and the runtime version stand outside `main`, so a new runtime
release makes no lesson answer stale. A course that does not move its pin
sees no new rules. The weekly drift issue in shared's plan has to report that.

## How a review hands in its answers

1. A helper writes the lesson's file with every rule that applies, the
   digests, and empty answers. Empty answers fail.
2. A reviewer who did not write the change reads the page and fills in the
   file. An agent's reviewer starts in a fresh context.
3. Each `meets` for a lesson rule quotes words from the page as evidence. The
   validator checks that the page has those words. A rule with nothing to look
   at in the lesson is `not-applicable`, with the reason.
4. The file is committed in the pull request that changes the lesson. The
   check then passes. A review that is only a comment changes nothing.

## Its limits

- The gate shows that each rule was answered for this text. It does not show
  that the answer is right. The quotes make a blind yes harder, not impossible.
- A pull request can remove the step from the workflow. That shows in the
  diff, and shared's weekly check should look for the step in each course.
- A one-word change makes a lesson's 55 answers stale. That is the price. The
  reviewer may keep old answers that the change does not touch, but signs for
  all of them by handing in the file.
- An answer can list too few files as evidence. Only a review finds that.

## Order of work

1. Turn on today's validator in C Foundry with the answers now being written.
   This needs no change in shared.
2. Add `scope`, the digests, the quotes and the helper here, with tests.
3. Split C Foundry's file, then ask the same of the RISC-V course.
