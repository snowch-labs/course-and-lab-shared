# Cold startup of the Debian v64 C guest

**The experimental Debian guest reached Bash 6.41 seconds sooner.** The
median prompt appeared at 25.52 seconds. Its first Bash command finished
at 25.90 seconds, missing the under-25-second goal. The first correct C
result arrived 4.53 seconds sooner despite a slower compiler invocation.

Private investigation on 17 December 2026, branch
`perf/debian-startup` from faf26af. The stock input is the security-refreshed
rc.3 assembly. The experiment retains a fresh machine, the 768 MiB memory
setting, verified on-demand storage, the C development layer and Bash.
It changes the private base disk and guest boot arguments. No change to
a release, deployment or course.

[All 20 trials](results.csv) · [Reproduce and interpret](REPRODUCE.md) ·
[Licensing review](../../../docs/licensing/review-history.md#2026-12-17--debian-startup-performance-probes)

## Comparison

Medians of three cold runs per row group. Stock uses 01, 17 and 20.
The experiment uses 14, 18 and 19. The first observation in each group
was exploratory. The two confirmation pairs independently saved 6.76 s
and 5.58 s to the prompt, and 5.29 s and 4.31 s to the first program.

| Metric | Stock | Experiment |
| --- | ---: | ---: |
| Bash prompt, s | 31.93 | 25.52 |
| Prompt range, s | 31.78–31.94 | 25.18–26.21 |
| First successful Bash command, s | 32.15 | 25.90 |
| Command agent ready, s | 31.54 | 26.19 |
| Bash and agent ping complete, s | 32.16 | 26.27 |
| First successful program including startup, s | 40.58 | 36.05 |
| First program range, s | 40.52–41.22 | 35.22–36.27 |
| First compile, link and run alone, s | 8.39 | 9.40 |
| Repeat compile, link and run, s | 2.63 | 2.94 |
| Encoded response bodies by prompt, MB | 26.51 | 24.01 |
| Encoded response bodies by first output, MB | 52.99 | 53.63 |
| Peak renderer RSS, MiB | 975 | 984 |
| Base disk, bytes | 19,607,552 | 35,450,880 |

In the experiment Bash appeared before the command agent. Courses should
wait for an actual agent response before sending work. A prompt alone
would overstate readiness. The test waits for both services and writes
the source before compiling. The time for the first compiler command
increased by 1.01 s and repeat time increased by 0.30 s. These costs
matter for exercise suites. Benchmark a full course before extrapolating.
The observed memory ranges overlap. The larger disk adds about 15.84 MB
to static hosting even though on-demand transfers through the first
program increased by only 0.64 MB.

## Where the improvement came from

Median duration within each run in seconds. Separate medians need not sum
to the median total. These are external observations at serial boundaries.

| Interval | Stock | Experiment |
| --- | ---: | ---: |
| Navigation to first serial byte | 8.49 | 9.12 |
| First serial byte to early init | 11.20 | 9.72 |
| Early init to Debian handoff | 3.27 | 3.12 |
| Handoff to Bash prompt | 8.63 | 3.28 |

The clearest gain came after the kernel had already started Debian.
The [setup program](setup.c) performs mandatory setup with direct system
calls. It mounts the same temporary filesystems, prepares loopback and
the hostname, and requires the 9p bridge before reporting success.
The winning variant reads ten unmodified kernel modules from the pinned
disk in dependency order. The existing supervisor still launches the
agent and Bash and restarts them. Nothing moved into a cached VM.

The same firmware and XZ-compressed Debian kernel still run inside v64.
Time before the first serial byte includes runtime loading, firmware and
early kernel work. This test cannot separate those costs. The measured
kernel interval after that byte also includes emulation and scheduling.

## Which changes mattered?

- **01–03, baseline and diagnosis.** Verbose kernel messages showed
  timer-based delay calibration was already active. The base-only prompt
  took 32.13 s, close to stock C at 31.93 s. The compiler disk alone does
  not explain the delay. In 02 the first SCSI line appeared at 20.98 s,
  both disks were attached by 22.88 s, SquashFS reported at 22.93 s and
  PID 1 handed off at 23.69 s. The last interval includes probing and
  overlay work. The trace does not isolate overlay time.
- **04–06, hardware and translation.** Suppressing i8042 keyboard and
  mouse probes on this serial VM took 30.07 s to Bash. Disabling ACPI
  alone took 31.27 s. Synchronous JIT publication took 31.42 s.
  The differences are too small to choose a JIT change from one trial.
- **07–08, disk and script.** LZ4 with the original setup reached
  Bash at 29.95 s but added 5.35 MB before the prompt. On a separate
  instrumented LZ4 trial, the stock script spent 2.32 s on directories
  and mounts, 2.09 s detecting and mounting the file bridge, and 0.50 s
  on final setup. That includes process startup. Serial diagnostics can
  change timings.
- **09–13, native setup.** A small musl program makes the mount and
  network system calls and uses one modprobe process for the bridge.
  The full LZ4 variant took 29.35 s, falling to 26.59 s with the combined
  device settings. Native setup with XZ took 29.48 s and 29.46 s
  respectively, with only 24.94 MB at prompt. The device settings alone
  on stock took 29.91 s. These single passes are exploratory. Some disk
  preparation overlapped early trials, especially 09.
- **14–16, direct module loading.** The helper loaded ten existing kernel
  modules in dependency order from the pinned base image. Combined with
  LZ4 and both device settings this reached Bash at 25.52 s. The next
  trial read ahead 33 base blocks and one development disk block
  identified before the agent ping in 14. It took 26.27 s. Adding
  nr_cpus=1 and preempt=none took 25.95 s. Neither improved the observed
  first program time. Keep verified on-demand loading. Reassess read-ahead
  separately on higher latency networks.
- **17–20, confirmation.** Two pairs reversed order, stock then experiment
  followed by experiment then stock. Keep these separate from release
  acceptance tests. Each timing run used fresh Chromium 160.0.8195.19,
  loopback HTTP, a 768 MiB guest and one emulated CPU on a shared Linux
  host with four CPU equivalents. The small sample cannot establish
  classroom latency.

## Recommendation and remaining work

Keep the native setup work for a follow-up. Do not ship this configuration
yet. Each of the three experiment runs missed 25 seconds even for the
prompt. The next controlled comparison should keep the native LZ4 image
fixed and restore ACPI, then test the same guest with an actual course
and repeated exercises. The first task establishes how much of the gain
survives with normal power management. The second checks the compiler
trade-off. Only then prioritise reducing time before early init.

The private `lean+direct` variant disables ACPI and i8042 probes for a
serial terminal. This could affect guest shutdown, interrupt routing or
other devices. It does not validate other lab profiles. The direct loader
is tied to 6.1.0-59-amd64 and this image's modules.dep. Generate and check
a dependency list when changing kernels or use the existing modprobe
variant. This helper requires a working bridge and cgroup2 and deliberately
rejects guests containing nsd. It does not support their optional setup.
No checkpoint, backend, new package or release input change is required
for these private measurements. Adoption would need a new reviewed build.

## Verification and limits

All 20 timed boots completed. All 19 C runs compiled and ran the program
twice and rejected invalid C. Separate Chromium acceptance runs on the
selected variant passed for base and C. Both checked corrupted block
rejection, editing, history, completion, Ctrl+C, timeouts and restarts.
Base requested zero C blocks. The C run tested a synthetic 9p course
import, Python, archives, Make, pkg-config 1.8.1, static and dynamic
linking, pthread compilation and diagnostics. Missing favicon requests
returned 404 without affecting the tests. No actual course was changed.

All five disk variants reproduced from verified inputs. The additional
[link evidence and open obligations](../../../docs/licensing/review-history.md#2026-12-17--debian-startup-performance-probes)
apply to the experiment. The private test site is not a distribution
bundle. Keep publication on hold.
