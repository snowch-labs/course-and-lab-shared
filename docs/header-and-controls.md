# Header and controls

The header carries the controls that belong to the whole course rather than to
one lesson: the code runner, the manuals, a calculator where the course needs one, and Settings, which holds the theme
and the offline copy. This document defines the header pattern, the icon and label
contract, and the forms those controls open: the runner panel, the first-start
introduction, the recovery dialog, the Settings panel, the Manuals panel and
the calculator.

The source is the course design guide of CUDA Python Lab ("Header and course
row" and "Header icons and labels") and its modules, at commit `3ced65a` in
both cases.
Detail taken only from CUDA C++ Lab's documents is marked **(C++ Lab)**. The
Manuals control is new in the shared shell and has no course source. The code
is `@lab-platform/shell` in [platform/shell](../platform/shell/README.md).

## Header pattern

The header holds a home link with the course mark and name, a short subject
subtitle, and the shared controls in this order. The subtitle hides below
1120 CSS px. Below 480 CSS px the course name shows where it fits. Where it
does not, the mark stays as the home link, with the course name as its
accessible name:

1. **Code runner**, with a terminal icon, when the course has a managed
   execution environment.
2. **Manuals**, with a book icon, if the course offers it. It is optional.
   A lesson still names its tool references in its text.
3. **Calculator**, if the course works with bits, hexadecimal or signed
   numbers. It is optional.
4. **Settings**, with a gear icon. It opens one panel with the theme and the
   offline copy. It carries the status badge of the offline copy.

The owner decided on 2026-12-22 that Settings replaces the separate Offline
(or App status) and Theme controls. That leaves room for the course name on
most phones. "Settings" names this panel only.

The **Source and licences** link is not in the header. It stands beside the
lesson's main Run button (see [Source and licences](#source-and-licences)).
The owner decided this on 2026-12-22, because a text label between icons
looked out of place on a phone. A course that still has the link in its
header, right after Code runner, keeps it there until its release that adds
the new one.

For a course that pins a runtime, a complete offline copy is the
course's own files and the runtime's saved copy, both verified (see the
[offline and update design](offline-update-design.md)).

Do not add a control for a capability the course does not provide. A course
without a complete offline copy says so in the Settings panel; never show a
control that implies an unavailable download. Keep
subject-specific links such as Reference where a course has them.

The course navigation (contents, progress and breadcrumbs) sits in its own row
below the header. Lesson-level output, progress and errors stay beside the
editor, not in the header.

## Icons and labels

- Use bundled official Material Symbols Rounded at 24 px, followed by a short
  visible label with an 8 px gap. Labels are Code runner, Manuals,
  Calculator and Settings.
- At 900 CSS px and wider, keep every label visible, on one line. Below
  900 px, Code runner, Manuals, Calculator and Settings may show their icons only. The label then stays as the control's accessible name
  and its tooltip. Do not shrink text or clip a label that is shown.
  From 900 to 1119 px the gaps are smaller, so that the labels and the
  course name fit.
- In a course that still has the **Source and licences** link in the header,
  it keeps its visible text at every width, because the runtime release
  contract asks for a link with that visible text. On a phone it may wrap onto two lines of at least 14 px text, with
  a 4 px gap after its icon. Below 360 CSS px its icon may hide, and below
  480 px it may hide where that lets the course name show.
- Each control is at least 48 px tall and grows to fit its icon and label.
  A control that shows its icon only is at least 44 px wide.
- Controls have a quiet transparent surface, a visible keyboard focus outline,
  and matching alignment and spacing.
- The accessible name and tooltip describe the action or the full status. The
  name of Settings includes the status its badge shows, for example "Settings:
  saving for offline use". The full status is in its tooltip.

### Status badge

Code runner and Settings carry a status badge over their icon. Manuals
and Calculator carry none. The badge on Settings is that of the offline copy.

- A 15 × 15 px circle, 5 px beyond the right edge and 3 px below the 24 px
  icon, with a 2 px border in the page surface colour and an 11 px white
  glyph.
- The glyph, not the colour alone, carries the state:

| Badge | Glyph and colour | Code runner | Settings |
| --- | --- | --- | --- |
| Ready | Tick, green #176b5b | Environment resident | Not used |
| Saved | Tick, green #176b5b | Not used | A complete saved copy passed verification |
| Busy | Activity arc, blue #175cd3 | Starting or working | Transfer or verification |
| Update | Upward arrow, blue #175cd3 | Not used | A newer version is offered, or a verified update waits for restart |
| Neutral | Dot, grey #52616b | Not started, or released | Not saved |
| Unavailable | Exclamation, red #b42318 | Genuine failure to start | Genuine failure |
| Paused | Pause, amber #925500 | Not used | A paused transfer, also of the runtime alone |

- The busy glyph stays recognisable without motion; its animation stops under
  reduced motion. In forced-colours mode the badge uses system colours.
- Do not add a second status line, a legend, a pill or a status column.
- Drive the Settings badge from the same verified state as the panel shows. Hide a stale ready badge during verification, transfer or removal.
  Never infer readiness from a version number or from some cached files.
- Runner availability says nothing about physical hardware. A program error
  leaves the runner ready; a release or cancellation returns it to neutral,
  not unavailable.
- Announce meaningful changes through a visually hidden status region without
  repeating telemetry.

### Phones

The header is one row at every width from 320 CSS px. The owner decided
this on 2026-12-21 with the home page rules of the
[course design guide](course-design-guide.md#the-home-page): a phone
shows the lesson, not two or three rows of controls. The icon-only
controls and the hidden subtitle and course name above are how it fits.
The keyboard order stays the same, and nothing hides the focused element.
If a learner's own text size is too large for one row, the controls move
to a second row. They never leave the page or cover each other.

The course name gives way, not the row. A long name takes two lines at
every width. If that is not enough it is cut short on screen, and the whole
name stays in the page for a screen reader. Below 640 px the shell sets
the header's side margins itself, 8 px on each side of the screen, so the
row does not depend on the course's margins.

The shell can hide the course name only if it can tell the mark from the
name. The mark is an image, or an element with `aria-hidden="true"`,
inside the home link. The name is the link's text. A home link without a
mark keeps its name. The subtitle carries `data-subtitle`. Below 480 CSS px
the shell measures the name. It shows on two lines at most, in whole words,
or not at all. In C Foundry's type, "C Foundry" shows from about 344 px wide and "RISC-V Assembly
Lab" from about 375 px. At 320 px with all four controls, about 93 px are
left for the mark and the name.

Panels anchored to a control stay inside the viewport and scroll on
short screens.

### Theme

The theme is a labelled group of three choices in the Settings panel: Light,
Dark and Same as device. A choice applies at once and is kept. Same as device
is the first state, and choosing it forgets the kept choice.

The shell keeps the choice under a key derived from the app's base path. A
course that already stored `light` or `dark` under a key of its own names that
key, so that nobody loses a choice. A new theme must cover figures, feedback,
inputs and dialogs as well as the page background.

A course may still have its own theme control in the header. The shell then
takes it out of the header and works it from the panel, so the course's
handler and storage stay in charge. A theme list keeps all of its choices. A
button that switches between two themes offers Light and Dark only, and the
browser console says how to move on.

## Runner panel

The Code runner control opens a compact **nonmodal** popover for repeated
resource management.

- **Content:** a heading and Close; the state; WebAssembly memory allocated
  and the last run time, with a note saying what each excludes; Keep ready
  between runs with 5, 15, 30 and 60 minutes; and the lifecycle actions Start
  code runner, Stop run, Stop startup and Free memory, each shown only when it
  applies. The note "Stopping keeps your code and results." sits beside Stop.
- **Opening the panel does not start the environment.**
- **Dismissal:** Close and Escape close it and return focus to the control
  that opened it. A click outside closes it without moving focus. Moving into
  an editor frame closes it. A lesson change closes it.
- **Focus:** opening moves focus to Close. When a focused action is hidden or
  disabled, focus moves to the next available action or Close; status updates
  never take focus from other content **(C++ Lab)**.
- **Fit:** it stays inside the viewport while the page scrolls or resizes. All
  targets are at least 44 px tall.
- **Storage:** the idle choice is saved in browser storage and followed by
  other tabs of the course. If storage fails, the panel says the choice
  applies to this tab only.
- Browsers without native popovers get the same Close, Escape and outside
  click behaviour.

The [shared environment design](shared-environment-design.md) defines the
states, measurements and idle rules the panel shows.

## First-start introduction

A native modal dialog shown at the first startup in the browser, from the
header or from Run. A quiet start, which a course makes while the learner
reads, waits for the learner's first Run or header Start. It counts as seen only when the learner closes it. If a
start fails and the recovery dialog takes its place, it shows again at the
next start.

- Title "Code runs on your device", with the status line first, then the
  purpose and the idle policy, which names the selected period and the
  Code runner control.
- **Status line.** The first thing under the title says what is happening
  now, in larger text than the rest, with a mark beside it. A learner who
  pressed Run sees at once that something has started. The owner asked for
  this on 2026-12-22.
  - It follows the runner's real state, never a timer: starting, building,
    running, then how it ended. A start from the header ends in ready.
  - **Only the course knows how its program ended,** so the course says it in
    its reply: the run was done, ended with an error, was stopped at the time
    limit or by the learner, did not build, or had no compiler. The shell
    shows that. Without it the line reads "Finished. Go back to the lesson to
    see the result." with the neutral mark. The green tick shows only when the
    course said that the run was a success. The fields are in the
    [shell's README](../platform/shell/README.md#how-a-run-ended).
  - The shell itself knows when the runner could not start, stopped before
    the program finished, or was stopped, and says so.
  - When a run ends, the line sends the learner back to the lesson for the
    output, the compiler's messages or the reason. After a header start no
    lesson has the reason, so the line gives it.
  - It is a polite status region. Each phase is announced once and never
    takes the focus. The first is read as part of the dialog's description.
  - The mark turns while work goes on and stands still under reduced motion.
    The words alone carry the state. The mark and the coloured edge have at
    least 3:1 contrast with the panel in both themes.
  - It stays in view while the text scrolls, and nothing covers it. The
    buttons and the source line stay in view too, but only where they fit
    under it. With large text on a phone they come after the text instead.
    If the title and the status alone are taller than the screen, as with
    doubled text at 320 by 568 px, the status scrolls as well.
  - With large text the dialog first gives up space. Only if the two safety
    warnings would still start out of view do they come before the status.
    The order is settled when the dialog opens, and changes only with the
    screen or the text size, never under the reader's eyes.
  - A course names its own runtime in these sentences, and says how long a
    first start takes only if that is true on a slow connection.
- **The two safety warnings.** For a course that runs a guest: "Use trusted
  code only. Keep secrets out of the guest." It stands right under the status
  line, or right above it with very large text on a small phone. It is in view
  when the dialog opens, from 320 by 568 px and up to 200% text. The buttons
  never cover it, and it is never in a closed panel. The dialog opens before the learner's first program runs.
  The shell adds it for every course that shows its source links here.
- **Source and licences.** For a course that runs a guest whose licences
  need source links, the same links as the page's source block, as plain
  `<a href>` links, in one line that is closed by default. The owner
  decided this on 2026-12-22 (contract decision 47, as amended).
  - The line is a `details` element whose `summary` reads "Source and
    licences". The summary is in the dialog without opening anything. At the
    usual text size it is in view when the dialog opens, from 320 by 568 px.
    On a lower screen, or with large text on a phone, the learner may need
    to scroll to it. It is never hidden and never inside another closed
    panel.
  - It opens without scripts, by keyboard and by screen reader. While it is
    closed, every link is still in the page.
  - A link to a file reads as a plain label with the file name after it,
    such as "Complete source for the Linux system
    (complete-corresponding-source.tar.gz)". The label comes from the
    course's block or its options. The shell never makes one up, and never
    changes an address.
  - These links count in addition to the block.
- Actions: **Back to lesson** and **Code runner**. Both work in every
  phase, and the run goes on. Escape acknowledges and closes. A backdrop
  click does nothing. It never expires.
- Focus starts on the heading so a short screen starts at the status. Tab
  and Shift+Tab cycle through the two actions, the Source and licences line
  and, when it is open, its links.
- Back to lesson returns focus to the control that started it. Code runner
  opens the runner panel from the header control.
- Acknowledgement is stored only after an explicit choice. Before showing it
  in an already open tab, the shell rechecks storage for another tab's
  acknowledgement.

## Source and licences

The owner decided this layout on 2026-12-20
([decisions](licensing/decisions.md#source-link-placement)). It replaces
the earlier rule of full links beside each launch control.

A course that runs a Linux guest, or any guest whose licences need
source links, shows those links once per page, not after every editor.
The [runtime release contract](design/runtime-release-contract.md#its-own-html)
and, for the rc.4 guest, the
[source rules](licensing/source-distribution.md#downstream-rc4-source-access)
say what the links are.

- **The block.** One section per page, headed "Source and licences", in
  visible static HTML. It holds the runtime name and exact version, the
  notices page, each source file with its size and SHA-256, the release
  page and the reporting route. Put it at the end of the page, in or
  just above the footer. In a course that is one document it sits
  outside any element that a lesson change hides or replaces. Text
  inside a `hidden` element does not count. SHA-256 values wrap at
  320 px. If it is not in the footer, the footer links to it.
- **One line, closed.** Once its licensing recheck is done, the block is
  one line, closed by default (contract decision 47). Until then it is
  never inside a closed disclosure, dialog, popover or menu. After the
  recheck the block is a `details` element whose `summary` reads "Source
  and licences", visible on every page that can start or save the guest.
  It is never inside another closed disclosure, dialog, popover or menu.
  It opens without scripts, by keyboard, and a screen reader announces
  it as collapsed or expanded. The link beside Run and each full-screen
  view's short link open it, by a small script where the browser does
  not. It also opens when the page is printed, and when another link
  leads into it, where the browser or a small script can do so. Its
  content stays complete in the page's static HTML. The
  `details` wraps the block from outside: an element the course build
  fills inside it stays unchanged. The `details` has no `hidden`
  attribute, `hidden="until-found"` included. The course release that
  collapses the block is approved only once the course's check refuses a
  block inside another closed panel, and refuses a page whose block does
  not start with the two warnings.
- **The link beside Run.** A plain link with the visible text "Source and
  licences" stands in the row of the main Run (or Build and run) button and
  points to the block, for example
  `<a href="#source-and-licences">`. It is static HTML, shows whenever the
  button shows, and moves with it from step to step. It opens the block if it
  is closed, by a small script where the browser does not. It is not a button
  and opens no other panel. Keyboard order is Run, then this link. Following
  it never changes the lesson or the route, even while a program runs and
  before Linux starts. A course whose router reads the URL hash leaves this
  target out of routing, or scrolls to and focuses the block without a
  route change.
- **Quiet.** The link is small plain text with an underline, at least 44 px
  tall to tap. On a phone it may take two lines beside the button. It never
  pushes the button or the output down at 390 px and the usual text size.
- **Several buttons, or none.** With several Run buttons, only the main one
  has the link. A page with a separate button that only starts the guest has
  the link near that button too. The Code runner panel carries one beside its Start, which
  serves a home page without a Run button. A page that starts the guest
  without a button shows the link without one.
- **Full-screen views.** A modal or full-screen view that can start or
  use the guest, such as the expanded terminal or the expanded editor,
  carries one short "Source and licences" link, because the page is
  inert behind it. Activating the link closes the view, moves to the
  block and opens it.
- **First start.** The first-start introduction carries the same links,
  in one line that is closed by default (see above).
- **Warnings.** "Use trusted code only" and "Keep secrets out of the
  guest" are static text at the start of the block's content, once per
  page. The first-start introduction shows them in plain sight. They no
  longer sit beside Build and run. The owner changed this on 2026-12-22,
  because text that repeats on every page is not read. They are safety
  notes, not licence terms. A page that can start the guest without the
  introduction shows both beside its start control. The automated licensing
  review of 2026-12-22 found this enough, on conditions ([contract](design/runtime-release-contract.md#for-the-licensing-review-and-a-qualified-opinion),
  question 9).
- **Offline.** The Settings panel keeps its own full set behind one closed
  line, "Source and licences", directly under the save button (below). The
  owner decided this on 2026-12-22, because on a phone the open list filled
  the panel. The line is in view when the save button is, with nothing
  between them, and is never inside another closed element. An offline or archive copy of the course keeps
  its block on every page, as the online pages do, one line and closed
  in the same way.

## Recovery dialog

A persistent native alert dialog for runtime files that could not be loaded.

- Title "Code runner files could not be loaded" (configurable), an explanation
  that names the course's run control, and the actions **Reload lesson** and
  **Stay on lesson**. The course gives the word; without one it is "page".
  The explanation offers staying and running again first, which is enough when
  the connection was lost, and the reload after that.
- Escape and Stay close it and return focus to the control that started the
  run. Tab cycles between the two actions.
- Reload shows "Saving work…", calls the course's save hook, removes the
  release-pin and status-opening query parameters, and reloads. A failed save
  cancels the reload and shows the reason inside the dialog.
- If another modal is open, the dialog waits for it to close rather than
  stacking on it.

## Settings panel

The Settings control opens a native modal dialog titled Settings. It holds, in
this order:

1. **Theme:** the group above.
2. **A course's own settings,** if it has any, one labelled choice each, with
   a short description for each option. The course keeps the choice. The
   place is empty and unseen until a course fills it.
3. **Offline copy:** what App status held before.

**Compiler,** where a course has two. The choice is one course-wide setting
here, not a checkbox on every lesson. The owner decided this on 2026-12-22.

- The row names each compiler with what the learner gains and loses, for
  example "GCC" and "TinyCC: Builds faster. Points out fewer mistakes." The line that
  says which compiler versions build the code is here too.
- A lesson that needs one compiler uses it, whatever the setting says, and
  never fails because of the setting. The row says so.
- The output names the compiler when it is not the default one.
- **The offer.** After three slow builds in a row, a notice under Output says
  "Builds are slow on this device. Switch to the faster compiler? It points
  out fewer mistakes in your code." with Switch and Not now. A build is slow
  from 8 seconds, unless the course sets another limit. Only the build counts, never the
  start of Linux. The notice does not move the focus. It goes when the learner
  picks the faster compiler in Settings. After Not now it never
  shows again. It does not show while the faster compiler is not available,
  or in a lesson that needs the other one.

Nothing else moves in here. Code runner and Manuals stay in the header, and
Source and licences beside Run. An offer to save, where a course makes one, stays in the lesson.

The offline copy part:

- **The part on the runtime sends no request when Settings opens.** The owner
  decided this on 2026-12-23. That part shows one line from what the page already
  knows, the button "Show details and save", the line with the source items, and
  what clearing the site's data removes. If a start found damaged files or a
  withdrawn or suspended version, that part says the same as the lesson. A
  course with its own offline copy still asks whether a newer version of its
  pages is there, as [the offline design](offline-update-design.md) says. The
  button loads the runtime's frame. Then the part
  shows what is saved, the size and the save button. The frame has to be there
  before the learner chooses Save, so the size alone would not be enough.
- **Status:** one status line combining online freshness and offline
  availability, for example "Up to date online. Not saved for offline use."
  or "Up to date. Downloaded and ready to use offline.", with a tick only for
  a verified complete copy.
- **One primary action** at a time: Save offline copy, Update offline copy,
  Repair offline copy, Resume download in this tab, Restart to update, or
  Retry after a failed check. Later dismisses a prepared update without
  clearing it.
- **Progress:** one status line with the verified file count, a progress bar
  that is named for screen readers and has no second label on screen, and one
  button to pause or cancel. A pause keeps the files already here. The button
  stands in the place of the save button.
- **Finished means finished:** with a complete copy the panel shows a tick,
  the size and a quiet Remove, which asks first. It offers no save button, not
  even a greyed one.
- **Details:** a Version and download details disclosure with the running
  version, release detail, Check for updates, course-specific notes, and
  Remove offline copy (or Clear saved files for a partial copy) with an
  inline confirmation.
- **Storage:** a plain statement of what clearing site data removes, and
  Export work and Import work for the learner's work and progress. For a
  course that pins a runtime, the same runtime and source links as the
  page's source block (runtime release contract, section 5), and the
  runtime's offline archive, as ordinary download links. They are behind one
  closed line under the save button, with the introduction's words and labels.
  The runtime's name and version are the first line inside. The size of the
  main save and the effect of Remove on other courses stay in plain sight. What an add-on's save downloads stands
  beside its button, inside the add-ons line.
- **One screen on a phone.** The theme, a course's choice and the offline part
  fit 390 by 740 px without scrolling, while nothing is saved or kept and the
  runtime has no add-ons. The panel has no box inside its box. The runtime's
  state and size are one line.
- **Export work and Import work** stand under the line on clearing the site's
  data. Export writes one file with the learner's work in this course, and no
  settings. Import takes only work of this course from a file. Where a lesson
  has other work here, the panel asks which work to keep. Cancel changes
  nothing. Work that another tab saves meanwhile stays. While the page holds
  typing that the browser could not save, Export and Import stop and say why.
  When the browser has no room for all of the file, nothing changes.
  Afterwards the page opens again and says in how many lessons work came in.
  The programs in a playground are the learner's own. They are in the file
  too, and at import they join the programs that are here. A course that joins
  programs in this way writes the sentence that says so in the question.
  `platform/shell/src/work-file.mjs` does this.
- **Start the course again** stands below the offline part, away from Save, and
  only when the learner has work in this course. It asks first and says in how
  many lessons it clears code, answers and done marks. Settings, saved files,
  other courses and programs that are the learner's own, as in a playground,
  stay. Afterwards the learner is on the contents page, with Undo. Undo stays in
  Settings until the learner works again or closes the tab.
- Opening it does not download anything. Only an explicit action starts a
  save or update. The [offline and update design](offline-update-design.md)
  defines the states behind each message.
- **Keep as you go.** For a course that pins a runtime, the panel also
  holds the settings rows of
  [keep as you go](offline-update-design.md#settings-rows): what is kept and
  saved, a saved copy of an earlier runtime version with links to its own
  source, and, where a lesson needs one, the add-on sets behind one closed line
  that says which are saved or saving. While the course saves in the background,
  the Settings control shows its progress.

## Manuals

**Manuals** is an optional header control that lists references for the tools
used in the current lesson. It is new in the shared shell; no source course
has it. It supports the guide's rule to
[teach learners to use the manual](course-design-guide.md#teach-learners-to-use-the-manual).

- **Optional.** A course that supplies no references gets no control and no
  panel.
- **Same contract as the other controls:** official Material Symbols Rounded
  book icon at 24 px, the visible label Manuals, 48 px target, accessible name
  and tooltip "Manuals", placed after Code runner and before Settings. It has
  no status badge.
- **Nonmodal popover** with the runner panel's behaviour: focus moves to Close
  on opening; Close and Escape return focus to the Manuals control; a click
  outside closes it; it stays inside the viewport; a lesson change closes it.
- **Content follows the current lesson.** The panel is rebuilt for the route
  each time it opens and on every lesson change.
- **Phones:** the control shows its icon only; the panel fits the viewport
  and its targets are at least 44 px tall.

Each reference entry has:

| Field | Required | Shown as |
| --- | --- | --- |
| Tool name | Yes | Entry heading |
| Command that opens the manual or built-in help in the lab terminal | Unless there is a link or a shipped page | A button that sends it to the terminal, or copyable text |
| Link to the official documentation | Unless there is a command or a shipped page | "Official documentation", opening in a new tab |
| Version the lesson was checked against | Yes | "Checked against" and the version |
| Note: what the lesson uses it for, in the course's own words | No | A line below the version |
| Lab implementation marker | Only for a tool the lab built itself | "Lab implementation." and the options not implemented |

Typical commands are a manual page or a built-in help option:

```sh
man lscpu
lspci --help
```

- **Short reference.** The panel may also explain single calls or commands in
  the course's own words, each with its [shipped page](#pages-the-course-ships)
  or a link to its page in the official manual
  ([the four steps](course-design-guide.md#teach-learners-to-use-the-manual)).
  It opens with the calls of the lesson, and **All** shows every
  call. Each
  call has an example, and says where the course uses it first. A list of more
  than 20 calls has a search through all of them. When the search finds
  nothing, the panel links to the official manuals.
- **Lab implementation.** When the lab supplies its own version of a tool
  rather than the real one, the entry must say so and list every option it
  does not implement. An empty list is allowed and is shown as "Every option
  is implemented."
- **Terminal.** If the course has a terminal and supplies a function that runs
  a command in it, each command is a button that sends exactly that command.
  Otherwise the command is shown as text with a Copy button.
- **Empty state.** A lesson without references shows "This lesson has no tool
  references."
- **Validation.** An entry with no command, link or shipped page is rejected,
  and so is a call with neither a link nor a shipped page. So
  is a lab implementation without an explicit list of unimplemented options.
  An entry or call with a shipped page may leave out its link to the official
  documentation, and then the panel shows no outside link.
  A course's reference map is checked when the configuration is defined.

### Pages the course ships

A course that ships other people's reference material with its pages, a manual
set as in the [licensing checklist](licensing-checklist.md#reference-material-shipped-with-a-course),
shows it in the Manuals panel with the shared manual reader. Network Lab had the
first reader of its own; the owner approved moving it into the shell on 2026-12-28.
The code is `manual-reader.mjs` (see the [shell README](../platform/shell/README.md#a-manual-set)).

- **An entry opens its page.** An entry or a call that names a shipped page gets a
  button, such as "Read ip(8) here", which shows the page in the panel. When the
  entry names a part of the page, the button names it as the page's index has it,
  an option in code and a section as it is, such as "Read sysctl(8) at `-w, --write`",
  and opens the page there; the part is in the button's accessible name. A link to
  the official documentation, where the entry gives one, is still shown. An entry without a shipped page, such as one
  for a vendor's manual, works as before, and a course without a manual set sees
  no change.
- **The whole page, with its notice.** The reader shows a page as the set has it
  and changes none of its text. The page ends with its licence notice. A page whose
  notice is missing, does not end it, or is not shown with it, is not shown. Nor is
  a page with a style sheet, a style attribute or a script. A page's images come
  from beside the page in the set.
- **Around the page:** its title and where it comes from, a list of its sections,
  Find in this page with Next and Previous, a search of every page of the set, and
  a list of all pages. A link to another page of the set opens that page in the
  panel. A link to an option scrolls to it and marks it. A source file has its
  lines numbered, and its functions are in the list of sections.
- **Links from lesson text.** A lesson can link a page of the set in its prose:
  `<a href="?manual=printf.3&manual-at=conversion-specifiers" data-manual-page="printf.3"
  data-manual-anchor="conversion-specifiers">`. A plain click opens the panel at
  that page and part, and Escape returns the focus to the link. A click with a key
  held, or a middle click, follows the address, which opens the panel there in the
  new tab. A link to a page that the set does not have, or one with a target such
  as a new tab, works as an ordinary link.
- **Back to the list** shows the lesson's entries again, with the focus on the
  button that opened the page. Close and Escape close the panel as before.
- **In the terminal.** Where the guest has no `man`, `man NAME` typed in the
  course's terminal opens the page in the panel, and the terminal says so. A name
  that is not a page gets the pages with a similar name. The command never reaches
  the guest.
- **Offline.** The set is part of the course's own files. The course's offline
  copy saves it, and keeps the pages that a learner reads. When a lesson opens, the
  panel also reads the pages that the lesson's entries name, in the background once
  the page is idle, so that they are kept too. It reads nothing when the browser is
  offline, and a page that does not come is read at a later visit. The reader has
  no cache of its own.
- **Phones:** the panel is as wide as the screen. An example or a table that is
  wider scrolls inside its own box, which can take the focus.

## Calculator

**Calculator** is an optional header control for a course that works with bits,
hexadecimal or signed numbers. It opens over the lesson, so the learner keeps
their place.

- It shows one number as unsigned, signed and hexadecimal at the same time, and
  as bits that the learner can turn on and off, at 8, 16, 32 or 64 bits.
- It adds, subtracts, shifts, and works with AND, OR and XOR. When an answer does
  not fit in the size, the calculator says so, for the reading that the learner chose. **Show working** gives the last sum
  on paper, with its carries or borrows.
- On a phone it covers the lower part of the page. From 48rem it stands in a
  corner, and the lesson beside it still scrolls and works. A course can choose
  the corner for a page, and a button moves it to the other side.
- It is a tool and not a part of a lesson. It does not read or change the learner's
  program or its registers, does not know a lesson's answer, and no lesson needs
  it.
- It works without a runtime and without a connection. It loads when the
  learner first opens it, so it costs other learners nothing.
- The number stays when the calculator closes, until the page is left.

## Keyboard and focus summary

| Form | Kind | Opens with focus on | Escape | Focus after closing |
| --- | --- | --- | --- | --- |
| Runner panel | Nonmodal popover | Close | Closes | The opening control |
| Manuals panel | Nonmodal popover | Close, or a page's title or option when it opens at a page | Closes | The Manuals control, or the terminal that opened it |
| Calculator | Modal below 48rem, nonmodal from there | The number | Closes | The Calculator control |
| First-start introduction | Native modal | Heading | Acknowledges and closes | The control that started the environment |
| Recovery dialog | Native modal alert | Heading | Stays on the lesson | The control that started the run |
| Settings | Native modal | Close | Closes | The Settings control |

### Known limitations

- In the source code, the introduction returns focus to the control that
  started the environment only if that control is still connected. A lesson's
  Run button is often replaced by a hidden Stop button while the run is
  active. When Escape closes the introduction during that run, focus can land
  on the page body. The shell keeps the source behaviour; the demo's browser
  test records it.

## Verification

- `runtime_pin.py` accepts the source link after any row of buttons with a Run
  button in it. It knows a button by its name only, and cannot tell which Run
  button is the main one. Each course has a browser test of its own that finds
  the link beside the main Run button at 320, 360 and 390 px.
- Both themes and widths of 320, 360, 390, 430, 820, 1280 and 1440 px: the
  header is one row; labels visible at 900 px and wider; below that, each icon-only
  control has its accessible name and tooltip; "Source and licences"
  visible beside Run at every width, and nothing pushed down by it; targets at least 48 px tall and 44 px wide; no
  horizontal scrolling; panels inside the viewport. Also check 200% zoom
  and reduced motion.
- Keyboard: every control reachable in order; each form opens and closes as in
  the table above; focus returns as stated.
- Opening and closing the runner panel does not change the runner state.
- The header with the course's own name at 320 to 900 px, and at 105% text:
  one row, and the name whole or not at all below 480 px.
- Start code runner in the runner panel, by keyboard: the focus moves to the
  next action, and Escape returns it to the Code runner control.
- First-start introduction, on a slowed start: starting, building, running
  and done show in that order, each announced once, and match the lesson's
  own status. In the course itself, run a program that works, one that
  crashes, one that returns a status other than 0, one that never ends and
  one that does not build, and run without the compiler if the course can.
  None but the first may show the green tick. A start that fails and a runner
  that stops show their own sentences. Back to lesson works in each phase.
  Nothing covers the status at 200% text on a phone. The source line is closed, in view at
  320 by 568 px, opens by keyboard, and holds every link of the block while
  it is closed.
- Theme preference persists across reload and follows the device theme until
  chosen, and again after Same as device. A learner who chose a theme before
  Settings still has it.
- Settings badge states match the panel for a verified save, an
  interrupted download, a newer release, a restart and a removal.
- Manuals: absent without references; content changes with the lesson; the
  terminal receives the exact command; copyable text without a terminal.
  With a manual set: an entry opens its page whole, with its notice at the end;
  a page without its notice is refused; Back, find in the page, the search of
  every page and links between pages work by keyboard; `man NAME` opens the page;
  390 and 1200 px in both themes; a page opens without a connection from the
  course's offline copy.
- Calculator: a sum by keyboard alone and by touch; every answer at each size;
  the lesson still works beside the calculator from 48rem; the number is still
  there after closing; nothing in the lesson changes.
- Source and licences: from a deep lesson link, activate the
  link beside Run before Linux starts and again while a program runs. Each
  time the lesson and route stay the same, and the block is open, in
  view and has focus. In each full-screen view that can start the guest,
  the short link closes the view, moves to the block and opens it. With
  scripts off, the summary line opens the block by keyboard. Print
  preview shows the block open.

The source course's reusable check is `tests/header-controls.cjs` in the shell
package. It takes one or more served course addresses. The UI check does not
prove that an offline copy is complete.
