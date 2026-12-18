# Browser Linux rc.3 and JSLinux on a first C exercise

Private measurements on 16 December 2026. No deployment or release.
See the [separate Pages decision](licensing/rc3-pages.md). These measurements
compare two learner experiences. They cannot isolate CPU emulator speed
or predict the latency of a future Pages deployment.

The [follow-up comparison](../platform/experiments/linux-compare/README.md)
adds two v64 guest variants, RAM and shell probes, renderer and transfer
measurements and a [self-hosting review](../platform/experiments/linux-compare/SELF-HOST.md).
Keep these two rounds separate.

## Scope

- **JSLinux** used the [live Alpine x86-64 terminal](https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256)
  at 256 MiB with GCC 15.2.0. The kernel and filesystem came over the
  network. We observed the terminal text from the page, without
  intercepting requests.
- **v64** used the private Debian C development profile at 768 MiB,
  one virtual CPU and GCC 12.2.0. We served the [refreshed assembly](../platform/distribution/rc3/RESULTS.md)
  on loopback HTTP. We verified the inventory hash
  `6c8255b28262e4a28185d858228c436333e92273642d0e60b6aeb0cb695f9c89`
  and every site entry before starting the server. The provided loader
  verified assets and disk chunks on demand. We used the stock settings
  and no experimental prefetch or snapshots. We called bootProfile for
  c-dev and observed the serial console. There was no course archive,
  learner UI or additional workspace installation.

## How to repeat

Use separate fresh Chromium processes for the program and version tests.
We used Chromium 160.0.8195.19 on one shared Linux host. Browser storage
and guest state start fresh. Host filesystem and upstream caches may
persist. The runs were sequential within each group, with no control
over host contention or live server conditions. Timings start at page
navigation and exclude launching Chromium and the private preflight.

1. Wait for the guest's first shell prompt. Measure from navigation to
   the prompt. On rc.3 change to /tmp for a writable workspace. On
   JSLinux use the home directory. Use the shell's echo builtin to
   create lab.c without starting a compiler.
2. Time the two commands below, including linking, execution and return
   to the prompt. Append `; echo EXIT=$?` to check success. Require a
   separate line containing Hello, C! followed by EXIT=0. Keep the source
   fixed and use a fresh output filename for the repeat.
3. In another new browser and guest run `cc --version` twice, verifying
   the expected compiler and exit status. Keep that probe off the
   first-program path. Run both tests three times per platform.

```c
#include <stdio.h>
int main(void){puts("Hello, C!");}
```

```sh
cc lab.c -o a1 && ./a1
cc lab.c -o a2 && ./a2
```

JSLinux command timing starts at Enter and ends on the terminal update.
For rc.3 it starts when sending the command line over the serial port
and ends on the return of the prompt, polling every 5 ms. Timing
differences at the scale of a few milliseconds are inconclusive.
**Shell plus build** is the sum within each run, excluding source entry,
workspace commands and automation pauses. It estimates the wait once
a lab supplies the source. Actual page-to-output time also includes setup and input.

## Results in seconds

Each numbered row pairs the program trial with a separate version trial
by index. Lower is faster. The summary uses the median of each column,
including the per-run sums. All six builds and their repeats printed
`Hello, C!` and returned zero.

| Guest | Trial | Shell | First build and run | Repeat | Shell plus build | First version | Repeat version |
|---|---|---:|---:|---:|---:|---:|---:|
| JSLinux Alpine 3.23.0 | 1 | 15.611 | 13.024 | 5.323 | 28.634 | 1.392 | 0.162 |
| JSLinux Alpine 3.23.0 | 2 | 12.762 | 11.910 | 4.946 | 24.672 | 2.207 | 0.155 |
| JSLinux Alpine 3.23.0 | 3 | 13.544 | 13.649 | 5.037 | 27.193 | 1.816 | 0.179 |
| **JSLinux Alpine 3.23.0** | Median | 13.544 | 13.024 | 5.037 | 27.193 | 1.816 | 0.162 |
| v64 Debian rc.3 | 1 | 33.684 | 9.167 | 3.353 | 42.851 | 0.592 | 0.230 |
| v64 Debian rc.3 | 2 | 35.991 | 9.527 | 2.796 | 45.517 | 0.494 | 0.224 |
| v64 Debian rc.3 | 3 | 34.471 | 9.347 | 2.993 | 43.818 | 0.492 | 0.244 |
| **v64 Debian rc.3** | Median | 34.471 | 9.347 | 2.993 | 43.818 | 0.494 | 0.230 |

The median shell arrived about 21 seconds later on rc.3. Its first
compile, link and run took about 3.7 seconds less. In these conditions
the shell accounted for roughly four fifths of the calculated wait on
rc.3. Once the guest was running, the C loop was faster in all three
rc.3 trials. Repeating a version query does not exercise the compiler
frontend or linker. Use real program runs for learner-facing decisions.

For the next test, prioritise rc.3 startup. Repeat with a realistic
network path and a course workspace, then report time from the learner's
start action to the first correct program output. Do not infer an emulator
ranking from this small sample with different guest RAM, toolchains and
hosting. Earlier experiments with read-ahead used other configurations.
