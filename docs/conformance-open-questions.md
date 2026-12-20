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

The offline design says a saved copy includes "every file execution
needs". The [runtime release contract](design/runtime-release-contract.md#its-own-html)
says a course service worker never stores runtime requests.

Open question: how do the two documents divide the work? The owner
decided on this in shared issue #46. Rules OU-2 and RRC-3.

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
and section 5 of the contract ask for them beside each launch control on
every page that starts the runtime. Chapter pages pass today's check
and would fail the contract's.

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
lists working offline as a principle. A course can leave offline out
without failing any rule.

Open question: should an offline copy become a requirement for a
course with a managed environment, once the runtime can save itself?
Rules RP-5 and OU-2.

## 8. Manuals: optional or expected

The header design lists Manuals "when the course supplies tool
references". The course design guide says "A course may add" it. A
course that gives references in the lesson text can read it either way.

Open question: does a course that names tool references in its text
have to offer the Manuals control? Rules HC-4, HC-30 and CDG-43.
