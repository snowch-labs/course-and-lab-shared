# Lab acceptance

**Example decision.** A clean starter run passes. Nobody has attempted the
changed lesson independently. Mark starter CI as passed, leave learner
validation pending and keep the lesson in draft. Use the
[worked finding](learning-review.md) to plan the next test.

Use one [review record](../templates/minimal-lab/REVIEW.md) per candidate.
Identify the commit, shared revision, profile, browsers and reviewer. Mark each
item pass, fail, pending or inapplicable with a reason and evidence.

| Gate | Evidence |
| --- | --- |
| Starter CI | Tracked source screening, exact served tree and MIT notice, rejection tests and real HTTP browser run covering wrong and right answers, keyboard submission, narrow layout, saved edits, reset and storage failure |
| Lesson tests | Replace example assertions with expected results for each objective. Test every advertised runtime and recovery path from the [profile](runtime-profiles.md) |
| [Humanisation review](course-design-guide.md#humanisation-review) | List the prose AI wrote or substantially rewrote. Record what you changed or verified with the `humanizer` skill and editorial checks. Explain any manual fallback or exclusions. |
| Teaching review | Follow the [quality guide](course-design-guide.md) and [worksheet](learning-review.md). Separate technical accuracy from understanding. Record what to keep, simplify, defer or reteach in each section |
| Learner validation | Observe a beginner without coaching. Record first independent success, wrong turns and misconceptions. Ask for an explanation and a new task without hints, then repeat after a delay. Set success criteria before testing and retest failures |
| Accessibility and UX | Walk the full lesson by keyboard and screen reader. Check focus, status announcements, contrast in both themes, zoom, touch, recovery and clarity of the next step |
| Distribution | Complete [licence review](licensing-checklist.md), verify links from the deployment path, source availability and rollback. Identify the owner for maintenance |

The starter automates the first row only. Add project-specific tests to required
CI. Treat missing applicable evidence as pending. Report gaps explicitly and
obtain human review before declaring readiness. A passing PR run grants no
publication permission.

Every review of a course or a migration follows the
[conformance review brief](conformance-review-brief.md). It answers each
applicable rule in the [rule list](../conformance/README.md) in the
course's `CONFORMANCE.json`, not only the rules of one document.
