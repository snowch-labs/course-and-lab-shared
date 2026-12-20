# Open questions in the course guidance

An audit of C Foundry on 2026-12-20 checked every shared guidance
document, not only the teaching rules. It found eight places where the
documents disagree or assume something a course may not have. They are
recorded here for the owner. Except where a note says so, nothing here
changes a rule. A migration can cite either side of an open question, so
a review should name the question when it relies on one side.

The audit is in C Foundry issue #10. The rule ids are in
[`conformance/rules.json`](../conformance/rules.json).

## 1. Reuse across lessons assumes hash routing

The [shared environment design](shared-environment-design.md#why-the-environment-survives-a-lesson-change)
says the environment survives a lesson change only because the source
course is hash-routed. The [offline design](offline-update-design.md#what-the-learner-is-promised)
says "Hash navigation reuses the same document". The
[header design](header-and-controls.md) and the shell close panels on "a
lesson change", and Manuals follows the hash route. A course with one
page per chapter gets none of this for free.

Open question: must a course with more than one page use soft routing
or fast restore, or is a cold start on each page acceptable? Rules
CDG-37, SE-3, SE-8 and SE-28.

## 2. Cold starts: share or accept

The [course design guide](course-design-guide.md#execution-backend-portability)
says "share it across lessons in the reading window". The shared
environment design lists "Accept cold starts. Simple, and correct" as an
option for a course with one page per lesson.

Open question: is "accept cold starts" a permitted choice, or only a
description of the cost? Rules CDG-37 and SE-8.

## 3. Offline copy and the runtime release contract

The offline design said a saved copy includes "every file execution
needs". The [runtime release contract](design/runtime-release-contract.md#its-own-html)
says a course service worker never stores runtime requests.

Resolved by the owner's decisions of 2026-12-20 on shared issue #46.
The runtime saves itself through its own service worker, and a course
starts it through the runtime's frame. The course's worker still never
stores runtime files. The [contract](design/runtime-release-contract.md#offline-copies)
and the [offline design](offline-update-design.md) now say so. Rules
OU-2, RRC-3 and RRC-6.

## 4. Two files named release.json

The shell's offline build writes `release.json` (schema 1, a file list)
at the course root ([offline design](offline-update-design.md#release-contract)).
C Foundry's deploy adds its own `release.json` that names the release
tag. Rule 12 of the [release pipeline](../platform/release/README.md#contract-with-c-foundry)
forbids a course row with that name.

Open question: which file keeps the name, and what is the other one
called? Rules OU-3 and REL-12.

## 5. Where source links and warnings must appear

Rule 5 of the release pipeline checks only `site/index.html`. The
[source rules](licensing/source-distribution.md#downstream-rc4-source-access)
and section 5 of the contract ask for them on every page that starts the
runtime. Chapter pages pass today's check and would fail the contract's.

Where on the page: a change proposed on 2026-12-20 puts the full links
once per page in a "Source and licences" block, with a link to it beside
the control that starts the runtime and the same links in the first-start
introduction. It awaits the owner's approval and an independent licensing
review ([decisions](licensing/decisions.md#source-link-placement)).

Open question: should the pipeline's check cover every page with a
launch control now, before the move to a pinned runtime? Rules SD-1,
RRC-2 and REL-5.

## 6. Run time limit

The shared environment design and the shell use 90 seconds including
startup, taken from a worker course. A Linux guest that boots on the
first Run needs longer. Nothing says how long.

Open question: should the guidance set a limit, or a rule for choosing
one, for a machine backend? Rules SE-16 and HC-24.

## 7. Offline is optional, but the platform aims for it

The header design and the runtime profiles offer offline controls only
for a complete, verified copy. The [platform design brief](platform-design-brief.md)
lists working offline as a principle. A course could leave offline out
without failing any rule.

Partly resolved. On 2026-12-20 the owner decided on #46 that a course
must offer offline support, and that a lessons-only copy with honest
text is only an interim state. The [offline design](offline-update-design.md)
now says so (rule OU-8). Still open: whether the course design guide
and the runtime profiles should say it too, and by when a course must
offer a complete copy. Rules RP-5, OU-2 and OU-8.

## 8. Manuals: optional or expected

The header design lists Manuals "when the course supplies tool
references". The course design guide says "A course may add" it. A
course that gives references in the lesson text can read it either way.

Open question: does a course that names tool references in its text
have to offer the Manuals control? Rules HC-4, HC-30 and CDG-43.
