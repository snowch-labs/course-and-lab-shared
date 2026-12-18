# Repeat the diagnostic series

Start with [the verified RAM experiment](../ceiling/REPRODUCE.md).
Prepare its parent builds twice and keep the existing configuration and
digests. Use its SITE, TRIAL_DISKS, HARDENED, CHROMIUM, NODE_PATH, CORE
and an executable private TMPDIR. Run from the repository root on Linux
with Python 3.12, Node 24, readelf and Chromium 160.0.8195.19. Set OUT to
an unused absolute private directory outside Git, and SOURCE_TAR to the
retained rc.3 complete-corresponding-source.tar verified with the private
candidate checks. Keep the full original source, notices and build tools.
Never change pins to accommodate different inputs.

```sh
set -eu
umask 077
a=platform/experiments/emulator-lz4/diagnostic
export OUT SOURCE_TAR
cmp "$CORE/a.wasm" "$CORE/b.wasm"
cmp "$CORE/stock/LICENSE" "$SITE/licences/emulator/LICENSE"
cmp "$CORE/stock/LICENSE.MIT" "$SITE/licences/emulator/LICENSE.MIT"
python3 -B -m unittest discover -s "$a"
bash -n "$a/series.sh"
bash "$a/series.sh"
python3 -B "$a/evidence.py" "$SITE" "$SOURCE_TAR" "$OUT/bin1" "$OUT/bin2"
```

Run serially. The script preserves two pilot slots but does not
deliberately recreate the scheduling overlap of kernel2 and cpu1 in the
original investigation. Inspect any failure in the private directory.
Keep failed trials, retry separately and report exclusions. All tests
use a temporary HTTP origin bound to loopback. No lab server, public
service, course, network interception or checkpoint is involved. The
timer includes all resource loading from navigation. Guest measurements
from ready isolate execution once the verified files are resident.
The browser process itself launches before navigation.

The helper is built on two new guests with the embedded GCC using the
source in this directory. Source SHA-256, command and expected ELF hash
are in run.py and build.js. The series compares both builds, validates
notice and package correspondence and injects the checked bytes through
9p into fresh guests. The guest runs the helper from its private /tmp.
The loader and guest disks remain unchanged on disk. The kernel mode
adds temporary console and initcall flags in the private loader. The
per-trial deadline is 200 s, with a 95 s guest command deadline.

Use only the exported CSVs for sharing. Keep raw outputs in private
storage. CDP names may encode ephemeral guest addresses. The symbols
trial reads the disposable guest's own kernel symbol list after
measurement for page attribution. No host symbols are needed.
The table stays in the trial process. Never commit raw profiles, ELF
files, disks or guest logs. The CSVs exclude the symbol table and
addresses. Re-export from the retained private observations with

```sh
python3 -B "$a/diagnostic_stats.py" "$OUT" "$OUT"
```

Times in timings.csv are browser milliseconds since navigation except
resident_prompt, prepare, compile, inclusive and repeat, which are
durations. The compile duration includes result and prompt verification.
For touch, inclusive adds the entire pre-read. RSS is the sampled peak
sum of renderer resident sizes. In cpu.csv each row counts leaf samples
from the preceding recorded event to the named endpoint, starting at
VM creation for init. Counts depend on scheduling. In stages.csv, CPU
times are guest microseconds, page faults are per waited child and the
syscall columns are only enabled for calls1. The zero values in those
columns on untraced rows mean disabled. Loader rows give process order
and guest ticks. Never add intervals across separate diagnostic modes.
