# Measurement boundaries

## Common exercise

We launched a fresh Chromium process and a new context per trial on Linux
with four CPU equivalents shared on this host. We left the OS file cache
and upstream caches alone. Each trial started with an empty browser cache,
fresh guest memory and no prior filesystem changes, and no prior compiler invocation.
No snapshots, artificial throttling, request interception or speculative
read-ahead were added. The local loader verifies assets as the guest boots.
The local static servers and their operator-side inventory checks precede
navigation. The browser checks remain inside the measurements.

[Commands and assertions](trial.cjs) use the same two shell builtins to
write the following file into a writable directory. Local guests used
/tmp. The public console used its home directory.

```c
#include <stdio.h>
int main(void){puts("Hello, C!");}
```

Run `cc lab.c -o a1 && ./a1` and repeat with a fresh output name a2.
Both must print Hello, C! on its own line and exit zero. Compile malformed
source with `cc -fsyntax-only` and require an error and exit one.
Check `cc --version` only afterwards. This last probe is warm.
See the [earlier separate cold version probes](../../../docs/linux-rc3-jslinux.md).

- **Shell** starts at navigation and ends on the observed prompt. This
  excludes browser process launch. No course content or workspace install.
- **First and repeat** include compile, link, execution, exit status and
  the prompt. Local time starts when sending serial input and polls every
  5 ms. The demo starts at Enter and stops at the terminal update.
- **Paired** adds shell and first command within each run. It estimates
  wait with a supplied file. **Elapsed** includes the full observed time
  from navigation through first output and prompt, including directory
  setup, source entry, echo checks and automation delays. The public UI
  needs slower keystrokes and pauses, so retain both measures.
- **Network** counts finished page responses and sums Chromium's encoded
  lengths at each milestone. This includes non-disk traffic and can miss
  bytes still in flight or outside the page session. It is neither an
  exact wire measurement nor a full image size.
- **Memory** sums renderer RSS sampled every 300 ms through diagnostics
  and version checks. Shared pages may count twice, brief peaks may be
  missed and browser services outside renderers are excluded. Guest RAM
  is a configuration parameter, distinct from this host measurement.

## Scope and exclusions

The production Debian C guest uses a layered filesystem, guest services,
Bash and GCC 12.2.0. Experimental v64 guests use the same virtual CPU,
firmware, emulator, kernel, 14 modules, loader verification and chunk size,
but a [one-disk init](init/README.md), no course agent, a different libc
and GCC 15.2.0. They lack full course functionality. Only the local guest
comparison holds machine and HTTP environment constant. The local Bash
probe changes the interactive shell on the full Alpine disk. The trimmed
disk also changes /bin/sh and omits other tools.

The [public demo](https://bellard.org/jslinux/vm.html?cpu=x86_64&url=alpine-x86_64.cfg&mem=256)
runs over its ordinary network path with the original URL settings. Its
kernel, startup, guest contents, console, storage protocol and emulator
are not controlled. The terminal reported Alpine 3.23.0, despite 3.23.2
on the listing. Neither engine was tested against the exact same disk.
This cannot identify an emulator-only speed difference.

All timings use the browser's runtime verification for local images.
The earliest custom disk runs a2 and m1 predated the automatic whole-disk
gate. We subsequently rechecked their retained inputs against all pins.
The [current runner](run.py) validates the full local inventory before
serving. The live site is an external observation with no equivalent pin.

Four pilot records stay outside the serial comparison. Times in seconds
are unpooled, even where the program succeeded.

| ID | Guest | Shell | First | Repeat | Reason |
| --- | --- | ---: | ---: | ---: | --- |
| a1 | Alpine | — | — | — | Stopped after an unrecognised ash cursor query following the prompt. The harness now handles that sequence. |
| js1 | Public | 16.952 | 17.260 | 5.174 | Program passed. The later OS identity assertion failed to parse. |
| j2 | Public | 14.673 | 14.017 | 4.989 | Passed, but its last checks overlapped the start of j3. |
| j3 | Public | 13.681 | 14.684 | 5.709 | Passed, excluded for the same overlap. |

See the [reproduction sequence](REPRODUCE.md) for the retained run order.
This small exploratory sample gives direction. It cannot bound a classroom
network, shared-host contention or performance with a course attached.
