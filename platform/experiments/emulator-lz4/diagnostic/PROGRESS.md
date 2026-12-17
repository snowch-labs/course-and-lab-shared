# Private profiling record

17 December 2026 UTC, local perf/v64-lz4-emulator from 102c4d4.

- 16:09 — First unmodified RAM workload passed. Keep the same inputs,
  RAM, t10 switches, GCC flags and first result. The existing LZ4
  kernel has symbols, debug support and printk but no ftrace. Plan
  separate kernel logs, browser sampling and guest compiler stage
  measurements. Retain failures privately. No public deployment.
- 16:11 — First verbose kernel run paired 291 initcalls. pty_init
  alone advanced the emulated counter by 19.42 million in 667 ms.
  Second kernel run and the first CPU pilot overlapped briefly. Keep
  them separate from the serial measurements. The pilot exposed Rust
  symbols in Chromium. Inspect candidate decoding, long-mode execution
  and page dispatch across additional clean runs. Next build the
  project-owned process monitor twice in disposable guests, compare
  binary digests, test phase costs and quantify observer overhead.
- 16:14 — Two clean guest builds of the 16,520-byte diagnostic
  helper matched exactly. Only libc.so.6 is listed as needed.
  Checked nine C profile package notices against the matching retained
  source archive and checked the source descriptors and their parts.
  Three serial kernel traces complete, plus an overlapping pilot.
  Collecting clean CPU profiles next, then wrapper, split compiler,
  loader and syscall runs. No production input changes.
- 16:15 — First wrapped compile spent 6.143 s in cc1 and 1.908 s
  in collect2 and its children. cc1 had 172 major faults then none
  on repeat, even with all compressed blocks in verified RAM. Split
  run separated 3.718 s preprocessing, 3.605 s compilation, 0.444 s
  assembly and 2.381 s linking. Next test total time including a
  separate read of cc1, trace calls, check loader statistics and map
  active translated kernel pages to possible functions.
- 16:16 — Direct child syscall count for cc1 was 717 both times.
  The dynamic loader reported 2,102 relocations across the six process
  starts in each pass. Cumulative startup decreased from 78.08 to
  20.42 million guest ticks. These are independent diagnostics.
  Still to complete replicated CPU, control and phase series, examine
  translated pages, test pre-reading, export results and run gates.
- 16:18 — Three control and three serial CPU samples completed.
  The two most sampled translated kernel pages on first compilation
  mapped to LZ4 routines. Three of the top eight with LZ4-only
  symbols accounted for 347 of 7,798 first-build samples. None of the
  repeat's top eight matched. Inspect pre-read trade-off, finish
  phase replication, run local gates and retain raw profiles privately.
- 16:19 — All timed trials passed. Pre-reading cc1 reduced its
  major faults to 20 but gave 10.096 and 10.041 s including the read
  against 9.813 s median without it. Do not adopt. Seven exported
  CSVs regenerated identically. Final repository checks next.
- 16:20 — Local gates and retained rc.3 verification passed. Historical
  rc.2 archive readback skipped without ASSETS. Remaining experiments
  are indexed opcode lookup with differential tests, fallback and page
  dispatch counts, then selective compiler storage tests including
  bandwidth and memory. Keep publication and integration on hold.
