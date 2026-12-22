# Extraction report: app shell into `platform/shell`

`@lab-platform/shell` 0.1.0 holds the parts of a browser course lab that are
not about the subject: the shared execution environment, the header controls
and their forms, Settings (App status until 2026-12-22) with the verified offline release and its service
worker, and the restart participant. It also holds one **new** component, the
Manuals control, which no course had.

Designs written with it:

- [Shared execution environment](../../docs/shared-environment-design.md)
- [Header and controls](../../docs/header-and-controls.md)
- [Offline copy and updates](../../docs/offline-update-design.md)

Labels used below: **ran** means the command was run here and its result is
quoted; **inferred** means it was read from code or documents and not run.

## 1. Which revision was extracted

The repository names below identify private sources at the time of extraction.
The [shell manifest](../shell/manifest.json) records source file hashes.

| Item | Value |
| --- | --- |
| Repository | `snowch/cuda-python-lab` |
| Extraction commit | `3ced65a29ad77df0ba77848019c8a0ee718bc3d7` (branch cluster-device-identity) |
| Main at extraction | `445a594c4a4dbb358fadfa6a56b90cc2dd6e8318` |
| Design-only source | `snowch/cuda-cpp-lab` at `ed30ac7274f312705c53d0de2170c8d1d4881bd1`; no file copied |

The newer commit, `3ced65a`, was used. The two revisions differ only in
`src/run-worker.mjs` and `scripts/build.mjs`, neither of which is extracted.
All 20 extracted source files are byte-identical at both revisions (**ran**:
the manifest audit below). Both source checkouts were only read.

## 2. Source path to new path, and every change

`manifest.json` records each file's kind (extracted or new), source path,
source SHA-256 and whether it is identical at main. Six files are unchanged
copies; the rest changed as listed. "Course item" means a value that only
CUDA Python Lab uses; each became configuration with the course's value as the
preset (`presets/cuda-python-lab.mjs`) or, where the item is a shared default,
as the default.

| New path | Source | Change and reason |
| --- | --- | --- |
| `src/code-runner.mjs` | `src/code-runner.mjs` | Added the backend factory option (the old worker option still works) so a machine can replace the worker. All learner-facing messages moved into a table that a course can override. The time-limit text is derived from the configured limit (same text at 90 s). The Python-specific "prepared" message moved to the preset; the default is "Ready to compile and run your code." |
| `src/code-runner-settings.mjs` | `src/code-runner-settings.mjs` | The two fixed storage keys became a function of app id and introduction version, so two courses cannot share them. |
| `src/code-runner-host.mjs` | `src/code-runner-host.mjs` | The module ran on import; it is now a mount function. App id, backend factory, save hook, embedded-frame test, global name, header targets, editor selector, Run label, introduction version, storage keys, query parameters, time limit, messages and all panel and introduction text became options. Course text (the CUDA measurement note, purpose and preparation text) moved to the preset. Event names derive from the app id. Plain-text options are escaped. A local helper was renamed to avoid a clash with the new text option. |
| `src/runtime-recovery.mjs` | `src/runtime-recovery.mjs` | The dialog title and the query parameters removed before reload became options with the source values as defaults. |
| `src/runtime-recovery.css` | `src/runtime-recovery.css` | Unchanged. |
| `src/code-runner.css` | `src/code-runner.css` | Removed the rule for the course's navigation-status element. |
| `src/header-controls.mjs` | `src/header-controls.mjs` | Wrapped the mount options in one object and made the visible text configurable. Exported the icon helper and added the official book symbol for Manuals. |
| `src/header-controls.LICENSE.txt` | `src/header-controls.LICENSE.txt` | Unchanged. |
| `src/offline.mjs` | `src/offline.mjs` | The module ran on import; it is now a mount function taking app id, app name, meta names, download parameter, header options and text. Cache names and download IDs derive from the app id. Its import of the course's restart module was removed; a course imports its participant itself. |
| `src/app-status.css` | `src/app-status.css` | Removed an unused rule and two rules that target course selectors. |
| `src/restart-participant.mjs` | `src/experiment-state.mjs` | The module ran on import; it is now a factory taking app id, query parameters, snapshot selectors and text. The session-storage key derives from the app id. The CUDA lesson exclusions (latest-version disclosure, completion, work-version and prediction controls, and controls the lesson restores itself) moved to the preset. Unlocking tolerates an element that was never locked. |
| `src/service-worker.js` | `scripts/service-worker.js` | Reads a configuration object that the build prepends: app id, app name, release and download parameters, and the recovery page's language, theme key and subtitle. No other change (see section 4.3 for the diff). |
| `src/build-offline.mjs` | `scripts/offline.mjs` | Takes the configuration (app id and name, entry module, insertion anchor, meta names, parameters, recovery page and panel text), escapes panel text, and prepends the worker configuration. Imports the release contract from beside itself. |
| `src/retain-releases.mjs` | `scripts/retain-releases.mjs` | Import path only. |
| `src/release-contract.mjs` | `src/release-contract.mjs` | Unchanged. |
| `src/release-metadata.mjs` | `src/release-metadata.mjs` | Unchanged. |
| `src/media-range.mjs` | `src/media-range.mjs` | Unchanged. |
| `tests/code-runner.test.mjs` | `tests/code-runner.test.mjs` | The 16 source tests unchanged; 3 added. |
| `tests/release-contract.test.mjs` | `tests/offline.test.mjs` | The release test, run through the shell builder with the preset; configuration, metadata-age and media-range tests added. |
| `tests/header-controls.cjs` | `docs/testing/header-controls.cjs` | Unchanged. |

New files (not extracted):

| Path | Purpose |
| --- | --- |
| `src/backends.mjs` | Worker and machine backend factories |
| `src/config.mjs` | One configuration per course; storage-name listing |
| `src/manuals.mjs`, `src/manuals.css` | **New component:** the Manuals control |
| `presets/cuda-python-lab.mjs` | CUDA Python Lab's values |
| `demo/` (9 files) | Demo course for the browser tests |
| `tests/config.test.mjs`, `tests/machine-backend.test.mjs`, `tests/manuals.test.mjs`, `tests/browser.test.mjs`, `tests/manifest.test.mjs` | New tests |
| `scripts/manifest.mjs` | Manifest check and source audit |
| `package.json`, `README.md`, `licenses/NOTICES.md` | Package files |

Not extracted, and why:

- `src/browser-runner.mjs` attaches a lesson editor to the runner; it is
  course UI. The demo's lesson code shows the same calls.
- `src/learner-work.mjs` and `src/saved-version.mjs` own learner work. The
  shell only defines the hook they register.
- `src/app.mjs` owns routing and the theme preference. A course keeps them;
  the shell needs the lesson-change event and a theme button.
- `src/run-worker.mjs` is the GPU device's worker (`platform/devices/gpu`).

## 3. Commands

All from `platform/shell` unless stated. Build copies, logs and screenshots
are under `/home/user/platform-build/shell/`.

```sh
npm test
SHELL_EVIDENCE=/home/user/platform-build/shell/screenshots npm test
node scripts/manifest.mjs --check
node scripts/manifest.mjs --audit-sources SCRATCH_CHECKOUT_AT_3CED65A /home/user/ref/cuda-python-lab
node demo/build.mjs /home/user/platform-build/shell/demo-m
CHROMIUM=/opt/pw-browsers/chromium node tests/header-controls.cjs http://127.0.0.1:8765/demo-m/
```

The browser tests launch the preinstalled Playwright's full Chromium
(`channel: 'chromium'`), falling back to the executable in
`/opt/pw-browsers`. The headless-shell build accepts Background Fetch but never
completes it, so the offline journey hangs there; the source course's tests
use full Chromium for the same reason. Nothing was installed.

## 4. Verification (ran)

### 4.1 Shell tests

`npm test` ran 50 tests in 7 files: 50 passed, 0 failed (49 s). The final run
was concurrent with the course suite in section 4.3.

| File | Tests | Covers |
| --- | --- | --- |
| `code-runner.test.mjs` | 19 | The 16 source runner tests; preset messages; time-limit text; backend factory |
| `release-contract.test.mjs` | 4 | The source release test through the shell builder with the preset; configuration; metadata age; media range |
| `config.test.mjs` | 4 | Preset names are the course's exact names; two apps share no name; sections and validation; restart keys |
| `machine-backend.test.mjs` | 7 | Fake machine: restore once and reuse; boot with stage text; program error versus rejection; stop, destroy once and late result dropped; failed restore gives recovery; idle release destroys; crash; worker factory |
| `manuals.test.mjs` | 7 | Entry model and validation (section 6) |
| `manifest.test.mjs` | 1 | Manifest is current |
| `browser.test.mjs` | 8 | Demo journeys below |

Browser journeys on the demo (three hash-routed lessons, a protocol-compatible
demo worker, a real multi-file release served at a Pages-style prefix):

1. Header Start prepares without running; the introduction is modal and
   appears once; Escape returns focus to the header control; Run reuses one
   environment across two hash routes (one boot, two runs); memory figure.
2. Keyboard: introduction focus cycle and return, runner panel Escape and
   focus return, recovery dialog for a missing runtime file with Escape and
   focus return.
3. Idle release after the chosen period with the browser clock; Free memory
   reports zero and keeps editor text.
4. and 5. Save offline copy, reload with the host refusing every connection,
   run code; publish release B; Update offline copy; Restart to update across
   two tabs with different routes and drafts, both restored; Remove offline
   copy keeps drafts. Run once with Background Fetch and once with the
   in-page transfer.
6. Header at 360 and 1280 px, light and dark: labels visible, 48 px targets,
   no horizontal scrolling, panels inside the viewport; screenshots.
7. and 8. Manuals (section 6).

The source course's served-site header check passed against the demo build:
"header icons, 48px targets, both themes, widths, keyboard/modal and
persistence". It covers 320, 390, 820 and 1440 px.

### 4.2 Manifest

`--check` reports the manifest current. The audit reports "All 20 source
records match (3ced65a in the scratch checkout, 445a594 in the reference
clone)". Two clones are needed because the reference clone of main does not
contain the branch commit, and the scratch checkout is a one-commit clone.

### 4.3 No-regression swap in a copy of the course

In `/home/user/platform-build/shell/swapped`, a copy of the course at
`3ced65a` (node modules hard-linked), the shell was placed under `src/shell/`
and the course's modules were replaced by thin wrappers that call the shell
with the preset:

| Course file | Became |
| --- | --- |
| `src/code-runner.mjs` | Subclass of the shell manager with the preset messages |
| `src/code-runner-settings.mjs` | Re-export, with the two keys from the shell key function |
| `src/code-runner-host.mjs` | Mount with the preset, a worker backend for its run worker, and its save function |
| `src/runtime-recovery.mjs`, `src/header-controls.mjs`, `src/release-*.mjs`, `src/media-range.mjs` | Re-exports |
| `src/offline.mjs` | Imports its restart module, then mounts App status with the preset |
| `src/experiment-state.mjs` | Restart participant from the preset, same exports |
| `src/code-runner.css`, `src/app-status.css` | Import the shell CSS, then the removed course rules |
| `scripts/offline.mjs` | Shell builder with the preset |
| `scripts/retain-releases.mjs` | Re-export |
| `scripts/service-worker.js` | Deleted, so nothing can fall back to it |
| `scripts/build.mjs` | One added line copies the shell into the output |

Results:

- `npm run build` succeeded.
- The built `index.html`, including the injected App status markup, is
  byte-identical to the baseline build apart from the release ID.
- The built `sw.js` differs from the baseline only in the configuration
  object and the lines that read it (app id, app name, download-ID pattern,
  notification titles, the window-timeout message, the recovery page's
  language, theme key, brand and subtitle, and the two query parameters).
- The release ID differs, because the worker source and the added shell files
  are hashed.
- The same nine test files as the baseline:
  `code-runner`, `offline`, `deployment-assets`, `browser`, `lifecycle`,
  `download-recovery`, `download-native-progress`,
  `download-native-recovery` and `course-navigation`.

| Run | Result | Log |
| --- | --- | --- |
| Baseline (unmodified copy) | 47 of 47 passed, 7 min 26 s | `baseline/relevant.log` |
| Swapped | 47 of 47 passed, 7 min 0 s; the same test names as the baseline | `swapped/relevant.log` |

The course's other suites (lesson content and models) do not touch these
modules and were not run.

## 5. Interfaces

The configuration and the backend contract are in the
[shell README](../shell/README.md#configuration). In short:

- `defineShell({appId, appName, runner, appStatus, restart, offline, header, manuals})`
  returns one section per mount function, each carrying the app id.
- A backend factory returns a port with a post method, a terminate method and
  message and error handlers. `workerBackend(url)` makes a Worker;
  `machineBackend(createMachine)` adapts a machine with restore or boot, exec,
  destroy and optionally memoryBytes.

## 6. New component: Manuals

Written for the shell; not extracted. It follows the runner panel's popover
code and the header icon and label contract, and uses the official book
symbol from the course's bundled icons (Apache-2.0).

Verification list, all automated and passing:

| Check | Where |
| --- | --- |
| Entry needs tool and version; command or docs required; unknown fields, multi-line commands and non-http links rejected | `manuals.test.mjs` |
| Lab implementation needs an explicit unimplemented list; empty list allowed | `manuals.test.mjs` |
| References from a map or a function of the route; only own keys | `manuals.test.mjs` |
| Configuration carries the section and checks a map early | `manuals.test.mjs` |
| No control or panel without references | `browser.test.mjs` |
| Icon, label, accessible name; order Code runner, Manuals, Offline, Theme | `browser.test.mjs` |
| Enter opens; focus moves to Close; nonmodal; Escape and Close return focus | `browser.test.mjs` |
| Lab marker text with the exact options; docs link opens in a new tab; version line | `browser.test.mjs` |
| The terminal receives exactly the command, for two entries | `browser.test.mjs` |
| Content changes with the hash route; empty state; open panel closes on a route change | `browser.test.mjs` |
| Without a terminal: copyable text, Copy writes the exact command to the clipboard | `browser.test.mjs` |
| 360 and 1280 px, light and dark: panel inside the viewport, 44 px targets, no page overflow; screenshots | `browser.test.mjs` |
| Header layout test includes Manuals at 360 px | `browser.test.mjs` |

Screenshots are in `/home/user/platform-build/shell/screenshots`.

## 7. Documentation compared with code

| Topic | Documents say | Code does |
| --- | --- | --- |
| Native transfer stall | CUDA C++ Lab: 45 s without progress | CUDA Python Lab worker: 20 s, polling every 4 s |
| Paused badge colour | CUDA C++ Lab: #946200 | Guide and CSS: #925500 |
| Neutral badge glyph | CUDA C++ Lab: dash | Guide and code: dot |
| Restart to use saved update | CUDA C++ Lab: secondary action | Not in the CUDA Python Lab code |
| Same-document navigation | CUDA C++ Lab: router | Python course is hash-routed; its worker honours the request header, its pages never send it |
| Introduction focus return | Both designs: focus returns to the starting control | Only if that control is still connected and not hidden; when a lesson's Run is replaced by a hidden Stop, Escape leaves focus on the page body. Kept; the demo test records it |
| Recovery reload during a run | CUDA C++ Lab: cancel reload while a run is active | The dialog has no such check; it relies on the course's save hook |
| Header theme key | Not documented | The key the header uses when it creates a theme button is derived from the base path only, so two apps at the same base path would share it (does not affect CUDA Python Lab, which has its own button) |

The new documents describe the code and mark CUDA C++ Lab-only behaviour.

## 8. Changes a course needs to consume the shell (inferred; the swap did them in a copy)

1. Copy `src/` (and the preset, or its own configuration) beside the course's
   modules and into the build output.
2. Replace the modules listed in section 4.3 with calls to the mount
   functions, or keep thin wrappers as the swap did.
3. Keep the removed course CSS rules in the course's own stylesheet.
4. Delete the course's service-worker source; the shell builder writes
   `sw.js`.
5. A course with its own app id gets new storage, cache and event names; to
   keep installed learners' data, use the course's existing id, as the preset
   does.

## 9. Licences

The project adopted the [MIT licence](../../LICENSE) after extraction.
See the [shell notices](../shell/licenses/NOTICES.md) for the original
repositories and their terms at the time of extraction. The Material
Symbols paths retain their Apache-2.0 terms. Ship the licence text
beside the module.

## 10. Not verified, open questions, risks

- **Machine backend with a real emulator.** Tested only with a fake machine;
  timing, memory figures and crash reporting of a real emulator are untested.
  What "fresh per run" means for a machine is a course decision the shell
  cannot enforce.
- **Physical devices.** No Android, iOS or Safari testing. Chromium only.
- **Older installed workers.** Migration from a previously installed worker
  of a real course was not exercised by the shell's tests; the swap ran the
  course's own lifecycle tests, which cover what they cover.
- **Release ID.** A course switching to the shell gets a new release ID once,
  because the worker source and file set change. Installed learners see an
  update.
- **Licence**: see section 9.
- **Open question:** should the shell own a soft router for multi-page
  courses, or should such courses rely on fast machine restore? See the
  [shared environment design](../../docs/shared-environment-design.md#why-the-environment-survives-a-lesson-change).
- **Open question:** fix the introduction focus-return limitation in the
  shell (a behaviour change for CUDA Python Lab), or leave it to each course?
- **Open question:** the shell's defaults keep CUDA Python Lab's meta names
  and query parameters (which contain "gpu"). Neutral names would be clearer
  for other labs but would need the preset to set the old ones.
