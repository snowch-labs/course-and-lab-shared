# Repeat the black-box study

Start on the investigation branch with a fresh private scratch directory
outside Git. Keep all sites, disks, guest builds and browser profiles
outside the checkout. Do not deploy the trial. Read the [boundary and
results](README.md) and the [existing self-host review](../linux-compare/SELF-HOST.md)
first. The live controls contact the public demo using its normal page.
Run only a small number of trials, serially. Keep untrusted guest text
out of commands. Use a disposable browser without credentials.

## Inputs

- Linux x86-64, Chromium 160.0.8195.19, Playwright 1.66.0, Node 24,
  Python 3.12. Set CHROMIUM and NODE_PATH as in the
  [prior study](../linux-compare/REPRODUCE.md). The public site is
  mutable. Stop and review any change to service terms, guest identity,
  command success or terminal behaviour.
- Follow the [Debian setup](../debian-startup/REPRODUCE.md) through
  assembly and verification. Only the direct variant is needed. Keep
  SITE, TRIAL_DISKS and DIRECT_BUILD set. Keep the source and notices.
  The original parent inventory must match
  `6c8255b28262e4a28185d858228c436333e92273642d0e60b6aeb0cb695f9c89`.
  The experimental base disk must match
  `b2e8513799c586005551119e16620b44313364124dbe5c766173b0e7a85d8886`.
  The server rechecks both before local trials. No public binary is
  turned into a local fixture.

## Commands

Run from the repository root in Bash. OUT must name a new private
directory. Review the two excluded pilot rows already in results.csv.
The corrected runner does not try to reproduce their input errors.

```sh
set -eu
umask 077
p=platform/experiments/jslinux-study
mkdir -m 700 "$OUT"
export TMPDIR="$OUT"
python3 -B -m unittest discover -s "$p"
python3 -B "$p/report.py" "$p/results.csv"
node "$p/observe.cjs" >"$OUT/facts.json"
node "$p/observe.cjs" --boot-log >"$OUT/boot.json"
trial() {
    python3 -B "$p/measure.py" "$SITE" "$2" "$3" >"$OUT/$1.jsonl"
}
trial j1 public cold
trial v1 v256 cold
trial v2 v256 cold
trial j2 public cold
trial j3 public cold
trial v3 v256 cold
trial jpair public pair
trial vpair v256 pair
node "$p/observe.cjs" --timed >"$OUT/timed.json"
trial vt v256 trace
trial jcpu public cpu
trial vcpu v256 cpu
trial cache v256 cachepair
trial vt2 v256 trace
python3 -B "$p/payload.py" "$SITE"
python3 "$p/report.py" "$OUT"/{j1,v1,v2,j2,j3,v3,jpair,vpair,vt,jcpu,vcpu,cache,vt2}.jsonl >"$OUT/results.csv"
python3 "$p/report.py" "$OUT/results.csv"
```

A nonzero exit requires inspection. Keep partial rows and count timeouts.
Each prompt or command poll has a 105 s deadline and each measurement
subprocess has 240 s. Preserve empty logs separately as failures. Use
unique trial IDs for further attempts. Never pool trace, CPU or warm
visits with the three cold C trials. A new Chromium process starts for
each trial. Pair modes close the first page and create another page in
the same context, keeping ordinary HTTP and browser caches but starting
a new guest. No browser request rewriting, persistent profile, uploaded
disk or remote debugging of implementation code is required.

## Fields

See [results.csv](results.csv). Times are ms except uptimeValue and
timeEndValue in guest seconds. The two prompt columns bound first observed
readiness between the last negative poll start and first positive poll end.
A 15 ms sleep does not bound browser scheduling. Commands must return a
fresh marker, zero status and prompt. The C commands must also print the
expected greeting. usable includes typing the uptime query. first and
again start at Enter or a serial send. elapsed starts immediately before
navigation and ends at first successful command completion with the
greeting. Net counters are cumulative completed page-target CDP requests
and encoded bytes. firstNet.ms records the actual sample time. Blank
fields mean unmeasured or unavailable. Resource Timing groups use URL
suffixes only. Browser time origins for resource and local guest marks
can differ slightly from host navigation start. CPU counters in trace
mode are cumulative unsigned deltas sampled roughly every 100 ms with
additional samples at milestones. A full wrap within a gap would be lost.
