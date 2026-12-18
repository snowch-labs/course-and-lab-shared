# Follow-up journal

17 December 2026. Private branch perf/v64-lz4-emulator from e1f07c9.

- 12:27 UTC. The tablet recording shows two visible reloads near
  2.6–2.8 s, and a version query near 1.4 s. No cold-cache conclusion.
  Existing tablet data show 125 compiler-phase requests and 48.94 s
  waiting for disk in v64 Alpine. Goals are separate CPU, boot, module
  reuse and verified network tests, retaining fresh guest state.
- The 256-entry direct-mapped cache uses separate tags for reads, writes
  and execution. Changed capacity and mask together in the private build.
  Nine upstream paging tests passed on each size, with the collision
  fixture spaced at the actual capacity. Recheck independent builds,
  matched screens, real C, warm starts and delayed HTTP next.

- 12:30 UTC. Both offline 1,024-entry builds matched 41ff0fa9… and
  added 491,534 bytes. The reversed screens lowered walks in both
  directions but saved 667 ms then lost 315 ms to Bash. Keep 256.
  Initial module compilation was 6–21 ms. Disabling outlining raised
  generated code from about 7.7 MB to 12.0 MB at the prompt. Neither
  disabling bucket dispatch nor earlier hot recompilation helped.
  The training run identified 27 startup and 112 additional C blocks.
  Bound the list to the exact t10 manifest. Five scheduler tests pass.
  Next compare sequential and parallel delayed HTTP and module reuse.

- 12:30 UTC. All ten CPU probes passed. A larger cache took 20.36 s
  to first C versus 18.19 s in the training run, both local. No
  repeatable gain offsets the extra bytes. First delayed parallel run
  reached the prompt at 9.368 s and first program at 22.096 s. All 139
  blocks were consumed but 100 had arrived at the prompt. Check shell
  traffic with startup-only loading, and measure warm fresh instances.

- 12:32 UTC. First delayed demand run took 13.519 s to Bash and
  59.635 s to the first program. Startup-only reached Bash in 9.429 s
  versus 14.198 s demand in screens. The ten local probes report roughly
  121–122 million guest counter increments by init and 147–148 million
  at Bash. These include firmware work. Second delayed pair, separate
  module reuse, opt-in compiler loading, acceptance and gates remain.

- 12:34 UTC. Reversed delayed pair measured 59.731 s demand and
  21.699 s eager to first C. All 139 blocks were used through the
  full workload. Eager transferred 35–39 MB by Bash versus about 15 MB
  demand. Test opt-in activation so a shell session can stop at 27
  blocks. Rechecked both original hardened images and configs, both
  new modules, and emulator notices. Pending warm, intent, diagnostic
  trace, browser acceptance and final review.

- 12:35 UTC. With private HTTP caching Chromium reported 33 resource
  hits and about 70 KB transferred on the second guest. Reused compiled
  modules reached zero measured compile time but still took several
  seconds to reach Bash. The independent marker check passed. Complete
  all five pairs, then check explicit compiler activation, the full
  browser acceptance suite, boot markers and the final gates.

- 12:37 UTC. Five restart checks passed. Explicit module reuse made
  compilation zero measured milliseconds but cached starts remained
  8.86–8.88 s. First intent run was 9.710 s to Bash and 23.631 s to
  first C. The shell-only intent case retrieved exactly 27 blocks
  and did not launch the compiler queue. Keep the second sample,
  trace, acceptance, report regeneration and licence checks pending.

- 12:38 UTC. Second opt-in trial reached first C at 23.828 s. The
  two-run midpoint was 23.730 s versus 59.683 s demand, with 27
  blocks at the prompt and 139 total. Regenerated both CSV files
  byte for byte from the same logs. Final acceptance and separate
  boot diagnostics in progress.

- 12:39 UTC. Both profile acceptance runs and two extra diagnostic
  guests passed. In both diagnostics approximately 54 million counter
  increments separated the memory and serial device messages. Next
  investigate that interval without changing protections, repeat on a
  tablet and test byte caps, different working sets and isolation under
  concurrency. Distribution remains on hold. Review the final local
  checks and the historical archive gap before any further decision.

- 12:40 UTC. Reconciled all 24 process records with their batch logs.
  Final source, preflight, preview, starter, local pipeline and stock
  rc.3 archive checks passed. Historical rc.2 readback still skipped.
  Keep opt-in loading experimental. No hardware result or change to
  the production runtime. Next priority is a matched physical-device
  comparison with the same files, command and cache conditions.
