# Open questions in the course guidance

An audit of C Foundry on 2026-12-20 checked every shared guidance
document, not only the teaching rules. It found eight places where the
documents disagree or assume something a course may not have. They are
recorded here for the owner. Questions 9 to 11 came later, from a
licensing review. Except where a note says so, nothing here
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

Resolved on 2026-12-20. The owner decided that a Linux guest keeps
running between pages, with one document and soft routing. A course with
more than one page must have the environment ready within 3 seconds and
the first build done within 5 seconds after a page change. Fast restore
or a cold start counts only if it meets both. The owner may relax this
later if TinyCC becomes the default. The
[shared environment design](shared-environment-design.md#why-the-environment-survives-a-lesson-change)
now says so (rules SE-8 and SE-29). CDG-37, SE-3 and SE-28 are unchanged.

Extended on 2026-12-22. The owner decided that a course whose runtime
starts fast on a phone may start a fresh machine on each lesson page. The
[exception](shared-environment-design.md#exception-a-runtime-that-starts-fast-on-a-phone)
gives the limits (rule SE-31). Every other runtime keeps the rule above.

## 2. Cold starts: share or accept

The [course design guide](course-design-guide.md#execution-backend-portability)
says "share it across lessons in the reading window". The shared
environment design lists "Accept cold starts. Simple, and correct" as an
option for a course with one page per lesson.

Resolved on 2026-12-20 by the same decision. A cold start is allowed
only if it meets the targets, so a Linux guest cannot use it. Rules
SE-8 and SE-29. The exception of 2026-12-22 in question 1 covers a
runtime that starts fast on a phone, not a Linux guest on v64.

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

Resolved on 2026-12-20. The shell's file keeps `release.json`. C
Foundry's deploy marker becomes `deployment.json` when it adopts the
shell's offline build, and release rule 12 then forbids that name
instead. The [release pipeline](../platform/release/README.md#contract-with-c-foundry)
records this. Rules OU-3 and REL-12.

## 5. Where source links and warnings must appear

Rule 5 of the release pipeline checks only `site/index.html`. The
[source rules](licensing/source-distribution.md#downstream-rc4-source-access)
and section 5 of the contract ask for them on every page that starts the
runtime. Chapter pages pass today's check and would fail the contract's.

Where on the page: the owner decided on 2026-12-20 to put the full
links once per page in a "Source and licences" block, with a link to it
beside the control that starts the runtime, the same links in the
first-start introduction, and one short link in a full-screen view that
can start the runtime
([decisions](licensing/decisions.md#source-link-placement)). On
2026-12-21 the owner decided that the block becomes one line, closed by
default, once a licensing recheck is done
([collapsed source block](licensing/decisions.md#collapsed-source-block)).

Resolved on 2026-12-20. The pipeline's check will cover every page with
a launch control, in a change made after the RC.10 release so that RC.10
is not delayed. Until then rule 5 checks only `site/index.html`. Where
the links sit on each page is the proposal above. Rules SD-1, RRC-2 and
REL-5.

## 6. Run time limit

The shared environment design and the shell use 90 seconds including
startup, taken from a worker course. A Linux guest that boots on the
first Run needs longer. Nothing says how long.

Resolved on 2026-12-20. A machine backend has three limits: startup at
least 2 minutes and at least ten times the slowest measured start to
first build, a build 120 seconds, and a program run set per lesson, 30
seconds by default. A worker keeps 90 seconds. The
[shared environment design](shared-environment-design.md#stop-errors-and-timeouts)
now says so (rule SE-30). Rules SE-16 and HC-24.

## 7. Offline is optional, but the platform aims for it

The header design and the runtime profiles offer offline controls only
for a complete, verified copy. The [platform design brief](platform-design-brief.md)
lists working offline as a principle. A course could leave offline out
without failing any rule.

Partly resolved. On 2026-12-20 the owner decided on #46 that a course
must offer offline support, and that a lessons-only copy with honest
text is only an interim state. The [offline design](offline-update-design.md)
now says so (rule OU-8).

Resolved on 2026-12-20. The course design guide and the runtime profiles
now say it too. A complete copy is required from the course's first
release that pins a runtime able to save itself. Rules CDG-61, RP-5,
OU-2 and OU-8.

## 8. Manuals: optional or expected

The header design lists Manuals "when the course supplies tool
references". The course design guide says "A course may add" it. A
course that gives references in the lesson text can read it either way.

Resolved on 2026-12-20. No. The Manuals control is optional. A lesson
must still name its tool references in its text (CDG-43). HC-4 and HC-30
apply only to a course that offers the control. Rules HC-4, HC-30 and
CDG-43.

## 9. A course page's source links and the runtime's binary

Added on 2026-12-20 from the independent licensing review of the
proposed [source link placement](licensing/decisions.md#source-link-placement).
Under the runtime releases decision, the course-page source links are a
condition, and if one stops holding the runtime's binary comes down. So
one course's markup mistake obliges taking the runtime down for every
course.

Resolved on 2026-12-20. The owner decided as the review suggested. A
course page that lacks its block or link is fixed, or its launch is
turned off, for that course. The runtime's binary comes down only if its
notices page or a source file fails. The
[contract](design/runtime-release-contract.md#its-own-html) records it as
decision 38 (rule RRC-12). Rules SD-1, RRC-2, RRC-10 and RRC-12.

## 10. Source beside the capture artifact

Added on 2026-12-20 from the same review. The snapshot capture is kept
as a workflow artifact for up to 90 days, and any signed-in GitHub user
can download it, weeks before the release. The supplement source file may
not be public until the release, so a list of source files beside the
artifact does not give access to it.

Resolved on 2026-12-20. The owner decided as the review suggested. The
capture run uploads the supplement source file as an artifact of the
same run, kept at least as long, and the capture artifact links it,
the rc.4 base source asset and the repository archive at the capture
commit. This concerns the runtime, not a course rule. The
[contract](design/runtime-release-contract.md#snapshot) records it as
decision 39. As built, a capture run on `main` keeps the snapshot 89
days and the supplement source 90, GitHub's maximum. The list is
`digest.sources` in the capture report, `capture.json`.

## 11. Fixing a course page that lacks its source links

Added on 2026-12-20 from the licensing recheck of the source link
placement. Under decision 38 of the
[contract](design/runtime-release-contract.md#its-own-html), a course
page that lacks its source block or link is fixed, or its launch is
turned off, for that course. Nothing says how soon. The rc.4
[source rules](licensing/source-distribution.md#downstream-rc4-source-access)
still say to stop affected distribution immediately, and do not say
whether that means only the course's launch.

Resolved on 2026-12-20. The owner adopted both suggestions. A course
page is fixed, or its launch turned off, within 24 hours of the gap
being found. At 24 hours an unfixed page has its course's launch turned
off until it is fixed. rc.4 course pages have the same per-course scope.
The [contract](design/runtime-release-contract.md#its-own-html) records
these as decisions 41 and 42 (rules RRC-12 and SD-4).
