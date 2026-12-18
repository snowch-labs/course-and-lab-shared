# Where does the JSLinux prompt advantage come from?

**Focus the next v64 experiment on early Linux startup.** JSLinux
presented a prompt 13.7 s earlier on the cold medians. The lead fell
to 7.2 s by the first successful program. Once the command had been
entered, v64 finished both builds sooner in all three pairs. A fast
prompt is a real benefit for shell lessons even when the compiler
closes part of the gap.

Private investigation on 17 December 2026, branch
`perf/jslinux-black-box` from `1b88767`. [Measurements](results.csv) ·
[Reproduction](REPRODUCE.md) · [Hosting and rights](../linux-compare/SELF-HOST.md)

## Matched 256 MiB runs

Median [min–max] of three fresh browsers per guest on a shared Linux
host with four CPU equivalents. The order was J–V, V–J, J–V. The
[JSLinux console](https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256)
ran Alpine 3.23.0 with GCC 15.2.0 over public HTTPS. The other side
used the verified Debian rc.3 C inputs, GCC 12.2.0 and the private
[lean+direct experiment](../debian-startup/README.md) via loopback HTTP.
This changes the base disk and boot options, retains the C layer and
reduces guest RAM from 768 MiB for comparison. It is an experimental
Bash guest. See the earlier study for stock measurements.

| Time in seconds | JSLinux | v64 |
|---|---:|---:|
| Navigation to prompt | 13.57 [12.69–13.63] | 27.28 [25.91–27.33] |
| Navigation to successful uptime query | 14.72 [13.97–15.05] | 27.71 [26.25–27.72] |
| First compile and execution | 12.19 [11.65–16.55] | 10.43 [10.03–10.61] |
| Navigation to Hello, C! and prompt | 30.90 [29.36–34.76] | 38.10 [37.16–38.51] |
| Repeat compile and execution | 5.23 [4.91–5.40] | 3.29 [2.97–3.39] |

Each program uses stdio and puts, compiles via cc without extra flags
and runs in a new output file. The two public and local command paths
differ. Keyboard typing, echo checks and pauses cost the public side
about 4.6–5.1 s between prompt and first build submission, versus
0.65–0.80 s over serial including a local directory change. End-to-end
times include this work. Build times exclude typing and include shell
return. The detected prompt brackets were at most 83 ms wide. Command
completion has polling uncertainty too. No course import, agent handshake,
browser launch or GPU setup is included.

Pilots a and b stopped after an unexpected prompt on changing directories
and an input-length guard respectively. Both remain in the CSV. The
corrected harness kept the public home directory and shortened the test
filenames. All six cold C trials succeeded twice. There were no failed
CDP requests recorded at those milestones. The public service is mutable,
host and upstream caches may persist, and the sample is small.

## How v64 spends that time

| Interval | Median s | Range s |
|---|---:|---:|
| Navigation to emulator started | 0.88 | 0.33–1.00 |
| Started to first serial byte at normal verbosity | 8.38 | 8.22–9.32 |
| First byte to early init loading marker | 10.80 | 9.66–11.03 |
| Early init to Debian handoff | 3.47 | 3.25–3.75 |
| Handoff to Bash prompt | 3.46 | 3.36–3.62 |

Compute each interval before taking medians. They need not sum.
The early init marker follows profile selection and precedes early mounts
and module loading. The handoff includes disk and layer setup. Early
init took 20.13 s to reach on median, already longer than the entire
public wait for a prompt. Even eliminating the whole handoff-to-Bash
interval would leave most of the gap.

## Comparing kernel observations

On the public terminal, uname reported Linux 6.19.3. PID 1 was named
init. The root mount used 9p. The boot flags requested read-only root.
The normal kernel log had timestamps disabled. An additional visit using
the [documented cmdline option](https://bellard.org/jslinux/faq.html)
with printk.time=1 confirmed timestamps were enabled. It reached the
prompt in 13.063 host seconds. In that visit, Linux logged its version
at 0, 9p at 0.623, root mounted at 1.835 and the init launch message
at 1.866 **guest seconds**. The startup control and the timed visit
each returned 190 log lines. Kernel configuration and module count were
unavailable. These facts cannot establish how the web service boots,
whether it uses a snapshot, or what time it spends in firmware or decompression.

On v64, Linux 6.1.0-59-amd64 runs our early init before handing off to
Debian. Two SquashFS disks and a writable overlay support the C profile.
9p is available for course files. That differs from a 9p root, but the
timings do not isolate filesystem choice. Public guest uptime advanced
by about 25.1–29.4 s over about 25.2–29.4 host seconds after the first
query. Even matching rates later cannot synchronise the two initial clocks.
Subtracting uptime from prompt time would mislabel several stages.

## Small CPU control

In one fresh guest on each side, assemble the same original x86-64
loop and run it four times. The multiply-add recurrence has a dependency
chain and one predictable backwards branch. After 20 million updates
the low word must be 654669057. All eight exit checks passed.

| Enter to prompt, ms | First | Next three | Empty shell control |
|---|---:|---|---|
| JSLinux | 559 | 546, 562, 558 | 20, 23, 19, 20 |
| v64 | 677 | 509, 480, 521 | 24, 19, 21, 20 |

This includes process launch, code translation, scheduling and polling.
The empty shell command omits process launch. It is a noise indicator.
Neither hardware throughput nor compiler workload is represented by
this loop. Early boot runs much more varied code. Measuring cold code
translation and page faults there has more value than tuning this loop.
The first-iteration difference cannot identify JIT cost by itself.

## Clean-room boundary and limits

The observation path used visible terminal commands, ordinary keyboard
input and passive browser metadata. Resource Timing reduced URL suffixes
to category totals in the page. CDP counted completed requests and bytes
without reading bodies. No public emulator code, guest binaries,
configuration, disk contents or implementation traces were exported or
examined. No page functions were called to control the remote VM.
Normal browser execution and caching occur. The independent local
investigator inspected only our verified inputs. A separate read-only
review checked the measurement boundary, clock interpretation, controls
and licence limits. This is performance research, with no certification
of legal clean-room status or right to redistribute the public demo.

## Warm controls and CPU use

Each row below is one separate two-visit observation. Close the page
and reopen it in the same context. Reuse the browser cache, start a
new guest and check a command after both prompts.

| Service | First → second prompt, s | Transfer to prompt, decimal MB |
|---|---:|---:|
| Public | 11.955 → 4.893 | 8.88 → 0.000206 |
| v64 normal loopback | 27.643 → 26.242 | 23.76 → 16.01 |
| v64 with private immutable cache headers | 26.365 → 25.898 | 23.76 → 8.59 |

A warm public visit has a large observed advantage. The explicit private
cache experiment cut the local page's reported bytes by 64% while
saving 0.47 s within that pair. It retained all verification. This
does not estimate the benefit of caching on a remote course network.
Chromium may revalidate or refetch files despite cache hints. The
counters alone cannot distinguish every cache, worker and storage path.

In the three cold C pairs, median cumulative encoded transfers at the
prompt were 8.88 versus 23.76 MB, then approximately 42.07 versus
53.66 MB near the first program. The public first-program sample came
210–211 ms later than the greeting check. Worker traffic can be missed
by a page target. Resource Timing can omit entries and report opaque
or cached sizes. Avoid adding the two measures. Last Wasm-labelled
response ends were 3.26 and 0.18 s respectively on median, which
cannot measure compilation or instantiation.

Reported renderer CPU time to the prompt was 8.29 versus 68.90 CPU s
on the cold medians. This sums all threads of surviving renderer
processes, including parallel browser work. It omits exited processes
and CPU charged elsewhere. The disparity warrants investigating
compilation and cold guest code paths. It does not identify how each
engine works or measure energy.

## Where to look next

Two diagnostic v64 boots enabled verbose serial output and earlyprintk.
The second added an init-exec marker and retained guest timestamps.
Instrumentation changes timing, so these runs stay outside the headline
sample. Each row shows host time since browser navigation.

| Marker | Trace 1, s | Trace 2, s |
|---|---:|---:|
| Emulator started | 0.311 | 0.332 |
| Early console in kernel setup | 0.488 | 0.464 |
| Linux version message | 7.139 | 6.830 |
| Early init loading | 19.436 | 18.456 |
| Handoff | 22.832 | 22.116 |
| Prompt | 26.537 | 25.704 |

1. **Measure the path to init first.** The longest interval here is
   11.63–12.30 s between the Linux banner and early init. Trace 2
   observed the init launch message at 18.390 host seconds and 9.090
   guest seconds. Public init launch was at 1.866 guest seconds.
   The different devices, drivers, filesystems, init responsibilities,
   consoles and clocks preclude a direct subtraction. Trace device
   probes and waits on v64. Compare each change against a fixed control.
2. **Isolate the compressed kernel path.** Emulator start to early setup
   took just 132–177 ms including firmware. Setup to the version banner
   took 6.37–6.65 s and about 4.50 billion emulator-counted instructions
   in both runs, about 69% of the count to prompt. Maximum sample
   gaps were 216 and 220 ms. This is an interval containing setup,
   decompression, relocation, kernel work and console delay. The banner
   may be buffered. It does not measure XZ alone.
   [Private input inspection](payload.py) verified an 8,141,472-byte
   payload including its length trailer and a 65,907,520-byte decoded
   result. Three native in-memory checks and decodes cost 683, 1116
   and 609 ms. The browser has a different runtime and memory budget.
   No speedup was demonstrated by this control. Measure decode entry
   and exit before considering a different compression setting. The
   decoded ELF alone cannot replace a bzImage. Keep the loader contract,
   randomisation, digest checks, matching sources and notices.
3. **Retain functionality and remeasure.** Keep Bash and the course
   agent. Test normal ACPI, shutdown, repeated commands, real course
   imports, memory, bandwidth and latency at the supported 768 MiB.
   Require at least five balanced confirmation pairs per promising
   change. The present findings support a focused experiment. They
   give no basis for changing platforms, enabling snapshots, mirroring
   the public service or publishing a new runtime.

## Verification

Source screening, repository preflight, the private historical preview,
the UTF-8 browser exercise, study checks and prior disk and read-ahead
controls passed. The stock rc.3 archive verifier checked the embedded
source and notices. One independent historical rc.2 readback was skipped
because its full five-archive input set was unavailable. No hosted CI,
full production rebuild or licence clearance is claimed.
