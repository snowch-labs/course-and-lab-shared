# Cold boot, kernel and emulator tuning

Private v64 experiment on 17 December 2026. Branch
`perf/jslinux-black-box`, starting from `1682c0e`.
[All timings](results.csv) · [Emulator counters](counters.csv) ·
[Reproduction](REPRODUCE.md) · [Licence review](../../../docs/licensing/review-history.md#2026-12-17--private-kernel-timing-and-page-compilation-study)

## Decision

**Keep the 16,000-instruction setting as a candidate for validation.**
It improved both cold comparisons in reversed order, cut compilation
work and lowered observed renderer memory. The smaller prompt win
was 0.72 s, within the variation of the original controls. Two pairs
are too few to predict a classroom speedup or set a platform default.

### Cold C development guest

Medians of two fresh uninstrumented runs per setting with the same
experimental module. Times are from navigation except for the individual
build commands. The small sample median is the midpoint of two values.
Both C programs must print the expected greeting and exit successfully.

| Metric | 2,000 | 16,000 | Reduction |
|---|---:|---:|---:|
| Prompt | 27.18 s | 25.62 s | 5.7% |
| Verified Bash command | 27.58 s | 25.91 s | 6.1% |
| Agent round trip completed | 27.92 s | 26.28 s | 5.9% |
| First program including startup | 38.89 s | 36.28 s | 6.7% |
| First compile and run alone | 10.80 s | 9.81 s | 9.2% |
| Repeat compile and run | 3.36 s | 2.98 s | 11.2% |
| Peak renderer RSS | 959 MiB | 875 MiB | 8.8% |
| Encoded bytes by first result | 53,630,701 | 53,630,702 | negligible |

| Order | Prompt, s | First result, s | Peak RSS, MiB |
|---|---:|---:|---:|
| 16,000 then 2,000 (16–17) | 24.59 then 26.99 | 35.42 then 38.68 | 862 then 960 |
| 2,000 then 16,000 (19–20) | 27.37 then 26.64 | 39.105 then 37.142 | 959 then 888 |

Subtracting before rounding, the two prompt savings were 2.394 and
0.724 s. First-result savings were 3.260 and 1.963 s. Repeats differed
by 1 ms in the first pair. Most of the apparent repeat gain came from
the second pair. All measurements used loopback HTTP and fresh Chromium.
Renderer RSS can double-count shared memory. The byte comparison is
between settings on the new module. The stock module is 359 bytes smaller.

## What changed

A page of x86 instructions can be interpreted or translated into
WebAssembly. Translation has an upfront cost. Compiling a page too
soon can waste work when Linux changes or discards it, or when the
page is rarely used again. Waiting longer can make useful code slower.
The goal is to reach a working shell and finish a useful program sooner.

This investigation changed two Rust files **only in private build copies**
to make v64's 2,000-instruction trigger adjustable. The single-core guest
chooses a value at startup. The other thresholds for initial legacy and
16-bit execution remain in place. No generated code, kernel bytes, disk
images or compiled modules are included here. No public reference
implementation was examined or incorporated.

The local server verifies the rc.3 C site and the previously measured
[lean+direct disk](../debian-startup/README.md) and generates in-memory
profile manifests with trial hashes. Debian 6.1.0-59-amd64, Bash, the
course agent, one emulated core, 768 MiB and demand-loaded verified
disks are fixed. The original candidate and hosting remain unchanged.
The experimental disk still has the earlier ACPI, i8042 and module
list limitations. These results cannot be applied directly to stock
rc.3 or a remote classroom.

## Screening existing controls

Single cold C trials bracketed by two normal controls. Times are seconds
from navigation. These exploratory runs share a host with four CPU
equivalents. No adjustment was made for system load. The controls differ
by 1.81 s at the prompt and 1.84 s at first result.

| Trial | Change from lean+direct | Prompt | First program |
|---|---|---:|---:|
| 02 | Original emulator | 26.32 | 37.91 |
| 04 | Retain SMP instructions, noreplace-smp | 26.83 | 37.77 |
| 05 | Compile loops in cold functions too | 30.80 | 43.60 |
| 06 | Recompile for inline lookups after 65,536 executions | 29.29 | 42.69 |
| 07 | Enable page chaining | 30.18 | 42.17 |
| 08 | Double the translation access cache | 30.79 | 43.85 |
| 09 | Raise misses before recompilation from 64 to 512 | 27.04 | 38.66 |
| 12 | Original emulator | 28.13 | 39.75 |

Retain the original settings for all six. Each setting was tested only
once. Trial 06 changes when an already compiled function is optimised
again, a different question from when to first translate it.

## Kernel evidence

Trial 01 enabled verbose early serial output and initcall_debug on base.
A 2.275 s interval separated xstate setup and release of SMP alternatives
memory. The matching verbosity pair without initcall_debug (03 and 11)
showed 1.449 s with noreplace-smp and 2.497 s without. These markers
include other work. Measured C results in 04 did not show a consistent
end-to-end improvement. The crypto_algapi_init call spanned 1.213 s
in 01. No crypto self-test, integrity check or memory protection was
disabled for speed.

### Sampling decoded output

The pinned XZ payload expands to 65,907,520 bytes including ELF and
trailing data. The original image and the decoded digest are verified
before deriving seven 32-byte comparisons privately. Each underlying
sample occurs once in the decoded data and is absent from the compressed
image. The browser looks for matching output in the guest's aligned RAM
using the read-only physical memory API, leaving randomisation enabled.
It records only the last negative and first positive timing bounds.
No samples, addresses or guest dumps are saved.

Trial 10 sampled before machine readiness and failed to measure output.
Its guest and independent counters still succeeded. Trials 13 and 18
start observation at emulator-started. Keep these verbose runs separate
from the plain timings. Sampling and the console change the workload.

| Detection window, ms since navigation | Trial 13 | Trial 18 |
|---|---:|---:|
| 0, ELF header | 796–835 | 715–773 |
| 1, 2 MiB | 943–969 | 938–963 |
| 3, 0x2006040 | 4316–4342 | 4511–4537 |
| 4, 62 MiB | 4991–5017 | 5162–5187 |
| 5, near end at 0x3edab00 | 5141–5168 | 5311–5341 |
| 2, 16 MiB | 5292–5317 | 5486–5512 |
| 6, first load segment bytes at former header | 6193–6221 | 6461–6488 |
| Linux version message | 6598 | 6844 |

The interval from header to near-end match was **4.306–4.372 s**
and **4.538–4.626 s**. The 16 MiB match came later than the near-end
match both times. The decoder and subsequent processing need not
produce final bytes in file order. These are observations of availability,
not function boundaries. They do not identify a linear progress percentage
or guarantee a saving of four seconds. They support comparing compression
choices while preserving the setup and relocation path.

## Adjustable v64 build

The stock SHA-256 was
`b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35`.
Both clean Rust-stage builds of the experiment produced
`d4596b03d4954ceca7a0dfaf537058305031b554b9ec128b6161db7a9375ed25`.
The module grew by 359 bytes to 3,445,251 bytes. Comparing two thresholds
on the **same** module controls for build and layout changes. The
original module is a separate control.

| C guest diagnostic | 2,000 (14) | 16,000 (15) |
|---|---:|---:|
| Compilations by early init | 1,136 | 644 |
| Compilations by prompt | 1,659 | 932 |
| Of which recompilations | 760 | 416 |
| Compilations by first program output | 2,630 | 1,489 |
| Page-table walks by prompt | 2,662,434 | 2,807,818 |
| Prompt | 28.28 s | 25.21 s |
| First result | 40.59 s | 35.98 s |

The later threshold cut page compilations by 44% to the prompt.
Translation walks increased slightly. A page compiled fewer times
can spend longer under interpretation. Recheck both short and longer
workloads before selecting a default. Compilations and recompilations
overlap and should not be summed. The counts at program output precede
the shell return. The two traces have additional console overhead.

## Remaining work, in order

1. Confirm the threshold. Compare at least five fresh matched pairs on
   more than one host and include warm contexts. Compare against both
   the unmodified emulator and the compiled-in 2,000 control. Check
   8,000 and 32,000 only as exploratory settings. Remeasure sustained
   CPU work, larger builds, invalidation and guest isolation. Include
   the supported device settings and an actual course before adoption.
2. Compare compression choices using a reproducible kernel build with
   identical Linux source, configuration apart from compression, modules
   and boot contract. Measure the increased transfer cost of a faster
   decoder on a constrained network. Include verification and peak
   memory. Do not substitute an ELF for a bzImage.
3. Preserve the existing kernel checks. Trace the time between the
   Linux banner and early init with lower-overhead markers before
   removing devices. Check ACPI and shutdown. The guest still needs
   independent course compatibility and release review.

The previous [JSLinux comparison](../jslinux-study/README.md) used
256 MiB and a different command path. The current trials are not a
matched comparison against that service. Nothing in these results
clears a runtime, source archive or deployment for publication.

## Integration checks and limits

All 20 browser runs reached Bash and the course agent. The 14 C trials
each built and ran the greeting twice and rejected invalid C. Trial 10
had the separate diagnostic failure described above. Missing favicon
responses did not prevent the checks from completing.

With the experimental core at 16,000, both profiles rejected a corrupt
block, passed editing, completion, history, Ctrl+C, timeout recovery,
and restarted both serial services. Base requested 57 base and zero C
blocks. C requested 64 base and 281 C blocks. A synthetic course import
over 9p passed with Python, archive extraction, pkg-config 1.8.1, Make,
static and shared linking, pthread compilation and compiler diagnostics.
This is no substitute for a real course run. The C guest lacks perf.

The private stock candidate verifier checked corresponding sources and
notices. See the [review record](../../../docs/licensing/review-history.md#2026-12-17--private-kernel-timing-and-page-compilation-study)
for the preflight scope and historical input gap.
