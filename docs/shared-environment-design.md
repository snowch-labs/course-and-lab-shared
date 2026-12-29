# Shared execution environment

A lab that runs learner code needs an execution environment: a compiler and
runtime in a WebAssembly worker today, or an emulated machine restored from a
snapshot. Starting one is slow. This design starts the environment on first
use and shares it across every lesson in the reading window, so later runs
skip startup. It also defines when the environment stops, what each run gets
fresh, and what the learner is told.

The CUDA Python Lab runner at `3ced65a` adopted the contract described
in CUDA C++ Lab's `docs/code-runner-design.md` at `ed30ac7`. The
[extraction report](../platform/docs/extraction-shell.md) records the
original revisions of both private sources. Detail taken only from the
CUDA C++ Lab document is marked **(C++ Lab)**. The reusable code is
`@lab-platform/shell` in [platform/shell](../platform/shell/README.md).

## Browser guests

Follow the [v64 requirement](course-design-guide.md#use-v64-for-browser-guests)
for all emulated machines, except where its
[exception for another processor](course-design-guide.md#exception-a-course-that-teaches-another-processor)
applies. Key snapshots by the pinned emulator build,
machine configuration and guest image hashes. If any of these change,
discard the incompatible snapshot and start a fresh guest. Preserve the
learner's saved work separately.

## Ownership

**One reading window owns one environment.** A reading window is one browser
tab showing the course. It is not a global singleton: two tabs each own their
own environment, run independent experiments and each use memory.

- A lesson view attaches to the window's environment as a client. Leaving an
  idle lesson detaches the view and keeps the environment.
- Leaving a lesson while its job runs stops that job.
- One active job owns the reply callback. Another submission while a job runs
  is rejected; it does not replace the active job.
- Messages from an environment that was stopped are recognised by identity
  and dropped. A late reply cannot complete another lesson's job.
- The environment is an optimisation, never the owner of saved learner work.
  Drafts, results, predictions and completion marks are saved by the course.
  Stopping, freeing or losing the environment must not lose any of them.

### Why the environment survives a lesson change

The source course is **hash-routed**. Every lesson is a hash route of one HTML
page, so changing lesson does not unload the document, and the worker the
document owns stays alive. That is the whole mechanism; nothing persists the
environment across page loads.

A course that loads a new HTML document for each lesson loses the
environment on every navigation, because a dedicated worker belongs to its
document. Caching the
runtime files avoids a network transfer but not the startup. Such a course has
three options:

- **Hash or soft routing.** Keep one document and replace only the lesson
  content. CUDA C++ Lab enhances ordinary links with same-document navigation
  while the runner is resident, and falls back to a full page load for a
  reload, a new tab, a different release or an unsupported navigation
  **(C++ Lab)**. The shell's service worker honours that lab's navigation
  request header; the shell has no router.
- **Fast restore.** Accept a new environment per page and make startup cheap,
  for example by restoring an emulated machine from a snapshot. Each page load
  then pays the restore time.
- **Cold starts.** Simple, and correct, but every lesson pays the full
  startup. Allowed only if it meets the targets below.

On 2026-12-20 the owner decided that a Linux guest keeps running between
pages: a course with more than one page keeps one document and replaces
only the lesson content, as in soft routing. Every course with more than
one page meets two targets when the learner moves to another page by the
course's own navigation: the environment is ready within 3 seconds, and
the first build on the new page finishes within 5 seconds. Measure the
median of 5 runs, each in a new browser, at 100 Mbit/s with 40 ms
latency, on the project's CI runner. Record both times for each compiler
the course offers. Fast restore or a cold start is allowed only if it
meets both targets. With GCC as the default compiler, only keeping the
environment running meets them today. The owner may relax the targets
later if TinyCC becomes the default. A runtime that starts fast on a phone
has an [exception](#exception-a-runtime-that-starts-fast-on-a-phone).

In this section a page means an HTML document. The course design guide's
[one lesson per page](course-design-guide.md#keep-the-learner-tax-of-each-lesson-low) rule is
about what is on screen: one lesson at a time, each at its own address.
One document that swaps the lesson content meets both rules, and the
environment keeps running across every lesson change.

#### Exception: a runtime that starts fast on a phone

On 2026-12-22 the owner decided that a course whose runtime starts fast on a
phone may start a fresh machine on each lesson page, in place of keeping one
running across lessons. Each lesson may then be an HTML document of its own.
All of these must hold:

- **Fast on a phone.** On a freshly opened lesson page, with the runtime's
  files already downloaded, the runtime is ready within 2 seconds of the
  start, and the first program's result appears within 3 seconds of selecting
  Run. Both are the median of 5 page openings on a real phone that is three or
  more years old. The two targets above hold as well. The owner
  accepted these two limits on 2026-12-22.
- **Measured and recorded.** The course records both times, the phone, the
  browser and the runtime's version, and measures again when it takes another
  runtime version. A time from a computer, or from a browser that imitates a
  phone, does not count.
- **Work is kept.** Code, results, answers and progress are saved before the
  page closes, and are there when the learner returns. Leaving a page stops
  its machine, also while it starts or runs a program, and loses none of them.
- **Lessons stand alone.** No lesson needs a file or a setting that an earlier
  lesson left in the machine. A lesson that needs one provides it.

One page still owns one machine at a time, and every later run on that page
reuses it. A course that has not measured its runtime, or misses a limit,
keeps one document and one running environment. So does a course on a runtime
that starts slowly, such as `runtime-linux`.

A service worker is not a home for the environment: the browser may stop it at
any time. A SharedWorker's lifetime and support are not reliable enough on
mobile to be the only guarantee **(C++ Lab)**.

## Two kinds of environment

The manager does not care what the environment is. It receives a backend
factory and talks to the result through one message protocol.

| Backend | What it is | Startup | Per run |
| --- | --- | --- | --- |
| Worker | A module worker holding the compiler and runtime, as in the source course | Load and instantiate the toolchain | Fresh program state in the resident toolchain |
| Machine | An emulated machine, booted or restored from a snapshot; one per reading window, shared by every terminal and every lesson in that window | Restore the snapshot (or boot) | One command run in the machine |

The worker protocol is the source course's, unchanged. A machine backend
adapts a machine object with these methods to that protocol:

| Method | Required | Meaning |
| --- | --- | --- |
| `restore` | One of these two | Start from a snapshot; preferred when present |
| `boot` | One of these two | Start from nothing |
| `exec` | Yes | Run one request; resolves to its result |
| `destroy` | Yes | Release the machine; called at most once, when the environment stops |
| `memoryBytes` | No | The machine's own allocation, for resource reporting |

The [shell README](../platform/shell/README.md) gives the exact signatures.

## Lifecycle

| State | What is resident or executing | Actions offered |
| --- | --- | --- |
| Stopped | Nothing; lightweight configuration may remain | Run, or Start from the header |
| Starting | The environment is loading, booting or restoring | Stop run; Stop startup for a header start |
| Compiling | The current source is being compiled | Stop run |
| Running | The learner's program is executing | Stop run |
| Ready | The environment is resident with no job | Run, or Free memory |

The header badge shows availability: neutral before startup and after a
release, busy while starting or working, ready when resident, and unavailable
only for a genuine failure to start. A program error leaves the environment
ready. Ready means the tools are resident in this window. It does not mean the
course is saved offline, and it says nothing about physical hardware.

### Start on first use, or prepare from the header

- **Run starts the environment automatically.** No separate start step is
  needed.
- **Start in the header prepares without running.** It sends only a prepare
  request and never executes lesson code. Preparation leaves the console, the
  completed-run count and the last run time unchanged. Its ready message is
  "Ready to compile and run your code." (configurable per course).
- **Run during preparation queues one run** behind it. Stop cancels both the
  preparation and the queued run. A startup error reaches the waiting lesson.
- **Opening the runner panel does not start the environment.**

### Start while the learner reads

On 2026-12-28 the owner decided that a course whose learners come to run
code starts its environment when a lesson opens, as the network lab does,
so the first Run does not wait. A learner who only reads is better served
by a book. Such a start must keep to all of these:

- **Only where the learner runs code.** A lesson page with a Run control
  starts it. A contents page, a home page or a page of reference does not.
- **Quietly.** The course asks the runner for a quiet start. Nothing covers
  the page: the [first-start introduction](#first-start-introduction) waits
  for the learner's first Run or header Start, so its warnings still come
  before the first program runs.
- **Nothing more than a Run would fetch.** The start downloads only what
  the runtime's normal start downloads, and keeps it as decision 46 of the
  runtime release contract says. Not when the browser asks to save data.
- **The learner's choices stand.** Once in a reading window: after an idle
  release, Free memory or Stop, the environment waits for the learner.
- **The page says what it does.** A line near the top of the lesson says
  what the environment is doing, from the runner's own state. While the
  environment is stopped it offers the start. The line keeps one height in
  every state, so nothing under it moves.

A start may also warm the tools, for example with a throwaway build,
before the environment is called ready. Such work is part of the start: it
counts as no run, sets no run time and never shows lesson code.

#### How a course builds it

C Foundry (`site/linux-line.mjs`) does all of what follows. The xv6 lab
(`src/machine.mjs`) starts quietly when the browser is idle, keeps
Save-Data and reserves the line's height. What they learned:

- **Start when the browser is idle.** Wait for `requestIdleCallback`,
  with a timeout of about a second, and for the tab to be visible. Then
  call `runner.start({quiet: true})`. Check again just before the call:
  the learner may have chosen Run, or the browser may have stopped the
  environment, while the start waited.
- **Cancel a start that has not begun when the learner leaves.** In a
  course that changes lessons without loading a page, keep a token for
  the start that is due. Clear it when the lesson's line is removed, and
  make the waiting start check its token and that the line is still on
  the page. Without this, a start can run after the learner has gone to
  a contents page.
- **A failed quiet start opens no dialog** while no Run waits for it. The
  runner sends no recovery event for it. The line gives the runner's
  reason, and the next Run starts again. If the learner chose Run during
  the start, the start is no longer quiet: a failure then opens the
  recovery dialog, where the backend offers one.
- **Take the line's words from the runner's state, not from a timer.**
  One sentence for each state: starting, ready, running a program,
  stopped, failed. While stopped, the line ends with the offer to start.
  Give the line a status role, so that a screen reader says each sentence
  once, and keep a download's percentage out of the status text.
- **Reserve the height of the longest sentence.** At 320 px that is
  usually two lines, for example `min-height: 2lh` after a fallback in
  `rem`, or a `min-height` in `em` with a fixed line height. Make the offer to start a link-sized button inline in the
  sentence, not a full button. With the shell's 48 px button height, C
  Foundry's line grew when the offer appeared. Hide the offer while a
  start is due.
- **Warm the tools in the start, if the first build is slow.** C
  Foundry builds one throwaway program while Linux starts, so the
  learner's first build does not pay for the compiler's first run.

#### How to test it

- **A test that needs an idle runner asks to save data.** A lesson now
  starts its environment on arrival, so a test that reads the header's
  idle badge or counts boots finds the environment busy. Add an init
  script to its browser context:
  `Object.defineProperty(navigator, 'connection', {configurable: true, value: {saveData: true}})`.
  Do the same for a shared check that a course runs against its pages.
- **One test shows the start itself.** It opens a lesson in a fresh
  context and checks that the environment starts with no dialog open
  and the offer hidden, and that the first Run opens the introduction.
- **Fail the start on purpose.** Make the start fail before the lesson
  opens, with no Run chosen. Check that the line gives the reason, that
  no dialog opens, and that the next Run starts again.

Verification items 11 to 15 below list what to check in a real browser.

### Proposed warning before idle release

The current shell provides header Start, the start while the learner
reads, automatic startup on Run and idle release. This warning is a
design proposal: one notice below the course header. An earlier
proposal also asked the learner on arrival whether to start. The [start
while the learner reads](#start-while-the-learner-reads) replaced it on
2026-12-28.

**Before idle release.** While Ready, show the notice once per deadline
when at most 60 seconds remain. With the default setting, that is 29
minutes after preparation or the last run finishes.

> **Browser Linux will stop in 1 minute to free memory.** Your code and
> results will stay here. The next Run will start it again.
>
> **Keep ready** · **Free memory now**

Show the actual remaining time, including when a tab becomes visible late.
**Keep ready** starts a new idle period of the selected length from now
in this tab. It leaves the saved setting, run count, results and last run
time unchanged. **Free memory now** uses the existing release action.
Taking no action lets the original deadline stand. Reading, scrolling
and changing lessons never extend it.

Use the [idle release](#idle-release) deadline for both the warning and
release. Recheck the current environment, state and deadline before
showing or acting on a warning. Clear it on a new job or release and
recalculate it on a settings change. If the deadline has already passed,
release and show the stopped status. A stale action must never restart
the guest or interrupt a job.

Keep the notice visible while scrolling. Reserve space so it never covers
the editor, lesson text or controls.
Do not move focus on arrival or stack a notice over a dialog. Announce
each notice once via a polite status region, with keyboard-accessible
buttons outside the live text. Keep countdown ticks silent.

### Reuse across lessons

After startup, every later run in the window reuses the environment,
including runs from other lessons. With a
[fresh machine on each lesson page](#exception-a-runtime-that-starts-fast-on-a-phone),
every later run on that page reuses it. The source course's browser test checks
one worker across two lessons; the shell demo checks the same across two hash
routes.

### Fresh per run, retained between runs

| Fresh for every run | Retained while ready |
| --- | --- |
| Program state: for the source course, a new Python namespace and a new simulated GPU device | The loaded toolchain: Pyodide, NumPy, Numba, the compiler and the compiled simulator module |
| Program and device allocations | Nothing that a program created |
| Output and errors | Last successful run time, in this window only |

Nothing a program allocates may carry into another run as experiment state.
For a machine backend, the course decides what "fresh" means (for example a
new shell, a clean working directory or a restored snapshot) and states it.
The shell cannot enforce it.

### Stop, errors and timeouts

| Event | Environment afterwards |
| --- | --- |
| Program error (the program ran and failed) | Kept and ready |
| Stop run or Stop startup | Terminated; needs startup again |
| Startup failure or missing runtime files | Terminated; recovery dialog |
| Crash | Terminated |
| Run time limit | Terminated |

The run limit is 90 seconds in the source course, including startup and any
wait for a header preparation. The message names the configured limit.

On 2026-12-20 the owner set separate limits for a machine backend, such as a
Linux guest. Each message names its own limit.

- **Startup:** at least 2 minutes, and at least ten times the slowest
  measured time from start to first build. It never counts against the
  learner's program.
- **Build:** 120 seconds.
- **Program run:** set per lesson, 30 seconds by default, and stated beside
  the run control.

A worker backend keeps the 90-second limit.

### Idle release

- The default idle period is 30 minutes. The runner panel offers 5, 15, 30
  and 60 minutes.
- The choice is saved in the browser for this course, separately from course
  work.
- The period counts from the end of the last operation. Changing the choice
  counts from that same moment, so shortening an expired period releases an
  idle environment at once **(C++ Lab; the shell implements it)**.
- The idle policy never interrupts a running job. The run limit still applies.
- Browsers suspend timers in hidden tabs. The deadline is checked again on
  focus and visibility changes; it is best effort, not exact.

**Free memory** terminates the environment now and keeps editor text and
results.

## Resource reporting

Report only what is measured, and say what each figure excludes.

- **Memory** is the WebAssembly linear memory the environment allocated, read
  from the memory objects it declares (imports and exports). Never enumerate a
  dynamic linker's import proxies to find them; that can change symbol
  resolution. For a machine, report the machine's own allocation if it
  exposes one.
- Say **Unavailable** when the figure cannot be determined. Never estimate.
- Report zero after Free memory or any termination.
- The figure excludes JavaScript objects, compiled modules, other tabs and
  browser overhead. It is not total device memory and not a CPU percentage.
- **Last run** is wall time on the learner's device from the accepted Run
  request to its result, including startup, any wait for a header preparation,
  compilation and execution. It is not GPU time.
- Preparation, failed programs and cancelled runs do not replace the last
  successful time.
- Do not show a CPU percentage. Browsers have no accurate per-runner API
  **(C++ Lab)**.

## First-start introduction

The first startup in the browser opens one native modal introduction at once,
whether it came from the header or from Run. A quiet start, which a course
makes while the learner reads, does not open it, and nor does a lesson's
own preparation after it. It opens at the learner's first Run, even while
that start is still under way, or at a header Start once it has stopped.

- The page is dimmed and inert behind it. Startup, and any requested run,
  continue behind the dialog. The introduction is not a second confirmation.
- It closes only on Back to lesson, Code runner or Escape. A backdrop
  click does not close it, and it never expires.
- Only the learner's own dismissal counts. When the recovery dialog takes its
  place after a failed start, it opens again at the next start.
- Dismissal is stored in browser storage, so Start, then Ready, then Run does
  not show it again. A run queued during preparation does not show it again.
- Its first line says what the runner is doing now, from the runner's own
  state: starting, building or running. How a run ended comes from the
  course's reply. Without that it says only "Finished". After a header
  start it gives the next step. After a run it points to the lesson. The
  [header and controls design](header-and-controls.md#first-start-introduction)
  lists the phases.
- In a course that runs a guest it also says "Use trusted code only. Keep
  secrets out of the guest.", in plain sight, before the first program runs.
- Keyboard focus returns to the control that started it. See the known
  limitation in the [header and controls design](header-and-controls.md#known-limitations).

CUDA C++ Lab replaced a corner notice shown after the first run with this
modal at the first startup, after one learner reported on Android that the
notice appeared late and was easy to miss **(C++ Lab)**.

## Failure and recovery

Missing, failed or incompatible runtime files are an infrastructure failure,
not a fault in the learner's code. The runner reports such a failure with a
runtime-load flag, and the course shows the recovery dialog.

- A persistent native alert dialog with a dimmed backdrop. It never stacks on
  another modal and never disappears on a timer.
- Actions: **Reload lesson** and **Stay on lesson**. The course gives the word
  for its page; without one the dialog says "page". After Stay, the next run
  really tries again, with the learner's code as it is. Escape stays and returns
  focus to the control that started the run.
- Reload first saves source, case, prediction, results, open sections and
  scroll position through the course's save hook. A failed save cancels the
  reload and explains how to keep the work. CUDA C++ Lab also cancels the
  reload while a run is active **(C++ Lab)**; the shell dialog leaves that to
  the course's save hook, which may refuse.
- Reload needs a connection and never runs code automatically.
- The last genuine result is kept. Ordinary program and compiler errors stay
  in the lesson's console.
- The same dialog serves a header start and a lesson run.

## Saved work and restart

The environment never owns saved work. A course keeps drafts, per-case
programs, restore history, predictions, selections, completion and previous
results in its own storage, with their source. Freeing memory does not clear
results. Nothing reruns automatically after a restore or an update.

A restart to apply an update asks every open tab to save a separate session
snapshot first. A busy runner refuses the restart. See the
[offline and update design](offline-update-design.md#coordinated-restart).

## What a course supplies

| Item | Example in the source course |
| --- | --- |
| App id and name | The values in `presets/cuda-python-lab.mjs` |
| Backend factory | A worker built from its run worker module |
| Save hook for the recovery dialog | The restart participant's save function |
| Run label and course text | Run, plus CUDA-specific panel and introduction text |
| What is fresh per run | A new namespace and device per run |
| Embedded-view test | Lesson frames marked as workbenches do not own a runner |
| A lesson-change event | Dispatched by the router on each route |

## Verification

Check each of these with real code in a real browser:

1. Header Start prepares without running: no output, no run count, no run
   time.
2. The introduction appears once, from either entry point, and not again
   after Start, Ready, Run.
3. Run during preparation runs once, with one environment.
4. Two lessons reuse one environment, with fresh program state per run.
5. Stop during startup, compilation and execution; a crash; a timeout; a late
   reply from a stopped environment; each recovers on the next run.
6. Idle release after the chosen period, including a changed and a shortened
   period, and no release during a run.
7. Free memory reports zero and keeps editor text and results.
8. Memory shows Unavailable when it cannot be measured.
9. The recovery dialog: Escape and focus return, blocked reload when saving
   fails, no automatic run after reload.
10. Keyboard use of the panel and both dialogs, both themes, phone and desktop
    widths.

For a course that [starts while the learner reads](#start-while-the-learner-reads),
also check:

11. A direct lesson link on a phone, on a first visit: the environment
    starts with no dialog, and the first Run opens the introduction before
    the program's result.
12. A browser that asks to save data starts nothing until Run.
13. A start that fails: the line gives the reason, no dialog opens, and
    the next Run starts again.
14. A lesson change, or a move to a contents page, while the start is
    still waiting: no start runs after the learner has left.
15. The line keeps one height at 320, 390 and 1280 px, in every state,
    including while the offer to start shows.

For the proposed warning before idle release, with a five-minute setting,
warn at four minutes. Select **Keep ready** at 4:30 and verify the next
warning at 8:30 and release at 9:30. Repeat with a run during the warning
and with a hidden tab returning after expiry. Check that keyboard focus
stays in the editor and a screen reader announces the warning only once.

These are functional checks. They do not establish learning effectiveness or
performance on a physical device.
