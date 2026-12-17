# Repeat the private opcode study

Start from the repository root and the [private diagnostic guest](../diagnostic/REPRODUCE.md).
Reuse the pinned t10 CORE and original V64 inputs from the [parent build](../REPRODUCE.md).
Keep SITE, V64, CORE, HARDENED, TRIAL_DISKS, NODE_PATH and CHROMIUM.
The timing trials do not install the process helper or a course.
For the prior study's separate source and notice audit, retain its two
probe outputs, SOURCE_TAR and OUT or reproduce them first. Set TMPDIR to executable private
scratch, and BUILDS to a new absolute private path outside Git. Select
a host with room for two 550 MB expanded C filesystem streams, emulator
builds, browser profiles and logs. The script uses Linux memfd and procfs.
Set CACHE to the verified kernel source cache.
The supplied site and its original matching source and licence materials
must be available. Recheck them using the repository's private verification.

Use the locked offline Rust 1.97.0 toolchain with wasm32-unknown-unknown,
the original verified C objects, Python 3.12, Node 24 and the parent's
Playwright with Chromium 160.0.8195.19. Use the reviewed versions of
mksquashfs and unsquashfs. Neither root nor mounting guest filesystems
is required. Never substitute a hash to force a passing comparison.

```sh
set -eu
umask 077
o=platform/experiments/emulator-lz4/opcode
export BUILDS V64
cmp "$CORE/a.wasm" "$CORE/b.wasm"
python3 -B "$o/../early/verify.py" "$CACHE"
python3 -B "$o/../diagnostic/evidence.py" "$SITE" "$SOURCE_TAR" "$OUT/bin1" "$OUT/bin2"
mkdir "$BUILDS"
unset CPATH LIBRARY_PATH HOSTCFLAGS
python3 -B -m unittest discover -s "$o"
for kind in index compact wide
do
    bash "$o/build.sh" "$BUILDS/$kind" "$kind"
done
python3 -B "$o/native.py"
python3 -B "$o/../followup/paging_tests.py" "$BUILDS/index/a" "$BUILDS/wide/a"
python3 -B "$o/storage.py" > "$BUILDS/observed.json"
cmp "$o/disks.json" "$BUILDS/observed.json"
```

Each core build verifies the upstream input inventory twice, compares
both emulator notices against the original site, applies the parent
threshold generator and runs a compiled lookup oracle before building
Wasm. The Rust linker wrapper is invoked from the checked executable
source location so the private build storage can be noexec. Each browser
trial verifies both Wasm copies against the selected pin. The larger
translation cache also uses the prior [paging generator](../followup/expand.py).

The comparison oracle uses the two actual candidate functions with a
minimal encoding type and the exact source row keys. It compares both
pointer and length for every represented 256-key bank, the entire low
16-bit range, neighbouring gaps and extended probes. Other banks use
the original search. The native test harness compiles actual decoder
modules separately. It supplies GuestIp and ExecutionMode from the
pinned state module, assumes a long-mode-capable test CPU, passes through
the single test machine pointer and uses Rust debug assertions. These
test substitutes never enter the emulator. They do not establish
whole-machine equivalence. The external legacy decoder suite
tests/decode/decode.rs is absent from this source bundle. Only its
final module declaration is omitted in the disposable test crate.
The in-tree tests run alongside a deterministic comparison of 4,096
cases in each of seven modes under two feature masks. This includes
truncated inputs and compares complete debug representations.

## Run the trials

Use one browser at a time on an idle host. Keep every output directory
private. The runner makes a new session for each trial, continues to the
next trial after a failure and exits nonzero if any failed. Do not hide
an error by dropping its row. Retain raw observations outside Git.
The exporter refuses incomplete sequences or failed integrity checks.

```sh
bash "$o/batch.sh" "$BUILDS/screen" 0-ram 1-ram 2-ram 3-ram 4-ram 5-ram 6-ram 7-ram 8-ram 9-ram 0-ram 10-ram 11-ram 12-ram 13-ram 14-ram 15-ram 16-ram 17-ram 1-ram 0-ram
bash "$o/batch.sh" "$BUILDS/confirm" 0-demand 1-demand 2-demand 1-demand 2-demand 0-demand 2-demand 0-demand 1-demand
bash "$o/batch.sh" "$BUILDS/profiles" 0-cpu 1-cpu 2-cpu
bash "$o/batch.sh" "$BUILDS/accept" 1-accept
bash "$o/batch.sh" "$BUILDS/replicate" 1-demand 0-demand 0-demand 1-demand
bash "$o/batch.sh" "$BUILDS/storage" 1-demand 18-demand 19-demand 20-demand 1-demand
python3 -B "$o/records.py" "$BUILDS" "$BUILDS"
python3 -B "$o/summarize.py" "$BUILDS" > "$BUILDS/RESULTS.md"
```

The original run prepared the storage trials after the RAM screen.
Build and packing time is outside browser navigation. There is no hidden
fetch of disk blocks on the demand path. For the RAM screen the second
time origin is the instant all blocks are resident and checked. Both
clocks are exported. The harness does not expose these guests to the
public. All private servers listen only on loopback.

## Reading the exports

- results.csv gives cumulative navigation times in ms for ready, VM,
  init loading, handoff, prompt, verified Bash command, agent echo and
  first completed program. after_ready columns subtract residency time.
  gcc includes command dispatch, source listing, compilation, linking,
  execution and prompt return. repeat includes recompilation and execution.
  compile_us and instantiate_us are browser API durations for the Wasm
  module rounded to microseconds. They exclude background tiering.
  prompt_blocks counts individual disk requests by the prompt.
- CPU columns sum renderer CPU milliseconds through each milestone.
  They may exceed elapsed time. peak_KiB sums renderer RSS samples
  every 300 ms. It may double-count shared pages. Body columns count
  encoded same-origin resource bytes excluding document navigation.
  individual counts original disk requests through negative diagnostics.
- Counter values are cumulative at the named marker. first_steps
  counts interpreter steps, first_walks translation walks and first_wasm
  generated code bytes. Do not interpret these as host instruction counts.
- samples.csv gives aggregate Chromium leaf samples. init spans VM to
  the first init message. shell spans VM to prompt and includes init.
  first and repeat measure the respective command windows. Lookups
  inlined by the compiler may be attributed to callers. Raw profiles
  may contain guest addresses. Never commit or distribute them.

## Functional acceptance

Run the full-index candidate on the normal demand disks separately.
The inherited browser acceptance runner checks both profiles and
prints a transcript. Keep this file private despite the batch script's
common .json suffix. It is excluded from timing and table generation.

For compiler storage, each rebuild rechecks the original manifest,
each input block and both SquashFS tools. Each pack uses a transient
pseudo-file with data, three compression workers, fixed timestamps,
no xattrs and the reviewed image root mode. For rounds 19 and 20,
write only the selected tools and their parent directories in the
private packing tree. The packer runs actions before adding pseudo-files.
Require its action log to match the selected files exactly. Extract the full expanded
pseudo-file again and require exact equality of its SHA-256 with the
input. Two independent images must match, then the browser setup
rebuilds a third copy and checks the reviewed size and both digests
before issuing a new per-block manifest. The original files on disk
are never rewritten. Interrupted or failed attempts need a fresh
output directory and must be logged separately.
