# RC.5 handoff for the shared runtime

**Start on `feature/rc5-integration`. Keep RC.4 immutable.** The goal is a
reviewable release candidate. The working code is a private benchmark on
the RC.4 machine. No new release artifacts or production defaults exist yet.

## Starting point

| Role | Tested implementation before the handoff |
|---|---|
| Shared runtime | [5324ba5](https://github.com/snowch-labs/course-and-lab-shared/commit/5324ba530283fbf3b6d3136c9e54b888817dfadb), based on main at 216e43d |
| Consuming course | C Foundry integration revision `6fedb3e977c1cd0f97ed05263bfc90fc52f29d47`. Use its root RC5-HANDOFF.md for course-specific reproduction with authorised access. |

One release agent owns integration in both repositories and tests them as a pair.

Both repositories have a separate `perf/rc5-next` branch starting at
their handoff commits. Release integration owns the feature branches.
Research owns the perf branches. Evaluate individual changes with their
evidence and dependencies before cherry-picking. Never merge a whole
experiment branch into a release by default. RC.6 scope remains undecided.

## First work for the release agent

1. Read [AGENTS.md](AGENTS.md), the [experiment guide](platform/experiments/rc5/README.md)
   and [profile guidance](docs/runtime-profiles.md). Reproduce the paired
   baseline before changing runtime behaviour. Record both revisions.
2. Promote the supported behaviour from the private loader into an opt-in,
   versioned C development profile. The [benchmark](platform/experiments/rc5/benchmark.cjs)
   currently assembles a loader by substituting source strings. Replace
   these with explicit options and a tested public contract. Keep existing
   callers compatible and preserve manifest and part verification.
3. Preserve one running VM across lesson navigation. Define explicit
   ownership for start, teardown, cancellation, errors and retry. Let the
   course choose chapter inputs, full workspace expansion and compiler.
   Keep exercise IDs, assessment logic and compiler policy downstream.
4. Stabilise [compilerChannel](platform/experiments/rc5/compiler-channel.mjs).
   Reserve ttyS2 only with a compatible guest. Add capability detection,
   bounded probe lifetime and cleanup on guest loss. Check a missing UART,
   dropped and late notifications, repeated cancellation and a busy terminal.
   Reconfirm operation with an ordinary guest and no channel.
5. Provide the downstream agent with an exact shared revision, API changes,
   compatibility tests and any proposed release inputs. Run a paired browser
   regression before considering a candidate.

## Contract to preserve

- Request and result bytes are wake hints. Files, IDs, source digests,
  ownership receipts, timeouts and fallback polling remain authoritative.
  A missing byte must never cause duplicate submission.
- The guest may compile a fixed disposable source once, 500 ms after
  independent worker readiness. W requests preparation and C interrupts it.
  S, D, X and F indicate start, completion, interruption and failure.
  Exclamation mark wakes the guest and R hints that a result was published.
  Run immediately suppresses a scheduled probe. An active probe must be
  reaped and cleaned before learner work proceeds, even if C is lost.
- No synthetic learner result, automatic execution of drafts, forced wait
  for preparation or changes to the learner terminal. Verify fallback for
  unsupported profiles, resource constraints and background tabs.

## Reproduce and judge changes

Run the local checks below from this repository, then the full staged
checks in AGENTS.md. Keep private inputs and temporary URLs out of Git.

~~~sh
(cd platform/experiments/rc5 && node --test *.test.* && python3 -B -m unittest discover)
(cd platform/c-dev && python3 -B -m unittest discover && node --test parts.test.cjs startup.test.mjs runtime.test.mjs)
~~~

Point the course harness at this checkout's absolute
`platform/experiments/rc5` directory via SHARED_RC5. Its TABLET.md
describes the actual pthread exercise and fresh Chromium sessions.
Use the same workload and separate cold Run, navigation, first prepared
Run, second edit and sustained edits. Never pool them.

| Loopback Chromium, three fresh sessions each | Median cold Run | Median second Run |
|---|---:|---:|
| Desktop | 16.93 s | 1.94 s |
| Touch emulation | 15.90 s | 2.09 s |

The 12 s cold goal remains open. Touch emulation does not establish
physical tablet performance. The earlier five-second reading experiment
averaged 1.59 s for first Run in two warmed sessions. Results vary by host.
Require correct outputs, diagnostics, recovery, isolation and no unintended
guest restart before judging latency. Collect physical tablet evidence.

## Release holds and research boundary

Source screening, local preflight, shared tests and minimal lab checks
passed on the implementation baseline. Full archive and private site
readback were skipped without ASSETS and PREVIEW. The independent review
covered private experimentation only. The later chapter bundles require
fresh review. Follow [release verification](platform/distribution/RELEASE.md)
and [correspondence](platform/correspondence/README.md). Verify provenance,
licences, notices, corresponding source, reproducibility, recovery and
relinking for the exact assembled inputs. Record full CI, inventory digest,
profiles and fresh independent review on the candidate PR. Obtain explicit
owner approval for merge, publishing, visibility or deployment.

Research will test lazy GCC and chapter initramfs separately and together
on the integrated workload. Kernel, caching and snapshot work stay
experimental. Resolve clock drift, entropy, privacy and compatibility
before proposing snapshots. Do not change RC.4 pins, assets, tags or
publication branches to accommodate experiments.
