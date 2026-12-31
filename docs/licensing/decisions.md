# Distribution decisions and review triggers

**Only approved versions and channels are in scope.** Follow the
[independent subagent review procedure](../licence-compliance-and-remediation.md#independent-licensing-review)
for each candidate.

## Current owner decision for rc.4 and retained versions

On 2026-12-18 the owner adopted the [joint delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery).
The owner alone maintains releases and handles reports. No deputy or
separate storage backup is required. The owner confirmed monitoring the
reporting mailbox. Retain the temporary integrity tests. See the
[rc.4 offline review](rc4-offline.md) for licensing routes, security
scope and remaining delivery checks.

The [rc.4 prerelease](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4)
offers the self-contained offline bundle and identical complete source.
[Publication verification](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/50303042785)
retrieved both anonymously. The owner separately approved merging and
deploying the [Bash and GCC demo](../../pages/README.md#linux-demo)
after CI and independent review. That demo ran rc.4. It has since
[moved](#linux-demo-on-a-pinned-runtime). Offer the complete source beside Start
on the same site. The historical split-host preference applied to rc.3.

## Runtime releases

On 2026-12-20 the owner made these decisions for runtime releases under
the [runtime release contract](../design/runtime-release-contract.md).
They apply to that design only. The rules for rc.4 and its downstream
courses in this record stay.

**Source on the release only.** A runtime's source is offered as files
on its GitHub release. Each hosted binary has an exact link to every
source file beside it in static HTML, with size and SHA-256 (contract
section 2). Each course page that can start the runtime carries the same
links once, with a link to them beside the control that starts it, as
[Source link placement](#source-link-placement) says (contract section
5). No copy on the same site is required. Source is published and
checked anonymously before any Pages deploy, and checked weekly. A
failed check suspends the binary. These conditions are part of the
decision. If a version's notices page or a source file fails, its binary
comes down. If a course page lacks its block or its link, that course is
fixed, or its launch is turned off, within 24 hours of the gap being
found. At 24 hours an unfixed page has its course's launch turned off
until it is fixed. The runtime's binary stays up for every other course
(contract decisions 38 and 41).

Note added later on 2026-12-20. The owner reworded this condition when
deciding the source link placement. It said before: "Each hosted binary
and each course launch control has an exact link to every source file
beside it". The owner also separated a course page's links from the
runtime's binary.

**Basis.** The owner relied on these two FAQ answers.

FSF FAQ, as read by the owner on 2026-12-20. The GPL-2.0 FAQ
([SourceAndBinaryOnDifferentSites](https://www.gnu.org/licenses/old-licenses/gpl-2.0-faq.html#SourceAndBinaryOnDifferentSites)),
"Can I put the binaries on my Internet server and put the source on a
different Internet site?":

> The GPL says you must offer access to copy the source code “from the same place”; that is, next to the binaries. However, if you make arrangements with another site to keep the necessary source code available, and put a link or cross-reference to the source code next to the binaries, we think that qualifies as “from the same place”.
>
> Note, however, that it is not enough to find some site that happens to have the appropriate source code today, and tell people to look there. Tomorrow that site may have deleted that source code, or simply replaced it with a newer version of the same program. Then you would no longer be complying with the GPL requirements. To make a reasonable effort to comply, you need to make a positive arrangement with the other site, and thus ensure that the source will be available there for as long as you keep the binaries available.

The current GPL FAQ
([SourceAndBinaryOnDifferentSites](https://www.gnu.org/licenses/gpl-faq.html#SourceAndBinaryOnDifferentSites)),
same question:

> Yes. Section 6(d) allows this. However, you must provide clear instructions people can follow to obtain the source, and you must take care to make sure that the source remains available for as long as you distribute the object code.

**No qualified opinion.** The [decisions table](#decisions-required-before-distribution)
asks the owner and a qualified reviewer whether a network route
satisfies every licence, particularly GPLv2 §3. For runtime releases the
owner decided this alone, on the FAQ and the contract's conditions. No
lawyer reviewed it. The FAQ is the FSF's view. It is not a licence term,
and other copyright holders may not share it. The owner may seek a
qualified opinion later. If an opinion disagrees, reopen this decision.
On 2026-12-20 the owner decided when to seek one: before a course is run
by someone else, before a custom domain or any move off
`snowch-labs.github.io`, before the first release that is not a
prerelease, and on any report that disputes the source route. Not
before then.
Note added on 2026-12-27. These four fixed points no longer apply. A report that
disputes the source route still follows the incident procedure.
The contract's position on who distributes the runtime files is also the
project's own. No lawyer reviewed that either. The source route and that
position rest on the same unreviewed reading, so one opinion should
cover both.

**No written offer.** The project makes no written offer under GPLv2
§3(b) or LGPL-2.1 §6(c). The owner declined one, because a GPLv2 §3(b)
offer must stay valid for at least three years for any third party, and
an LGPL-2.1 §6(c) offer for at least three years for the same user. The
route relied on is equivalent access from the same place, under the
final paragraph of GPLv2 §3.

**Retention.** Release source files are never deleted or replaced, also
after the version's binary is no longer served. The only exception is an
incident: see [Release source](#release-source). This is how the
project keeps its releases. Keeping source after a binary is withdrawn
adds no promise or offer beyond what the licences, the rc.1 and rc.2
corrections and the rc.4 operator commitment already require.

**Deploy approval.** In this design, merging a reviewed change to a
runtime's `release/hosted.json` or to a course's `runtime.json` also
approves the matching Pages deploy. Merging the manifest change already
approves a release by the release pipeline in the same way. A deploy of
a runtime's Pages site that only removes hosted versions, for example to
suspend a binary, never waits for approval. No deploy that removes
source, or the rc.4 runtime or base source from shared Pages, is
approved by a merge or exempt. That is a retirement under
[Retiring superseded versions](#retiring-superseded-versions). Any other
Pages deploy still needs the owner's separate approval.

Note added later on 2026-12-20. The owner widened this. Merging a
reviewed change to the protected `main` of a runtime or course
repository approves the Pages deploy of that commit, lesson-only edits
included. The deploy runs from the merged commit on `main` and only
after its checks pass. Two kinds of deploy are still not approved by a
merge: one that removes source, or the rc.4 runtime or base source from
shared Pages, which is a retirement; and one that brings back a
suspended version, which needs the pull request that clears the
suspension and records the incident steps. Removal-only deploys of a
runtime's own hosted versions never wait. This repository's own Pages
site and legacy workflows keep the separate approval until its demo
becomes a consumer under the contract.

Note added on 2026-12-22. The [demo's move](#linux-demo-on-a-pinned-runtime)
makes it a consumer, so from that merge this rule covers this
repository's own Pages site. That merge also deploys, so the owner's yes to
it covers this first deploy too. The site's legacy workflows keep the separate
approval.

**Offline copies.** On 2026-12-20 the owner decided how a learner saves
a runtime for offline use (issue #46). The runtime saves itself through
its own service worker at its version path. A course starts it through
the runtime's frame and never stores runtime files, on its site or in
the learner's browser. The save panel carries the full runtime and
source links (reworded on 2026-12-20 with the
[placement](#source-link-placement); the meaning is unchanged), and
links the runtime's offline
archive, as ordinary downloads. A course's worker saving the runtime is
not used, and a course copying the runtime onto its own
site is rejected. When the page is online and sees that a saved version
was withdrawn for a rights reason, it does not start that copy. Offline,
the copy keeps working until the next online visit. An update moves to
the version the course pins. If the course still pins a withdrawn
version, the page says that no update is available until the course is
updated. A saved version retired only because a newer one exists keeps
running, and the update is offered, not forced. A saved copy of a
version suspended, or retired for another reason that is not rights,
also keeps running. When online, the page warns with the reason, the
reporting link and the update offer, and after a failed source check
with any correction notice (contract decision 20). The runtime's address
is one setting, `runtime_url` in the course's `runtime.json`. The
contract adds,
from the review on #46, that Repair and Update never fetch a retired or
suspended version. See the contract, section 3, "Offline copies". An
automated licensing review compared the options before the decision. An
independent automated licensing review of the amendment found nothing
that needs a design change. Its wording fixes and recommendations were
applied before merge. Recorded for a qualified opinion (contract
section 9, question 6): whether a copy kept in a learner's browser is a
further distribution; if so, whether the source links offered when it
was saved are enough; what the project owes holders of saved copies if
source is removed under the incident exception; and whether the
project's page may refuse to start a copy withdrawn for a rights
reason.

**Keep as you go.** On 2026-12-21 the owner decided that the runtime's
worker keeps each runtime file a start fetches, checked against the
manifest, without asking. Before any other file of a version, it keeps
the version's offline manifest and every notice and licence file, each
checked, and keeps nothing more if one fails. This is the one extra
download keeping makes, about 6.7 MB in 256 files, plus the 185 KB
manifest, for the current version before compression. The owner first
named the notices page, the terms and the licence texts, then chose
every notice and licence file on the licensing recheck's advice,
because the per-package notice files hold most copyright statements.
Any other download for offline use still needs the learner's yes, given after the first
successful build or in settings, and no start or fetch is made only so
that a file can be kept. The save may be split into sets, core first,
and a lesson does not offer an add-on's commands offline until its set
is saved. Source files and the offline archive stay plain links beside
every control that saves, the first offer and each add-on offer
included. A version withdrawn for a rights reason does not start from
kept files either, and the warnings of decision 20 apply to them. This
amends save rule 1 (contract decision 46). It applies from the first
runtime version built for it.

An independent licensing recheck of the amendment on 2026-12-21 found
that keeping is not a new act of conveying: it enables no other party to
receive a copy, and the conditions for the copy are the ones already met
for a saved copy, if the kept copy carries its notices. It found that
splitting the save into sets does not affect equivalent access to the
source, because the place and the source offered there do not change.
Its wording fixes were applied in the same pull request. It is a careful
reading, not legal advice. Recorded with contract section 9, question 6.

**Review.** An independent automated licensing review checked the first
draft of the contract at 31da8de. Its conditions were applied, except the
written offer it recommended as a fallback, which the owner declined, and
its three-year retention period, which the owner replaced with never
deleting release source. It rated release-only source as moderate risk on
the literal "same place" wording for the GPL-2.0-only kernel and the
LGPL-2.1 glibc and TinyCC, and low to moderate only with a written offer.
The owner accepted that risk. A second automated review checked the
revised contract and these amendments at 0c26ede on 2026-12-20 and found
nothing blocking. Its findings were applied in this change. Neither
review is a legal opinion.

## Runtime release answers of 2026-12-20

Later on 2026-12-20 the owner approved answers to the open points of the
[runtime release contract](../design/runtime-release-contract.md), section
9, decisions 20 to 36, and later decisions 39 and 40. These touch
licensing:

- Each release carries three source files: the base, a supplement with
  no course file, and the runtime repository at the release commit. The
  snapshot's component lists all three, and the inventory check will enforce
  it (decisions 25 and 31).
- Every input whose code ends up in a shipped file is in a release source
  file. The releases are the store if an input disappears upstream
  (decision 26). On 2026-12-21 the owner made one exception. GCC's two
  start-up objects, `crtbeginS.o` and `crtendS.o`, are linked into the
  supplement's static TinyCC and session helper. For them the project
  relies on the GCC Runtime Library Exception, version 3.1, and does not
  ship GCC's source. The supplement carries a notice that names the
  exact GCC version, quotes the exception and says where that GCC source
  is published, and the exception's full text. Its build fails if any
  other GCC code is linked in (decision 44).
- TinyCC ships with real headers and its helper library. New licence
  rows cover the headers, `libtcc1.c` with its runtime linking exception
  and the LGPL helper files (decision 21).
- The new notices page replaces the RC.4 `index.html`. The RC.4 pages and
  their notices stay under `notices/rc4/` (decision 22). Hard links
  become full copies, so each notice path holds its text (decision 23).
- Every module used to start the runtime carries the directions comment
  (decision 29).
- The source checks follow any HTTPS redirect and compare the bytes
  (decision 24). A definite failure of a source check suspends the
  binary at once. A failure that stays transient suspends it after 24
  hours of failed checks of that version, one after the other (decision 36,
  amended on 2026-12-23).
- On 2026-12-21 the owner added the Debian snapshot archive,
  `snapshot.debian.org`, to the build tools' host list, as a fallback
  behind `deb.debian.org`. Every Debian input is still checked by its
  pinned SHA-256 (decision 45). This changes only where a build may
  fetch an input. What ships, and its source, do not change.
- GitHub's immutable releases setting is not used, because it would
  block removals the project's rules require. Source retention rests on
  the never-delete rule and the weekly check (decision 33).
- The capture artifact is kept for 90 days with a list of the source
  files beside the snapshot (decision 34). Later on 2026-12-20 the owner
  decided that the same run uploads the supplement source file as an
  artifact, and that the list links it, the rc.4 base source asset and
  the repository archive at the capture commit (decision 39). As built,
  a run on `main` keeps the snapshot 89 days and the supplement source
  90, GitHub's maximum, so the source outlives the snapshot. The list is
  `digest.sources` in the capture report, `capture.json`. The source of a
  guest package newer than the rc.4 base source is kept and listed there too
  (decision 59).
- The capture on `main` is warm while GCC is the default, taken after
  one throwaway GCC build. Its source rows are the same as a normal
  capture's (decision 40). The throwaway build compiles a file from the
  runtime repository, never a course file (decision 43).

The next independent licensing review of the runtime checks each of
these. No review of them has happened yet.

## Simulated GPU for C programs

Decided by the owner on 2026-12-27, for an add-on set of `runtime-linux`: a
simulated GPU, built from the source of `runtime-gpu`, for lessons that write GPU
programs in C++. This allows no release. Each release still needs a review of
its exact files and the owner's yes.

- **GCC's exception, wider than decision 44.** For the add-on the project relies
  on the GCC Runtime Library Exception, version 3.1, for GCC 12's start-up
  objects `crtbeginS.o` and `crtendS.o` and for code from the headers of its C++
  library. For the library with SHA-256
  `29553c95142142440a4ab4e861be008438e49c09ecb6d7d8827a20958fce9c1e` two independent
  automated reviewers found its conditions met. The review of each release checks
  them again. glibc's start-up objects `crti.o` and `crtn.o` are inside too, under
  their own permission to link. The source of both is on the release all the same, in the base
  source, because the C set has the same versions (contract decision 57).
- **Source.** Every release that carries the add-on carries its source files too.
  The add-on's own source, without GCC and glibc, is also served beside it on
  the same site (contract decision 56).
- **Learners' programs.** Two of our files, `gpu.h` and `gpu-direct.o`, go into each
  program that a learner builds. They are under MIT-0, which asks for no
  notice.
- **Words.** The header uses the public words of CUDA C++, such as `cudaMalloc`,
  because the lessons teach them. "CUDA" and "NVIDIA" only describe. They are in no
  name of a product, package, repository or address. The pages that offer the
  add-on must say that the project is independent of NVIDIA.
- **Scope of the reviews.** They read the licences of what is distributed, and
  how the files were written. They are technical evidence, not a legal opinion.

## Source with files taken out

Decided by the owner on 2026-12-23. First use: `runtime-gpu`. `runtime-linux` uses it
for zlib in the simulated GPU (contract decision 60).

> **Source with files taken out**
> - A source archive may leave out files that we may not pass on, or don't want to.
> - The archive lists every file that was taken out, with the reason and a link to the original project.
> - The program we ship builds from the shortened source and gives exactly the same bytes.
> - Every licence that asks for the full source still gets the full source.

## Source link placement

**Decided by the owner on 2026-12-20,** after an independent licensing
review. The review's fixes were applied before the decision. The same reviewer rechecked the fixes at ef8ea2d on 2026-12-20 and found nothing blocking.

**Why.** Under the earlier rule a course with many editors on one page
repeated a sentence and five links after every editor. On 2026-12-20 the
owner asked to "relax this to give the best user experience and still
meet license obligations".

**Decision.** On each course page that can start a runtime or the rc.4
guest:

- The full links appear once, in a "Source and licences" block of
  visible static HTML: runtime name and exact version, notices page,
  each source file with size and SHA-256, release page and reporting
  route. It is never in a panel the learner must open, and it sits
  outside anything a lesson change hides.
- A "Source and licences" link to the block sits beside the control that
  starts the runtime. With the shared header that is Code runner.
  Following it never changes the lesson or route.
- The first-start introduction carries the same links, so they are on
  screen the first time a browser fetches the runtime.
- A modal or full-screen view that can start or use the guest carries
  one short link. A lesson's Build and run needs none. One short link
  there is allowed.
- The save panel keeps its full set. The notices page keeps the links in
  the same row as each binary. Both are unchanged.
- A course page that lacks its block or its link is fixed, or its launch
  is turned off, for that course, within 24 hours of the gap being
  found. A block that the header link does not open, with scripts on,
  counts as a missing link. At 24 hours an unfixed page has its course's launch turned off
  until it is fixed. The runtime's binary does not come down for every
  course. rc.4 course pages have the same per-course scope (contract
  decisions 38, 41 and 42).

This replaces "beside each launch control", also in the condition under
[Runtime releases](#runtime-releases), which is reworded there. The
[contract, section 5](../design/runtime-release-contract.md#its-own-html)
(decisions 37 and 38), the
[rc.4 source rules](source-distribution.md#downstream-rc4-source-access)
and the [header design](../header-and-controls.md#source-and-licences)
carry the wording. The demo decision for rc.4 above ("Offer the complete
source beside Start") concerns the shared demo page, which has one Start
control. It stays as it is.

**Basis.** This is the project's careful reading. It is not legal advice
and no lawyer reviewed it. The licence texts tie the source to the place
the object code is copied from. They say nothing about each button on a
page. GPLv2 section 3: "offering equivalent access to copy the source
code from the same place counts as distribution of the source code".
LGPL-2.1 section 4 says the same, and section 6(d) asks to "offer
equivalent access to copy the above specified materials from the same
place". GPLv3 section 6(d) allows another server "provided you maintain
clear directions next to the object code saying where to find the
Corresponding Source". The FAQ the owner relied on (quoted under
[Runtime releases](#runtime-releases)) accepts "a link or
cross-reference to the source code next to the binaries".

The runtime's files are served from the runtime site, and its notices
page lists the source in the same row as each binary. That page is
unchanged. On the course page, the header link is a cross-reference
beside the control that starts the runtime. It leads to exact links on
the same page, one step away and reachable by keyboard before any boot.
The first-start introduction shows them at the first download.

**The FAQ, read again.** On 2026-12-20 at about 23:11 UTC the GPLv2 FAQ
and the current GPL FAQ were fetched from `www.gnu.org`. Both quotations
under [Runtime releases](#runtime-releases) match the entry
SourceAndBinaryOnDifferentSites word for word. Each had dropped its
final full stop, which is now restored. Three more entries bear on this
decision:

- GPLv2 FAQ, AnonFTPAndSendSources: "You can make the sources and
  binaries available on different machines, provided they are equally
  easy to get to, and provided that you have information next to the
  binaries saying where to find the sources."
- Current FAQ, AnonFTPAndSendSources: "No matter what you do, the source
  should be just as easy to access as the object code, though."
- Both FAQs, HowCanIMakeSureEachDownloadGetsSource: "As long as you make
  the source and binaries available so that the users can see what's
  available and take what they want, you have done what is required of
  you."

None of them asks for a link at each control. The first two set an ease
test. The block meets it only because it is one step away, on the same
page and never in a closed panel. The rule keeps those conditions for
that reason. The phrase "next to the binaries" appears again. On a long
page, the header link may be scrolled out of view when a learner uses a
Build and run far below it. The review judged the page to be the place,
so the link in the header and the block on the same page meet "next
to". The FAQ wording does not settle that point either way. The recheck
read the FAQ directly and kept that view. A header that stays in view,
or a link in the lesson's status line while the runtime downloads, is
optional margin, not a requirement.

**Margin kept.** The exact links stay on every page in static HTML, not
only on the notices page. The header link is visible at every width.
Nothing is hidden in a closed panel. The rc.4 same-site copy stays.

**Independent licensing review, 2026-12-20.** A fresh automated review
checked the proposal at a535438. Verdict: fix first. It found that one
block and one header link per page meet the licence texts, that a
lesson's Build and run needs no link of its own, and that showing the
first-start links once per browser is enough. It asked for these fixes
before merge: the new rules carry interim wording until approved;
following the header link never changes the course's route; a
full-screen view carries a short link; the block sits outside anything
a lesson change hides. They were applied at 7a30d73, before the owner's
decision. The interim wording was removed when the owner decided. The
same reviewer rechecked the fixes at ef8ea2d on 2026-12-20 and found
nothing blocking. The review is not a legal opinion.
It could not read the FAQ, which was unreachable from its environment.
The FAQ was read afterwards, as above.

**Amended on 2026-12-21.** From decision 47 the block is one line,
closed by default, and the header link opens it
([collapsed source block](#collapsed-source-block)). Once its recheck
is done, this replaces "It is never in a panel the learner must open"
in the decision, "and never in a closed panel" in the basis, and
"Nothing is hidden in a closed panel" under margin kept. The ease test
is then met because the exact links are on the same page and one step
from the control that starts the runtime, as before: the header link
moves to the block and opens it. The rest of this decision stands.

**Amended on 2026-12-22.** The first-start introduction carries the same
links in one line, closed by default. See the amendment under
[collapsed source block](#collapsed-source-block).

**Amended again on 2026-12-22: the link beside Run.** The owner decided that
the "Source and licences" link leaves the header and stands beside the main
Run (or Build and run) button, at every width. This replaces "With the shared
header that is Code runner" and "A lesson's Build and run needs none" in the
decision. Where this section or the next one says "header link", read "the
link beside Run". The basis does not change: a cross-reference stands beside
the control that starts the runtime, and the exact links are one step away on
the same page. The point about a header link that is scrolled out of view
falls away, because the link is now where the learner presses Run.

The automated licensing review of the same day found the idea safe on these
conditions. It is not a legal opinion.

1. The link is plain static HTML with the text "Source and licences", in the
   same row or group as the button, and shows whenever the button shows. In a
   lesson in steps it moves with the button.
2. It opens the block and moves to it, and never changes the lesson, even
   while a program runs.
3. With several Run buttons, it is at the main one only.
4. The Code runner panel keeps its text link beside Start. This serves home
   pages without a Run button.
5. The closed line at the end of every page, the first-start introduction,
   Settings, the save offers and the full-screen views keep their links.
6. A page that starts Linux without a button shows the link without one.
7. A browser test checks the link at phone widths.

A course keeps its header link until the release that adds the new one, so no
page is without both. The [contract, section 5](../design/runtime-release-contract.md#its-own-html)
(decision 37, as amended) carries the wording.

An automated licensing look at the wording and at the built demo page followed
on 2026-12-22 ([record](https://github.com/snowch-labs/course-and-lab-shared/pull/71#issuecomment-7974659148)).
It found all seven conditions met. It also advised one more link: a page with
a separate button that only starts the runtime has the link near that button
too. The licences do not ask for it, because the exact links are one step away on the
same page. But that button starts the download, and it may come long before
the Run button. The rule and the demo page have it.

## Collapsed source block

**Decided by the owner on 2026-12-21. Needs licensing recheck** before
it applies. Until then the block stays open, as in
[source link placement](#source-link-placement).

**Why.** With one lesson per page, the full block with its SHA-256
values takes a large share of a short page. The owner asked whether it
could be hidden without breaking the licences.

**Decision.**

- The "Source and licences" block on a course page becomes one line,
  closed by default: a `details` element whose `summary` reads "Source
  and licences".
- The line stays visible on every page that can start or save the
  runtime. It opens without scripts, by keyboard and by screen reader.
  The header link and each full-screen view's short link open it, by a
  small script where the browser does not. It also opens when printed,
  and when another link leads into it, where the browser or a small
  script can do so.
- The content inside stays complete, in the page's static HTML, and
  stays in the offline copy.
- "Use trusted code only" and "Keep secrets out of the guest" move out
  of the block, beside the lesson's Build and run, in the same course
  release that collapses the block. A page whose block is still open
  may keep them in it. Changed on 2026-12-22, see the note below.
- The header link, the first-start introduction, the full-screen views'
  short link and the save panel's full set do not change. Following
  the header link opens the block.
- The `details` wraps the block from outside, so an element that a
  course build fills inside it, and any check of that element, does not
  change.
- The course release that collapses the block is approved only once
  the course's check refuses the warnings inside any `details`, and
  refuses a block inside another closed panel.

**Note, 2026-12-22: the warnings.** The owner changed where the two
warnings appear, because text that repeats on every page is not read. They
are safety notes, not licence terms. They now show in the first-start
introduction, in plain sight, and as static text at the start of the
block's content on every page that can start the runtime. They no longer
sit beside Build and run. The course's check requires them there instead
of refusing them inside a `details`. The runtime's notices page keeps
them. The automated licensing review of 2026-12-22 found it enough, on four
conditions (contract, question 9).

**Note, 2026-12-22: the save panel.** The owner decided that the panel that
saves the runtime keeps its full set behind one closed line, "Source and
licences", directly under the save button. Before, the set was open there.
All of it stays in the page while the line is closed. This changes "the save
panel's full set" above only in how it is shown. The automated review
of the same day found that no licence requires the list to be open, and named
what must stay in plain sight (contract, question 10). Later that day the
owner put the add-ons behind a closed line of their own, below it. An add-on's
size and source link stand beside its button, inside that line.

**Note, 2026-12-24: the runtime's version in the save panel.** The owner
decided that the runtime's name and exact version are the first line inside
"Source and licences", and no longer stand in plain sight above it. A learner
cannot do anything with them, and inside the line they stand next to the source
files that they belong to. What else must stay in plain sight stays.

The [contract, section 5](../design/runtime-release-contract.md#its-own-html)
(decision 47), the [header design](../header-and-controls.md#source-and-licences)
and the [rc.4 source rules](source-distribution.md#downstream-rc4-source-access)
carry the wording. It reaches learners with the next course release
after the recheck.

**Basis.** This is the project's careful reading. It is not legal advice
and no lawyer reviewed it. GPLv3 section 6(d) asks for "clear
directions next to the object code". GPLv2 section 3 and LGPL-2.1
sections 4 and 6(d) accept equivalent access to the source from the
same place. The header link stays beside the control that starts the
runtime. The summary line names the source on every such page. With
scripts on, which the runtime needs to start, the header link moves to
the block and opens it, so the full links are one step from that
control, as before. The first-start introduction still shows them in
full at the first download. The open
block on every page, and the size and SHA-256 beside each link, were
the project's own rules, not licence terms.

This changes one condition of the earlier basis. [Source link
placement](#source-link-placement) says the block meets the FAQ's ease
test "only because it is one step away, on the same page and never in a
closed panel". There, the closed panel is a condition, not only margin.
A closed block is still on the same page. The runtime needs scripts to
start, and with scripts on the header link moves to the block and opens
it. So the exact links are one step from the control that starts the
runtime, as before. Without scripts no runtime is fetched; the summary
line still opens the block by one more activation. The project relies
on the first case, not the second.

**For the recheck.**

1. Is a closed disclosure, whose visible line reads "Source and
   licences" and opens to the full links, "clear directions next to the
   object code"? Is it still equivalent access from the same place?
2. Does it meet the notice duties for the course's own MIT and Apache
   notices, which today sit visibly after the block? The rule does not
   move them. May they move inside the block?
3. Does anything in earlier decisions need the open block? The basis of
   [source link placement](#source-link-placement), quoted above, is
   the one place found.

**Licensing recheck, 2026-12-21.** A fresh automated review checked the
proposal. Verdict: fix first. It found that a closed block meets the
licence texts on one condition: the header link opens the block
whenever scripts run. The course's own MIT and Apache notices may stay
outside the block or move inside, if the links stay plain static links
and the files they point to stay served and in the offline copy. Source
link placement's basis named the closed panel as a condition, so it is
amended above. The review asked for three wording fixes: this amendment
and basis, one strength for opening the block everywhere, and decision
38's scope. All three were applied in the same pull request. It found
decision 48 safe. The review is not a legal opinion.

**Amended on 2026-12-22.** The owner decided that the links in the
first-start introduction become one line too, closed by default. That
dialog says in three sentences that code runs on the learner's device. Its
eleven source links took most of a tablet's screen.

- The line is a `details` element whose `summary` reads "Source and
  licences". The summary is in the dialog without opening anything. With
  large text the reader may need to scroll to it. It is never hidden and
  never inside another closed panel. It opens without scripts, by keyboard
  and by screen reader. The owner agreed to this wording on 2026-12-22, on
  the licensing reviewer's advice. It replaces "always visible in the
  dialog". Someone who uses large text needs the runner's status first,
  and the header link does not change.
- Every link of the page's block stays in the page while the line is
  closed, with the same addresses. A link to a file reads as a plain label
  with the file name after it.
- This replaces "The first-start introduction still shows them in full at
  the first download" in the basis above, and "The first-start introduction
  shows them at the first download" under
  [source link placement](#source-link-placement). At the first download
  the dialog now names the source and is one step from the links. The
  header link beside the control that starts the runtime, and the block on
  the same page, do not change.
- The licensing review of 2026-12-22 found it enough for the licences
  ([record](review-history.md)). It is not a legal opinion.

## Source links in v0.1.0-rc.10

v0.1.0-rc.10 was published on 2026-12-21. Each of its pages has a
"Source and licences" section with the RC.4 source files, their sizes
and SHA-256. It also links this release's course source, its source
supplement and its release page. Those three links show no size or
SHA-256. A chapter page shows them only once the home lesson has loaded
in the same window. The home lesson is the only page that can start
this release's guest. This falls short of the
[placement rule](#source-link-placement), which asks for the links on
every page, with sizes and SHA-256.

On 2026-12-21 the owner accepted this for RC.10 only. The release page
lists both release files with their SHA-256. The independent recheck
read the gap as short of the project's own wording, not a licence
breach. The rule itself does not change. See the
[history](review-history.md#2026-12-21--owner-decision-on-the-rc10-source-links).

The fix is in C Foundry `c1f8d4e`, which v0.1.0-rc.11 pairs. When the
course deploys a release from that revision, it writes the three links,
with sizes and SHA-256, into every lesson page on its site, as static
HTML. The offline bundle's own pages are built before the release files
exist and do not change. There the three links still show only on the
home lesson, after its release check, and without sizes or SHA-256.
Closing that gap needs a change to the shared release build. The RC.10
acceptance does not cover it.

## Offline bundle pages in v0.1.0-rc.11

On v0.1.0-rc.11's offline bundle pages, the release's three source links
show only on the home lesson, after its release check, and without sizes
or SHA-256. On 2026-12-21 the owner accepted this for RC.11 only. The
bundle carries the complete paired source as `source.tar`, the same
bytes as the standalone source file. The course's deployment checks that
the two match, and `OFFLINE.md` tells the reader to extract it. The
independent recheck read the gap as short of the project's own wording,
not a licence breach. The rule itself does not change. The fix is
tracked: the offline pages will point at the bundle's own source files.
See the
[history](review-history.md#2026-12-21--owner-decision-on-the-rc11-offline-bundle-pages).

## Offline bundle pages in v0.1.0-rc.12

v0.1.0-rc.12 pairs C Foundry `8adcfda`, which has one page per lesson.
The offline bundle holds 16 pages, built in the same way as in RC.11.
On them the release's three source links show only once the home lesson
has run its release check: on the home lesson, and on pages opened from
it in the same window. A page loaded on its own, or read without
scripts, does not show them. They show no size or SHA-256. The
supplement link resolves once `source.tar` is extracted into `web/`, as
`OFFLINE.md` describes. A local browser check of the course pages found this at `8adcfda`. It found the
same at `c1f8d4e`, RC.11's pages, whose text above names only the home
lesson.

On 2026-12-21 the owner accepted this for RC.12 only. The reason is the
same as for RC.11. The bundle carries the complete paired source as
`source.tar`, the same bytes as the standalone source file. The
course's deployment checks that the two match, and `OFFLINE.md` tells
the reader to extract it. The gap is short of the project's own
wording, not a licence breach. The rule itself does not change. The fix
is the next piece of work after RC.12, before the course moves to a new
runtime: the offline pages will point at the bundle's own source files.
See the
[history](review-history.md#2026-12-21--offline-bundle-pages-in-v010-rc12).

## Release source

On 2026-12-20 the owner decided that never deleting source covers every
published release, in this repository and in each runtime repository,
not only runtime releases. So this repository and each runtime
repository stay public and are never made private, deleted or
transferred. On 2026-12-30 the owner extended both to each course
repository that holds a [course source release](#course-source-releases).

On 2026-12-20 the owner added one exception. A published release's
source file may be removed only on the owner's recorded decision in an
incident, under "Contain" in the
[incident procedure](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check).
Examples are a secret, or material the project may not distribute. A
corrected, separately named source file is published beside it. The
binary is suspended if it no longer corresponds. Nothing else removes a
release source file.

## Releases by the release pipeline

On 2026-12-19 the owner made the merge of a reviewed pull request to
`main` the only approval for a release by the
[release pipeline](../../platform/release/README.md). See the
[history](review-history.md#2026-12-19--release-on-merge). The pipeline
published v0.1.0-rc.7, v0.1.0-rc.8 and v0.1.0-rc.9 this way on
2026-12-20, and v0.1.0-rc.10, v0.1.0-rc.11 and v0.1.0-rc.12 on
2026-12-21. rc.12 was the latest on 2026-12-21.

The [decisions table](#decisions-required-before-distribution) asks for
a reviewed digest before distribution. For these releases nobody sees
the exact bytes before they are public, so no digest is reviewed in
advance. The licensing review and the independent review check the
manifest, the notes and the pinned course build in the pull request
before the merge. The pipeline then attests both files before publishing
them. The attestation binds the digests of both files to a run of
`release.yml` on `main` at a named commit. The release notes repeat them
and give the web inventory's digest, which is not attested separately.
Release notes can be edited later, so the attestation is the record to
rely on. It does not show that anyone reviewed those bytes, or that they
are complete or meet the licences. A manifest may pin digests under
`expect`. None of rc.7 to rc.12 did.

## Course source releases

On 2026-12-30 the owner made these decisions for a course's source
release: the source of the binaries a course serves itself, published as
a release of the course's own repository by
[course-source-release.yml](../../.github/workflows/course-source-release.yml).
See [Course source releases](../../platform/source-release/README.md#course-source-releases).
They do not change the rules for runtime releases. A course that pins a
runtime still checks that runtime's source as the
[contract](../design/runtime-release-contract.md#what-the-course-checks)
says.

**Never deleted.** A published course source release is never deleted,
and its files are never replaced. Its source stays available for as long
as any binary built from it is served. After that, the rule under
[Retiring superseded versions](#retiring-superseded-versions) applies:
the source stays on its release, and so does any source that a binary
still served depends on. The only exception is the one under
[Release source](#release-source).

**Merge is the approval.** Merging a reviewed pull request to the
course's `main` is the only approval. The workflow publishes after the
merge, with no environment approvals, workflow inputs or hand-copied
values, as for [releases by the release pipeline](#releases-by-the-release-pipeline).
Unlike those releases, the course's inventory pins every file by size
and SHA-256, so review sees each digest before the merge.

**Checking the public download.** Before anything deploys, one run
downloads every file without signing in and checks its size and SHA-256.
Until a run has done so, every run on `main` tries again. Each later
deploy checks the release's file listing and digests through the GitHub
API, and the course's weekly workflow downloads every file without
signing in. A full download on every deploy is not required. This
differs from runtime releases, whose source is checked anonymously
before any Pages deploy.

## Retiring superseded versions

On 2026-12-20 the owner decided to host the current versions only. The
project cannot host every version it builds. A runtime under the
[runtime release contract](../design/runtime-release-contract.md) hosts
at most two versions at once. This replaces the instruction to preserve
superseded versions in the
[delivery policy](../licence-compliance-and-remediation.md#source-and-binary-delivery).
It also replaces PR #36, which is closed without merging. That pull
request would have withdrawn a retired version's bundle and source
together. That part is not adopted.

When a version is retired, its binary comes down first: any hosted copy
and the offline bundle. Its source files stay on its release. They are
never deleted or replaced. Two kinds of other source also stay:

- Source that a served binary depends on. The rc.4 base source on shared
  Pages stays while any served runtime depends on it. The rc.6, rc.7 and
  rc.8 guests are built on it, and until 2026-12-22 the C Foundry site
  linked to it as the base source. On 2026-12-20 the owner decided that
  this copy may come down later, only by the owner's recorded retirement
  decision, after no served binary depends on it. The source file on the
  rc.4 release then stays as the source for earlier recipients. It is
  never deleted.
- The rc.1 and rc.2 source-only corrections. They answer for binaries
  that were withdrawn without their source.

rc.8 supersedes rc.4, rc.6 and rc.7. There is no rc.5 release. The first
retirements are [below](#retirement-of-rc6-to-rc12). On
retirement the offline bundle comes down with any hosted copy, as the
owner confirmed on 2026-12-20. The source stays.
Before rc.4 is retired:

- rc.8 or a later release must be live on the C Foundry site and pass
  its hosted check.
- No deployed page may still load the rc.4 runtime on shared Pages.
- An independent licensing review must check the retirement.

Record each retirement here with the tag, the date and what was checked
first.

### The offline archive of runtime-linux v0.2.0-rc.1

On 2026-12-23 the owner made an exception for one version of
`runtime-linux`, `runtime-linux-v0.2.0-rc.1`. By the rule above its offline
archive would come down together with its hosted copy. For this version the
archive may stay longer.

- **What stays for a time:** `runtime-linux-v0.2.0-rc.1-offline.tar` on its
  release page, 1,110,272,000 bytes, SHA-256
  `3b02911da7f8a287733f2f6c4b8c77929fb674fe59f5724ca135772c91d39e3d`.
- **From when:** from the day when the hosted copy comes down. That happens
  when v0.2.0-rc.3 takes its place on the runtime's site.
- **Until when:** until C Foundry works on v0.2.0-rc.3. The last day is
  2027-01-20, also if C Foundry does not work on it by then. The owner then
  removes the archive.
- **Why:** the runtime's site is built from the archives. While this one is
  there, a reviewed pull request can host v0.2.0-rc.1 again if v0.2.0-rc.2
  turns out to be bad. Without it, that is impossible. For the same reason
  v0.2.0-rc.1 must be off the site before its archive is removed.
- **What stays for good:** every source file on that release, as for every
  retired version. The weekly check goes on checking them. So the source
  stays beside the archive.
- **What does not change:** after a definite failure the archive still comes
  down, whatever the day (contract, section 2). For a version that is not
  hosted the check only opens an issue, and the owner removes the archive
  under the incident procedure. The same holds when a passing fault leaves
  required source unavailable: nothing comes down by itself. The rule stays as it is for every other version.

The retirement gets its own record here once the archive is gone, with the
date and what was checked first.

### Linux demo on a pinned runtime

On 2026-12-22 the owner decided to move the demo on shared Pages off
the rc.4 runtime, so that rc.4's hosting there, and the weekly check of its
served source, can end. The demo becomes a consumer under the
[contract](../design/runtime-release-contract.md) with its own
[runtime.json](../../runtime.json).

**Two steps.** A merge to `main` deploys this site within minutes, with
no further approval. So the move and the removal are separate changes:

1. The demo starts `runtime-linux-v0.2.0-rc.2` from that runtime's own
   Pages site. The rc.4 runtime, notices and source stay on this site,
   linked from the demo page and from
   [Licences and source access](../site-licensing.md). Nothing is removed.
2. A later change removes the rc.4 runtime and base source from this
   site. It is a retirement and needs the conditions below.

**Which version.** The pin is runtime-linux v0.2.0-rc.2, the latest
published. The C Foundry course pins v0.2.0-rc.1. On a slow connection
rc.1 gives up its fast start after 15 seconds and downloads more, while rc.2 goes
on for as long as data arrives. rc.2 also keeps its files on the device,
which the shared shell shows and can remove. The demo is a low-risk first
place to use rc.2. The cost: runtime-linux hosts two versions at most, so
while the demo and the course pin different ones, a third cannot be hosted.

The demo moves to v0.2.0-rc.3, the version that C Foundry pins, by the merge
of the change that adds this paragraph. Then v0.2.0-rc.2 has no known page
that uses it, and can make room for v0.2.0-rc.4. v0.2.0-rc.4 is a security
update, so the demo moves on to it once it is published. The demo then moves to
v0.2.0-rc.5, the first version with the simulated GPU add-on, by the merge of the
change that adds this sentence. A second page of the demo,
`linux/gpu-check.html`, tries that add-on on a reader's own phone, tablet or
computer. It is not a lesson, and no lesson says yet that the add-on works on a
phone.

**If a deploy is urgent.** Each deploy waits for the check of the pinned
runtime. If the runtime's source or site is down, that check also blocks a
deploy that turns the demo off. The owner then unpublishes the site, as in
the [incident procedure](../licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check).

**Before step 2.** rc.4 is not retired, and its conditions are those in
[Retiring superseded versions](#retiring-superseded-versions) and in the
[operator commitment](source-distribution.md#operator-commitment-and-evidence):

| Condition | State on 2026-12-22 |
| --- | --- |
| rc.8 or later is live on the C Foundry site and passes its hosted check | The course is live on runtime-linux v0.2.0-rc.1. Recheck on the day. |
| No deployed page loads the rc.4 runtime on shared Pages | Not met until step 1 is deployed and checked live. |
| No served binary depends on the shared base source copy | Not met. The rc.4 runtime on this site depends on it, so both come down in one deploy. Confirm the live C Foundry site no longer links to it. |
| An independent licensing review checks the retirement | Not done. |
| The owner's recorded retirement decision | Not recorded. The merge of step 2 alone does not approve it. |

The files on the shared `v0.1.0-rc.4` release, its tag, notes and
attestations stay in both steps. `runtime-linux` builds from the files.
Until step 2 is deployed, the weekly check of the served rc.4 source is
still required, and no workflow runs it.

### Retirement of rc.6 to rc.12

**Status: done on 2026-12-22. The owner removed all seven offline bundles.**
These are shared releases, `v0.1.0-rc.N`. The owner decided on
2026-12-21 that rc.6, rc.7, rc.8 and rc.12 would come down once the C Foundry
course works on `runtime-linux`, with no waiting period
([contract decision 50](../design/runtime-release-contract.md#decided)).
The course went live on `runtime-linux-v0.2.0-rc.1` on 2026-12-22. The
owner confirmed it on a tablet and a phone that day, knowing that the
retirement removes the way back to the old site.

The hosted copies were files on GitHub releases. This repository's Pages
site serves only the rc.4 runtime. The C Foundry site stopped serving
rc.12 when the switched course replaced it.

These seven offline bundles came down, 7,679,610,880 bytes in all. The
owner added rc.9, rc.10 and rc.11 on 2026-12-22. The file was
`c-foundry-offline.tar` on each release:

| Release | Bytes | SHA-256 | Removed on |
| --- | --- | --- | --- |
| `v0.1.0-rc.6` | 1,096,796,160 | `8f81afd21f98acd9362fb1757c295f6ba5ca00f5aa047a59e8f8d2976f559eb6` | 2026-12-22 |
| `v0.1.0-rc.7` | 1,096,826,880 | `608aed428bdddeb25cdb97ae2c9f0d492e3241b5e034033a4d6e5e0775609a1d` | 2026-12-22 |
| `v0.1.0-rc.8` | 1,096,826,880 | `494e935b50befd4eac43e4a1a8cb1e68c80d863b8e1f2cfd90626d41b9212cd0` | 2026-12-22 |
| `v0.1.0-rc.9` | 1,097,041,920 | `31ca086be74a3c8440e5481bc712f21777e3638f28602939b269d4d070e7718c` | 2026-12-22 |
| `v0.1.0-rc.10` | 1,097,328,640 | `3d25993b07856f1f9917b4ed84e36ec27c66af64e081a7748c3683f553424935` | 2026-12-22 |
| `v0.1.0-rc.11` | 1,097,318,400 | `230919ec26482a9ad74a997a33d763ab230556267002a70cb6baf3bb604e8904` | 2026-12-22 |
| `v0.1.0-rc.12` | 1,097,472,000 | `5c55a0d9f9f564dd61da48c1850ed4d89bf35285d9349b9e639520c3e83e1553` | 2026-12-22 |

These stay:

- `c-foundry-source.tar` on each of the seven releases, under the rule
  above. `runtime-linux` also downloads the rc.7 one, by size and
  SHA-256, whenever it builds its base.
- Everything on `v0.1.0-rc.4`, and the rc.4 runtime and base source on
  shared Pages. `runtime-linux` builds from the release files. The
  demo on shared Pages ran that runtime when this was decided. It has since
  [moved](#linux-demo-on-a-pinned-runtime).
- The rc.1 and rc.2 source-only corrections.
- The tags, release pages, notes, digests and attestations.

The owner decided two points on 2026-12-22:

- **Source.** The bundles come down and the release source stays. The
  plan of 2026-12-21 said "binaries and source together", and contract
  decision 50 has been corrected. The rule above says source is never
  deleted, and `AGENTS.md` allows one exception, an incident. The review
  of PR #36, which would have removed both together, returned a hold for
  several reasons. It found that the licence texts themselves do not
  require keeping a version once its binaries are withdrawn everywhere.
  It also found that a later request for source could then not be met.
- **rc.9, rc.10 and rc.11.** The plan of 2026-12-21 did not name them.
  They were superseded too, so their bundles came down in the same step
  and their source stays.

The design spike
[C Foundry #17](https://github.com/snowch-labs/c-foundry/pull/17), closed
without merging on 2026-12-22, also downloaded the rc.9 bundle. Its
checks would fail if someone ran them again. No workflow on a main branch
downloaded rc.9, rc.10 or rc.11.

**What remains owed now that the bundles are down.** The project makes no
written offer ([above](#runtime-releases)). Its own records leave three
duties: keep the release source, which is a practice and adds no promise
beyond the licences; keep the rc.1 and rc.2 corrections; and keep the
rc.4 operator commitment in
[source-distribution.md](source-distribution.md#operator-commitment-and-evidence).
The rc.4 source also answers for binaries still served. rc.4 is not
retired. Its served source must still be checked every week
([rc.4 delivery](rc4-offline.md)). On 2026-12-22 no workflow ran that
check, so it is still to be set up. The reporting route stays open to
earlier recipients. The published notes of rc.6 and rc.7 invite people to
"request source", with no time limit. While the source files stay
public, the project can meet such a request. Whether such an invitation
binds the project is a question the review of PR #36 left for qualified
advice. This restates the project's records. It is not a legal opinion.

Checked before the removal:

- C Foundry's `main` could no longer deploy a shared release.
- An independent licensing review had checked this retirement. One did on
  2026-12-22 ([review history](review-history.md)). It recommended
  adding rc.9, rc.10 and rc.11. A recheck the same day read the text that
  adds them and found it safe to proceed. Both were automated and are not
  a legal opinion.
- At 10:57 UTC on 2026-12-22 each release's `c-foundry-source.tar`
  downloaded anonymously, with the SHA-256 in its release notes.

The owner used a script. For each release it checked the source first,
removed the bundle only if it had the expected size, added the retired
line and then checked the links. The line is at the top of each
release's notes: it is retired, the bundle link no longer works and the
source stays. This is how a release is marked retired.

Checked after the removal, at 11:15 UTC on 2026-12-22, without signing
in for the links:

- Each bundle link answers 404.
- Each source link answers with the right size. GitHub lists the same
  SHA-256 for each file as before:

| Release | `c-foundry-source.tar`, bytes | SHA-256 |
| --- | --- | --- |
| `v0.1.0-rc.6` | 792,360,960 | `136db836e44d3725e116380ac67da343e31785755ff3428015a96a10e7d8d54f` |
| `v0.1.0-rc.7` | 792,381,440 | `ba7d605f73ba21cbc1ecf434a991b4da5f57c241178b1fbaf9741b18e8f660c0` |
| `v0.1.0-rc.8` | 792,381,440 | `2767425303c3f1ab08cd90fb9e96ce84110dac8212b2dd333b589b9ad4b16a18` |
| `v0.1.0-rc.9` | 792,504,320 | `e3a1519c4f31d6a33f22c20cfad85c4779d950d9340f9394d1afc7164db407ed` |
| `v0.1.0-rc.10` | 792,657,920 | `f72b95269b06024c825dede1affcde1dd7a375c7a300240332e0589aec9a71a6` |
| `v0.1.0-rc.11` | 792,657,920 | `4d49279d719599417261a0597040ab0f5eef54966353a7cf94f0e4aaf4819096` |
| `v0.1.0-rc.12` | 792,739,840 | `d9baa3a7a55fdad6102e274399b0991803640bd7668b11d0a0b82f381e13bdff` |

- Each release lists only `c-foundry-source.tar`.
- Each release's notes begin with the retired line.
- The two rc.4 release files are still there, with the same sizes and
  SHA-256.

## Downstream delivery of unchanged rc.4

A downstream lab may propose the [shared source arrangement](source-distribution.md#downstream-rc4-source-access)
for an unchanged runtime. The course and the complete source must be on
the same public site under one responsible operator. The source can be
served from the shared project path on that site. Also provide a direct
versioned GitHub Release download. A course can omit its duplicate archive
only after independent review of that exact arrangement. Record the
downstream inventory and both URLs in the course PR.

This option leaves the shared demo and self-contained release unchanged.
It grants no blanket clearance for linking to a separate host alone.
A different origin, operator, version, binary or licensing arrangement
requires a new assessment. Keep a course-local copy if eligibility is
uncertain. Approval of a change to this policy is separate from approval
to distribute any particular build.

Note added on 2026-12-20. This section still applies to unchanged rc.4.
Runtime releases under the [runtime release contract](../design/runtime-release-contract.md)
offer source as files on the runtime's release, linked beside each
binary, with no copy on the same site. For runtime releases under the
contract, the contract, its licensing reviews and the owner's decision of
2026-12-20 are the new assessment this section asks for. They clear the
route, not any build. Each runtime release still needs its own CI and
independent licensing review, and they assess no other version or
arrangement. See [Runtime releases](#runtime-releases).

## NVIDIA organisations

The NVIDIA text rule of the
[licence checklist](../licensing-checklist.md) (LC-28) counts files in
repositories of github.com/NVIDIA and of any other GitHub organisation
listed here. The owner adds an organisation with the date and a link to the
decision. None is listed.

## Owner decisions for rc.3

| Approved scope | What this means |
|---|---|
| Engineering direction | Continue with the BusyBox-free v64 base and optional C development layer, verified on-demand loading and mandatory licensing and reproducibility checks. |
| Hosting preference | Plan for GitHub Pages to serve the runtime and local notices with direct, versioned links to corresponding source on GitHub Releases. Review equivalent access under GPLv2 §3 and test the actual delivery route before deployment. |
| Original retention policy | Superseded by the current owner decision above. The [history](review-history.md#owner-decisions-for-rc3) preserves the original decision. |

## Engineering choices

| Choice | Status and rationale | Reconsider when |
|---|---|---|
| Fresh base and optional C layer | Implemented on main in [PR #12](https://github.com/snowch-labs/course-and-lab-shared/pull/12). Removed BusyBox and static tini from the final guest, avoiding those historical static combinations. Keep pinned build inputs and test both profiles. | A dependency, binary, link mode, compiler, feature or disk changes |
| GitHub Pages runtime with source only on GitHub Releases | Historical rc.3 proposal. See the [current downstream conditions](#downstream-delivery-of-unchanged-rc4) for rc.4. From 2026-12-20 this is the route for [runtime releases](#runtime-releases). | Reassess equivalent access and continued availability for each new channel. |
| Sibling site and source directories | Implemented privately. Preserves a fallback with adjacent source access. The full set exceeds one Pages site. | A split host fails review or delivery checks. Stage and verify all sources before moving binary traffic. |
| Cloudflare R2 or another object store | Deferred. Can accommodate a shared hostname and configurable CORS but adds infrastructure, access policy and recovery work. | Capacity, caching, origin requirements or review justify the operational cost |
| Manual pages credited from Debian's whole copyright file | Chosen by the owner on 2026-12-30 for load-balancing-lab#56, instead of leaving out nfs-utils' exports(5) and nfs(5). When Debian's copyright file for a page's package is not machine-readable and is the record of who holds the copyright (as for pages that name no one), the [manual-set tool](../../platform/manuals/README.md) shows that file whole and verbatim in the page's notice (`copyright.debian_file`), says that its holders are the package's and not the page's alone, and notes it in `LICENCES.md`; the check requires both. It never writes a name itself. A file with no copyright line for the package itself (the FSF's line of a licence text and the Debian packaging's do not count), or a page that nothing credits, still stops the build. See the [2026-12-30 review entry](review-history.md#2026-12-30--manual-sets-pages-whose-debian-copyright-file-is-not-machine-readable). | The independent review or a qualified reviewer finds the package-wide file is not enough for a page, or Debian makes the package's file machine-readable (then use its stanza) |
| Offline bundle | Built and checked privately. Contains complete source once and the runtime. At about 1.07 GB it is unsuitable for a single Pages site. | Any runtime, source, notice or build recipe changes |

## Decisions required before distribution

| Responsible party | Open question | Evidence to record |
|---|---|---|
| Owner and qualified reviewer | If a historical issue affects this distribution, what permissions or remedies are needed? | Exact files, historical linkage and exception analysis, affected channels, published corrections and any applicable notices |
| Independent licensing subagent | Are actual linked components, notices, documentation, advertising statements and exceptions covered for each proposed profile? | File-specific assessment against the [obligations register](../../platform/distribution/rc3/obligations.json), including GCC eligibility and library replacement rights |
| Owner and qualified reviewer | Does the proposed network route satisfy every applicable licence, particularly GPLv2 §3? | Reviewed URLs, screens, licence route, access terms and fallback decision |
| Owner as sole maintainer | Is delivery reliable and supported? | Security review, monitored reporting route, anonymous checks, versioned inventories and embedded source comparison |
| Owner | May these precise materials be distributed? | Reviewed digest, CI run, approved destinations and explicit, separately recorded publication and deployment decisions |

Notes added on 2026-12-20. For runtime releases the owner answered the
third question alone, without a qualified reviewer. See
[Runtime releases](#runtime-releases). For releases by the release
pipeline, merging the reviewed change is the decision in the last row.
The digests are established as described under
[Releases by the release pipeline](#releases-by-the-release-pipeline).
For runtime releases, merging a reviewed change to the protected `main`
of a runtime or course repository also approves the Pages deploy of that
commit, with the limits under [Runtime releases](#runtime-releases).

Keep the affected distribution on hold if a decision remains unresolved.
Reopen the relevant entries on a new report, upstream terms change, mirror
move, source outage or new downstream use. Record the old and new
assessment and the reason for the change in the [history](review-history.md).

## Historical source-only decision

The source-only corrections are available on the original
[rc.1](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.1)
and [rc.2](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.2)
tags. Keep those downloads available. The earlier [single-tag workflow](../../platform/source-release/decision.json)
remains held. Do not dispatch it for these corrections. Keep historical
rights questions on record for any affected distribution review.

## rc.3 GitHub Releases proposal

Both [stage decisions](../../platform/binary-release/decision.json) are
held. The proposed sources and offline prereleases require separate
approvals. The original private assembly remains ineligible.
Independent review of the separate delivery archives, resolution
of the issues above, security assessment, source retrieval checks
and fresh review of the actual materials remain necessary. Public source
access must be verified before binary delivery. Pages deployment remains
a separate decision.
