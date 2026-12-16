# Fresh rc.3 C guest and the legacy x86 compilation threshold

This is a separate follow-up to the [rc.2 experiments](README.md).
The first private rc.3 comparison uses the BusyBox-free guest and Bash
from shared revision 1f74bef47054160eb3a746aab6ce10d9ae231bea.
The production inventory SHA-256 is
`07fe35d5fcd7a76054adbb98bd9c5705603ef9619ba1946731987066c3c3d377`.
The experiment changes only a private copy of the host loader. It neither
reuses running machine state nor changes the kernel, memory, disk or
verification logic.

## Hypothesis and method

Early guest execution dominated previous measurements. The emulator has
a threshold for compiling legacy x86 pages. Compare the default
(50,000 interpreted instructions per page) with a request for 5,000.
Earlier translation could shorten the interpreter phase or increase
compiler work for code used only briefly. This examines one option,
without attributing a specific interval exclusively to the JIT.

Five consecutive pairs alternate which setting runs first, starting
with default. Each trial launches a new Chromium process and context
with no shared browser cache. Host file caches remain warm. One guest
runs at a time on Linux with four shared CPUs, a single emulated core
and 768 MiB guest RAM. Chromium 156.0.8078.79 uses real loopback HTTP.
There is no request interception. The test uses a minimal review page
with production runtime files, without course setup, public navigation
or source downloads. It does not predict WAN or full course latency.

The harness adds browser launch, page setup and navigation to guest
milestones. It samples renderer RSS every second and can miss brief peaks
or count shared pages twice. The first serial byte depends on console
verbosity. The shell must answer a command after the prompt and the first
program must compile and exit successfully. Repeat measures a separate
compile and execution. Transfer counts come from browser resource timing
since the start of the guest trial. The original Node stdin pilot failed
before browser launch due to a global performance binding. A function
wrapper isolates the benchmark script. The pilot is excluded from timings.

## Repeat privately

Use a separate checkout at the revision above. Follow its
`platform/distribution/rc3/README.md` through private verification.
Use the checked result2 site, the pinned Chromium test dependency via
NODE_PATH and CHROMIUM set to the executable. Keep the matching source
archives and notices with the private build. The experiment copies only
the site into a temporary directory and binds to loopback. Keep the
temporary directory outside Git. Run from the investigation branch.

```sh
set -eu
lab=perf/v64/rc3
bench="$CHECKOUT/platform/experiments/musl-boot/debian/ux/bench.cjs"
python3 -B "$lab/heat.py" "$WORK/new/result2/site" "$bench" > "$WORK/heat.jsonl"
python3 -B "$lab/heat_summary.py" "$WORK/heat.jsonl"
```

The scripts are original MIT project work. The guest exercise is the
project's existing MIT benchmark loaded from the verified checkout.
Keep the loader, firmware, program sources, binaries, temporary profiles
and detailed logs out of Git. The production distribution hold applies.

## Results

All ten [guest trials](heat.jsonl) completed. Times are seconds unless
indicated. Values show median [minimum, maximum]. The final column
summarises within-pair differences. Positive time means a slower trial.

| Metric | Default | Early | Early minus default |
|---|---:|---:|---:|
| setup s | 0.46 [0.43, 0.74] | 0.50 [0.42, 0.76] | 0.04 [-0.28, 0.32] |
| first serial s | 10.74 [10.47, 12.09] | 10.97 [10.27, 11.62] | 0.50 [-1.61, 1.06] |
| agent s | 39.28 [38.73, 40.96] | 40.40 [38.99, 41.73] | 1.26 [-1.32, 2.44] |
| shell s | 40.11 [39.40, 41.69] | 41.10 [39.77, 42.51] | 1.42 [-1.30, 2.40] |
| first program s | 49.91 [48.69, 51.17] | 50.56 [49.43, 52.10] | 0.23 [-0.84, 3.20] |
| repeat s | 3.02 [2.88, 3.23] | 3.10 [2.98, 3.38] | 0.22 [-0.25, 0.32] |
| peak MiB | 760.89 [743.02, 803.60] | 780.23 [764.02, 787.23] | 18.22 [-23.37, 39.72] |
| shell transfer MiB | 25.28 [25.28, 25.28] | 25.28 [25.28, 25.28] | 0.00 [0.00, 0.00] |
| program transfer MiB | 49.81 [49.81, 49.81] | 49.81 [49.81, 49.81] | 0.00 [0.00, 0.00] |

Keep the default. The earlier translation request did not consistently
reduce time to first serial output, shell or first C result. The median
paired shell change was a 1.42 s slowdown. These five pairs on one host
cannot resolve small effects. Both settings met the 60 s first-program
target here. Neither approached a 30 s shell.

Next measure the time between the first serial output and the agent on
this exact guest. Use private diagnostic runs to separate module loading,
mounts and process startup. Compare against unchanged controls because
serial logging itself costs emulated time. Test warm starts and a realistic
course workspace before extrapolating to learners. No default change,
release or deployment is proposed.
