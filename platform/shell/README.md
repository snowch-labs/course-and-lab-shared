# @lab-platform/shell

The app shell for browser course labs: the shared execution environment, the
header controls and their forms, Settings with the verified offline release
and its service worker, and the optional Manuals control.

Version 0.1.0. Extracted from CUDA Python Lab at `3ced65a` (identical at main,
`445a594`, for every extracted file); see [the extraction report](../docs/extraction-shell.md)
and `manifest.json`. The Manuals control is **new**, not extracted. In
`manifest.json` a file is `extracted`, `new` (written here, MIT), or
`third-party`: someone else's work copied in unchanged, such as the manual
pages of the reader's test fixture, with its source (`owner/repo@commit:path`),
that file's sha256 and its licence.

Designs:

- [Shared execution environment](../../docs/shared-environment-design.md)
- [Header and controls](../../docs/header-and-controls.md)
- [Offline copy and updates](../../docs/offline-update-design.md)

## Layout

| Path | Contents |
| --- | --- |
| `src/config.mjs` | One configuration per course; storage names a configuration uses |
| `src/backends.mjs` | Worker and machine backend factories |
| `src/code-runner.mjs` | The environment manager |
| `src/settings-choice.mjs`, `src/slow-build-offer.mjs` | A course's own choice in Settings, and the offer to switch after slow builds |
| `src/course-reset.mjs` | Start the course again: clears the learner's work in one course, with Undo |
| `src/calculator.mjs`, `src/calculator-panel.mjs`, `src/calculator-math.mjs`, `src/calculator.css` | **New.** [The Calculator control](#calculator-new) |
| `src/chapter-end.mjs` | **New.** [The end of a chapter](#the-end-of-a-chapter-new): the way to tell what was unclear, and the question about a star |
| `src/work-file.mjs` | Export work and Import work: the learner's work in one course to a file, and back |
| `src/code-runner-host.mjs` | Header control, runner panel, first-start introduction, recovery wiring |
| `src/code-runner-settings.mjs` | Idle choices, preference keys, formatting |
| `src/runtime-recovery.mjs` | The recovery dialog |
| `src/program-input.mjs`, `src/program-input.css` | **New.** The field for typing into a running program, and the loop that follows the program |
| `src/program-files.mjs`, `src/file-tabs.mjs`, `src/file-tabs.css` | **New.** [A program of several files](#a-program-of-several-files-new-component): the one text with a `#file` line before each file, and the tabs above the editor |
| `src/header-controls.mjs` | Icons, labels and badges for header controls; the Settings control, its panel and the theme choice |
| `src/offline.mjs` | Offline copy part of the Settings panel, and the offline client |
| `src/restart-participant.mjs` | The page side of the coordinated restart |
| `src/service-worker.js` | Service worker source; the build prepends its configuration |
| `src/build-offline.mjs` | Build step: release manifest, immutable copies, Settings markup, `sw.js` |
| `src/retain-releases.mjs` | Build step: keep prior releases on the host |
| `src/course-files.mjs`, `src/course-copy.mjs`, `src/course-worker.js` | **New.** The list, the saved copy and the service worker of [a course of small pages](#save-a-course-of-small-pages) |
| `src/course-offline.mjs`, `src/course-offline.css` | **New.** The Settings part of [a course of small pages that pins no runtime](#a-course-without-a-runtime) |
| `src/release-contract.mjs`, `src/release-metadata.mjs`, `src/media-range.mjs` | Shared by page, worker and build |
| `src/manuals.mjs`, `src/manuals.css` | **New.** The Manuals control |
| `src/manual-reader.mjs`, `src/manual-reader.css` | **New.** [The manual reader](#a-manual-set): whole pages of a course's manual set, in the Manuals panel or on a page of its own |
| `src/lesson-start.mjs` | **New.** Folds the text above the steps into one line in the step with a program of its own |
| `src/course-parts.css` | **New.** The parts that every course has: colours, type, page frame, home page, chapter page and the four lesson steps |
| `src/*.css` | Styles for the above. The colour names come from `course-parts.css`, or from the course until it uses that file |
| `presets/cuda-python-lab.mjs` | The configuration that reproduces CUDA Python Lab |
| `demo/` | A three-lesson hash-routed demo course used by the browser tests |
| `tests/` | Unit and browser tests; `header-and-intro.test.mjs` covers the one-row header and the first-start introduction; `header-controls.cjs` is the source course's served-site check |
| `demo/course/` | Every part of `course-parts.css`, on five pages without a build |
| `scripts/course-style.mjs` | **New.** Checks that a course keeps the shared style |
| `scripts/manifest.mjs` | Checks `manifest.json` and audits it against clones |
| `licenses/NOTICES.md` | Copyright and licences |

The browser modules import each other by relative path. A course copies
`src/` beside its own modules (the demo copies the files flat).

## Course style (new)

`course-parts.css` styles what every course has. Load it after the shell's other
sheets and before the course's own sheet:

```html
<link rel="stylesheet" href="shell/course-parts.css">
<link rel="stylesheet" href="course.css">
```

The class names are the interface, and the pages in `demo/course/` show each of
them in use. The [design page](../../docs/design/course-style.md) says why each
part looks as it does. A course's own sheet holds two things:

- its accent, `--accent` and `--on-accent`, light and dark, written as `#rrggbb`
- the parts that it alone has, each with a class of its own, in the shared colours

```css
:root{--accent:#1f5a96;--on-accent:#ffffff}
@media(prefers-color-scheme:dark){:root:not([data-theme]){--accent:#9cc8ff;--on-accent:#0b1a2b}}
:root[data-theme=dark]{--accent:#9cc8ff;--on-accent:#0b1a2b}
.registers{border:1px solid var(--soft);background:var(--paper)}
```

The code shrinks so that a line of 36 characters fits a narrow phone. A course with
shorter lines sets `--code-fit` on `:root` in its own sheet, so that its code stays
larger. The value is (its longest line + 3) x 0.605.

A phone or a browser can make text larger, and then a line of code is not 24px high.
So a mark behind a line gets no height or place in pixels. Put it in `.marks`, first
in `.editor`: one line break for each line above it, then the `.marker` with one line
break for each line that it marks.

```html
<div class="editor"><div class="marks" aria-hidden="true">


<div class="marker is-look">
</div></div>
```

This marks line 4. The program must not get a height in pixels either. Give it one
row, and it is as high as the line numbers beside it. After the last number, add an
empty line if the program ends with a line break, and 16px of padding if a line is
wider than the editor, for the scrollbar.

`--line` is for the edge of a control, and `--soft` for a card or a rule between
rows. If a part needs a colour that is not there, add it to the shared sheet.

Run the check on the built site, from the shared checkout that the course pins:

```sh
node .work/shared/platform/shell/scripts/course-style.mjs --own course.css .work/site
```

It fails when the own sheet styles a shared part or a plain element, or holds a
colour other than the accent. It also fails for a page with a look of its own, a
class that no sheet knows, a changed copy of a shared sheet, or an accent that is
hard to read. It reads pages and sheets, not scripts, so it does not see a class
or a style that a script sets. It cannot see whether a page looks right. The
pages of a manual set keep every rule but one: their classes are mandoc's or a
documentation tool's, so a class that no sheet knows is not an error there. A
page counts as one only if a folder's `index.json` lists it inside that folder
(the reader's path rule, so no `..`), it is a fragment, not a whole document,
and it ends with an element whose id is `licence-notice`. Every other page,
including the reader's own page, is checked in full.

## Configuration

```js
import {defineShell} from './config.mjs';

export const shell = defineShell({
  appId: 'network-lab',          // lowercase, digits, hyphens; names every key
  appName: 'Network Lab',
  runner: {runLabel: 'Run', introVersion: 1, text: {}, messages: {}},
  appStatus: {baseMeta: 'gpu-base', releaseMeta: 'gpu-release'},
  restart: {stripParams: ['download', 'gpu-release'], snapshot: {}},
  offline: {entryModule: 'offline.mjs', recoveryPage: {}, text: {details: []}},
  header: {},
  manuals: {references: {/* route: [entry, ...] */}},   // optional
});
```

`defineShell` copies the app id (and name) into each section, so each section
can be passed straight to its mount function. Every storage key, cache name,
event name, download ID and the runner's global name derive from the app id;
`storageNames(config, baseHref)` lists them. Two courses with different app
ids share nothing. The defaults keep CUDA Python Lab's meta names and query
parameters; the course-specific text has neutral defaults, and the CUDA text
is in the preset.

| Section | Used by | Main options |
| --- | --- | --- |
| `runner` | `mountCodeRunner` | `createBackend` (required), `save`, `embedded`, `globalName`, `headerTargets`, `editorSelector`, `runLabel`, `introVersion`, `keys`, `sources`, `stripParams`, `timeoutMs`, `messages`, `text` |
| `appStatus` | `mountAppStatus` | `baseMeta`, `releaseMeta`, `downloadParam`, `header`, `text` |
| `restart` | `createRestartParticipant` | `stripParams`, `snapshot` (`lock`, `details`, `controls`, `restoreSkip`), `text` |
| `offline` | `buildOffline` | `entryModule`, `insertBefore`, `baseMeta`, `releaseMeta`, `releaseParam`, `downloadParam`, `recoveryPage` (`lang`, `themeKey`, `subtitle`), `text` |
| `manuals` | `mountManuals` | `references` (map or function) or `reference`, `set`, `runInTerminal`, `getRoute`, `headerTargets`, `text` |

A course wires them up at load:

```js
import {mountCodeRunner} from './code-runner-host.mjs';
import {workerBackend} from './backends.mjs';
import {createRestartParticipant} from './restart-participant.mjs';

const participant = createRestartParticipant(shell.restart);
const runner = mountCodeRunner({
  ...shell.runner,
  createBackend: workerBackend(new URL('./run-worker.mjs', import.meta.url)),
  save: participant.saveReadingState,
});
```

The Settings entry module calls `mountAppStatus(shell.appStatus)`. The build
calls this after writing the course:

```js
await buildOffline(outputDirectory, {commit, date}, shell.offline);
```

The router dispatches the lesson-change event (`appId` followed by
`:lesson-changed`) on every route change. A lesson attaches to the runner with
`configure`, `execute` and `detach`, as `demo/app.mjs` shows.

### The first-start introduction

A course that starts the environment while the learner reads calls
`runner.start({quiet: true})` ([Start while the learner reads](../../docs/shared-environment-design.md#start-while-the-learner-reads)).
A quiet start does not open the introduction, and nor does a lesson's own
preparation after it. The learner's first Run opens it, even while the quiet
start is still under way, and then follows that run; so does a header Start
once the runner has stopped. `runner.job.quiet` is true while a quiet start is the job.
A quiet start that cannot load the runtime opens no recovery dialog either:
the learner's next Run tries again, and shows it if that fails too.

The dialog's first line says what the runner is doing. The shell works the
phase out from the runner's state, and the end of a run from what the course's
reply says ([How a run ended](#how-a-run-ended)). A course's own words go in
`text.introStatus`:

| Key | Shown when | Source of the phase |
| --- | --- | --- |
| `starting` | A run is waiting for the environment to start | `runner.state` is `starting` |
| `preparing(mode)` | The learner pressed Start in the header | The job is a preparation |
| `building` | The program is being built | A stage with phase `compiling` |
| `running` | The program is running | A stage with phase `running` |
| `done` | The run was a success | The reply's `outcome` |
| `program-failed` | The program ended with an error or a signal | The reply's `outcome` |
| `timed-out` | The program was stopped at the course's time limit | The reply's `outcome` |
| `no-compiler` | Nothing was built, because there is no compiler | The reply's `outcome` |
| `build-failed` | The program did not build | The reply's `outcome`, or `compileError` |
| `finished` | The run ended and the reply does not say how | A reply without an `outcome` or an error |
| `run-failed` | The run ended with an error and the reply does not say which | `programError` without an `outcome` |
| `start-failed` | The environment could not start | A failure before the program could run |
| `failed` | The environment stopped during the run | Any later failure or time limit |
| `stopped` | The run was cancelled | The runner was released, or the reply's `outcome` |
| `prepared` | Ready after Start in the header | The preparation ended |

The default words are in `defaultText.introStatus` in
`src/code-runner-host.mjs`. The dialog passes on the backend's phases, so a
backend must name them: `stage('Compiling…', 'compiling')`. `runner.outcome`
holds how the last start or run ended. A lesson preparation's own stage text
is shown as it is.

`introStatus` replaces the earlier `introPreparing`, `introRunning`,
`introReady` and `introAfterRun`. The shell ignores those now and names them in
a console warning, so a course moves its words over when it updates.

The status stays in view while the text scrolls. The buttons and the source
line do too where they fit under it, which the shell measures.

#### How a run ended

The shell cannot tell a crash from a success: the exit status and the time
limit belong to the course. So the final reply of a run says it, in `outcome`:

| `outcome` | Send it when |
| --- | --- |
| `done` | The program was built, ran and ended with status 0 |
| `program-failed` | It ran and ended with another status or a signal |
| `timed-out` | It ran and the course stopped it at its time limit |
| `build-failed` | The compiler refused it, or did not finish |
| `no-compiler` | Nothing was built, because the compiler is not available |
| `stopped` | The learner cancelled the build or the run |

```js
return {...result, outcome: result.expired ? 'timed-out' : result.status ? 'program-failed' : 'done'};
```

- Without `outcome` the dialog says "Finished. Go back to the lesson to see
  the result." with a neutral mark. It never claims a success that the course
  did not claim. An unknown value counts as missing and gives a console
  warning.
- `done` does not count in a reply that also has `compileError` or `error`.
- The field changes the dialog, `runner.outcome` and the run time in the
  panel. Only `done` sets that time. A failed, timed-out or stopped run keeps
  the time of the last success. A reply without `outcome` or an error sets it
  too, because the shell cannot tell. The lesson still gets the whole reply.
- `replyOutcomes` in `src/code-runner.mjs` lists the values.

**The two safety warnings.** With `sources`, the introduction also says "Use
trusted code only. Keep secrets out of the guest.", right under the status line.
Translate it with `text.introWarnings`. Do not remove it. A learner who closed an
earlier introduction does not see a new one, so raise `introVersion` in the
course release that takes this version of the shell. The dialog counts as seen only when the
learner closes it. After a failed start that put the recovery dialog in its
place, it shows again at the next start. With `sources`, `mountCodeRunner`
throws when no `headerTargets` element is on the page, because the dialog
could not show. A course that runs a guest without `sources`, or starts it
without `mountCodeRunner`, gets no warnings from the shell and must show both
beside its own start control. The page keeps the two
warnings as static text at the start of its source block's content
([contract](../../docs/design/runtime-release-contract.md#its-own-html)).
Both warnings are in view when the dialog opens, from 320 by 568 px and up to
200% text. With very large text on a small phone the shell puts them before the
status line. It settles the order when the dialog opens and again only when the
screen or the text size changes.

**The recovery dialog.** Its buttons read "Reload page" and "Stay on page". A
course whose pages are lessons passes `text: {recoveryPlace: 'lesson'}`. The
dialog says to stay and run again first, and to reload if that does not help.

**Source and licences.** Pass `sources: true` to show the links of the page's
`#source-and-licences` block in the dialog, in one line that is closed by
default. `sources: {block, labels}` names another block, or gives labels by
file name:

```js
sources: {labels: {'complete-corresponding-source.tar.gz': 'Complete source for the Linux system'}},
```

- A label comes from `labels`, else from `data-label` on the block's own
  link. The file name follows it in brackets. With neither, the link keeps the
  block's own text, so a block that already reads "Complete source for the
  Linux system (complete-corresponding-source.tar.gz)" needs no option. The
  shell never makes up a label.
- Addresses are copied unchanged. Links inside a `hidden` element are left out.
- The shell handles Tab for the actions, the line and its open links. A course
  that built this list itself deletes that code, or the links show twice.
- If the page has no such links, `mountCodeRunner` throws and no runner is
  mounted.

### The header's one row

`mountHeaderControls` and `app-status.css` keep the header on one row from
320 px. A course's header needs a home link (`.brand` or `data-home`) with a
mark (an image or an `aria-hidden="true"` element) and the name as text, and
`data-subtitle` on the subtitle. The controls sit in one `nav` or
`.header-actions` element. Pass `brandSelector` for another home link, or
`null` to leave it alone. A long name takes two lines and is then cut short on
screen; the whole name stays in the link for a screen reader. Below 480 px the
shell measures the name and shows it whole, on two lines at most, or not at
all; the source link gives up its icon where that makes the difference. Below
640 px the shell gives the header 8 px side margins, whatever the course's are.
At 320 px, four controls leave about 93 px for the mark and the name. Check a course at 320 px with
`tests/header-controls.cjs`.

### The Settings control

`mountHeaderControls` turns the course's `#app-status-open` button into one
gear, and its dialog into the Settings panel. The ids keep their older names,
so that courses and their tests go on working. The dialog is the one the button
names in `aria-controls`, or `#app-status-dialog`. The shell sets its title and
puts the theme group first. Everything else in the dialog stays as it was.

```js
mountHeaderControls({baseMeta: 'my-course-base', themeKey: 'my-course-theme'});
```

With `defineShell`, put `themeKey` in `header`. `mountAppStatus` passes it on,
and the offline recovery page reads the same key.

- **Theme.** Without `themeKey` the choice is stored under the app's base path
  followed by `:header-theme`, as before. The values are `light` and `dark`. Same as device removes
  the key. A script in the page's head that applies the stored theme early
  needs no change.
- **The offline copy.** Its status shows as the badge and in the control's name.
  The words are in `text.states`.
- **A choice of the course's own.** Use `mountSettingsChoice`, below. The place
  is between the theme and the offline copy, and takes no room while it is
  empty.
- **Without App status.** A course that passes `themeKey`, or has a theme
  control in its header, gets the gear and a panel that holds the theme.

A course written for the separate Offline and Theme controls still works:

| The course has | What happens | To move on |
| --- | --- | --- |
| No theme control, as C Foundry | Nothing to do. Stored choices are kept. | Nothing |
| A theme button | It leaves the header and the panel presses it. Light and Dark only, with a console warning. | Delete the button and its handler, pass its storage key as `themeKey`, and set `insertBefore` for `buildOffline` |
| A theme list (`select`) | It leaves the header and the panel sets it. All choices stay. | As above, if the values are `light` and `dark` |
| A theme button and `themeKey` | `themeKey` is ignored, with a warning | Delete the button |
| `text.offline`, `status`, `offlineLabel` or `switchTo` | Ignored, with a warning | Use `text.settings`, `text.themes` and `text.states` |
| An App status button without a dialog the shell can find | The theme control stays in the header, with a warning | Name the dialog in `aria-controls` |

`buildOffline` puts the button before `insertBefore`, which is still the old
theme button by default. The demo uses a `<!-- settings -->` comment. The build
warns if no page has the text.

#### A course's own choice

`mountSettingsChoice` adds a labelled group of choices to the panel. Call it
after `mountHeaderControls`, on every page that has the panel. The course stores
the choice and acts on it. The shell stores nothing.

```js
const row = mountSettingsChoice({
  id: 'compiler',
  label: 'Compiler',
  options: [
    {value: 'gcc', label: 'GCC', description: 'The usual choice. Points out more mistakes in your code.'},
    {value: 'tinycc', label: 'TinyCC', description: 'Builds faster. Points out fewer mistakes.'},
  ],
  value: chosenCompiler(),
  onChange: value => chooseCompiler(value),
  note: 'GCC 12.2 and TinyCC build your programs.',
});
```

- `onChange` runs for each choice the learner makes, at once. If it returns
  `false`, the choice was not kept: the group goes back and says so.
- `row.set(value)` shows a change made elsewhere, for example in another tab.
  It does not call `onChange`.
- `row.note(text)` changes the line under the group. Use it to say "This
  lesson always uses GCC." The setting stays as it is. The course picks the
  compiler for each build, so such a lesson must build with GCC whatever the
  setting says.

#### The offer after slow builds

`mountSlowBuildOffer` shows one notice under Output after three slow builds in a
row, with Switch and Not now. It needs `app-status.css`.

```js
const slow = mountSlowBuildOffer({
  appId: 'my-course',
  after: () => document.querySelector('#output'),
  available: () => tinyccReady() && chosenCompiler() === 'gcc' && !lessonNeedsGcc(),
  onSwitch: () => { chooseCompiler('tinycc'); row.set('tinycc'); },
});
// After each build that used GCC:
slow.built(buildMs);
```

- Report the time of the build alone: from the moment the compiler starts to
  the moment it ends. Leave out the start of Linux, the wait for it and the
  program's own run. The shell cannot tell these apart, so the course measures.
- A build is slow from `slowMs`, 8000 by default. `inARow` is 3 by default. A
  quicker build starts the count again.
- `available()` is asked when the offer would show. Return `false` when the
  faster compiler is missing or in use, or the lesson needs the other one.
- Not now is kept in this browser under `<appId>:slow-build-offer`, and the
  offer never shows again. The learner can still switch in Settings.
- The notice is announced politely and does not move the focus. While an offer
  to save for offline use is open, it waits for a later build.
- If `onSwitch` returns `false`, the notice says that nothing changed.
- An open offer goes when `available()` turns false. A choice made with
  `mountSettingsChoice` does this by itself. After any other change, such as a
  choice in another tab, call `slow.check()`.

## Backends

`createBackend` is a factory that returns a port: an object with
`postMessage(data)`, `terminate()`, and the `onmessage` and `onerror` handlers
the manager assigns. A dedicated Worker is a port.

- `workerBackend(url, options)` returns a factory for a module worker. The
  worker protocol is CUDA Python Lab's, unchanged: a request carries a type
  (prepare or run), the source, the run ID and the mode; the worker replies
  with stage messages, optional trace events and telemetry, then one final
  reply with output, error, program-error and runtime-load flags and the
  WebAssembly memory size.
- `machineBackend(createMachine, {stages})` adapts an emulated machine.
  `createMachine()` returns an object with:

| Method | Required | Contract |
| --- | --- | --- |
| `restore(context)` | One of the two | Start from a snapshot; used when present |
| `boot(context)` | One of the two | Cold start |
| `exec(request, context)` | Yes | Resolve with the final reply fields, `outcome` included ([How a run ended](#how-a-run-ended)); reject only for an infrastructure failure |
| `destroy()` | Yes | Release the machine; called at most once |
| `memoryBytes()` | No | Current allocation in bytes, or null |

The context holds an abort signal, a stage reporter, a crash reporter and
`telemetry()`, which reports a new `memoryBytes()` between replies. The
machine starts on the first request; requests run one at a time. By default a prepare
request only starts the machine. A rejected start is reported as a runtime
load failure, so the course shows the recovery dialog. Nothing is posted after
the environment stops.

### Prepare fixed lesson dependencies on a machine

For a machine backend, call `runner.prepareLesson(id)` when the route changes.
Use a stable, short identifier chosen by the course, or `null` for a lesson
without dependencies. Map routes to known recipes in trusted course code.
Navigation while stopped only selects the recipe. Start and the first Run
both work. A live machine prepares in the background as the learner reads.

```js
// In the route handler, after detaching the previous editor
runner.prepareLesson(route === 'using-libraries' ? 'sample-library' : null);

// In createMachine(), with a course-owned installer and verified inputs
machine.preparation = {
  async fingerprint(id, context) {
    if (id !== 'sample-library') throw Error('Unknown lesson recipe');
    return installer.checkInputs(context.signal);
  },
  async build(id, context) {
    context.stage('Installing the sample library…', 'starting');
    return installer.install(context.signal);
  },
  async verify(id, receipt, context) {
    return installer.checkInstallation(receipt, context.signal);
  },
};
```

The course supplies the three installer methods. See the [private v64
exercise](../experiments/lesson-preparation/README.md) for a working adapter.

- Check inputs on every request. Return a lowercase SHA-256 digest over
  authenticated dependencies, including the recipe, toolchain, flags and
  runtime identity. A machine's immutable inputs can be pinned at boot.
  Reject unknown revisions. Exclude the learner's editable client.
- Build in a clean directory with only the selected trusted inputs. Return
  a receipt the host can keep in memory. Check installed content against
  that receipt after installation and before reuse. Return true on success,
  false to request one clean rebuild, and throw on trust failures. Changed
  inputs during a build or failed post-build checks stop the machine.
- One installation is remembered per machine. The adapter serialises
  preparation and execution. Only `exec` receives the program. Compile
  current edits on every Run. Use the original course checker for grading.
  Never use editor text as an installer command or trust a guest-writable
  receipt. A mutable guest cannot independently attest its own integrity.
- Honour the abort signal and runner time limit. Progress appears in the
  introduction and runner panel. One Run can wait for preparation. Later
  navigation coalesces to the latest recipe. Release discards preparation,
  and speculative work does not extend the existing idle deadline.

Use the matching runner and machine adapter together. The adapter accepts
the recipe through `postLesson(request, id)` internally. A plain message
cannot select a dependency by adding a `preparationId` field. Capture a
fresh copy of all nested editor inputs at the time the learner presses Run.
The adapter copies the request envelope, not the contents of nested objects.
Worker courses keep the existing protocol. Do not opt in on a Worker.

On resume, navigation checks for an expired idle deadline before preparing.
Run starts a fresh machine if needed. Keep drafts and earlier results in
the reading window and stop the guest on page exit. Pass the machine abort
signal into every fetch and reject stale completions. A stopped installation
and its queued Run are cancelled together. Wait for a new Run after retry.
A second fingerprint check prevents reusing files when inputs change during
verification. See the [private Fast session exercise](../experiments/emulator-lz4/fast/SESSIONS.md).

## Runtime frame (new component)

A course that pins a runtime release in `runtime.json` starts Linux through
the runtime's own `frame.html`, not a copy of the machine. The frame lives in
the runtime's folder on the same origin, so its files stay outside the
course's service worker scope (RRC-3).

```js
import {machineBackend} from './code-runner.mjs';
import {readRuntimePin, openRuntimeFrame, frameMachine} from './runtime-frame.mjs';
import {mountRuntimeOffline} from './runtime-offline.mjs';

// Keep the pin once it is read, and never keep a failure to read it.
let pinned = null;
const runtime = () => (pinned ??= readRuntimePin(new URL('runtime.json', document.baseURI)).catch(error => {
  pinned = null;
  throw error;
})).then(pin => openRuntimeFrame(pin.runtime_url));
const createBackend = machineBackend(() => frameMachine(runtime, {
  build: (guest, request) => guest.run(buildScript(request), request.input),
}));
// The course supplies the release's size, report address and offline archive
// for this version. The label names the version: a save is remembered by it.
mountRuntimeOffline({runtime, label: 'Linux v0.2.0-rc.3', bytes, report, archive});
```

- `readRuntimePin` accepts one runtime with a release tag, an `https` (or
  local test) address on the page's origin whose path ends in the tag's
  version, such as `/v0.2.0-rc.2/`, with no query. It refuses anything else.
  It also refuses `runtime-linux-v0.2.0-rc.1`, and says so in the console. The
  learner reads that the course needs an update, with no Try again and no reload
  dialog, because neither can help.
  That version saves its files in name order, so a paused save holds runtime
  files with few of their notices. **Do not release this shell on a course that
  pins v0.2.0-rc.1:** Linux would not start there. Move the pin to v0.2.0-rc.2
  or later in the same course release. `readRuntimePin(url, {allowRefused:
  true})` is for tests only. A copy of v0.2.0-rc.1 that a learner saved before
  still shows in Settings, with its size, links and Remove.
- `openRuntimeFrame` adds one hidden frame per page, the first time a build
  needs Linux, and keeps it across lesson changes. If the frame does not load,
  or Linux fails to start in it, the next run gets a new frame (`retry()`), so
  trying again works without a reload. It checks the sender and
  origin of every message. `call(cmd, args, onProgress)` rejects with a plain
  sentence. The frame's own error code is in `error.detail.frameCode`.
  `ready` fails if the frame's ready message names another version than the
  pin. If the frame loads but never says ready, for example because
  `frame.html` is missing, `ready` fails about 5 seconds later instead of
  waiting the full minute. `onEvent(listener)` receives the frame's events,
  which carry no `id`. `damaged` turns true when a reply reports the saved
  copy as damaged, and turns false again once a save completes. `entry` is
  what the site last said about this version in a start or a `status` reply,
  or null. A change of it comes as the event `site`.
- A learner may stop while Linux starts and run again at once. v0.2.0-rc.1 and
  rc.2 cannot end a start, so the new run waits until the old one is over and
  stopped. The lesson and the panel say so (`stoppingText`), and the run's time
  limit begins after the wait. If the old one has not ended after `stopWaitMs`
  (60 s), a new frame takes its place. A runtime that can end a start gets `stop` at once.
- `frameMachine` turns the frame into a machine for `machineBackend`, so Stop,
  Stop startup, Free memory and the idle release all stop Linux in the frame.
  The next build starts it again in the same frame. `exec` runs
  `tasks[request.task]` with a guest whose `run(script, input)` resolves with
  status, output, errors and whether the time ran out. An unknown task is
  refused. If the frame reports a `crash` event while Linux runs (rc.2 and
  later), the runner hears about it in plain words.
- `capabilities(hello)` works out what the frame offers from the fields its
  `hello` returns. v0.2.0-rc.1 sends none of these. From rc.2 the fields are
  `keep`, `sets`, `kept` and `tinycc`, and `status` adds
  `memory: {guest, emulator}`. The runner's memory figure is
  `memory.emulator`. The shell asks for it after each task and never holds
  the result for the answer, because `status` can wait on the network. From
  v0.2.0-rc.3 `features` names the newer commands. `console` is true when a
  program can take typed input.
- `mountCourseReset({appId, name, home, isWork, count, mark})` adds "Start the
  course again" to the Settings panel, before `#app-status-details`. `isWork(key,
  value)` says which `localStorage` entries are the learner's work; leave out
  settings, saved files and programs that are the learner's own. `count(keys)`
  gives the number of lessons. `mark(key)` gives what stays in an entry's place,
  for a course whose other open tabs know a restart by it. The copy for Undo is
  in `sessionStorage` under `<appId>:cleared-work`; without room for it the panel
  says so and asks once more.
- `mountRuntimeOffline` adds a Linux section to the Settings panel: status and
  warnings with a Report link, the size, Save for offline use with progress,
  which stays off until the size is known and the site says the version may
  be saved,
  one closed "Source and licences" line under the button with the source items and
  offline archive (RRC-8), with the source files under "Complete corresponding
  source for exactly this version:" as the contract words it, the clearing-site-data statement (OU-10), Verify,
  and Remove with its warning that other courses will download Linux again.
  This section sends no request when Settings opens. It then shows one line,
  the button "Show details and save" (`#runtime-look`), or "Show details" after
  an earlier save, the source items, and the statement on clearing site data. If
  a start on this page found damaged files, or a version that is withdrawn or
  suspended, the section says so before the button too. That button loads the
  frame and shows the rest, after 0.7 seconds at the earliest, so that a double
  tap changes nothing. A course's browser tests must press the button and wait
  until Save is visible. A course with its own offline copy (`mountAppStatus`)
  still asks its site for `release.json` when Settings opens. While a save
  runs or is paused, the details show at once. The `refresh()` that the function
  returns shows them too.
  One main button shows at a time: Save, Pause, Resume or Try again. While
  saving, one status line and the bar show the same count, and the header's
  Settings control shows busy. A visually hidden live region speaks at the
  start, at each tenth of the files or every 20 seconds, and at the end. With
  a complete copy there is a tick, the size and Remove, and no Save. A line
  beside Remove says that it affects other courses on the site;
  `save()` then does nothing. If the site's status warns, there is no
  Save, because the frame refuses to save a version the site
  no longer hosts.
  The runtime has no command that stops a save. So the save runs in a second
  hidden frame of the same version (`another()` of `openRuntimeFrame`), and
  Pause closes that frame; Linux in the first one goes on. The second frame is
  opened with the details, before the click, because the runtime saves only just
  after a click that the frame has seen. With v0.2.0-rc.2 and nothing kept, the
  panel does not open it, because that version's worker then fetches 260
  files. The save then runs in the first frame, and Pause replaces that
  frame. Pause goes away while Linux runs there. It is back when Linux stops or
  its start fails. A runtime object without `another()`
  still saves, without Pause. Pass `exportsWork: true` when Settings has Export
  work. The clearing-site-data line then speaks of work that was not exported,
  and otherwise of all the learner's work. After a start reports the copy as damaged, the panel shows
  it as incomplete, with "Save again to finish". The function throws if the
  page has no `.runtime-sources` links, because the source items must sit
  under Save (RRC-8). `labels` takes the same plain labels as `sources.labels`
  of `mountCodeRunner`; give both the same.
- With a frame that keeps as you go (runtime-linux v0.2.0-rc.2 and later,
  contract decision 46), the same section also shows the settings rows of the
  [offline design](../../docs/offline-update-design.md#settings-rows):
  - the "Keep Linux files from my visits" checkbox, only when the learner turned
    keeping off before, until Settings closes. It sends the frame's `keep` from
    the click;
  - what is kept, in whole megabytes. Kept files are never called saved: with
    nothing saved, the check, Remove and its question say "kept". With nothing
    kept there is no line;
  - Save with the size still missing. When the version has add-on sets, Save
    saves the core set first (`save({sets: []})`);
  - a line saying that the main save leaves out the add-ons;
  - the add-on sets behind one closed line, which names them and says which
    are saved or being saved. Inside, each has its short name, a link that opens the
    panel's source line, its own Save button and what that button downloads:
    the set, the core files still missing, and any add-on asked for before
    that is not complete, because the frame saves all of these. Pass
    `addons: false` when no lesson needs an add-on; the panel then does not name
    them;
  - "This browser may remove saved files…" when persistent storage was
    refused;
  - an older version that this course saved for the learner, until the new one is
    saved, directly under the source
    line, with its size and Remove after a question. It removes that
    version alone, and a running Linux goes on. The row links that version's
    release page, which has its source files, and its notices page where the
    copy has one. The address comes from the release link in the page's own
    source block, so that link must end in
    `/releases/tag/<runtime>-<version>`, with the names of the runtime's folders on the
    site. Another runtime's link is never used. v0.2.0-rc.2 cannot size a copy
    of v0.2.0-rc.1, so the shell adds up that copy's own manifest. If the copy
    is not whole, it shows the number of files instead.

  `tidy()` removes the files that a move to a newer version left on the device.
  Call it when a program has run; `built()` and a complete save call it too. It
  removes older versions of the same runtime only, and none that a course on the
  site saved or is saving (`<appId>:runtime:saved` and `:saving` in this
  browser). A copy that carries the runtime's own mark of a save, whole or
  paused, and any copy of runtime-linux v0.2.0-rc.1, stays until the learner has
  saved the new version. It uses the browser's storage itself, because the frame removes files
  only after a click. A course that still pins the older version downloads it
  again.

  Remove stops Linux first: it calls the course's `stop`, then the frame's
  `stop`, then `remove`, then the course's `course.remove()`. A running Linux
  would otherwise keep the files it reads next again.
- "Check saved files" shows only when something may be wrong with them. The
  space left shows only when less than 500 MB would remain after the save, or it
  will not fit. The mount also returns `verify()`, for a course that wants a check.
- Resume, and "Save again to finish", send the add-ons of the save that was
  paused or stopped again, for as long as the page is open. The frame notes them
  only once its notices are here, so an early pause would lose them.
- A save downloads only what the learner saw and agreed to. A frame that
  reports no sizes (rc.1) needs `bytes`. Without it Save stays off, and a console warning tells the
  course's author. The click reads
  the size again and sends nothing if it has grown. An interrupted save
  resumes at the next visit for the sets and size remembered in localStorage
  under `<appId>:runtime:saving`, and not at all without them. An offer whose
  save cannot resume may show again; Not now still hides one for good. It runs in
  the hidden frame for saves, where clicks do not count while it lasts: rc.2 would
  take a click at the wrong moment for a request to save everything. If that frame
  does not load, the save waits for the next visit. Where the browser has locks, two tabs do not save the
  same version at once, and a tab never forgets a yes while another tab's save
  runs. It is forgotten only after two readings of the device agree that it no
  longer fits.
- Every wait has a limit: `waitMs` (10 s) for an answer, `frameMs` (65 s) for
  the frame to load, `slowMs` (5 minutes) for a check or a removal. What is
  on the device is read before the site's status. What cannot be read is
  said, with Try again, and Save stays off. A save has no limit, but says so
  when no file finishes for `stallMs` (30 s). Before the first file it says after
  `askMs` (5 s) that the browser may be asking whether the site can keep data, as
  Firefox does, unless the browser has already agreed. The count and the size stay
  beside that message. The frame also counts files that it could not fetch. The
  shell leaves out those counted without a connection, and every `recountMs`
  (10 s) compares the count with the files on the device.
- The course's count of its own missing bytes (`course.missingBytes()`) runs
  once at a time, however many parts ask. On a slow device, while Linux
  starts, it can take longer than `waitMs`. The part then stays as it is in its
  first seconds, folded, saying that it checks, and waits up to `countMs` (60 s)
  in all. A count that fails after `waitMs` is tried once more in the time that
  is left. After `countMs` it says that the size could not be read, with Try
  again, and Try again waits for a count that still runs rather than start a
  second one. A count that began before the lessons were saved or removed is
  not used. A first save looks up no file: `course-copy.mjs` gives the whole
  list's size when no copy of that version is on the device, and otherwise
  looks up all files at once.
- Where the browser blocks storage, naming `localStorage` already throws. The
  shell guards each read. Every part still mounts, and what it would remember
  lasts for the visit.
- The mount returns two calls for the lesson:
  - `built()`, after a successful build, in the cases where a lesson offers to
    save: the learner saved an earlier runtime version, or the runtime does not
    keep the files it fetches. For any other learner do not call it: saving is in
    Settings ([the offer](../../docs/offline-update-design.md#the-offer)). It puts the offer
    "Save this course for offline use? About N MB more." after the lesson's
    status line (`offerAfter`), with Save for offline use, Not now and a
    Source and licences link, and one sentence naming an add-on. N is the core
    set still missing plus `course.missingBytes()`, to the nearest 10 MB. If
    `missingBytes()` fails or gives no number, there is no offer. The
    notice takes no focus, and a status line announces it. Save runs `course.save()` and the core save from
    the click, with progress in the header. Not now hides it for good, and an
    offer left unanswered shows again after a later build. If `course.save()`
    rejects or gives `false`, the notice says so and the course is offered
    again. The
    answer is kept in localStorage under `<appId>:runtime:offer`. If the
    learner saved an earlier runtime version and the course now pins
    another, the update is offered instead, until they answer. Nothing downloads before a
    yes.
  - `needSet(name)`, before a lesson offers a command whose files are in an
    add-on set. Online, and the set not on this device, it offers the set
    until the learner answers. Offline, it puts "This needs …, which is not saved on this
    device…" after the status line and returns `{ready: false}`, so the
    lesson does not offer the command (save rule 12). That line shows beside
    any offer still on the page. It always resolves. If the device could not
    be read, the add-on is ready online and not ready offline.

  ```js
  const offline = mountRuntimeOffline({runtime, label, report, archive, appId: 'c-foundry',
    stop: () => runner.release(), offerAfter: () => document.querySelector('main [role="status"]'),
    course: {missingBytes, save: saveCourse, remove: removeCourse}});
  // after a build whose program ran, in the cases above:
  offline.built();
  // before offering a debugger command:
  if (!(await offline.needSet('gdb')).ready) hideDebugCommand();
  ```

  When a run fails offline because a file of an add-on set is missing, the
  message names the set by its title.
- A course that added the "Complete corresponding source…" line itself can
  delete that code once it pins this shell. The panel now has the line
  (`#runtime-source-files-title`) and the list (`#runtime-source-files`).
  C Foundry's `nameSourceFiles()` finds no source rows left to move and does
  nothing, so both can stand until it is deleted.
- Failures read as plain sentences and never show a module address. A
  withdrawn or damaged runtime does not open the runner's reload dialog,
  because reloading cannot fix it.
- From v0.2.0-rc.3 the code `network` says that a file did not arrive although
  the device says it is online. The words name the connection and fit what
  failed: a start, a run or a save (`networkText`).
- Where the browser blocks storage for the site, runtime-linux v0.2.0-rc.2
  cannot start. The start error and Settings then say so (code
  `start-blocked`), without a retry that cannot help. From v0.2.0-rc.3 Linux
  starts from the network and only saving is refused (code `storage-blocked`,
  and `storage: 'blocked'` in `hello`). Settings then says that, and offers no
  save. The shell goes by the frame's answers, not by the version's name.
- Saving needs a click. The click reaches the same-origin frame as user
  activation, so call `save` only from a click handler.

Set `timeoutMs` on the runner: the default includes the start of Linux.

The course puts the link to the block in its own static HTML, right after the
main Run (or Build and run) button and in the same row:

```html
<div class="actions"><button id="run">Build and run</button><a
  href="#source-and-licences" class="run-source-link" data-source-link>Source and licences</a></div>
```

Where other buttons share the row, such as Step and Stop, the link comes after
them, at the end. Keep other text out of the row: on a phone there is no room for it.

`run-source-link` in `code-runner.css` gives it small, quiet text and 44 px to
tap. In a row that wraps (`display:flex; flex-wrap:wrap`) it takes two lines on
a phone before it would take a row of its own. A lesson in steps moves the whole
row, never the button alone. The course's own click handler opens the block with
`openSourceBlock()` and leaves the route as it is. The course also puts one in
the Code runner panel. A page without a Run button also needs one plain link in
`main`.

`runtime_pin.py` accepts the link after any row of buttons with a Run button in it.
It knows a button by its name only and cannot tell which Run button is the main
one. So each course needs a browser test of its own: the link stands beside
the main Run button at phone widths and pushes nothing down.

A course that still has the link in its header keeps it until the release that
adds the new one. `mountHeaderControls` goes on giving that link the controls'
look: a 24 px `license` icon, the text as the label, the same height, padding,
hover and focus outline. Pass `sourcesSelector: null` to leave it undecorated.

Trust and framing:

- Same origin is the trust boundary. The runtime and every course on the
  same Pages host can script each other, and a sandbox would not change that.
  The frame keeps its own CSP. A course that sets its own CSP must allow
  `frame-src 'self'`.
- Pages cannot send `frame-ancestors`, so another site could frame a course
  and trick a click on Save or Remove. Remove needs two clicks. This is not
  yet handled; one option is to turn both off when the page is framed.

Deferred, waiting for a later runtime-linux version, the course or tracker #67:

- Cancelling one build. No runtime version has a cancel command yet (rc.2
  has none), so leaving a page or pressing Stop during a build stops Linux.
  The shell does not depend on one; this is a runtime follow-up.
- Pausing or cancelling a running save, and removing one add-on set: rc.2's
  frame has no command for either. Remove removes the whole version.
- Moving the router into shared and the machine adapter into runtime-linux.

## Save a course of small pages

For a course whose lessons each have a page of their own
([design](../../docs/offline-update-design.md#a-course-of-small-pages)).

1. Copy `course-files.mjs`, `course-copy.mjs` and `course-worker.js` with the
   other shell files.
2. Beside the first page, add `sw.js` with the course's id and the path of the copy:

   ```js
   self.COURSE_ID = 'c-foundry';
   importScripts('shell/course-worker.js');
   ```

3. After every change of a course file, run
   `node site/shell/course-files.mjs site --add runtime.json=runtime.json`. It
   writes `site/course-files.json`. Use `--add` for each file that the build adds to
   the site. In the checks, run the same with `--check`.
4. In the page's script, give the copy to Settings. `root` is the address of the
   course's first page, and `appId` is the same as `COURSE_ID`.

   ```js
   const copy = mountCourseCopy({appId: 'c-foundry', root});
   mountRuntimeOffline({runtime, label, appId: 'c-foundry', course: copy, …});
   ```

Settings then shows the lessons and the runtime as one copy with one button.
The words are `wholeCourseText`; a course whose runtime is not Linux gives its
own in `text`. A page of a course must not need a file that the list does not
have.

Each file must arrive within 30 seconds of the last bytes it sent. A large
file, such as a saved machine, may take as long as it needs on a slow
connection. `save({progress})` calls `progress(files done, files, bytes here, bytes)`.

### A course without a runtime

A course whose machine or trial runtime is one of its own files pins no
runtime. Its whole course is one copy, and Settings needs no runtime frame.

1. Copy `course-files.mjs`, `course-copy.mjs`, `course-worker.js`,
   `course-offline.mjs`, `course-offline.css` and `app-status.css`, and add `sw.js`
   as in step 2 above. Load both style files on every page.
2. Write the list with `node site/shell/course-files.mjs site --no-runtime`. The
   course has no `runtime.json`, and the list says `"runtime": null`. Leave the
   machine's files in the list, and in the checks run the same with `--check`.
3. Mount the part after the Settings panel is on the page:

   ```js
   const copy = mountCourseCopy({appId: 'network-lab', root});
   mountCourseOffline({copy, appId: 'network-lab', stop: () => machine.stop()});
   ```

`mountCourseOffline({copy, dialog, after, control, appId, text, stop})` shows
whether the course is saved (none, partial or complete), the size still to
download, Save with a progress bar, and Remove after a question. `stop` runs
before Remove, to stop the machine that reads the files. A failed save keeps
the files already here, and the next Save fetches only the rest. The words are
`courseOfflineText`, which says "the lessons and their machine"; a course
gives its own in `text`. The part sets `data-offline-state` on the Settings
control, so the header shows "saved" or "saving". It returns
`{section, state, refresh(), save(), remove()}`.

`tests/course-copy.test.mjs` runs in Chromium. Set
`BROWSERS=chromium,firefox,webkit` to run it in the others too.
`tests/course-offline.test.mjs` runs in Chromium.

## Typing into a program (new component)

`program-input.mjs` lets a learner answer a program while it runs, as in a
terminal: one field and Enter under the output. The rules are in
[Programs that ask for input](../../docs/course-design-guide.md#programs-that-ask-for-input).
It needs `runtime-linux` v0.2.0-rc.3 or later. Load `program-input.css` with it.

A course task starts the program and follows it. The page has the field:

```js
import {followProgram, mountProgramInput} from './program-input.mjs';

const tasks = {
  async open(guest, request) {
    const built = await guest.run(buildScript(request));
    if (built.status) return {compileError: true, stderr: built.err};
    return {turn: await followProgram(guest, guest.console.open({directory, seconds: 10}), request)};
  },
  // action: type, end or close
  turn: async (guest, request) =>
    ({turn: await followProgram(guest, guest.console[request.action]({line: request.line}), request)}),
};

const input = mountProgramInput(output, {name: 'lesson 3.5', stop: stopButton,
  onLine: line => send('type', line), onEnd: () => send('end'), onStop});
input.begin(event.currentTarget);  // a new program
input.wrote(text);                 // what it has written, as it comes
input.running();                   // it runs, so Enter has to wait
input.ask();                       // it waits: the field gets the focus
input.ended(nextButton);           // it ended, or was stopped

// Linux stopped while the program waits. busy: a task of this page runs.
runner.addEventListener('change', () => {
  if (runner.worker || busy || input.form.hidden) return;
  input.ended(buildButton);
  status.textContent = 'Linux stopped. Build again to run this program.';
});
```

- **Listen for `change`.** While a program waits no task runs, so no reply says
  that Linux has stopped. That happens after the idle time, with Free memory
  and when a file for Linux does not arrive. Without the listener the page
  still says that the program waits.

- `guest.console` has `open`, `type`, `more`, `end`, `close` and `check`, with
  the arguments and results of the frame's commands of the same name.
- `followProgram(guest, turn, {heard, stopping})` calls `heard(out, running)`
  with what the program writes, until it waits, ends or is stopped. When
  `stopping()` turns true it closes the program. It returns the last turn, with
  `state` as `wait`, `exit`, `time`, `output`, `stop` or `gone`.
- `ask()` returns `{words, question}` for the course's one live region, or
  nothing when a line that the learner entered early has already gone to the
  program. `question` is what the program has written since the last line, so
  after a wrong answer it has the reason too. Long output is cut to its last
  lines. Announce both, once. Empty the live region when a line is sent, and
  say there, once, when the program runs on. Else it still says that the
  program waits. The field gives the question as its description only to a
  learner who comes back to it.
- `keyboard` in the options is `text` (the default), `number`, or `auto`:
  numbers when the question names one. `end: true` shows an End input button.
  The "Letters keyboard" switch shows on touch screens unless `keyboard` is
  `text`. The learner's choice stays for later programs too, until `reset()`.
- With an older runtime, `guest.console` fails with a plain message in the
  result's `error`, and `programError` is true, so Linux keeps running. The
  learner reads that this version of Linux cannot take typed input and that
  trying again will not help. A page can know it before a build from
  `machine.capabilities.console`, once Linux has started.
- What a lesson does with the turns stays in the course: when a build is
  needed, which inputs a fix step types, and how the answers are judged.

`tests/fixtures/runtime/typing.mjs` is the smallest page that uses all of it.

## A program of several files (new component)

From RISC-V Assembly Lab's Chapter 10. A lesson's program, saved work, hints and
checks keep a program as one text. A program of several files is that text with a
line `#file NAME` before each file. The rules for lessons are in
[Programs of several files](../../docs/course-design-guide.md#programs-of-several-files).

```
#file main.c
#include "count.h"
int main(void) { return count("hi"); }
#file count.h
int count(const char *text);
```

A text whose first line is not a `#file` line is one plain program, as before, so a
course of single files changes nothing.

**The `#file` line never reaches a compiler.** In assembly with `#` comments it is a
comment, but in C it is an unknown directive, and two `.c` files cannot be joined
into one translation unit anyway. So the build always gets the files one by one,
without their `#file` lines, and the course writes each to its own file. The one
text is only for keeping and reading the program. A hint or check that looks for
words can name a file, as in `/#file count\.h[^]*int count/`.

**Any line that starts with `#file ` starts a file**, also one with a wrong name, so
that `problems()` can say what is wrong. RISC-V Assembly Lab's own `files.mjs` took
only lines with a right name, so an assembly comment such as `#file names below`
now starts a file, which `problems()` reports.

The names a file may have are the course's setting:

```js
import {programFiles, C_FILES, ASSEMBLY_FILES, where} from './program-files.mjs';

const files = programFiles(C_FILES);   // .c and .h; ASSEMBLY_FILES: .s and at most one .ld
// or programFiles({extensions: ['c', 'h'], once: [], most: 6})

files.split(source);         // [{name, text, lines}], or null for one plain program
files.join(list);            // the one text
files.problems(list);        // words for the learner, [] when all is well (see below)
files.program(source);       // {files: [{name, text}]} or {source}: what the build gets
files.place(source, line);   // a line of the one text -> {file, line}
files.lineOf(source, file, line); // and back
files.isName('count.h');     // true
where(4, 'count.c');         // "line 4 of `count.c`"; where(4) is "line 4"
```

- **Round trip.** `join(split(text))` is `text`. `split(join(list))` gives the same
  names and texts, as long as no text has a line that starts with `#file `: such a
  line starts a new file. `lines` is a file's number of lines, 0 for a file whose
  `#file` line comes straight before the next one. A text has no final line break
  unless the file ends in an empty line.
- **`problems(list)`** finds a wrong name, a name used twice, a second `.ld`, more
  than `most` files (6 unless the course sets it), and a line inside a file that
  starts with `#file`. Call it on the editor's list of files **before** `join`: on
  the joined text that last fault has already made a new file, and cannot be seen.
  Never refuse to save: keep the work as it is, and show the words.
- **`program()`** refuses a program with problems. It throws an `Error` whose
  `problems` are the words, so no file with a name such as `../x.c` is ever written.
  Each text it gives ends in a line break.
- **`place` and `lineOf`.** Line 0 means no line and stays 0. A `#file` line is
  line 0 of its file, and so is a line past the end of the text. `lineOf` gives 0
  for a file that is not there, or a line past the end of its file.
- A name starts with a letter or `_`, has up to 41 letters, digits, `_` or `-`, and
  one of the endings.

### The tabs

The tabs stand above the course's own editor. `file-tabs.mjs` knows nothing about
the editor: the course keeps the texts and puts the chosen file into the editor.
Load `file-tabs.css` after `course-parts.css`.

```js
import {mountFileTabs} from './file-tabs.mjs';

const tabs = mountFileTabs(panel, {label, place, onChoose, text});
tabs.show(names, selected);   // a new program: the tabs, with no marks
tabs.mark(['count.c']);       // files with a fault: a mark, and ", has a fault" for a screen reader
tabs.select('count.c', {focus: true}); // choose a file, as a message about it does
tabs.name; tabs.index; tabs.names;      // the chosen file, and all of them
```

- `panel` is a box around the editor. While there are tabs it gets
  `role="tabpanel"` and `aria-labelledby`, and both go again when the tabs go. So
  pass a wrapper, never the textarea itself. `label` names the tablist (default
  "Files"). By default the tabs stand just above `panel` and the note just below
  it. `place(strip, note)` puts them elsewhere, such as into the bar above the
  editor. `text.note(count)` and `text.fault` change the words.
- `onChoose({index, name, previous})` comes after each change of file: from a tab,
  a key, or `select()`.
- `show(names, selected)` draws the tabs of a new program, and takes away all
  marks. A program of one file, or `null`, has no tabs: the course's own label names
  the file. The file in view stays chosen if the new program has it, else
  `selected`, a place or a name. `show()` does not call `onChoose`.
- `select(name, {focus: true})` also moves the focus to the tab. To show a line
  of that file, the course then moves its editor there.
- The tabs follow the ARIA tabs pattern: one tab in the Tab order, the arrow keys,
  Home and End move and choose, and the choice follows the focus. The note
  describes the tablist. A choice or a mark changes the tabs in place, so the
  focus and a screen reader keep their place. The chosen tab is bold with a bar on
  top, not only another colour. Tabs are at least 44 px and wrap onto more rows
  on a narrow screen or with large text. A long name breaks.

### An editor such as C Foundry's

A lesson card there has a `.bar` with `<label for="code-…">main.c</label>` and
Reset, then an `.editor` with `pre.numbers` and the textarea:

```js
const card = textarea.closest('.lesson-card'), name = card.querySelector('.bar label');
let list = files.split(lessonProgram);
const store = () => { if (list) list[tabs.index].text = textarea.value; };
function load(text) {
  textarea.value = text;
  redraw();   // the page's own line numbers and marks: setting .value fires no input event
}
const tabs = mountFileTabs(card.querySelector('.editor'), {   // the wrapper, not the textarea
  place: (strip, note) => { card.querySelector('.bar').after(strip); card.querySelector('.editor').after(note); },
  onChoose({name: file, previous}) {
    list.find(one => one.name === previous).text = textarea.value;   // keep the edit
    name.firstChild.data = file;                                     // the label names the file
    load(list.find(one => one.name === file).text);
  },
});
function start(program) {   // the first visit, saved work, and Reset
  list = files.split(program);
  tabs.show(list?.map(one => one.name));
  if (list) name.firstChild.data = tabs.name;
  load(list ? list[tabs.index].text : program);
}
function save() {           // and before a check or a build
  store();
  const said = list ? files.problems(list) : [];
  keep(list ? files.join(list) : textarea.value);   // always saved
  return said;              // show these words, and build only when there are none
}
```

`tests/fixtures/program-files/tabs.html` is the smallest page that uses both, and
`tests/file-tabs.test.mjs` checks it at 320, 390 and 1024 px, light and dark, with
text at 200%.

## Manuals (new component)

```js
import {mountManuals} from './manuals.mjs';

mountManuals({...shell.manuals, runInTerminal: command => terminal.run(command)});
```

Each reference entry has these fields:

| Field | Required | Meaning |
| --- | --- | --- |
| `tool` | Yes | Tool name |
| `version` | Yes | The version the lesson was checked against |
| `command` | Unless there is `docs` or `page` | One line that opens the manual or help in the lab terminal |
| `docs` | Unless there is `command` or `page` | Absolute http or https link to the official documentation |
| `page`, `anchor` | No | A page of the course's [manual set](#a-manual-set), and a part of it |
| `note` | No | One line, in the course's own words, of what the lesson uses the tool or its page for |
| `lab` | For a lab-built tool | An object whose `unimplemented` list names every option not implemented; an empty list is allowed |

- An entry or call with a `page` may leave out `docs`, and then shows no outside
  link. A `docs` link that it does give is still shown. A page that is not in the
  set shows no button, so without `docs` the learner has no way to it: check that
  each `page` is in the set.
- Without references, no control or panel is mounted.
- Without `runInTerminal`, each command is copyable text with a Copy button.
- The panel follows the hash route by default; pass `getRoute` for another
  router.
- `referenceEntry` and `referencesFor` validate entries; `defineShell` checks
  a reference map early.

### A short reference of calls

A course that teaches a language or a library explains single calls. Pass
`reference` in place of `references`:

```js
mountManuals({appId, reference: {
  calls: [{id: 'grid', group: 'Write and start a kernel', name: 'cuda.grid(1)',
    what: 'Gives a thread its own number.', example: 'i = cuda.grid(1)', note: 'The first thread gets 0.',
    first: 'lesson 1.2', manual: 'Numba', docs: 'https://…', words: 'index'}],
  manuals: [{name: 'Numba', version: '0.68.1', docs: 'https://…'}],
  lessons: {'own-place': ['grid']},                     // route: ids of its calls
  limits: {title: 'What does not work here', items: ['…']},   // optional
}});
```

- `group` is the heading that the call stands under. `first` comes after
  "First used in". `manual` is the name of one of `manuals`.
- `note`, `words` and `limits` are optional. `words` are more words that the
  search should find. A call with a [`page`](#a-manual-set) may leave out
  `docs`. The other fields shown are required, and `callReference` checks them.
- A route in `lessons` opens with its own calls, and **All** shows every call.
  A route that is not in `lessons`, such as the home page, always shows every
  call.
- `text.here` can be a function of the route. A task whose program is almost empty can list the
  calls of its chapter, and then the button says so: `here: route => isTask(route) ? 'In this chapter' : 'In this lesson'`.
- Within a lesson the panel opens again as the learner left it.
- From 21 calls on (`SEARCH_FROM`) the panel has a search. It looks through
  all calls, whichever button was pressed. The search does not take the focus
  when the panel opens, so a phone opens no keyboard.
- A lesson that has a button of its own for the panel can click `#manuals-open`.
  The panel stays in view, also when the header is not.
- When nothing is found, the panel links to the official manuals.

### A manual set

A course that ships manual pages, chapters of a project's manual or source files
gives the Manuals panel its manual set. The set is the folder that
`platform/manuals` builds (`index.json`, `search.json`, `pages/`, `licences/`,
`source/`, `NOTICE.md`), with the format in that folder's README. The design is in
[Header and controls](../../docs/header-and-controls.md#pages-the-course-ships).

```html
<link rel="stylesheet" href="shell/manual-reader.css">
```

```js
import {mountManuals} from './shell/manuals.mjs';

const manuals = mountManuals({appId, references: {
  'lesson-2-1': [{tool: 'ip', version: 'iproute2 6.1.0-3', command: 'man ip-address',
    docs: 'https://manpages.debian.org/bookworm/iproute2/ip-address.8.en.html',
    page: 'ip-address.8', anchor: 'delete'}],              // a page of the set, and a part of it
}, set: {
  url: new URL('manuals/', import.meta.url),               // the set's folder
  pageUrl: new URL('manuals/', import.meta.url),           // optional: the reader's own page
  keepAll: false,                                          // optional, see Offline below
}, runInTerminal: command => terminal.run(command)});

// In the terminal, before a line goes to the guest:
const reply = await manuals.man(line);   // null: not `man`, or no set
if (reply !== null) terminal.print(reply);
```

- `manuals.mjs` loads `manual-reader.mjs` only when a course gives a set, so a
  course without one needs neither the file nor its download. A course with a set
  serves `manual-reader.mjs` beside `manuals.mjs`.
- `page` and `anchor` are optional fields of a reference entry and of a call in a
  short reference. An entry whose page is in the set gets a button that opens the
  page in the panel. Its `docs` link, if it has one, is still shown. An entry whose page is not in the set
  shows no button. With an `anchor` that the set's index names, the button names
  that part (`text.readAt` and the part's label, an option in code); otherwise it
  says `text.read`, "Read NAME here".
- `note` is an optional field of a reference entry: one line, in the course's own
  words, of what the lesson uses the tool or its page for. It is shown below the
  version.
- `set` is the set's address, or `{url, pageUrl, keepAll, notices, groups, text,
  manText}`. `notices` is the list of pages and licences (`'NOTICE.md'`), `groups`
  the headings of the list of all pages, `text` and `manText` the words of the
  reader and of the terminal's replies. A set alone, without references, gives a
  panel with the search and the list of all pages. The words that say where a
  page's licence is (`from`, `goNotice`, `notice`, `notices`, `allFrom`,
  `excerpts`, `resultLicence`) may be the course's own, in its language, but not
  empty: an empty one gives the reader's own words. A course must keep their
  sense. `notices` cannot be `null`: the list of all pages always links it.
- `man(line)` opens the page that a `man` command names and returns what the
  terminal prints. The same helpers are exported by `manual-reader.mjs` for a course
  that wires its terminal itself: `loadManualSet(url)`, `findPage(set, name,
  section)`, `nearPages(set, name)`, `manCommand(set, line)` and `manReply(result)`.
  As man-db does, a name in another case finds its page when only one name fits,
  and a quoted name (`man 'ip(8)'`) is the name.
- The reader's own page:
  `mountManualPage(element, {set: './'})` on a page such as `manuals/index.html`,
  which shows `?page=ID#ANCHOR`. Links in the panel then lead there. Without
  `pageUrl` they lead to the course's page with `?manual=ID&manual-at=ANCHOR`,
  which opens the panel at that page, so a link opened in a new tab still shows
  the page through the reader, never the bare fragment.
- Links from lesson text: `<a href="?manual=ID&manual-at=ANCHOR"
  data-manual-page="ID" data-manual-anchor="ANCHOR">`. With a set, a plain left
  click on such a link anywhere in the document opens the panel at that page and
  anchor, with the link as the place Escape returns to. A click with a modifier
  key, or a middle click, follows the `href`, which opens the panel by the
  `?manual=` address. A page that the set does not have leaves the link as it is,
  and so does a link with a `target` other than `_self` or a `download` attribute.
- Search results come from `search.json`. Each is a short excerpt, and the
  results say so; each links to its page and to the page's licence.
- Every page needs its notice, an element with the id `licence-notice` that ends
  the page. The reader does not show a page without one, with text after it, or
  with the notice hidden or of no size. It reads the fragment inertly first
  (`readFragment`), and refuses a page with a script, a style sheet, a style
  attribute or an embedded document (`iframe`, `object`, `embed`). As a second
  defence it removes event-handler attributes and `javascript:` addresses. A
  page's images and other files (`src`, `srcset`, `poster`, SVG `href`) are made
  whole against the fragment's own address, so a document's figure at
  `../source/...` comes from the set, not from beside the course's page. It
  changes no text of a page: only link addresses, and the marks of Find in this
  page, which go again.
- A page's kind is `man` (the default), `document` or `source`. The title comes
  from the entry. The list of sections comes from the page's headings, with a
  source file's functions. A source file has its lines numbered by the style.
- Offline: the set is part of the course's files, so it goes in
  `course-files.json` (or the release) like any other file, and the course's copy
  saves it. Without a saved copy, the course's worker keeps each page that a
  learner reads. When a lesson opens, the panel also reads, once the page is idle,
  the pages that the lesson's entries and calls name, with `index.json` (unless the
  reader's own load of it already went through the worker), so that the
  worker keeps them (`keepManualPages`), and the images and files those pages show
  that are inside the set. Not `search.json` and not the rest of the
  set. It waits until the course copy has given the worker its list of files
  (`listed`, from `mountCourseCopy`), because the worker keeps nothing before that,
  and a page counts as read only once the browser's storage has it: one that is
  not kept is read again up to three times in the same visit, and then at the next
  lesson or visit. It reads nothing offline and never slows the lesson. `keepAll: true` also reads every page of the set once when the
  reader first shows a page, so the worker keeps the whole set. That fetches the
  whole set without a question, so it is off by default.

Verification list for Manuals (all automated, see below): absent without
references; book icon, label, accessible name and header order; keyboard open
with Enter, Escape and Close return focus to the control; nonmodal; lab marker
with the exact unimplemented options; documentation link opens in a new tab;
the terminal receives the exact command; content changes with the route; empty
state; an open panel closes on a route change; copyable text and clipboard
without a terminal; 360 px and desktop in light and dark themes with the panel
inside the viewport and 44 px targets; the short reference with the calls of the
lesson, all calls, an example, the search and its empty result, inside windows
from 256 to 780 px high, and the focus in view going backwards. With a manual set
(`tests/manual-reader-browser.test.mjs`): an entry opens its page with the text
unchanged and the notice at its end; a page without its notice, with text after
it, with a hidden or tiny notice, a style or a script is refused, and handlers and
`javascript:` links are removed; a page's figure from beside the page, kept by
a lesson for use offline; an anchor that is not a valid escape; excerpts with
their licence links, and links in a new tab without the reader's own page; the
licence lines in a course's words but never left out; the focus back to the
terminal after `man` with the panel open, and kept when the set loads; a link
in lesson text, with a plain click, a modifier click and a page the set lacks; the
list of sections, Find in this page, Back with the focus, links between pages,
links to an option, the search of every page and the list of all pages; a document
and a source file; `man NAME` in a terminal, and Escape back to it; a course
without a set, and a set alone; 390 and 1200 px in both themes with the panel in
the viewport, no sideways scrolling and 44 px controls; and without a connection,
pages kept from a visit, the whole set with `keepAll`, the reader's own page
from a saved copy, and a lesson's own pages kept in the background while a page
of another lesson is not.

## Calculator (new)

A calculator for numbers of 8, 16, 32 or 64 bits, for a course that works with them.
[Header and controls](../../docs/header-and-controls.md#calculator) says what it does
and when a course offers it.

```html
<link rel="stylesheet" href="shell/course-parts.css">
<link rel="stylesheet" href="shell/calculator.css">
```

```js
import {mountCalculator} from './shell/calculator.mjs';
mountCalculator();
```

Only the control loads with the page. `calculator-panel.mjs` and
`calculator-math.mjs` load when the learner first opens the calculator, so a course that
saves itself for use offline has to save these files too.

## The end of a chapter (new)

`chapter-end.mjs` puts two things on the last page of a chapter: a line that leads to
the course's feedback form on GitHub, and a box that asks for a star. The rule is in
the [course design guide](../../docs/course-design-guide.md#the-end-of-a-chapter).

```js
const end = mountChapterEnd({
  appId: 'example', repository: 'https://github.com/example-org/example',
  chapter: 'Chapter 1: Your first program',
  after: document.querySelector('[data-progress]'),
  finished: () => lessons.every(isDone),
});
end.show(); // again, when a part of the chapter becomes done
```

The box appears when `finished()` is true. After either button it does not come back
in that course. A learner who does not answer sees it at the end of two chapters, and
then no more. The browser keeps this under `APPID:star`, which is not work: leave the
key out of `isWork`. The box stays away without a connection, and in a browser that
keeps nothing, because a "no" would be lost there.

The course's repository needs the form at `.github/ISSUE_TEMPLATE/unclear.yml`, with a
field whose `id` is `chapter`. The link fills that field in.

```yaml
name: Something was unclear
description: Tell us which part of a chapter was unclear.
body:
  - type: input
    id: chapter
    attributes: {label: Chapter}
    validations: {required: true}
  - type: textarea
    id: unclear
    attributes: {label: What was unclear?, description: "The lesson's number helps us to find the place. Everybody can read what you write here."}
    validations: {required: true}
```

## Tests

No dependencies are installed. The browser tests use the Playwright package
already on the machine and skip if it is missing.

The required `preflight` check runs the manifest check and every test here for a pull request
that changes `platform/shell/`, and on main (see [release-checks.yml](../../.github/workflows/release-checks.yml)).
It installs Chromium and fails if a browser test skips for want of Playwright. The tests that
need a downloaded runtime-linux release still skip there.

```sh
npm test                       # all tests, one file at a time
npm run test:unit              # unit tests only
npm run test:browser           # browser tests on the demo
npm run manifest:check         # manifest.json is current
```

The browser tests for the runtime frame use a fake frame. To run the same
hook against a real runtime-linux release, v0.2.0-rc.1 or v0.2.0-rc.2,
download its offline archive (1.1 GB) from the release page and check its
SHA-256 there. The test tells the version from the `SHA256SUMS` file.
Unpack its `SHA256SUMS` and version folder (303 MB), then name the unpacked
top folder:

```sh
tar -xf runtime-linux-v0.2.0-rc.1-offline.tar runtime-linux-v0.2.0-rc.1/SHA256SUMS \
  runtime-linux-v0.2.0-rc.1/runtime-linux
RUNTIME_LINUX_ROOT=$PWD/runtime-linux-v0.2.0-rc.1 RUNTIME_REAL_REPORT=real.json npm run test:real
```

The test checks every file of the version folder against `SHA256SUMS`, and
that file against the release's published digest. The browser's saved copy
needs another 320 MB. The check takes about two minutes. It covers starting Linux, GCC and TinyCC builds, a lesson
change, Stop, Stop startup, Free memory, saving for offline use, a start
from the saved copy with the runtime host refused, a withdrawn version,
Remove and a failed start. On rc.2 it also saves an add-on from nothing,
closes the tab part way, and compares what was sent with the size on the
button. It records timings in the report file.

Screenshots go to the directory named by the SHELL_EVIDENCE variable (default:
a temporary directory). Keep them out of the repository.

To check the manifest's source records against clones of CUDA Python Lab (the
extraction commit is on a branch, so a clone of main may not contain it):

```sh
node scripts/manifest.mjs --audit-sources CLONE_WITH_3CED65A CLONE_WITH_MAIN
```

Third-party records are not part of the extraction and are left out of the
audit. Their `sourceSha256` is the file at the commit their source names.

To run the source course's header check against the demo, build it, serve the
build directory over HTTP, and pass the served address:

```sh
node demo/build.mjs /tmp/shell-demo
node tests/header-controls.cjs http://127.0.0.1:8000/shell-demo/
```

## Licence

The project's shell code is covered by the [MIT licence](../../LICENSE).
The bundled Material Symbols retain their Apache-2.0 terms. See the
[notices](licenses/NOTICES.md) for attribution and distribution instructions.

## Touch terminal for Browser Linux

Copy `src/terminal.mjs` and `src/terminal.css` alongside the lab. The adapter
`src/bash.mjs` is optional and is for the rc.4 guest only. A course on a pinned
runtime does not use it, and neither does the
[Pages example](../../pages/linux/linux.mjs), which
connects the shared controls to a heading, scrollable output and command form.
The host owns execution. Call `remember(command)` when submitting a command,
`update()` after changing the input's disabled state, `update(true)` once
interruption is available and `reset()` when disposing of the guest. Keep one
terminal per page and one outstanding request per agent.

With the rc.4 adapter, the Tab button and Alt+/ use Bash compgen for simple unquoted prefixes.
Physical Tab still moves focus. Completion never runs the typed line. The
adapter uses ttyS1 for agent requests and ttyS0 to signal the active process
group. Ctrl+C requests SIGINT. Programs can catch or ignore it. Detached
jobs can continue. Each submission starts a new Bash process. Files last
until reset. History stays in memory. Only Copy writes to the clipboard.

Run the [Pages checks](../../pages/README.md) for the real Wasm guest tests.

## Touch code editor

Copy `src/editor.mjs` and `src/editor.css` with the lab. Load the stylesheet
and call `const editor = attachEditor(textarea)` once after importing
`attachEditor`. Give the textarea a label that remains available in the
expanded dialog and a character limit appropriate to the runtime.
Read its ordinary value to compile. Listen for input events to mark old
output stale. Use `editor.setText(source)` for undoable replacement.
Edits stay in memory. Copy code uses the clipboard only when requested.

Tab inserts four spaces or indents selected lines. Shift+Tab outdents.
Escape leaves the text area or closes the expanded view. More offers C
symbols, optional paired brackets and a matching bracket action. Matching
skips simple C comments and literals and is a navigation aid, not a parser.
Line numbers count unwrapped source lines for compiler diagnostics.
The [Pages checks](../../pages/README.md) exercise the editor with GCC.

### Short screens

With 540 CSS pixels of visible height or less, both tools use one row of
keys. The controls respond to visual viewport changes, including a software
keyboard that reduces the visible area. In the editor use More, then Next
to cycle through symbols, cursor and indentation controls, and bracket
tools. Back returns to the main keys. Escape moves focus from the textarea
to the visible keys. Escape from a key closes the expanded editor.

In Bash, More switches history, completion and slash to shell symbols
and changes Copy to Clear. Ctrl+C stays available on both rows while a
command can be interrupted. Back restores the main controls.
