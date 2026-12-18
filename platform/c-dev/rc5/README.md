# Private RC.5 C development profile

API version 1 is a separate opt-in build for v64, x86-64 and 256 MiB.
The machine, manifest version and disk hashes remain RC.4. No existing
caller or release pin needs to change. Leave other guests on their current
profiles. This tree alone is incomplete for distribution.

## Build contract

Run Node 22 or newer. Call `require('./profile.cjs').buildProfile(root)`
with a private directory containing the checked machine components.
The returned `assets` Map contains relative filenames and bytes. Emit it
unchanged to one directory, including the demand-read parts. The build
checks whole disks, machine files and packs against pinned digests.
Treat the generated profile-data module, loader and channel as trusted
application code. Pin the entire assembled inventory outside the served
tree. No caller-supplied hash or response header overrides those checks.

The private [offline input tool](../../experiments/rc5/offline_inputs.py)
accepts the published complete offline tar, an authorised external course
checkout matching the experiment pins and a fresh private output path, in
that order. Use Python 3.12 with zlib 1.3.2. It verifies the original tar
against the Pages pin and reads selected components in memory. The exchange
remains outside shared. It omits the benchmark-only bytecode cache.
Use prepare_trial.py with the full verified private archives and cache
when repeating historical benchmarks.

## Session ownership

Import `bootProfile` and `profileVersion` from loader.mjs. Check for version
1 and call `await bootProfile('c-dev', root, onError, {signal})` once per
session. Root is a directory URL ending in a slash. The owner keeps this
VM across navigation, aborts on teardown and awaits vm.destroy() before
reusing session resources. A startup rejection or a fatal callback ends
that session. Retry with a fresh controller. vm.sessionSignal also aborts
on fatal errors. vm.prepareCompiler() shares one verified pack operation.
Missing optional packs fall back to ordinary verified reads. Corruption
terminates the session. A consumer owns workspace selection and installation.

Only set compilerEvents to true for a known ttyS2 guest. The consumer checks
the guest capability independently of worker readiness. After readiness,
compilerChannel(vm, vm.sessionSignal, options).ready() permits one W after
500 ms. Keep the returned channel and call cancel() on learner intent, busy
terminal or loss of visibility, even before ready. Supply canPrepare for
resource policy. The default 10-second watchdog requests interruption.
The guest must independently kill, reap and clean up on deadline or request
admission. Never run the disposable output. S/D/X/F report preparation only.

Create resultHints(vm, vm.sessionSignal) per request. Call ring() only after
publishing files, wait(pause, ms) between result reads, and close() in finally.
The pause callback accepts milliseconds and an optional AbortSignal and
resolves on interruption. R wakes at most eight waits. Keep ownership receipts,
digests, request IDs, deadlines and polling authoritative. Never resend a
request because a hint was missing.

Run `node --test *.test.mjs` here and the staged checks in AGENTS.md.
See the [release holds](../../../docs/licensing/review-history.md).

For private assembly also call `buildNotices(root)` on the same module.
Include every returned entry and expose a link to the notices. It checks
the pinned RC.4 legal texts and the 237 items in terms.sha256. Supply
course-specific notices separately. These files alone do not constitute
complete corresponding source.
