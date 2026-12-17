# Repeat the Debian experiment privately

Start at the investigation branch in the shared repository. Use a fresh
private directory outside Git on Linux x86-64. The output disk is a
benchmark input only. Keep the binaries, build logs, signed package cache,
notices, original sources and compiler maps private. Do not export the
test runtime or replace any release files.

## Prerequisites

Use the verified security-refreshed [rc.3 C assembly](../../distribution/rc3/RESULTS.md).
Set SITE to its site directory with the original SHA256SUMS in the parent.
Keep matching corresponding-source archives. Use the Chromium, Playwright,
Node, Python and squashfs-tools versions from the [comparison](../linux-compare/REPRODUCE.md).
Set CHROMIUM and NODE_PATH accordingly. The benchmark binds only to loopback.
It runs one real Chromium process per trial with no interception.

Set BUILD to the verified private musl 1.2.3 build containing m and
musl-1.2.3. To recreate these directories without old distribution inputs,
start from an empty BUILD and the [signed-source instructions](../musl-boot/minimal/README.md).
Set INPUTS to the directory containing musl_1.2.3.orig.tar.gz. Use Debian
GCC 14.2.0-19 and binutils 2.44-3. From the checkout root run

```sh
set -eu
umask 077
h="$PWD/platform/experiments/musl-boot/minimal"
(cd "$INPUTS" && sha256sum -c "$h/inputs.sha256")
mkdir -m 700 "$BUILD"
(
  cd "$BUILD"
  export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1700000000
  tar -xf "$INPUTS/musl_1.2.3.orig.tar.gz"
  cd musl-1.2.3
  ./configure --prefix="$BUILD/m" --disable-shared CC=gcc
  make -j4 install
)
```

## Assemble and verify

Use absolute paths. Set WORK to a new private output folder and run in Bash.
Allow about 400 MiB beyond the existing site, toolchain and source caches.
For independent rebuilds, run in two new directories and compare outputs.

```sh
set -eu
umask 077
p=platform/experiments/debian-startup
mkdir -m 700 "$WORK"
export SETUP_BUILD="$WORK/modprobe" DIRECT_BUILD="$WORK/direct"
export TRIAL_DISKS="$WORK/images"
mkdir -m 700 "$TRIAL_DISKS"
python3 -B -m unittest discover -s "$p"
node --test "$p/ahead.test.cjs"
bash "$p/link.sh" "$BUILD" "$SETUP_BUILD" link
bash "$p/link.sh" "$BUILD" "$DIRECT_BUILD" direct
for kind in lz4 steps native native-xz direct
do
    python3 -B "$p/disk.py" "$SITE" "$TRIAL_DISKS" "$kind"
done
```

The builder checks both squashfs-tools executables, the original inventory,
all base chunks, the reassembled disk, setup script, replacement executable,
link-member inventory and notices. The private repack uses a single
processor, fixed timestamps and numeric root ownership. The final image
must match [its exact pin](disk.py). A second extraction checks contents,
symlinks and modes. No Debian C layer file is rebuilt. Any mismatch warrants
investigation. Do not repin a changed input to continue.

## Measure

```sh
bash "$p/series.sh" "$SITE" "$WORK/results"
python3 -B "$p/bench.py" "$SITE" lean+direct accept
```

The first command replays [the 20 trials](results.csv), checks the observed
read-ahead set, and keeps a per-run JSON record and log. The second runs
the existing [guest acceptance suite](../musl-boot/debian/browser.cjs) for
both profiles. For a single measurement, use the variant and profile from
any row, for example

```sh
python3 -B "$p/bench.py" "$SITE" lean+direct c-dev
```

The server generates private manifests and substitutes the associated
hashes in a temporary in-memory loader. The deterministic replacements
are static responses for the experiment. Both manifests still require
the original rc.3 site pin and the test disk pin. The browser verifies
each manifest, runtime asset and demanded disk block. The private server
does not generate missing distribution materials.

## Read the results

[Results](results.csv) give milliseconds since navigation, except for
repeat_duration which measures just the second build and execution.
Browser launch and operator-side file checks precede navigation. vm marks
the return of bootProfile, not completion of asynchronous emulation.
serial marks the first byte, init the early PID 1 message and handoff
its final message before entering Debian. shell marks the prompt.
interactive waits for Bash to change directory, identify itself and echo
a response. agent records the readiness line independently. ping waits
for both shell and a successful serial round trip. source follows two
shell builtins writing a C program. first includes compilation, linking,
execution, the Hello, C! output and return to Bash. Both builds must exit
zero and invalid source must produce a diagnostic and exit one.

Bytes are cumulative encoded response bodies reported by resource timing
at prompt and first output. This excludes navigation, headers and unfinished
requests. The [previous study](../linux-compare/METHOD.md) used a different
network counter. Peak sums renderer RSS samples every 300 ms through the
diagnostic, so shared pages can be counted twice and brief peaks missed.
The host file cache persists. Browser caches and mutable guest state do not.
These trials omit course installation and classroom network latency.
