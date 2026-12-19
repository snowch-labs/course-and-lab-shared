# RC.5 startup experiments

This private branch measures changes to C Foundry startup on the RC.4
machine. RC.4 stays frozen. No new release, hosted site or distribution
approval is implied. Keep guest images, course inputs, Python bytecode,
temporary URLs and session logs outside Git.

## Reproduce privately

Use a new private scratch directory on Linux. Set the following paths.

- `RELEASE` points to a verified [RC.4 build directory](../../fast-release/README.md).
- `COURSE` points to an authorised read-only checkout matching the
  [course pins](../harden-linux/course.json) at revision `f229833`.
- `CACHE` is the canonical [48-module cache](../emulator-lz4/workspace/REPRODUCE.md)
  built in a private guest. Its SHA-256 is checked before use.
- `B` is a new absolute output path outside those inputs and the repository.
- `CHROMIUM` is the browser executable. Supply Playwright Core through
  `NODE_PATH`. Trials here used Node 24.22.3 and Playwright Core 1.66.1.

From this directory run

```sh
set -eu
umask 077
export B CHROMIUM NODE_PATH
python3 -B -m unittest
node --test startup.test.mjs
python3 -B prepare_trial.py "$RELEASE" "$COURSE" "$CACHE" "$B"
node benchmark.cjs control chapter both combined cache
node benchmark.cjs combined/building-libraries control/building-libraries
node benchmark.cjs idle cancel
```

The diagnostic driver accepts the same component layout from individual
private builds. It checks kernel, firmware, JS, indexed core, initramfs,
both disks, the five packs and all course exchange inputs. It reconstructs
an instrumented C-only loader from the RC.4 session template, disk reader
and authenticated pack decoder. This does not run the release packaging
workflow. A different gzip implementation can change archive bytes.
Use Python 3.12 with zlib 1.3.2 for the chapter pins. Investigate drift
before changing any pin.

## Comparisons

Each CLI run launches a fresh browser process per mode. Measure milliseconds
from navigation to a Bash prompt with the agent ready, completed workspace,
Run request, first verified example and second completion. Subtract first
from repeat for the duration of the second invocation. Bytes count HTTP
response bodies through first output. The driver uses loopback and no-store
responses. It exercises the real guest setup and Make commands. It excludes
the surrounding learner interface, editor and UI worker requests.

| Mode | Archive | Python cache | Compiler packs |
|---|---|---|---|
| control | Full | Off | After prompt |
| chapter | Selected | Off | After prompt |
| cache | Full | On | After prompt |
| both | Selected | On | After prompt |
| combined | Selected | On | During boot |
| idle | Combined setup | On | Fixed probe after setup, then Run |
| cancel | Combined setup | On | Interrupt an active probe before Run |

The default command is `make example EXAMPLE=first-program-1 RUN_ONLY=1`.
Append `/building-libraries` to use example 6 and verify the library ABI
and output. Keep other lessons on the full archive. The two subsets retain
the full non-native tree, shared metadata and libraries, plus the chosen
chapter and its examples. Each is a fresh guest with its own starter copy.
Do not switch chapters in place or assume all examples and reset flows
work. Verify their dependencies and tests first.

The cache is a pinned, opt-in upload. Each guest extracts its own copy.
The original startup script launches all three course workers. Compiler
preparation uses the existing session promise. The optional probe compiles
a fixed empty program without running learner code. The driver owns the
serial port until the probe has completed or interruption returns a prompt.
A real integration must route each Run through the same gate. Keep idle
warmup off by default. No snapshots are used.

## Tablet check

On an authorised local computer connected to a test tablet, run
`node benchmark.cjs --device`. The server binds only to IPv4 loopback.
Keep its random URL private. With Android USB debugging already configured,
use `adb reverse tcp:PORT tcp:PORT` with the printed port number. Open the
printed loopback URL on the tablet. Choose the chapter and mode, then
start a fresh guest. Record the values and failures locally. Each new
trial navigates again. Stop with Ctrl+C and remove the forwarding with
`adb reverse --remove tcp:PORT`. Do not expose the course on a public
host. A USB test still excludes real network latency.

Alternate full and combined trials on the same device, at least five pairs
per chapter. Separate new-browser and returning-browser samples. Check
immediate Run, cancellation, edits, resets and a real worker request before
considering a default change. Retain the original full archive as fallback
for unreviewed chapters. Integrity errors must stop the attempt.

## Private desktop results

[Trial records](results.csv) include the failed initial pilot. That pilot
omitted native/course.json. The corrected subset includes both manifests
and is covered by a regression test. Each successful run verified the Make
command and its repeat in an independent guest. The first pilot control
used the unchanged full archive. Driver validation and the optional device
page were added between batches. Compare time within the same chapter.

| Verified example | Full workspace | Combined workspace | Full first result | Combined first result | First result saved |
|---|---:|---:|---:|---:|---:|
| first-program-1 | 26.06 s | 12.95 s | 44.80 s | 29.69 s | 33.7% |
| building-libraries-6 | 24.47 s | 13.20 s | 64.03 s | 50.05 s | 21.8% |

Two fresh Chromium 156.0.8078.79 processes per arm per row, Linux amd64
loopback, four host CPU equivalents, one emulated CPU and 256 MiB.
The RC.4 worktree and all component pins were unchanged. This is a private
study of the real setup and Make path. It uses separately rebuilt pinned
components and the diagnostic loader, without rebuilding the complete
offline release. No Android hardware measurements are included.

On first-program-1 the chapter-only trial reached a workspace in 13.28 s
and first output in 40.15 s. The full course with bytecode took 33.27 s to
first output. With both optimisations and ordinary compiler timing it took
29.96 s. These are single runs. Prioritise the chapter and cache changes.
The incremental value of early compiler delivery remains uncertain.

One uninterrupted idle probe took 10.21 s, leaving 6.96 s from Run to
verified output and 30.35 s overall. A separate cancellation during the
probe released the terminal in 14 ms and both learner commands succeeded.
No gain in total time from blocking Run is established.

The local device page also passed a separate Chromium touch-viewport
smoke test at 800 × 1080. It reached first-program output at 28.44 s and
repeated successfully. This desktop check is excluded from the medians.

## External course benchmarks

Set `RC5_EXPERIMENT` to an absolute private directory to run a trusted
course experiment with the same machine, timing origin and loopback server.
Supply a flat `inventory.json` mapping filenames (including `trial.mjs`)
to lowercase SHA-256 hex digests. The harness checks every digest before
serving. Use only reviewed inputs. The local inventory is a trust root and
the module executes in the same browser origin as the guest assets.

The browser module exports `async trial({mode,inventory})` and returns JSON
metrics. Import `bootProfile` from `../loader.mjs` and pass `./` as its
document-relative machine root. Resolve course files against `import.meta.url`.
Inventory keys use `/experiment/<filename>` and contain bytes and sha256.
The module owns cancellation, validation and VM cleanup. Run
`node benchmark.cjs MODE ...` with the existing B and NODE_PATH settings.
External mode skips built-in course inputs and is CLI-only. Unset the
variable to reproduce the original study. This is a private test interface.

## Integration branch

The private loader accepts an optional `compilerEvents: true` in the
fourth argument to bootProfile. Reserve ttyS2 only for a guest explicitly
supporting this protocol. Normal boots keep it disabled. The guest and
compiler policy belong to the consuming course. There is no change to
the released manifest, machine, guest images or default course runtime.

For one idle compilation per VM, create a compilerChannel with the VM
and the session AbortSignal. Call ready() at independent worker readiness
and cancel() at the first learner request, even before readiness. Idle
time defaults to 500 ms. W asks for a disposable compile and C requests
interruption. Guest notifications S, D, X and F indicate start, completion,
interruption and failure. The guest must reap and clean up before serving
a request even if C was lost. A separate request protocol uses ! for
wake and R for result hints. Never infer ownership or success from a byte.
Keep the file exchange, verified receipts, deadlines and fallback reads.
Use only in the private benchmark until compatibility, licensing, tablet
and guest lifecycle tests are complete.
