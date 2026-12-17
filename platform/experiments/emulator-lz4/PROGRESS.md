# Private investigation log

17 December 2026 · perf/v64-lz4-emulator · from 6cd8b91

- 11:54 UTC. Rechecked the staged site and matched both independent
  hardened LZ4 kernel and config copies. The offline stock Rust rebuild
  matched the reviewed WebAssembly pin. Reusing the earlier audited
  adjustable module build, testing two fresh directories. A direct
  Python import encountered a circular import during setup. Retained
  the original harness entry point with runpy. No guest ran on that
  attempt.
- Plan. Screen the first-translation threshold with an unchanged stock
  control and a patched 2,000 control. Then isolate other JIT costs,
  combine promising settings and confirm with paired full C trials.
  Track runtime readback, time to verified Bash, agent response, CPU,
  memory, compiler success, diagnostics and a real lesson if available.
  Repeat technical gates and document skips. No distribution changes.

- 11:55 UTC. Both independent offline builds reproduced d4596b03…,
  359 bytes above stock. Both emulator licence files matched the
  verified site's copies. The first stock guest reached Bash in
  10.259 s with 802 translations and 351 recompilations. At 16,000
  the figures were 9.234 s, 406 and 161. At 1,000 they were 11.215 s,
  999 and 448. These are individual screens. Test higher thresholds
  and the cost of repeated entry misses next. No change to defaults.

- 11:57 UTC. Completed t01–t07 plus three controls. All fired the
  intended switches and passed Bash and the agent exchange. Lowest
  prompt time 9.234 s at 16,000. Lowest CPU 20.34 renderer seconds
  at 64,000, where the prompt took 10.359 s and hardware page walks
  in the emulator rose sharply. The stock prompts spanned 10.259 to
  11.046 s. Keep these screens out of the paired confirmation.
  Next test t08–t15 relative to 16,000 and then five combinations.

- 11:58 UTC. t08–t15 completed. At 16,000 instructions, raising the
  unserved-entry threshold to 256, 1,024 and 4,096 reduced recompiles
  at Bash to 121, 86 and 58. Prompt times were 9.212, 8.706 and
  8.564 s. Turning off hot inlining gave 8.470 s once with 162
  recompiles. No clear benefit from a larger access cache. Try stock
  at 1,024 and 4,096, bracket the 16,000 threshold and combine the two
  best prompt settings. Include first and repeat C commands in this
  selection. Fixing a report module name collision got all five new
  tests passing. Paired confirmation and licensing gates still due.

- 11:59 UTC. Both 10-guest screens have complete, individually checked
  JSON and zero JIT failures. Editing the Bash driver to constrain
  output paths while it was running caused a trailing parse error
  after it had written the tenth JIT result. The stable script passed
  bash -n. Reparsed all 20 records, including that final stock control.
  Keep the running driver unchanged during subsequent batches.

- 12:01 UTC. Full selection runs reached the first C result in 25.210 s
  on stock, 23.709 s on stock with 4,096 misses, 19.372 s with 16,000
  and 4,096, and 18.603 s with 8,000 and 4,096. The adjustable module
  merits a separate five-pair check. Finish t19, t16 and t20 and
  compare responsiveness, CPU and repeat costs before selecting.

- 12:02 UTC. Finished all 20 settings. t18 was fastest to first C in
  selection at 18.603 s. Selected t10 (19.372 s) for its lower CPU,
  smaller peak RSS, faster repeat and consistent prompt in both runs.
  t20 was 5 ms quicker to first C with an extra setting disabling hot
  inlining. Prefer keeping that optimisation available for longer jobs.
  t16 (19.646 s) needs just one stock switch. Confirm stock, t10 and
  t16 in five new matched blocks with rotating order. Keep all selection
  trials separate. Next run acceptance and the real course workload,
  then verify release evidence and report the residual risks.

- 12:03 UTC. Comparing the full driver log to the individual files
  identified an additional stock invocation caused by that script
  edit. Recovered both distinct stock results (10.775 and 9.962 s)
  from the append-only log, checked all eleven JSON records against
  it and recorded the extra screen in the reproduction sequence.
  Neither stock screen enters confirmation. The first confirmation
  pair was a near tie to first C (22.458 vs 22.482 s), so retain
  the full planned sample and all reversals.

- 12:05 UTC. First two blocks completed with one near tie and a
  reversal on repeat command time. In block two stock, t10 and t16
  reached first C at 23.862, 20.911 and 22.812 s. Keep the comparison
  running through all five blocks. The lesson and both-profile
  acceptance runs are queued after the last timed browser exits.

- 12:06 UTC. Three blocks complete. Stock versus t10 to first C was
  25.240 vs 19.433 s in the third block. All three t10 runs used less
  renderer CPU by Bash and less peak renderer RSS. Variation in vm
  creation alone is visible in block three. Finish blocks four and
  five before drawing conclusions. Keep the real lesson separate.

- 12:07 UTC. Fourth stock and t10 runs completed. At 8.106 s to
  Bash the fastest paired t10 run still required 20.11 renderer CPU
  seconds. The 5 s prompt and 15 CPU-second goals remain open. Check
  the stock-only switch through the last block and finish the
  acceptance, course and source checks.

- 12:09 UTC. All 43 measured records match the private logs. Two
  exports of results, counters and summary match byte for byte.
  Matched medians for stock / t16 / t10 were 10.924 / 9.237 / 9.079 s
  at the prompt and 23.862 / 21.358 / 19.704 s at first C. Same 139
  disk requests per full run. Real classroom workload and independent
  base and developer profile tests still to finish.

- 12:10 UTC. Stock first-program lesson passed twice. Bash 10.396 s,
  workspace 33.694 s, first result 63.262 s, repeat 6.610 s. The staged
  paths passed tracked source and credential screening. Compare t10
  with this workload, run functional acceptance and complete preflight.

- 12:13 UTC. t10 completed the lesson twice and passed the existing
  base and C acceptance suite. First C 57.608 s. Workspace setup alone
  fell only 0.411 s. Preflight needed separate temporary directories
  for a 249 MiB private preview copy and executable test doubles. The
  three CI test files then passed individually except the unavailable
  historical archive readback. Verify the loader-only path too.

- 12:14 UTC. Both variants passed base and C development browser
  acceptance. The loader-only rerun logged only the missing favicon
  for each profile. Original rc.3 package verification passed. Remaining
  work for a future decision includes constrained devices, warm browsers,
  longer courses, separate workspace profiling, full successor inventory,
  security and licensing review and approvals. The historical rc.2 set
  remains unavailable. No release or production default change.
