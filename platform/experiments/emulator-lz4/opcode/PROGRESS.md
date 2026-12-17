# Private optimisation log

17 December 2026 UTC, local perf/v64-lz4-emulator, base 717c8dd.

- 16:22 — Begin with the two binary searches identified by profiling.
  The reviewed catalogue has 1,711 sorted rows, 1,102 distinct keys
  and 22 opcode banks. Keep all ordering, feature checks and invalid
  encodings unchanged. Compare native lookups before running Wasm.
  Next check repeated builds, then screen execution settings, memory
  translation and compiler storage. No release or hosting changes.
- 16:23 — Full-bank native comparison passed all 65,536 low keys,
  all bank slots, neighbouring gaps and extended map probes. Building
  two independent Wasm modules from verified upstream inputs. Next
  compare compact lookup and a larger translation cache.
- 16:25 — Full decoder index rebuilt identically twice. The first
  compact and larger-cache builds have separate pins. Require byte
  matches, licence comparisons and paging tests before the full
  RAM screen. Retain three original controls for time drift.
- 16:27 — Three reproducible cores, all notice comparisons and both
  nine-test paging suites passed. Initial RAM results after residency,
  original 8.390 s to Bash and 20.469 s through GCC, full index 6.503
  and 16.535 s, compact 6.373 and 15.616 s. These are single samples
  in fixed order. Complete the screen, native decoder tests, independent
  interleaved confirmation and compiler disk comparisons before drawing
  conclusions.
- 16:28 — Rounds 3–5 varied translation thresholds. Earlier
  recompilation reduced interpreter steps at first output from 4.18M
  to 1.86M but raised translations from 746 to 806 with no faster
  end result in the single run. Use a separate, balanced demand
  confirmation for the two actual decoder implementations. Keep all
  17 CPU screens separate from confirmation.
- 16:30 — Rounds 6–9 all reached a usable shell and two programs.
  Disabling miss batching took 19.149 s to first output and lowering
  the hot inline threshold took 20.573 s after residency. Page chaining
  finished in 16.112 s. No decision from one trial each. Finish dispatch
  and address translation controls, then rebuild C storage and verify
  the demand-loaded path.
- 16:31 — Eleven rounds complete. Original second control 7.276 s
  to prompt and 18.193 s to first result. Disabling bucket dispatch
  or outlining pushed aggregate renderer CPU through first output
  to 69.74 s or 73.49 s and raised sampled RSS. Next compare page
  spans, cache sizes, then rerun each index on verified demand reads.
- 16:35 — All 21 RAM trials through round 17 passed. The three
  controls took a median 7.583 s to the prompt after residency.
  Larger translation caches cut translation walks to about 235k
  from 632k for the full index without a clear shell gain.
  All three isolated native suites passed 17 tests each including
  57,344 generated comparisons per build. External legacy test
  module unavailable. Next check C disk identity, three balanced
  demand blocks and residual CPU costs.
- 16:37 — Compiler disk preflight refused round 18. The host umask
  changed the SquashFS root mode from 0777 to 0700. A diagnostic
  pack showed only this metadata difference among 4,414 entries.
  No rejected disk booted. Explicitly preserve the input mode inside
  the image only. Require the same full expanded digest and two
  reproducible builds per layout. Linux source, retained C toolchain
  sources and notices and original diagnostic binary checks passed.
  Continue decoder confirmation and profiling on original disks.
- 16:39 — Seven demand trials complete. Both lookup variants
  finished ahead of the original in both complete blocks. All
  cases so far used the same 140 disk requests across the complete
  test. Retain the new browser cache, module reuse and miss-count
  guards. Await the final block, CPU profiles and corrected disk
  repacks before selecting a candidate.
- 16:40 — Nine demand tests passed. Full index medians were
  6.886 s to Bash and 16.992 s through first output against 8.090
  and 19.874 s. Slowest full-index first output beat the fastest
  original. Repeat unchanged. Prepare base and C acceptance on the
  full index. CPU attribution, disk tests and local gates remain.
- 16:41 — All three CPU profiles passed. In the full-index build
  lookup fell from 14.6% to 1.4% of VM-to-prompt leaf samples and
  from 12.1% to 1.2% during the first compilation command. The
  corrected first disk now matches its complete expanded input.
  All five selected targets occur once as regular files. Finish
  the two-build checks and demand runs, test base and C acceptance,
  then run two additional reversed pairs of full index and original
  to check whether the improvement persists. Keep their results
  separate from the three-way comparison.
- 16:42 — Both corrected 64 KiB disk builds matched. The second
  layout is rebuilding with the compiler frontend uncompressed.
  Record the source obligations and the rejected preflight alongside
  the results. Complete the remaining storage builds, then run
  original and modified images on verified demand reads.
- 16:44 — The first two nominal selective layouts reproduced
  identical bytes to each other. The packer applied no actions to
  its pseudo-files. Rejected both before timing. The accepted 64 KiB
  size alone cannot establish a performance gain. Materialise just
  the selected regular files and require the packer's exact match
  list, distinct images and full expanded tree identity.
- 16:46 — The corrected five-target pilot passed. Base and C demand
  acceptance passed with the full index, including console and agent
  recovery, 9p workspace, Python, pkg-config, archive extraction,
  library builds, pthreads and invalid C. Only the favicon was missing.
  Run the reversed pairs, reproduce all corrected disks, time rounds
  18–20 with two full-index controls, then regenerate and check results.
- 16:48 — Both additional pairs retained. All five matched
  full-index prompts were sooner, four first programs sooner.
  One first program regressed 1.058 s. Updated five-run medians
  are 8.213 to 7.517 s for the prompt and 20.758 to 18.010 s
  for the first program. The effect is smaller than the initial
  three-way result. Await the corrected storage series and final
  gates. No timing trials dropped.
- 16:51 — Three distinct disk layouts reproduced twice each after
  enforcing the exact packer actions. All expanded to the same
  SHA-256 as the input. The 64 KiB layout added 7,348,224 bytes,
  cc1 alone 18,464,768 and five files 21,053,440. Test the third
  rebuild of each on demand between unchanged controls. Finish
  negative tests, local checks and the licence record.
- 16:53 — Original demand control 43.661 MiB and 10.272 s for
  compile and execution. The 64 KiB case used 43.671 MiB and
  10.791 s. Uncompressed cc1 alone used 56.025 MiB and 10.380 s.
  Both passed with original content. Complete round 20, closing
  control, reproducible exports, local gates and decision record.
- 16:54 — All 20 rounds, 42 recorded runs and separate profile
  acceptance complete. Original compile times bracket all three
  storage trials. Keep original disks. Both CSVs and the tables
  regenerated identically. Next run staged gates, then keep the
  full index private for broader device and dispatch work.
- 16:55 — Staged local gates and retained rc.3 verification passed
  after fixing a directory variable in the scratch runner. Historical
  rc.2 ASSETS unavailable. No hosted CI or distribution approval.
  Remaining work is device and workload validation, upstream test
  coverage and investigation of interpreter and page dispatch costs.
  Keep all changes local and publication on hold.
