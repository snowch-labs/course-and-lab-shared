# Browser Linux performance research

Reviewed 17 December 2026 against shared main `b105df2`. The current
engineering track is [private rc.4 verification](../platform/fast-ci/README.md).
There is no approved public Fast distribution.

Use the [LZ4 Fast measurements](../platform/experiments/emulator-lz4/fast/README.md)
for the earlier private prototype. Five Android tablet starts gave median
times of 5.415 seconds to a prompt and 11.982 seconds to the first small
C program. Those figures exclude installation of a full course workspace.
They are not an rc.4 release benchmark. Measure from the learner's Start
action to both the first prompt and a successful program, including any
workspace setup. Record cold and warm trials separately, count bytes and
requests, and keep failures. A prompt alone can hide a slow compiler.

## Archived research

Keep the original GitHub branch names and existing tracking references.
“Archived” means the experiment is inactive. GitHub still permits branch
updates subject to repository rules. The evidence links pin exact commits.
Each branch contains work outside the private Fast history.

| Branch and final study | Decision | Reopen when |
| --- | --- | --- |
| [perf/v64-startup-investigation](https://github.com/snowch-labs/course-and-lab-shared/blob/5f589e4005dc58f69daaa35da59038cdeba3a20b/perf/v64/INVESTIGATION.md) · 19 commits | Keep [checkpoint measurements](https://github.com/snowch-labs/course-and-lab-shared/blob/5f589e4005dc58f69daaa35da59038cdeba3a20b/perf/v64/cold/RESULTS.md) and [translation trials](https://github.com/snowch-labs/course-and-lab-shared/blob/5f589e4005dc58f69daaa35da59038cdeba3a20b/perf/v64/rc3/HEAT.md) as baselines. The fast checkpoint had stale clocks and differing captures. Continue with fresh boots and authenticated optional disk packs. | A measured course workload still misses its target and a prototype demonstrates repeatable captures, fresh clocks and guest isolation. |
| [perf/freebsd-v64-feasibility](https://github.com/snowch-labs/course-and-lab-shared/blob/ce3f4c17dd11ffeedf6d46eac313ef6b5dead610/platform/experiments/freebsd/README.md) · 1 commit | FreeBSD booted and compiled C. Linux-specific kernel exercises still require Linux. The prototype lacks the full course environment. | A course explicitly needs FreeBSD and can validate its tools, licensing and support requirements. |
| [perf/openbsd-v64-feasibility](https://github.com/snowch-labs/course-and-lab-shared/blob/8cdea9d18408e7f8826be6d6670100ebaa524d0b/platform/experiments/openbsd/README.md) · 6 commits | Preserve the [distribution hold](https://github.com/snowch-labs/course-and-lab-shared/blob/8cdea9d18408e7f8826be6d6670100ebaa524d0b/platform/experiments/openbsd/READINESS.md). The [LLVM probe](https://github.com/snowch-labs/course-and-lab-shared/blob/8cdea9d18408e7f8826be6d6670100ebaa524d0b/platform/experiments/openbsd/lean-llvm/README.md) measured registrations, without demonstrating a faster guest executable. | An OpenBSD lesson needs it, or a measured toolchain change justifies a new comparison and review. |

The later Debian startup, Linux comparison, black-box comparison and
LZ4 emulator experiments are already ancestors of the Fast verification
branch. Continue work there. Preserve the original test conditions when
comparing their results. Do not import third-party emulator binaries.

## GitHub triage

- [PR #3](https://github.com/snowch-labs/course-and-lab-shared/pull/3)
  merged the earlier cold-start work. Retain the history.
- [PR #10](https://github.com/snowch-labs/course-and-lab-shared/pull/10)
  closed without merging. Its three-site rc.2 deployment is obsolete.
  Keep withdrawn release materials out of new deployments.
- [PR #19](https://github.com/snowch-labs/course-and-lab-shared/pull/19)
  remains a separate historical and rc.3 recovery review. Fast checks
  do not exercise both historical recovery kits. Assess that work on
  its own merits before closing it.
- No open performance issue or pull request required closure at review time.
  File future regressions against the measured profile and exact revision.
