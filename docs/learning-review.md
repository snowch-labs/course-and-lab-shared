# Learning review worksheet

**Example finding.** After editing a greeting, the terminal still said “Done”.
A reader could mistake the last build for the edited program. Label the
old output and ask the reader to predict what the executable will print
before rebuilding. The screen state is an observation. The predicted
confusion needs testing with a learner.

Copy one record per finding.

```text
Task and evidence
Observed result
Possible consequence
Change to try
Retest and outcome
```

Use this worksheet with the [shared quality guide](course-design-guide.md).
Copy the tables into the course audit. For a lesson, include the path into
it and the first task that depends on it. For a course, cover every section.
Start the report with the most important thing a learner could get wrong.

## 1. Define success before inspecting the interface

Record the resource, build, route, audience, prerequisites, devices and
available evidence. Complete these sentences in terms a learner could use.

- By the end I can **do** ___ under ___ conditions. Success looks like ___.
- I can **explain or predict** ___ because ___.
- A week later I should still remember ___ and be able to look up ___.
- When ___ changes in a real situation, I can adapt by ___.

List the smallest set of ideas needed for those outcomes. For each one,
name the task that fails without it. A difficult prediction or diagnosis
can be the point of the lesson. Preserve that effort. Distinguish it from
remembering a hidden setting, finding the next instruction or decoding a
term that the explanation itself introduced.

## 2. Walk the resource as a beginner

Start at the normal entry point with fresh state. Before reading ahead,
write down what you think the goal is, what you would do next and what
you expect to happen. Try a plausible wrong answer, recover, leave and
return. Try the next task without the worked solution.

| Step and visible cue | Prediction and action | Observed result | What must I decide, remember or find? | Necessary challenge or avoidable cost? |
| --- | --- | --- | --- | --- |
| | | | | |

Inspect the same path from four perspectives. Use one finding for an issue
even when several perspectives explain it.

- **First-time learner.** Can I tell what matters, why I should care and
  when I have succeeded? Where does my confidence exceed what I can explain?
- **Instructional designer.** Does each objective have a prerequisite,
  demonstration, practice opportunity and independent assessment? Is help
  withdrawn before the learner must transfer the skill?
- **Cognitive psychologist.** What must be held in mind together? Which
  analogy or omission encourages a false rule? Where could a learner
  retrieve a prior idea after a gap instead of rereading the answer?
- **UX specialist.** Trace attention between instructions, controls and
  results. Check visual competition, unfamiliar interactions, navigation,
  focus, keyboard and touch access, small screens and error recovery.
  Follow the [rendered review checks](course-design-guide.md#review-and-verification).

For each lesson, list the sentences that fail
[Every sentence earns its place](course-design-guide.md#teach-specialist-concepts-and-tools-at-the-point-of-need),
in the way its last point says.

A reviewer predicting confusion is making a hypothesis. Label it separately
from a learner's observed behaviour or words.

## 3. Score the evidence

Give each row a rating, a precise reference and a short reason. Use **0**
for a demonstrated barrier or error, **1** for partial support or dependence
on unplanned help, **2** for meeting the stated criterion, and **unknown**
when the evidence cannot decide it. Mark an inapplicable row with a reason.
Identify the evidence as inspection, execution or learner observation.
Keep the rows separate. A strong interface cannot compensate for a false
claim, and runnable code alone cannot establish understanding.

| Dimension | Evidence to seek | Rating, reference and limits |
| --- | --- | --- |
| Technical accuracy | Verify claims, examples, edge cases and simulation limits against real behaviour or authoritative documentation. | |
| Objectives and sequence | Each prerequisite appears before use. Learners can name the task and why it matters. | |
| Mental model | Learners explain the mechanism, predict a contrasting case and identify where an analogy breaks. | |
| Learner effort | Count avoidable decisions, lookups and context switches. Flag repeated material, unexplained terms and premature detail. | |
| Interaction and access | Learners can find the next action, reach the result, interpret feedback and recover with their input method. | |
| Assessment and feedback | The task distinguishes reasoning from copying. Feedback addresses a specific misconception and enables another attempt. | |
| Engagement and confidence | Learners make meaningful choices and compare confidence with actual performance. | |
| Retention | After a delay learners reconstruct the key idea without the worked example. | |
| Practical competence and transfer | Learners complete a changed task independently and justify the evidence they used. | |

For every explanation that is accurate but easy to misread, record the true
claim, the mistaken inference and a counterexample that separates them.

## 4. Decide what to change

Use one row per section, including sections worth keeping. Choose **keep**,
**simplify**, **remove**, **defer**, **make optional** or **teach differently**.
Name the essential challenge that must survive the edit.

| Section and objective | Evidence and learner consequence | Decision and concrete edit | What stays challenging? | How to check |
| --- | --- | --- | --- | --- |
| | | | | |

Propose a shorter route through the minimum concepts. Show what moves out,
where optional depth rejoins the route, and how the final task still tests
every objective. Compare the number of required steps and decisions before
and after. Include a rewritten explanation and a replacement assessment
for the highest-impact problem.

Rank findings by consequence and reach. Address incorrect models, blocked
access and invalid assessments first, then recurring friction, then polish.
Give each recommendation an evidence reference, confidence level and
observable success criterion. Record uncertainties for learner testing.

### Worked example of a review finding

A networking lesson reports “The server replied to ping.” That can be true
while a beginner concludes the website works. The missing distinction is
between reaching a host and receiving a response from a particular service.

**Revised explanation.** “Ping received an echo reply from this address.
What evidence would show that the web service also answers? Try a web
request and compare the two results.”

**Replacement task.** Give learners an echo reply and a refused web
connection. Ask which conclusion each result supports, what remains unknown
and what they would check next. Accept a reasoned test that distinguishes
possible causes. If they conclude the service is healthy, ask which result
contains an HTTP response. Later, reverse the evidence with a working web
request and unanswered pings. Ask whether the same reasoning still applies.

Keep the prediction, the conflicting evidence and the diagnosis on the
core path. Offer packet formats after the learner can explain the result.

## 5. Validate with real learners

1. Recruit people with the stated prerequisites, including users of relevant
   access methods. Record prior experience and obtain consent for observation.
2. Give comparable beginners the original or revised path with the same
   goal. Avoid teaching the solution during observation. Record first actions,
   detours, requests for help, misconceptions, recovery and completion.
3. Ask for a prediction and confidence estimate before a changed task.
   Score independent completion and the explanation separately using a
   rubric agreed in advance. Record any prompts given.
4. After about a week, ask for unaided recall, then give a fresh realistic
   problem with the normal tools and references. Check whether learners
   can select a method, interpret evidence and explain its limits.
5. Report participant counts, missing follow-ups and counterexamples.
   Set the success threshold before testing. Prefer a shorter path only
   when it reduces avoidable effort while preserving accuracy, access,
   delayed recall and independent performance. Use a small pilot to find
   problems and state what remains uncertain.
