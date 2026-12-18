# Workspace and first command

17 December 2026 UTC. Local follow-up from ab0a618. Leave the shared
runtime, all course files, publication, deployment and merges untouched.

- 13:19 — Unmodified lesson control reached Bash at 8.076 s, workspace
  at 29.827 s and first result at 61.929 s. Three diagnostic failures
  retained privately. The temporary driver omitted the checked pin file,
  sampled before WebAssembly was ready, then assumed /usr/bin for tar.
  Restored the sourced pin, delayed sampling and resolved both bin paths.
  Next separate extraction, copy, worker and compiler activity. Check
  reproducibility and source coverage before considering experiments.
- 13:23 — A fourth diagnostic attempt produced the greeting and
  status zero but its own Python exit marker interrupted the exact
  output check. Filtering just that marker let both commands pass.
  The successful trace measured 18.536 s around tar (overlaps worker
  startup), 4.290 s in cp and 17.232 s from the Python launch marker
  to gcc. GCC took 10.667 s. The C development disk has 585 .py files
  and zero .pyc entries. A first cache builder assumed GNU tar options
  absent in the guest. Now testing canonical packaging outside the VM
  after native guest compilation. Still need reproducibility, validation,
  developer workload and negative integrity tests.
- 13:24 — Second build attempt created guest bytes but the test did
  not return the existing shell counters, so its assertion stopped
  the export. Preserved those counters. First successful archive
  contains 48 modules and is 1,454,080 bytes. Each module matched a
  Python source name, mtime and size on the verified C disk. Still
  require an independent fresh byte match before using this archive.
- 13:25 — Second fresh successful build matched the first, SHA-256
  231b3031fa9ee21ff74bb6932157b00aa1b3f87aeb29309523c9718f2397760c.
  Checked the three Python source package parts and matching notices.
  Test one native browser expansion of the pinned course gzip, then
  alternate the verified bytecode cache and standard guest. Count all
  inputs from navigation. No public distribution or change to course files.
- 13:29 — Browser gzip plus verification took 74 ms but the workspace
  took 38.254 s in that probe. The first cache pair saved 9.349 s to
  the first working example. Both controls spent about 27 s on the
  initial command. Continue paired tests and separately check cache
  reads, library ABI, 27 examples, policy and entropy. New source and
  cache validation checks are in place.
- 13:30 — Second pair saved 7.654 s overall despite 2.153 s later
  workspace readiness. Comparing all three pairs through the repeat.
  Check a separate clean cache copy in verbose Python with writes
  disabled after timing, then library and Part 1 regressions. The
  local builder now refuses a drifted canonical digest as well as
  checking the pin at use time.
- 13:33 — Third pair saved 5.417 s to the first result. Median paired
  gain 7.654 s. Median workspace readiness worsened 2.153 s. Fresh
  extraction with bytecode writes disabled confirmed Python read
  argparse, pathlib and subprocess from the cache. Native worker PID
  alive. Pending extended examples, final export checks and local gates.
- 13:34 — Extended cached trial passed Chapter 38 library ABI and value,
  all 27 distinct Part 1 examples, mitigation and entropy availability
  checks. The exports were identical on a second run. All timed pairs
  retained. Finish the local gate suite and review before committing.
- 13:35 — Local gates and retained rc.3 archive verification passed.
  Historical rc.2 readback skipped without ASSETS. Keep cache private.
  Next compare on-demand delivery and tablet conditions. Check the
  repeat-command cost, worker requests, reset and learner edits before
  any release proposal. Keep the cache out of the default profile.
