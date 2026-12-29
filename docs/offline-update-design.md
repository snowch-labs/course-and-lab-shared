# Offline copy and updates

A lab should open current published pages when connected, keep an open lesson
stable, and give a complete verified course when the learner explicitly saves
it. Saving a replacement must keep the previous usable copy and all learner
work. A metadata check, an installed shortcut or a few cached pages do not
make a course ready offline.

This design draws on CUDA Python Lab at `3ced65a` and the CUDA C++ Lab
documents `docs/offline-update-design.md` and `docs/app-status.md` at
`ed30ac7`. The [extraction report](../platform/docs/extraction-shell.md)
records the original revisions of both private sources.
Detail taken only from the CUDA C++ Lab documents is marked **(C++ Lab)**;
where the CUDA Python Lab code differs, this document says so. The code is
`@lab-platform/shell` in [platform/shell](../platform/shell/README.md).

On 2026-12-20 the owner decided that a course must offer offline support
(issue #46). A copy of the lessons only, with honest text that the
runtime needs a connection, is an interim state until the course's
runtime can save itself. On 2026-12-20 the owner also decided when that
state ends: a complete offline copy is required from the course's first
release that pins a runtime able to save itself. For C Foundry that is
its move to `runtime-linux` v0.2.0-rc.1. For a course that pins a runtime, the
[runtime release contract](design/runtime-release-contract.md#offline-copies)
says how the runtime saves itself. This document covers the course's
side.

On 2026-12-21 the owner decided "keep as you go" for a course that pins
a runtime (contract decision 46). The course starts at once with no
prompt. The runtime keeps each file a lesson fetches. On 2026-12-22 the
owner decided that a lesson then makes no offer to save the rest: saving
stays in Settings. See [Keep as you go](#keep-as-you-go). It applies from the first runtime
version built for it.

## What the learner is promised

- Online visits and reloads open the published course without a full
  download. An open lesson is never replaced automatically. Hash navigation
  reuses the same document and release.
- **Save offline copy** saves the whole current course, including lessons
  never visited and every file execution needs. A course that pins a
  runtime saves its own files itself and asks the runtime, through the
  runtime's frame, to save the pinned version. The course's own copy
  never holds runtime files.
- **Downloaded and ready to use offline** appears only after every file of the
  saved release passes a byte-count and SHA-256 check. A transfer that reached
  100% is not enough. For a course that pins a runtime, the runtime's
  saved copy must verify too. Kept files alone never make a copy ready,
  however many there are. A save that checks every file of the set,
  kept ones included, does (save rule 11).
- **Update offline copy** saves a replacement through the same verified
  transfer, then offers **Restart to update**. No second download or second
  offline opt-in is needed.
- **Repair offline copy** resumes an incomplete saved release, reusing files
  that still verify.
- A failed or cancelled update leaves the previous verified copy usable.
  Cancelling keeps verified files for an explicit resume.
- **Remove offline copy** deletes only this app's caches and registration. It
  keeps drafts, preferences, predictions, completion, results and other apps.
- Online freshness and offline completeness are separate facts. "Up to date
  online" does not mean downloaded.

The promise covers files stored in this browser profile. Eviction, removal by
the learner or profile loss can break it. On an explicit save the page asks
for persistent storage where supported; refusal does not block saving.
No browser granted it in the tests of 2026-12-20, so the design never
relies on it.
Offline use needs HTTPS or localhost, storage access and a controlling service
worker. External links and separately installed tools are outside the copy.

### One origin holds every course

Every course and the runtime are served from `snowch-labs.github.io`.
Browser storage belongs to the origin, not to a course. So clearing site
data, or eviction when the device is short of space, removes every
course's saved copy, the runtime's saved copy and all saved learner work
at once. This is reasoned from how browsers keep storage, not tested.
The quota is shared, and any page on the origin can read or
delete what another stored. The quotas measured on 2026-12-20 are in the
[runtime release contract](design/runtime-release-contract.md#results-of-2026-12-20-offline-tests):
about 1 GB in WebKit on Linux, and far more in Chrome, Firefox and
Safari on a desktop. Phones were not tested.

Keeping as you go does not change this. Kept runtime files are in the
same storage, so clearing site data removes them too.

On 2026-12-20 the owner decided that every offline option includes:

- a request for persistent storage when the learner saves;
- **Export work** and **Import work**, which save a learner's drafts,
  predictions, results and progress to a file and restore them from
  one, so the work does not live only in browser storage;
- a plain statement in the offline panel of what clearing site data
  removes: the offline copies of every course and of the runtime, the
  runtime files kept from visits, and saved work on this site that has
  not been exported, for every course on the site. A course without
  Export work says that all of the learner's work goes.

## Keep as you go

This applies to a course that pins a runtime, from the first runtime
version built for it (contract decision 46).

1. **Start at once.** No prompt and no download question.
2. **Keep what the lesson fetches.** The runtime's worker keeps each
   runtime file a start fetches, checked against its SHA-256, with the
   runtime's notices page, notice files and licence texts. The course's own worker
   keeps each course page the learner visits, checked against
   `release.json`. Apart from the offline manifest and the notice and
   licence files (contract save rule 9), and a lesson's manual pages
   (below), nothing extra is downloaded, so this needs no consent.
   A repeat visit then fetches no runtime file and does not depend on
   the browser's ordinary cache.
3. **Saving the rest is in Settings,** with its size. A lesson does not
   offer it to a new learner, because the files that the lessons use are
   already kept (owner decision, 2026-12-22). [The offer](#the-offer) says
   when a lesson still makes one.
4. **Settings show** what is kept and saved, and a way to remove it.

Any course with a manual set, whether or not it pins a runtime, keeps a
lesson's manual pages as it goes. A lesson keeps the manual pages that its
Manuals entries name: once the page is idle, the Manuals panel reads them in
the background, with the set's `index.json` and the images and files that
those pages show inside the set. It reads no other part of the manual set
(owner decision, 2026-12-28).

### The offer

A lesson offers to save the course after a successful build in two cases:

- The learner saved an earlier version of the runtime, and the course now
  pins a new one. The lesson offers the new one once, until the learner
  answers ([a new runtime version](#a-new-runtime-version)).
- The runtime does not keep the files it fetches. Then a course may offer the
  rest, because nothing is on the device without a save.

A runtime that keeps its files (runtime-linux v0.2.0-rc.2 and later) gets no
other offer to save the course. Add-on sets have [their own](#add-on-sets).

The offer is a notice under the lesson's status line. It takes no focus
and does not block the page. It reads:

> Save this course for offline use? About N MB more.
>
> [Save for offline use] [Not now]

N is worked out on the page from what is still missing, rounded to the
nearest 10 MB. It is the whole of what the click downloads, and no
click downloads more than the page showed. If the size cannot be read,
the page says so and there is no offer or save until it can. Where the
runtime's save is split into sets, the first
offer covers the course and the runtime's core set. It adds one sentence
naming what comes later, for example "Debugging tools are offered when a
lesson needs them." Every offer, the first and each add-on set's,
carries a "Source and licences" link to the page's source block
([runtime release contract, section 5](design/runtime-release-contract.md#its-own-html)).

- **Not now** hides the offer for good. The save button in settings
  stays.
- **Save for offline use** asks for persistent storage, then downloads
  in the background while the learner keeps working. Progress shows in
  the badge of the header's Settings control. A closed tab resumes on the next visit,
  for the sets the learner agreed to and no more than that size.
- **No answer**: the offer shows again after a later successful build.
- The page says the course is saved only once both the course's pages
  and the runtime are. If the course's own pages fail, it says so and
  offers them again.
- If the device runs out of storage, the save stops at once. The header
  says "Offline download stopped: not enough storage on this device."

### Add-on sets

A runtime may split its save into a core set and add-on sets, such as
a debugger or a second compiler. The course offers an add-on set when a
lesson first needs it, in the same way as the first offer. The size
includes any core files still missing, because an add-on set is saved
with the core set. Offline, a lesson does not offer a command whose files are in an
add-on set that is not saved. Running it would stop the runtime, with no
error inside it. The lesson says which set the command needs, and
offers to save it when online.

### Settings rows

These go in the Settings panel, under Offline copy:

- Files from visits are kept without a question. The checkbox "Keep Linux files
  from my visits" shows only to a learner who turned keeping off before, so that
  the learner can turn it on again.
- What is kept: "Linux files kept from your visits: 31 MB. They let
  Linux start without downloading again." The save button follows, with
  its size. With nothing kept, or only a saved copy of the same size, there
  is no line.
- While saving: "Saving Linux: 412 of 1,214 files, about 320 MB in all. You
  can close this and keep working." [Pause saving] One line gives the count.
  The progress bar under it has a name for screen readers and no second label
  on screen. The runtime reports files only, so no figure for the bytes done
  is shown. If no file finishes for a while, the panel says so and keeps the
  count and the size. Without a connection the count stands still and the
  panel says why. Before the first file, when nothing arrives for 5 seconds,
  the panel says that the browser may be asking to keep data and where to
  answer: Firefox asks, and the save waits. The count is of files that are here and checked, so files
  that could not be fetched are left out.
- When paused: "Saving is paused at 412 of 1,214 files. The files already
  here stay." [Resume saving] A pause also ends the learner's yes, so no
  later visit carries on by itself. Linux itself goes on. Resume finishes the
  same save, its add-on included, and shows the size of all of it.
- When saved: a tick and "Linux is saved on this device. 317 MB." There is
  no save button while a complete copy is here. [Remove saved Linux files]
- [Check saved files] shows only when something may be wrong: a start or a
  check found damaged files, or the copy is not complete.
- How much space is left shows only when it is short, or when what is still to
  save will not fit.
- One main button at a time: save, pause, resume or try again. The panel
  never shows a greyed save button beside another one. Closing the panel does
  not stop a save.
- A screen reader hears the start, each tenth of the files or a line every 20
  seconds, and the result. It does not hear every file.
- The add-on sets, behind one closed line: "Add-on tools: GDB and Python
  3.11", then "Saving: …" or "Saved: …" when there is something to say. Inside,
  each add-on set: its short name, what saving it downloads beside its button,
  core files still missing included, Save, and a "Source and licences" link. The
  button says "Save", and its full name to a screen reader. A line
  outside says that the main save does not include them. The progress, pause
  and failures of an add-on's save show outside as well. A course whose lessons
  need no add-on does not name them.
- If persistent storage was refused: "This browser may remove saved
  files when your device is short of space."
- Always: "Saved files and your work are kept in this browser. Clearing
  site data for snowch-labs.github.io removes both, for every course on
  the site. Export your work to keep a copy." [Export work] [Import
  work] It stands above Remove, in no closed element.
- Remove asks first: "Remove saved files? Your code and progress are
  kept. Other courses on this site that use the same runtime version
  will download it again." It removes the course's caches and the
  runtime version's kept and saved files. It never touches work.
- Files of an older version of the runtime are no task for the learner. Once a
  program has run with the version that the course uses now, the course removes
  them. It never removes a version that the learner saved or began to save, nor
  a newer version.
- An older version that the learner saved stays until the learner saves the new
  one. Until then it has a row: "Linux v0.2.0-rc.1: 290 MB.
  This course does not use it. Other courses on this site may." [Remove] The
  row links that version's release page, which has its source files, and its
  notices page where the copy has one.
- Files kept from visits are never called saved. With nothing saved, the
  buttons and questions say "kept" instead.

The figures above are examples. The page shows real ones.

### A new runtime version

When the course pins a new runtime version, keeping starts again in
that version's cache. A learner who saved is offered the update, with
its size, until they answer. Nothing downloads for the new version until they say
yes. The earlier version's saved copy stays until the new version is saved, or
the learner removes it. Files that were only kept go once a program has run with
the new version.

### Not yet tested

Keeping was tried only in a spike, in headless Chrome, on a local copy
of a runtime release. These are not tested yet:

- Firefox, Safari and other browsers;
- phones and tablets;
- storage limits while keeping, and eviction, including Safari's removal
  of storage for a site not used for 7 days;
- an add-on set downloaded over a real network, and real transfer sizes
  from Pages.

## A course of small pages

On 2026-12-24 the owner decided on a smaller way for a course whose lessons
each have a page of their own. The lessons of such a course are about 1 MB in
all. A background download, version folders on the site and a restart of every
window are made for one large page with recordings, and would only give the
learner questions about updates. A course uses either this section, or the
sections from [Four identities](#four-identities) to
[Worker upgrades and cleanup](#worker-upgrades-and-cleanup). What the learner is
promised, [Keep as you go](#keep-as-you-go) and
[One origin holds every course](#one-origin-holds-every-course) hold for both.

The code is `course-files.mjs`, `course-copy.mjs` and `course-worker.js`, with
`runtime-offline.mjs` for Settings, or `course-offline.mjs` for a course that
pins no runtime.

**The list.** The build writes `course-files.json` beside the first page: every
file of the course with its size and SHA-256, and the runtime version that the
course pins. The site keeps no older versions of the course.

**Saving.** One button in Settings saves the lessons and the runtime together,
with one size. The runtime is saved first, then the lessons. The page checks the size and
SHA-256 of every file. It says that the course is saved only when the lessons
and the runtime are both here in full. A save that stops keeps its files for
the next try. A file may take as long as it needs while its bytes keep coming.
Its download stops only after 30 seconds without any, so a large file still
finishes on a slow phone.

**A course without a runtime.** A course whose machine or trial runtime is one
of its own files pins no runtime. Its list names those files with the lessons
and says `"runtime": null`. One button in Settings saves the whole course, with
one size, and the course counts as saved only when every file is here in full.
Remove stops the machine first. The saved copy comes up to date by itself, as
in Updates below, because no runtime has to wait for the learner.

**Reading.** The network comes first. A page on this device is used when the site
does not answer within 8 seconds, or answers that it is down. A page that is not
on this device has no such limit, so a slow connection still opens the course.
After a silence the copy comes first for 30 seconds. A page that came from the
saved copy gets its files from there. A page from the site gets its files from
the site, until it has checked that its own files are those of the copy. The
worker asks the site about each file, also when the browser could still use an
earlier one: GitHub Pages lets a browser do that for ten minutes. Some browsers
use an earlier style sheet without asking the worker, and a first visit has no
worker. So each page also names its own styles and its first script with the
version of the course, as in `course.css?v=1a2b3c`. A course that changes
lessons without a full page load compares that version, and loads the page in
full when the versions differ. So a page never has the styles or the first
script of another version. In a browser without a worker, the scripts that the
first script loads can still be up to ten minutes old. A file that the copy does not have, and a page
that the site does not have, get the site's own answer. An address that ends in
`/` is the page of that folder. When the browser's storage fails, the site
answers as it would without a worker.

**Keeping.** Without a saved copy, the pages and files that a visit loads are
kept without a question. Only a file with the size and SHA-256 of the list is
kept, so the sign-in page of a network never takes the place of a lesson. When the course changes, kept files that are no longer
the course's own go at the next visit. A lesson that is not here gives a page
that says so, says how to save the course, and links to the first page if that
is here.

**Updates.** A saved copy comes up to date by itself at a visit with a
connection. There is no question and no restart. Only files that changed are
fetched, into a new copy beside the old one. The old copy goes when the new one
is complete and checked, and no open page reads it any more. An open lesson is never replaced. When the new
version of the course pins a runtime that the learner has not saved, the saved
lessons wait. A page that was opened before that change does not save the new
lessons either, and asks for a reload. That runtime is large, so the learner is asked
([A new runtime version](#a-new-runtime-version)), and until then the older lessons
work with the runtime that is here. The older runtime goes only after both the
new runtime and the new lessons are saved.

**The worker.** It only reads the copy, and does the same for every version of
the course, so a new worker takes over at once. The page writes the copy, one
window at a time.

**Names.** Each cache name starts with the app id and the course's path.
Remove deletes those caches and the runtime's files, and no work.

## Four identities

These can legitimately differ, and the interface must not conflate them
**(C++ Lab)**:

| Identity | Meaning | Changes when |
| --- | --- | --- |
| Running document | The version of this page and its assets | Reload, navigation to another release, or an explicit restart |
| Published release | The last successfully checked deployment | A fresh metadata check succeeds |
| Saved selection | The release chosen for offline use, and whether it verifies | A first save or an explicit restart selects it; missing files invalidate it |
| Installed worker | The service worker code handling requests | The browser installs and activates a new worker |

The release ID is derived from content, not from the Git head. Commit and date
are provenance only.

## Release contract

The build writes one validated `release.json` beside the course, and an
immutable copy of every file under the release's own directory.

| Field | Meaning |
| --- | --- |
| `schema` | 1 |
| `id` | SHA-256 of the service worker source and the sorted generated files |
| `commit`, `date` | Provenance, or null for a build outside a clean checkout |
| `bytes` | Total bytes of all files |
| `files` | Sorted entries, each with an app-relative path, bytes and SHA-256 |
| `retainedReleases` | IDs of prior releases kept on the host, when the build retains them |

- Validation rejects duplicate or escaping paths, reserved lifecycle paths
  (the worker, the manifest and the release directories), invalid hashes,
  inconsistent totals, a missing index.html and more than 10,000 files.
- The build fills the release ID into each HTML page and adds two metadata
  elements (the app base and the release ID), the Settings entry module and
  the Settings markup. Then it hashes the final bytes.
- The manifest and the worker are not in their own file list.
- Every runtime dependency is listed: lazy modules, workers, WebAssembly,
  fonts, captions, posters, downloads. A later button must not need an
  unlisted network file. A runtime pinned under the runtime release
  contract is not listed. The course's `runtime.json` names it, and the
  runtime saves itself.
- The hashes detect incomplete saves and mixed deployments. They are not a
  signed release; authenticity rests on HTTPS and deployment access.
- A clean checkout embeds its revision. Another build says it is a
  development build instead of inventing one.

### Publication and retention

Publish the HTML routes, the stable worker file `sw.js` and the manifest
`release.json` together with the immutable release directories. Never change
bytes under a release URL.
Before publishing, the build retains the **two** most recent prior releases
with their manifests and every declared file. It reuses a local file only when
its size and SHA-256 match, and verifies downloaded prior files before copying
them. Retention failure stops publication. Retained releases never hold
runtime files, and do not count towards the current download. An old
open tab can therefore still fetch its original runtime after a
deployment. Archives in a release must be built
reproducibly, so unchanged content gives identical bytes.

## Routing

| Request | Rule |
| --- | --- |
| Top-level navigation or reload | Network first with an 8 second deadline, buffering the HTML within it; on a connection failure or a server error, the selected saved release |
| Genuine online 404 | Kept as a 404 |
| A file under a release directory, or a request pinned to a release | That release only, verified; never unrelated live bytes |
| The restart navigation | The exact verified target of the committed transaction |
| `release.json` and release metadata | Network only, never from a cache |
| A saved media file with a Range header | The correct partial response from the cached complete file |
| A missing or corrupt saved page | A self-contained recovery page |

- Release metadata is fetched with the no-store cache mode, a cache-busting query
  and an 8 second timeout. A positive Age header is accepted only within an
  explicit max-age of at most 600 seconds. A failed check clears the offered
  version without hiding verified offline availability.
- The page checks on opening, focus, reconnection and return to visibility,
  at most once every 15 seconds, and once a minute while visible and online.
  A manual check skips the throttle.
- The recovery page needs no cached script, style or font. It is never cached
  over a lesson and never served as script, style or WebAssembly. It takes
  part in a restart.
- Requests marked as same-document lesson navigation by a header follow the
  navigation rules, and the response echoes the header **(C++ Lab)**. The
  worker supports this; the hash-routed source course does not send it.

## Stored state

Cache names start with the app id and the exact registration base URL, so a
sibling lab on the same origin is never touched. Selection state is separate
from each release's file cache and from learner work.

| Field | Purpose |
| --- | --- |
| `active`, `saved` | The selected offline release, and the intent to keep a complete copy; saved alone does not prove completeness |
| `previous` | The previous selection, kept across a replacement |
| `pending`, `pendingSaved` | A verified replacement waiting for restart, and its offline intent |
| `partial` | A release with resumable files |
| `visited` | A recently visited online release, possibly incomplete |
| `restartToken` | Binds the selection to the exact restart navigation |

A separate download request record holds its ID, release, the initiating
version, mode, consent, stage, progress and error, so a reopened page finds the
same request rather than starting a competing one.

## Transfer

1. On an explicit save, update or repair, request persistent storage where
   supported.
2. Reuse files that already pass size and SHA-256 checks; request only the
   rest. Check the decoded bytes, never Content-Length: GitHub Pages
   compresses some files, so Content-Length is the compressed size.
3. Use Background Fetch when the browser has it, and import each response
   only after verifying it. API presence is not success: if native transfer
   fails to start, the same request continues in the page.
4. In the page, persist progress and consent. A hidden or closed page may
   pause; a consented request resumes on return or reconnection.
5. After transfer, verify the whole release before marking it ready or
   changing the selection.
6. Select a first saved copy at once only if no other selection needs
   keeping. Otherwise store it as pending and offer a restart.

**Retries.** Retry a file that answers 503, and back off when the host
answers 429. GitHub Pages returned both during large saves on
2026-12-20.

**Stalls.** A native transfer that stops reporting progress is handed to the
page under the same request ID and consent. The CUDA Python Lab worker does
this after 20 seconds without progress, polling every 4 seconds; CUDA C++ Lab
documents 45 seconds. Each file in the page path has a 15 second inactivity
deadline renewed by received bytes.

**Cancel** records the withdrawn consent before aborting. A late native event
cannot revive it or select a cancelled replacement, and cannot disturb a job
that is already verified.

Cache changes are serialised. Full verification scans are coalesced only while
running. A file found damaged during a scan invalidates that scan.

## Status presentation

One Course status section and one primary action at a time:

| Situation | Status and primary action |
| --- | --- |
| Current online, no complete saved copy | "Up to date online. Not saved for offline use." Save offline copy |
| Current online, runtime files kept from visits, not saved | "Up to date online. Files from your visits are kept. Not saved for offline use." Save for offline use |
| Complete current copy | "Up to date. Downloaded and ready to use offline." No action |
| Current online, saved copy is another version | "Up to date online. The offline copy is a different version." Update offline copy |
| Newer version published | "Update available", plus any verified availability. Save or Update offline copy |
| Incomplete saved copy | "Offline download incomplete". Repair offline copy |
| Transfer running or paused | Stage, progress and any error. Cancel download, or Resume download in this tab |
| Verified replacement ready | "Update ready". Restart to update, with Later |
| Metadata check failed | The failure, verified availability unchanged. Retry |
| Online, and the saved runtime version was withdrawn for a rights reason | Why the saved copy will not start. Update offline copy to the version the course pins. If the course still pins the withdrawn version, no update is available until the course is updated |
| Online, and the saved runtime version was retired only because a newer one exists | "Update available". The saved copy keeps running. Update offline copy, never forced |
| Online, and the saved runtime version was suspended, or retired for another reason that is not rights | A warning with the reason and the reporting link. The saved copy keeps running. Update offline copy to the version the course pins. If the course still pins that version, no update is available until the course is updated. After a failed source check, also the correction notice and the corrected source link, when `status.json` has them |

In the last three rows a saved runtime version includes runtime files
kept from visits (contract decision 46): a version withdrawn for a
rights reason does not start from kept files either.

The badge on the Settings control follows the same state; see the
[header and controls design](header-and-controls.md#status-badge). Remove
offline copy becomes Clear saved files when the copy is partial.

For a course that pins a runtime, the panel beside **Save offline
copy** also carries the same runtime and source links as the page's
source block
([runtime release contract, section 5](design/runtime-release-contract.md#its-own-html)),
and the runtime's offline archive, as ordinary download links. A page
cannot fetch release assets, so these are links, not part of the saved
copy. A runtime update always moves to the version the course pins. Remove
offline copy deletes the course's own caches. Under keep as you go,
Remove saved files also removes the runtime version's kept and saved
files, after saying that other courses on the origin may use them (see
[Settings rows](#settings-rows)). Without keep as you go, Remove does not
delete the runtime's saved copy.

CUDA C++ Lab also offers **Restart to use saved update** as a secondary action
when a different, explicitly saved replacement is verified **(C++ Lab)**. The
CUDA Python Lab code has no such action.

## Coordinated restart

A restart is a guarded transaction, not a reload or a worker activation.

1. The Settings panel sends a restart request; the worker verifies the pending release.
2. The worker sends a prepare message with a token to every course window.
3. Each window saves and locks, or refuses.
4. If every window is ready and the set of windows has not changed, the worker
   stores the exact target with the token in the selection, then sends commit.
   Each window reloads into the new release and restores its work.
5. Otherwise the worker sends abort. Windows unlock and keep the current
   release.

A window refuses while its runner is busy, during text composition, before the
page has finished loading, or when its snapshot cannot be saved. The busy
check is an event the course's runner answers with a reason. Locks make the
main content and navigation inert and release themselves after 12 seconds.

The snapshot is stored in session storage under a key made of the app id, the
page path and query, and a version suffix. The release-pin and status-opening
query parameters are removed from the key, because the link that opens Settings removes
them before reloading. The snapshot holds the hash route, scroll position,
open sections and form values; a course can exclude controls it restores
itself. Durable drafts stay in the course's own storage. Code is never rerun
to recreate output.

## Worker upgrades and cleanup

- Never call skipWaiting unconditionally, and never treat worker activation as
  selecting a course update.
- Recognise an existing complete copy only by verifying it; recognition never
  downloads, infers consent or replaces a pending selection.
- Cleanup keeps the selected, previous, pending, resumable, visited and open
  document releases.
- Removal deletes only this app's caches and unregisters only this
  registration.

## What a course adapts

| Setting | Source course value |
| --- | --- |
| App id and name | Its own id and name |
| Base and release metadata names | Its existing names |
| Release query parameter | Its existing pin parameter |
| Download query parameter | Its existing parameter |
| Settings entry module and insertion point | Its existing module and the place of its theme button |
| Recovery page language, theme key and subtitle | Its own |
| Course-specific notes in the download details | What the download includes |
| Snapshot selectors and exclusions | Its lesson controls |

Changing the app id changes every cache, storage and event name. Migrate an
existing course deliberately rather than resetting installed learners.

## Verification

Use independently built releases, a real service worker, CacheStorage and HTTP
responses. Block the host itself for the offline step; page-level offline
emulation can let a cold worker reach the server and pass falsely.

1. Save, refuse the host, reload: the saved release opens and runs code.
2. Open a lesson never visited, in a new tab, with the host refused.
3. Interrupt or cancel a save: no false readiness; verified files reused.
4. Native transfer and the in-page path both complete.
5. Publish a changed release: the open tab is unchanged; Update offline copy,
   then Restart to update across two tabs with different work; both restore.
6. A busy tab or a failed snapshot refuses the restart and unlocks.
7. Remove the copy: drafts, preferences and sibling apps remain.
8. Metadata timeout or a stale response: no misleading update offer.
9. An old open tab after a deployment can still start its runtime.
10. For a course that pins a runtime: save, refuse the host, reload,
    and start the runtime through its frame. The course's caches hold no
    runtime file.
11. Export work, clear site data, import the file: drafts, predictions,
    results and progress return.
12. For keep as you go: visit once, then refuse every runtime request
    and reload. The runtime starts and builds from kept files. Every kept
    file matches the manifest, and the notices page opens offline.
13. With a runtime that keeps its files, a new learner sees no offer after a
    build, and a learner with an older version saved sees one. Any offer shows
    again after a later build if it was not answered. Not now hides it for good. Save shows progress in the header. Remove keeps
    work.
14. Offline, with an add-on set not saved, the lesson does not offer its
    commands.
15. Compare what each save downloads with the size shown: Settings, an
    offer, an add-on with and without the core set, and a save resumed
    after the tab closed.

Automated checks do not replace testing on a physical Android or iOS device.
