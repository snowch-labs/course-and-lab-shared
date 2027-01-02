# Licence review before import and distribution

For a missing source, suspected violation or failed check, follow the
[licence compliance and remediation policy](licence-compliance-and-remediation.md).

**Every licensing rule has a check, or says why it needs a person.** Each list
item, table row and bold-led paragraph of this checklist, of the
[compliance and remediation policy](licence-compliance-and-remediation.md) and of
[Offering corresponding source](licensing/source-distribution.md) has an entry in
[conformance/rules.json](../conformance/rules.json). Obligations still written as
plain paragraphs are tracked in shared issue 135, so write a new licensing
obligation as a list item or a bold-led paragraph. A rule is automated only when,
for every course its `applies_when` selects, a check runs in CI that the course
cannot skip and that fails when the rule is broken. Such a rule names the script
of that check and a test that proves it. Any other rule is checked by a person,
with a reason: the gap and the issue that closes it, or, where a machine cannot
check it, such as a judgement on whether a licence is unclear, why not and the
human step that covers it. `conformance/check.py` fails on a rule with neither,
and on such an item that has no entry.

- Inspect names and intended sources first. Exclude secrets, private history,
  generated binaries and unverified CUDA interfaces. Resolve unknown rights
  before copying. Public availability alone grants no redistribution permission.
- **NVIDIA text.** Text from NVIDIA's documentation, or text that matches it,
  ships only where NVIDIA publishes the same words under an open licence. A
  run of words counts as published so only when it is found word for word in a
  documentation file of a repository in NVIDIA's own GitHub organisation
  (github.com/NVIDIA, or another organisation the owner has recorded under
  [NVIDIA organisations](licensing/decisions.md#nvidia-organisations)), at a
  full commit recorded with the file's path and SHA-256, and that file's own
  licence header, or the repository's LICENSE where the file has none, names
  NVIDIA as a copyright holder and gives BSD-2-Clause, BSD-3-Clause, MIT,
  Apache-2.0 or CC-BY-4.0. Another licence needs the owner's recorded
  approval. A file that carries other terms never counts, even in a repository
  whose LICENSE is open: an NVIDIA licence or agreement, a `LicenseRef-`
  licence, or NVIDIA's proprietary notice. Only documentation counts: rst and
  Markdown pages, and the docstrings and comments of other files, such as
  Python files, Cython `.pyx` files and stub `.pyi` files. That includes open
  copies of the CUDA interface, such as numba-cuda's Python
  `cudadrv/enums.py`. These never count: the code of any file other than an
  rst or Markdown page; headers (`.h`, `.hpp`, `.cuh`, and Cython `.pxd`
  files); C, C++ and CUDA source files; generated files; and binaries.
  Comments in headers and in C, C++ and CUDA source files never count either.
  This says only where a run may be found; the rules that exclude such files
  from a course are unchanged. The text of a licence listed above, or of one
  the owner has approved, is not NVIDIA text where it ships whole and
  unchanged, apart from its copyright lines, as the licence or notice of
  something the course or runtime release ships. This covers no other text in
  the same file, and no NVIDIA licence, agreement or proprietary notice. The
  copy still carries NVIDIA's copyright line and licence text. The copy may
  come from another project, such as Numba.
  Each run of 6 or more words in the copy that matches NVIDIA's documentation
  must be found so, or have the owner's decision. The owner records the
  decision in a snowch-labs issue or pull request. It names the copy by its
  project and version, and gives the SHA-256 of each file that holds a run,
  as the copy's source archive holds it. It also names each run's length,
  file and line, and the reason. One decision may cover several runs,
  provided it names each run's length, file and line. The decision covers
  those files in every course and runtime release that ships them unchanged:
  it ships each file, or builds what it ships from it, from exactly those
  bytes, and its build changes no docstring or comment in it. A build that
  does is another file. The decision does not carry over to another version
  of the copy: another version of the project, or a file with another
  SHA-256. A new version is decided again. A run of 6 or more words that is
  not found needs that decision, however short it is.
  In a copy from a project outside snowch-labs, two kinds of run need no
  covering file and no decision. A number or letter list is a run in which
  every word is a number or has one or two characters, or which uses no more
  than two different words. An unbroken string is a run that, as it stands in
  the copy, holds no space, tab, line break or slash, and in which no hyphen
  joins two words of three or more letters. Shared's
  `conformance/nvidia_text_shape.py` sorts the runs, and reads words, spaces,
  slashes and hyphens as its notes say. The licence review gives the number of
  runs of each kind in each file, with the SHA-256 of the file as it ships and
  the version of the tool that sorted them, in place of each run's line and
  its covering file or decision. Every other run, every run in the course's or
  the runtime's own files, and every run in text that a snowch-labs build or
  patch adds to a copy, is found or decided as above. So a run with a space in
  it that is not such a list, as in prose, a message or a docstring, stays as
  strict as before. This is a deliberate exception to the rule, which the
  owner approved on 2027-01-02. A change to how the tool sorts runs is a
  change to this rule. For every other run, the licence review records its
  length, the NVIDIA page it matches, and the file that holds it or the
  owner's decision. The copy carries NVIDIA's copyright line and licence text
  from that file as well as its own project's notice.
  NVIDIA's documentation sites and PDFs stay linked only, even where an open
  file holds the same words, and lesson text stays in the course's own words.
  This is the owner's policy, not a legal judgement; an unresolved rights
  question still goes to the owner for qualified advice.
- **NVIDIA text in a runtime release.** The NVIDIA text rule above binds each
  runtime release tagged on or after 2027-01-02 (UTC), as well as each
  course. Earlier releases are not held by this item. runtime-gpu
  v0.1.0-rc.6 to rc.8 follow the owner's interim decision in runtime-gpu
  issue #25.
  The runtime repository keeps one record for each release, in the file
  `release/nvidia-text/<version>.json`, where `<version>` is the version
  that `release/manifest.json` gives, such as `v0.1.0-rc.9`, at the commit
  the release's tag points at.
  The record covers the files of the runtime that a learner's browser
  receives or that the offline archive holds, apart from the source
  archives that the release offers as the source of what it ships.
  The record lists each copy in those files that holds text matching
  NVIDIA's documentation, by its project and version, and the SHA-256 of
  each file that holds a run, as the copy's source archive holds it. It
  names any change the build makes to such a file. For each run of 6 or more
  words it gives the length, file and line, and the NVIDIA page it matches.
  It also gives the covering file, by repository, full commit, path, SHA-256
  and licence, or a link to the owner's decision. It never quotes the run.
  For number or letter lists and unbroken strings in a copy from a project
  outside snowch-labs, it gives instead the number of each kind in each
  file, with the SHA-256 of the file as it ships and the sorting tool's
  version, as the NVIDIA text rule allows.
  An entry for a file whose SHA-256, and the change the build makes to it,
  are unchanged may be copied from an earlier release's record. A release
  with no such text says so in its record. The record is complete before the
  release pull request merges, and the release's independent licensing
  review checks it. Until then the release is on hold. A record found
  incomplete after the tag is a failed check: the release is handled under
  the incident procedure, and a new release carries a complete record.
  A course that pins a runtime release answers the NVIDIA text rule for the
  runtime's text by citing that release's record at the pinned commit. It
  does not measure the runtime's text again. It still measures the text it
  ships itself. For a release tagged earlier, the course answers for the
  runtime's text as before, at its pin move.
- Inventory code, text, diagrams, fonts, icons, fixtures, tools, transitive
  dependencies, patches and generated outputs. For each record origin URL or
  authorship, exact revision, digest, copyright, licence text, modifications,
  scope (build, test or shipped) and obligations. Check compatibility for
  the intended use. Preserve required notices and attribution.
- Review staged diffs and the actual served tree. The starter allows only
  inventoried UTF-8 files under site with the original MIT notice. After
  rights review compare `sha256sum site/*` for the flat example with
  SITE.sha256. Change only reviewed entries in sorted path order. Include
  nested and hidden files if added. A new licence or binary requires an
  appropriate inventory and independent checks before expanding the policy.
- For rc.4 on Pages start with [Pages assembly and verification](../pages/README.md)
  and the [distribution notice](../platform/distribution/NOTICE.md).
  The [rc.2 obligations](../platform/distribution/rc2/NOTICE.md) apply to historical review. Verify source,
  build instructions, notices, checksums and applicable acknowledgements on
  the actual host. Keep corresponding source accessible for the required
  period, including after upgrades. Document retention and responsibility.
- Does a source archive have files taken out? Check the four points of
  [Source with files taken out](licensing/decisions.md#source-with-files-taken-out).
- For release candidates and corrections, follow the
  [independent review procedure](licence-compliance-and-remediation.md#independent-licensing-review).
- Run the [shared licence check](../platform/licence-check/README.md) in CI on
  every pull request and every push to `main`, and make the deploy wait for it.
  Call shared's `course-licence-check.yml`, pinned to a full commit on shared's
  `main`. It fails on everything its README lists under
  ["What fails"](../platform/licence-check/README.md#what-fails). Among
  them: a served file is not in the course's inventory with its licence and
  origin; a file lacks the pinned source its licence asks for; a page outside
  a manual set, or a bundle, lacks its notices or the reporting route; a
  manual set fails the shared manual-set tool's check; or `CONFORMANCE.json`
  does not validate. It also fails when a file the inventory gives origin
  `course` or `generated` holds licence or copyright wording its entry and the
  course's holders do not cover, or 20 or more words in a row of others' work
  that the course ships. A licence text or notice fails unless it is plain
  text or a notice page without active content. What the check cannot find is
  listed in its README and in shared issue #164, and stays with the licence
  review above. A pass is technical evidence, not a legal opinion: the reviews
  in this checklist still happen.
- Record reviewer, scope, decision and evidence in the PR. Any missing rights,
  incompatible terms, unverified inputs or unavailable required sources block
  distribution. Escalate uncertainty to the owner for qualified review.

**Example record.** For the starter’s site/app.mjs, record the shared
commit, Christopher Snow’s MIT notice in site/LICENSE, the matching
SITE.sha256 entry and the result of comparing the served file. Leave the
record pending until the comparison passes and the notice is present.

A digest detects changed bytes. It cannot establish authorship or licence
compatibility. Review changes to inventories, test dependencies and the checks
themselves independently. Re-run [acceptance](lab-acceptance.md) after changes.

## Reference material shipped with a course

These rules apply when a course ships other people's reference material with its
pages: manual pages, a project's manual, kernel documentation or a standard. Network
Lab's manual set (`manuals/` in network-lab, reviewed on 2026-12-27) is a worked
example. A Manuals control that only links to a reference online ships nothing, and
these rules do not apply to it.

- **The document's own licence governs.** Read it in the document's source first,
  and record the package's licence file beside it. The two can differ: in Debian 12,
  nft(8) is CC BY-SA 4.0 and the Linux man-pages project licenses page by page.
  Where they differ, follow the document.
- **Every shipped page shows its notice.** At the end of each page: the copyright
  and author lines from the source (or the whole original header, where the licence
  asks for it) or from its package's Debian copyright file (one stanza's lines, the
  stanza `pages.json` names, when the file is machine-readable; otherwise the whole
  file, verbatim, marked as the package's), the licence linked to its full text, the package and exact version,
  a link to the unmodified source, and a dated note of what the course changed, with
  who changed it.
- **Keep the text.** Convert the format, add anchors and links, but do not shorten,
  reword or drop any part, including the authors, copyright and see-also sections.
  If the converter cannot keep something, list it in the page's note of changes. A
  build check should fail when the visible text changes.
- **The source travels with the course.** Commit the unmodified source of every
  shipped page, in the form the package installs it and, where it is generated, the
  upstream file it is made from. Link to it from the page. Do not rely on an archive
  keeping old versions online.
- **Ship every licence text.** Keep the full text of each licence used, each
  package's copyright file, and a list of every page with its licence. Put any
  advertising acknowledgement a licence asks for in that list.
- **When the licence is unclear, leave the page out.** List it with the reason. Do
  not guess, and do not ship it while the question is open.
- **GFDL material ships only with the owner's approval.** The GNU Free
  Documentation Licence has rules the shared tool does not keep: invariant
  sections, cover texts and the history section. A page under it ships only
  when the owner has approved that page. Record the approval in the course's
  `pages.json`, as the page's `licence.gfdl_approved`, with who approved it
  (`by`), the date (`date`) and where the course keeps those rules for it
  (`kept`). The [manual-set tool](../platform/manuals/README.md) enforces this
  on every build. It stops on a page under `GFDL-*`, or whose source names the
  licence, that has no such record, and its check fails on a built set with
  such a page.
- **Check it on every build.** A course check fails when a page lacks its notice,
  its licence text, its committed source or its line in the list.
- **Build it with the shared tool.** A course that ships reference material
  builds its set with shared's [manual-set tool](../platform/manuals/README.md)
  and runs the tool's check in CI, so that every rule here is checked the same
  way in every course.

Different kinds of reference carry different terms:

| Reference | Usual licence | What it adds |
| --- | --- | --- |
| Linux tool manual pages | GPL, BSD or MIT, varying by package | Nothing beyond the rules above |
| Linux man-pages project (sections 2, 3, 5, 7) | A per-page licence, such as VERBATIM_ONE_PARA | Include the header verbatim, and add the author and date of a nontrivial change |
| GNU manuals | GNU Free Documentation Licence | Only with the owner's recorded approval (see the GFDL rule above). Then ship the licence, keep the invariant sections, cover texts and title-page rules, and list the changes as the licence asks |
| Linux kernel documentation | GPL-2.0 (read the SPDX header) | Nothing beyond the rules above |
| Python's documentation | PSF-2.0 | Each page's notice shows CPython's whole licence text, its `LICENSE` file, and the PSF copyright line. The shared manual-set check fails on a page whose notice lacks the text, verbatim, or the copyright line |
| Protocol standards (RFCs) | IETF Trust Legal Provisions | Ship them whole and unchanged; quote, do not adapt. Code in them is under a BSD licence |
| Other projects' manuals, such as BIRD's | The project's own licence | Read each one |
| Vendor manuals, such as NVIDIA's | Usually no redistribution | Link to them only, and write any summary in the course's own words. The one exception is NVIDIA text that the NVIDIA text rule above allows; NVIDIA's documentation sites and PDFs stay linked only |

A shared manual reader, if one is built, must keep these rules for every course
that uses it.
Shared's [manual-set tool](../platform/manuals/README.md) builds a set from a
course's list of pages and pinned inputs: Debian manual pages, chapters of project
manuals and source files. Its check fails on a missing notice, licence text,
committed source or list entry, and on a source page whose code differs from its
pinned file. It can draw a document's diagrams at build time with pinned tools, of
which nothing ships, and format its citations with its own code; its check fails when
a drawing tool's text reaches a diagram, or a tool that drew one is not listed with
its licence.
The shell's reader (`manual-reader.mjs` in
[platform/shell](../platform/shell/README.md#a-manual-set)) keeps them in these ways.
It shows each page as the set has it and changes none of its text: it changes only
link addresses, and the marks of Find in this page go again before the next search.
It refuses a page whose notice is missing or does not end the page: text after the
notice, a notice that is hidden or has no size, and a page with a style sheet, a
style attribute or a script are all refused. It shows the
notice where the page has it, at the end, with its links to the licence text and the
unmodified source, and it says above each page that they are there. Its list of all
pages links to the set's `NOTICE.md`, and a course cannot remove that link or the
line about the licence, though it can translate them. Search results are short
excerpts, marked as such, each with a link to its page's licence, and a link to a
page opened in a new tab goes through the reader, not to the bare page. The rest
stays with the course's build and its check (`platform/manuals`).
