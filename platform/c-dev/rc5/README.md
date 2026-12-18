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

## Private prepared state

This feature is disabled unless a trusted consumer explicitly invokes
`tryPrepared(root, onError, ownerSignal, spec, initialize)`. Callers keep
the conventional boot path independent. A null result requests exactly
one normal boot. Cancellation propagates. Once admitted, never restart
a learner session automatically.

Only a fresh isolated capture on the identical pinned machine may supply
the descriptor. Keep the compressed bytes and SHA-256 together in trusted
process memory. Bind machineKey() to the trusted loader and machine manifest,
which pins v64, firmware, kernel, initramfs and both disk layouts. Use
compilerEvents on capture. Accept no URL, saved learner state or metadata
from a download. The private reader only allows loopback on the same origin,
caps gzip at 32 MiB and output at 64 MiB, and checks the exact lengths.
The 15 second budget includes the emulator-loaded event and initialization.

Before handing the guest to any consumer, run initializeSession from
session.mjs with the verified static session.c executable. Use a fresh
256-bit Web Crypto seed and separate challenge on each attempt. The Linux
helper credits and reseeds the kernel RNG, checks nonblocking getrandom,
requests current wall time and sets CLOCK_REALTIME. Require the challenge
and readback within one second. No learner or worker activity is permitted
before admission. No network device is available in the guest.

This protocol trusts the browser, host clock, capture process and build.
It cannot rotate every cloned kernel secret, identifier, process or timer.
Do not distribute RAM images or use this guest for secrets. Require security
and licence review, authenticated provenance, source delivery, device tests
including suspend and clock drift, and explicit owner approval first.

## Pinned initramfs overlays

For the private v64 profile only, overlay.py builds a new initramfs from
the verified original boot.cpio. Supply the MIT init source from
fast-evidence/init/helper.c in the frozen source archive and a separate
musl installation to helper(). The one source change prepends /overlay
to the two C development lower layers. The helper and newc image are
reconstructed outside the repository. The consumer supplies verified
relative file names, bytes and modes. Keep its packaging policy and
lesson selection out of the machine loader.

The optional bootProfile initramfs setting is a trusted build descriptor
with path (a simple .cpio filename in the profile root), bytes (up to
16 MiB) and sha256. The normal reader checks size and digest before
launch. Omit it for the original boot path. On capture pass the same
descriptor to machineKey and on restore as the final argument to
tryPrepared. A different image or plain machine rejects the state
before download. A successful restore already contains the lower layer.
Additional payloads in RAM require their own rights and privacy review.

Run the overlay tests from here with B set to the private machine inputs.

~~~sh
python3 -B -m unittest test_overlay
node --test loader.test.mjs
~~~
