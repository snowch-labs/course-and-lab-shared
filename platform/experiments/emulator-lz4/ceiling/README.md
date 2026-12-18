# How fast can a fresh v64 guest start?

17 December 2026 · Local study on `perf/v64-lz4-emulator` from `de949d9`

[Reproduce](REPRODUCE.md) · [Local trials](local.csv) · [Public console trials](public.csv)
· [Pack digests](pins.json) · [Progress](PROGRESS.md)

**Pack the small set of blocks needed to boot, offer the GCC blocks on
request and keep investigating CPU time.** Loading both disks up front
would cost learners more memory and time to the prompt. Even after all
network activity ends, a fresh tuned guest takes about 7.4 seconds
to reach Bash here. There is no evidence for a two-second v64 boot
with this kernel, emulator and host. The experiment leaves releases,
hosting and production defaults untouched.

## 1. Remove every runtime request from the measured boot

Three fresh browser processes per condition, ordered RAM, demand,
demand, RAM, RAM, demand. Linux Chromium 160.0.8195.19, four shared
host CPUs, 256 MiB guest RAM, one virtual CPU, hardened LZ4 Debian
C guest and experimental t10 core. Browser launch and static site
generation are excluded. New contexts have no previous HTTP cache.
Host caches can persist. Measurements are wall seconds, with medians
and observed ranges. Each program result requires successful execution,
the expected greeting, zero status and a returned prompt.

| Interval | Demand on loopback | Entire guest in RAM |
|---|---:|---:|
| Navigation to Bash | 8.902 (8.164–9.335) | 10.214 (9.618–11.264) |
| Navigation to first result | 22.067 (20.390–23.216) | 21.225 (21.069–23.244) |
| Verified residency to Bash | — | 7.434 (7.159–7.829) |
| Verified residency to first result | — | 18.766 (18.289–19.809) |
| Source installed to first result | 11.469 (11.269–13.029) | 10.675 (9.835–10.866) |
| Recompile and run | 3.939 (3.726–4.060) | 3.565 (3.396–3.584) |
| Peak renderer RSS, MiB | 696 (696–717) | 1,044 (1,040–1,050) |

The RAM trial fetched and checked 934 blocks, 244,629,504 disk bytes,
six at a time. Runtime plus disks and loader measured 253,912,351
body bytes. The second clock starts immediately before the module
import, after fetching and verifying everything. Every RAM trial
checked for zero disk misses and zero subsequent same-origin resource
requests. No saved machine state. The RAM clock is a diagnostic best-case
estimate for this configuration. Only navigation totals describe cold
learner wait. RSS samples sum renderers every 300 ms and can double-count
shared pages or miss brief peaks.

## 2. Boot from a measured subset

Freeze the ordered reads of the first successful RAM run through source
installation, including the Bash check and guest agent echo. The 27
blocks compress to 5,374,322 bytes. Fetch and verify this one file
before VM creation. Ordinary loopback produced a prompt at 8.041 s
and first output at 20.323 s in the pilot. The C profile needs no
further disk request up to the first compile in the measured runs.
The underlying Linux and C disks are unchanged. This trace belongs to
the C guest. Train other profiles separately. The base-only test retains
the normal demand path.

## 3. Reduce compiler round trips

After writing the source, request four parallel gzip files containing
the next 113 blocks in round-robin order. They total 25,119,410 bytes.
The harness waits for verification before sending the compile command.
The timer includes that wait. A shell-only course can omit the GCC
group entirely. A real course could trigger it from an explicit Run
action. Other commands can still request arbitrary original blocks.

| 290 ms additional delay per disk or pack response | Bash | First program | From source | Repeat | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Demand 1 | 12.676 | 59.612 | 44.766 | 3.518 | 748 |
| Packed 1 | 8.638 | 21.400 | 11.746 | 3.736 | 724 |
| Packed 2 | 9.309 | 22.453 | 11.946 | 3.753 | 797 |
| Demand 2 | 12.530 | 59.309 | 44.675 | 3.937 | 766 |

The two-run midpoints fell from 12.60 to 8.97 s at Bash and 59.46
to 21.93 s through the program. Total body bytes through the first
result fell from 45,770,016 to 39,781,480. By the prompt they were
15,099,168 and 14,662,070 respectively. The two GCC fetch, unpack
and check intervals were 1.163 and 1.186 s. All 140 packed indices
were needed in the original training workload. The request count for
those blocks fell from 140 to five. This does not imply that all 140
demand requests were serial. Extra work is possible on other commands.

This is a latency sensitivity test. It inserts a fixed wait on the
server, without bandwidth limits, packet loss or extra delay on core
assets. It cannot predict tablet speed. Two pairs and one pilot are
insufficient for a memory or regression guarantee. A short local
bundle rebuild overlapped the final demand control. No two measured
browsers ran together.

## 4. Challenge the emulator

Median intervals in the tuned RAM runs were 92 ms from ready to VM,
1,322 ms from VM to first serial byte, 3,505 ms to the init loading
message, 439 ms to handoff and 2,050 ms from handoff to Bash. These
are consecutive intervals with independently computed medians.
The initial core Wasm compile took 6.4 ms and instantiation 1.0 ms
on median. Dynamic compilation continues well after those calls.
The first serial byte is not a reliable kernel entry marker.

| RAM setting | Ready to Bash, s | Compilations at prompt | Guest counter, millions |
|---|---:|---:|---:|
| t10 median | 7.434 | 301 | 136.10 |
| Original module and defaults | 9.461 | 800 | 137.30 |
| JIT disabled | 31.989 | 0 | 136.80 |
| Fastboot requested | 7.682 | 302 | 136.66 |
| Disable 16/32-bit tier | 7.291 | 298 | 136.67 |
| Request synchronous publication | 7.529 | 301 | 136.24 |

Except t10 these are single screens. The original core took 22.817 s
through the first result after residency. At the prompt the interpreter
averaged 4.28 million guest counts/s and t10 about 18.31 million.
These are elapsed guest counters. They do not measure hardware
throughput or host instructions. Disabling translation also changes scheduling.
About 110 million of 136 million counts already occurred by the first
init message. The translated retirement counter was roughly 93% of the
guest total at the prompt. Keep translation. The tiny difference from
turning off the earlier tier needs replication before adoption.

One additional t10 run timed dynamic WebAssembly instantiation promises.
By the prompt 301 calls accumulated 2.646 s, with at least one pending
for 2.034 s in total. By the first result 746 calls accumulated 6.435 s
over 4.774 s of overlapping activity. The longest calls were 52 and
62 ms respectively. Scheduling and concurrent execution contribute.
Subtracting all that time from boot would overstate the possible gain.

The pinned emulator already loads the kernel directly by bzImage.
`src/cpu.js` lines 3132–3143 and `src/kernel.js` lines 193–201 still
use an option ROM and firmware handoff. The fastboot setting changes
CMOS (cpu.js line 4020). With diagnostic early serial enabled, VM to
Linux version message was 792 ms normally and 774 ms with fastboot.
Logging affects timing and both values include early kernel execution.
Neither measures pure firmware cost. A complete firmware bypass was
not implemented. Even saving the whole interval would leave most of
the gap. The sync request can fall back to async (cpu.js lines 610–627).

## Warm loads, integrity and limitations

One real page reload with an HTTP cache and a fresh guest produced
9.786 then 9.912 s to Bash, and 23.484 then 23.385 s to the first
result. All 13 measured resources hit cache on reload. Resource Timing
reported zero transfer bytes for them. Navigation itself is separate.
Every block was checked again. This single pair gives no evidence
that a warm HTTP cache alone delivers an instant prompt.

The shell-only run with 290 ms additional delay reached Bash in 8.666 s,
verified Bash at 9.007 s and received the agent echo at 9.119 s.
It transferred 14,659,951 body bytes through the prompt. The optional
compiler group was empty. The missing-pack test encountered five
unavailable responses and completed via 140 verified original reads.
A one-byte corruption stopped boot at the outer SHA-256 check. Unit
tests also cover inner corruption, duplicate or reordered blocks,
short or oversized output and redirects. A first pilot timed out on
an unterminated shell heredoc. Its status check was moved to the next
line before all reported runs.

The fixed selection binds to the exact C profile manifest. Each gzip
has a content-addressed path, compressed length, digest, bounded
expanded length and ordered original per-block checks. Serve raw gzip
bytes without HTTP Content-Encoding transformation. Absent browser
decompression or HTTP 404, 408, 429, 502, 503 or 504 permits demand.
Unexpected statuses, redirects, transport exceptions and mismatches
stop the trial. A stalled response needs a separate timeout strategy.
Each page uses a single manifest and VM. The in-page map is private
to this harness. Before production, scope caches by reviewed manifest
and block digest, enforce response size limits during receipt, test
cancellation, simultaneous VMs, arbitrary commands and eviction,
and protect the loader and manifest with reviewed pins. No cache
shares guest writes, RAM or credentials across these page loads.

Both base and C-development acceptance runs passed. Checks included a
bad block digest, Bash editing and Ctrl+C, agent timeout and recovery,
base isolation and on the C guest a 9p fixture, Python, archives,
pkg-config, make, static and shared clients, pthread build, execution
and negative diagnostics. This wider fixture used the packed boot and
normal demand loading afterwards. A repeat with HTTP error tracing
identified the two browser 404s as requests for the absent favicon.
The acceptance harness rejects other HTTP errors. At the prompt in both delayed
packed tests, 24 of the boot group's 27 blocks had been requested.
By agent readiness all 27 were used. All 140 were used by first result.

## The same public Alpine command in Chromium

Five independent browser processes navigated to the public JSLinux
x86-64 Alpine VM with 256 MiB, then each performed a normal page
reload. Their HTTP caches persisted only across that pair. The first
pair also compiled before reload. The other four reloaded immediately
after the initial prompt. The final two reproduced the recorded input
pause. Used keyboard events and visible text with a 20 ms polling
delay. No public emulator implementation was inspected or copied.

| Visible event, seconds | Median | Range |
|---|---:|---:|
| New navigation to prompt, five | 15.455 | 14.087–16.806 |
| Reload to prompt, five | 6.066 | 5.210–7.148 |
| Listing to greeting and prompt, five reloads | 16.444 | 10.336–17.827 |
| Recompile and execute, five reloads | 6.427 | 6.338–7.318 |

The single new-context compile produced its first result at 35.182 s
from navigation, 15.777 s after the listing. On reload the first
pair needed only 10.336 s after listing, with a compile already in the
earlier visit. The four prompt-only initial visits avoid that advantage.

| Observed sequence | Prompt | Prompt to listing | Listing to result |
|---|---:|---:|---:|
| Supplied Android recording, approximate | 2.50 | 13.52 | 3.32 |
| Chromium reload 4 | 5.210 | 13.633 | 16.444 |
| Chromium reload 5 | 6.066 | 13.536 | 13.372 |

On visits 4 and 5, completed encoded transfer bytes at prompt and
at command submission were unchanged at 262 and 266 respectively.
Totals through first result rose to 28,722,191 and 33,107,932 bytes.
The pause did not hide additional completed transfers here. Transfers
in flight, cache activity or guest CPU work remain possible.
A new visit took about 8.88 MB through the prompt. Clearing visible
site storage does not establish HTTP cache state.

The command lists the source, builds with `gcc -Wall -O2` then runs
`time ./hello`. The shell time output only measures execution. Timings
above use browser wall time. The recording starts at visible terminal
clearing, while the browser harness starts just before reload. Its
listing detector waits for the return statement to become visible.
The two environments differ in CPU, OS, compiler, network, cache
history and input method. Local v64 also checks Bash and the agent.
A public HTTPS demo versus private loopback cannot isolate an emulator
speed difference. The tablet result is real visible evidence that
this host did not reproduce.

## Next decisions

Keep the five request design as a private experiment. Repeat on the
same Android device with the same connection and separately controlled
HTTP cache states. Compare prompt, successful command, listing to
result and navigation to result. Use at least five pairs, include
timeouts, test constrained bandwidth and measure course fixtures.
Instrument the kernel before init, high-frequency translated paths
and the first compiler invocation. Hitting 3 s to Bash and 6 s to
first result even after residency would require roughly 2.5× and
3.1× improvements respectively. The warm targets of 1 s to prompt
and 1 s to repeat also remain unmet. These results do not justify
a release, a switch to a different emulator or distribution of a
third-party VM. See the [licence record](../../../../docs/licensing/review-history.md).
