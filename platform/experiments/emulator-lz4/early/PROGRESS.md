# Early Linux investigation

17 December 2026, UTC. Local investigation from 91ed34d on
`perf/v64-lz4-emulator`. Keep binary distribution and deployment on hold.

- 12:57 — With early serial diagnostics, Linux spent 19.42 M instructions
  in pty_init. The verified 6.1.195 source separates legacy and Unix98
  initialisation. Counts 0, 16 and 64 took 0.064, 1.30 and 4.92 M there.
  Plain screening suggests trying four legacy pairs. Paired fresh boots
  underway. Still need terminal capability, workload, verification and
  review checks. Keep diagnostic text private.
- 13:00 — First three paired boots reached Bash later with four pairs
  despite consistent counter savings. Keep all samples and separate
  serial-to-init from post-init timing. Added negative tests and a
  live terminal probe. Queued a smaller-memory control, an authorised
  read-only lesson and both guest profile checks. Repeat prompt-only
  AB/BA trials in a separate batch before drawing conclusions.
- 13:02 — All five full pairs passed. Four pairs reduced the median
  guest counter at Bash by 19.26 M but the prompt was 878 ms later
  across medians and the first result was later in all five comparisons.
  Hold this change back. Complete terminal, low-memory, profile, lesson
  and prompt-only checks before the final recommendation.
- 13:03 — Verified 374,994 counter increments in pty_init at four.
  Eight concurrent Unix98 pseudo-terminals passed bidirectional checks
  with 256, four and zero legacy pairs. Continue with the reduced RAM,
  course, acceptance and independent prompt series.
- 13:07 — All six RAM trials passed. 256 MiB saved a paired median
  0.842 s to the prompt with four legacy pairs. First program time
  worsened once and peak RSS medians differed by only 16 MiB. Retain
  existing capacity for course work. Await the lesson, both profiles,
  prompt-only confirmation and source gates.
- 13:08 — Read-only C Foundry first program passed twice. Workspace
  preparation after upload cost 27.878 s and the first make command
  33.103 s in the compatibility sample. Checked source package pins,
  emulator licence texts and two in-memory loader assemblies. Finish
  both profiles, the separate prompt series and final local checks.
- 13:09 — Both profiles passed the existing browser acceptance tests
  with four legacy pairs. Isolated the page-load 404 to /favicon.ico.
  Final twelve fresh prompt-only launches underway. Outstanding work
  includes validating the exports and running all local gates.
- 13:12 — Six prompt-only pairs all favoured four legacy pairs with
  a median paired saving of 832 ms. The earlier complete workload had
  the opposite result. Keep defaults. All 41 timing and diagnostic
  records exported twice identically. Local gates, retained rc.3
  archive checks and deterministic assembly passed. Historical rc.2
  readback skipped without ASSETS. Further work requires controlled
  device runs, workspace and first-command profiling and attribution
  of the early xstate-to-pid interval. No production changes.
