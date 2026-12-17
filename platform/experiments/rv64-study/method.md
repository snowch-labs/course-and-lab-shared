# How to read the trials

These are single-machine feasibility results. Every browser ran locally in a fresh process against an allowlisted loopback HTTP server. No service workers, CDN, request interception, saved VM or remote application server. The host OS file cache could persist across runs. The browser profile is disposable except for the explicit persistent-cache trials. Configuration and source identities are in the linked research notes. Private scripts, guest fixtures and course files stay outside this repository.

## Measurement boundaries

- All times are seconds. The navigation clock is the browser's monotonic performance timer. Launch covers starting Chromium and creating a page. It is separate from navigation. Setting up the private server, producing the test images and verifying release archives on the host are build or staging tasks. They are outside the learner interval. The harness supplies the block digest map out of band from the verified image. A production deployment must authenticate and deliver that map and account for its cost.
- Shell readiness requires a successful Bash command and a returned prompt. Detecting the first prompt alone is insufficient. In the RV64 tests the course was already on the disk. The v64 tests include transferring and installing course inputs through 9p after the prompt. This affects cross-system comparisons.
- A column beginning with nav_ measures from navigation through the indicated response. Other command times start at the send and end at the next status and prompt. Check success before interpreting a result. A failed command also has a duration when it returned control. Blank means unobserved. Summed renderer RSS is sampled at roughly 100 ms intervals. It can count shared pages twice, miss spikes and omit browser and GPU memory.
- MiB columns use the sum of completed browser resource encoded body sizes at a milestone. They exclude protocol overhead, page setup and in-flight requests. Trace is the number of speculative block indices. Hits and invalid count persistent reads and detected bad reads. Retry indicates that speculative work failed and demand loading remained available. The fault cases are simulated. Clock_bit identifies the alternate RV64 time-counter mask.
- The tests retain the original assessment's checking of library installation, exports, pkg-config and program output. The earlier ready-made client path times the client separately after a fresh library build. It cannot replace the complete assessment. Neither a fast Hello nor an early prompt implies the full exercise is ready.

## Trial groups

| Series | Interpretation |
| --- | --- |
| train, modern | Working set discovery and boot checks, including the failed generic firmware |
| comparison | Six matched original disk runs with both full assessments and prepared client work |
| sizing, plans, persistent | Block sizes, read-ahead and verified reuse, with the interruption case ending after two Hellos |
| firmware, bsd, extended | Source-built BBL and inconclusive BSD entry probes |
| variant, fixed, counter | Initial trials under host load, including the Debian trap, then the counter fix with two firmware choices |
| matched, hardening | Two fresh guests per image with two Hello commands, two imports and an unmodified assessment |
| compiler, measured | TinyCC CRT and runtime support failures, then the library export failures |
| split, reference | Mixed compilation and GNU linking, then a separate GCC Hello control on the identical TinyCC image |
| rejections | Deliberately damaged HTTP bodies. Failure to reach a prompt is expected and must match the specific digest error. |

Reproduce comparisons on the same host before drawing conclusions from a few seconds. Repeat cold and returning learner runs on actual target tablets and constrained networks. The shared platform still requires v64. All experiments here are outside the release recipe and no hosted access or distribution is approved.

## Input and integrity checks

The separate Debian package index matched the SHA-256 in the signature-checked trixie InRelease. The 67 selected Debian archives matched the package hashes. Rechecked all 41 Alpine inputs against the earlier verified capture. Private disk generation compared the complete byte image, including the reserved clock and entropy placeholder, before injecting per-boot data. These are assembly and input checks. They do not establish the source correspondence of an alternate distribution.

The four rejection trials in order damaged the Wasm, the new BBL, the small kernel and a requested disk block on the loopback server after constructing the expected digest map. All four failed with the corresponding digest error before a shell reply. These cases are separate from the successful recovery of damaged *cached* bytes using a good origin. An initial test-server syntax error occurred before launch and was fixed before running these trials.

The public research record contains only original notes and [numeric RV64 measurements](measurements.csv) plus the [four v64 cache trials](rc4.csv). There are no guest images, code imports or release recipe changes. The private replay requires the original course fixtures, verified package caches, source and pinned release inputs. Licensing questions for replacement firmware, compiler runtimes, upstream packages, source delivery and notices stay open. A future candidate needs a fresh independent review against its actual bytes and the separate publication decision.

## Verification record, 17 December 2026

Local checks on the research branch passed. No remote workflow, independent candidate approval or publication was requested for these notes. All release inputs remain unchanged from the branch base.

- Source path, credential and binary screening, whitespace checks, Fast release tests, distribution tests, distribution CI tests, rc.3 tests, release and rc.3 preflight, Fast assembly, cache and pack tests, C development Python and Node tests, and the starter browser exercise passed. The two Node groups reported 8 and 6 passes with zero skips.
- The full offline historical review ran against the pinned fixture inputs. A first attempt lacked scratch space to copy the preview. The repeat after removing the disposable kernel build tree passed all 25 review cases with no skips. No fixture size, expected digest or test was relaxed.
- The existing private rc.4 inventories, linked source records and browser checks passed including the base and C development guests, course access, compilation, libraries, recovery and modified libc in both profiles. The disposable replacement site omits the five acceleration packs. Its C development run reported five HTTP 404 responses and still passed using demand reads. The unmodified candidate did not report those errors. The minimal starter also had an unrelated missing favicon.
- The full rc.4 release was read back and exercised. It was not rebuilt as part of this research. The reproducibility evidence above covers the individual experimental builds. The upstream archives and previous private study are required to reconstruct them. The experimental system is not cleared for redistribution.
