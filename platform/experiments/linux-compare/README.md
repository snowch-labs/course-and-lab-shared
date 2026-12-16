# Should we switch the C lab to JSLinux?

**Keep v64 and investigate Debian startup first.** The public JSLinux
terminal started fastest. Debian rc.3 compiled and ran the first program
faster once the shell was ready. The [self-hosting review](SELF-HOST.md)
found neither a released browser x86-64 build path nor terms clearing a
mirror of the deployed engine and guest. This is a reason to hold a switch,
with no conclusion about the publisher's own compliance.

Private investigation on 16 December 2026. Branch
`perf/linux-emulator-comparison` from 4725755, including the security
refresh in b105df2. No release, deployment or course changes.

[Reproduction](REPRODUCE.md) · [Method and exclusions](METHOD.md) ·
[Individual trials](results.csv) · [Package evidence](alpine/README.md)

## Results

Seconds, median of three fresh browsers per row. First and repeat include
compile, link, execution and return to the prompt. Paired adds shell and
first within each run. Elapsed measures navigation through the first
successful program, including setup, source entry and automation pauses.
The public terminal required slower input. Both numbers matter.

| Guest | MiB | Shell | First | Repeat | Paired | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v64 Debian rc.3 | 768 | 35.33 | 9.32 | 3.00 | 44.66 | 45.04 |
| v64 Alpine ash | 768 | 26.99 | 11.69 | 3.48 | 38.69 | 39.41 |
| v64 trimmed Bash | 768 | 26.32 | 10.54 | 3.08 | 37.16 | 37.77 |
| Public JSLinux | 256 | 14.27 | 15.79 | 5.27 | 30.11 | 33.83 |

Shell and paired ranges in seconds. Network columns show median cumulative
MB and completed responses. Peak is median sampled renderer RSS in MiB.

| Guest | Shell range | Paired range | At shell | At first program | Peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| v64 Debian rc.3 | 35.26–38.72 | 44.24–48.46 | 26.53 / 53 | 53.02 / 154 | 1036 |
| v64 Alpine ash | 25.88–28.02 | 36.84–39.89 | 17.39 / 18 | 49.66 / 141 | 997 |
| v64 trimmed Bash | 25.44–29.21 | 35.44–39.75 | 17.83 / 20 | 49.57 / 141 | 1001 |
| Public JSLinux | 14.15–14.32 | 28.91–30.64 | 8.88 / 24 | 44.12 / 46 | 910 |

The public shell arrived 21.07 seconds sooner than Debian's on median.
The paired first program advantage was smaller at 14.54 seconds. A
repeat build and run took 2.27 seconds less on Debian. These are small
samples, with the live service on the network and the v64 assets on
loopback. A course installation would add more work.

Both experimental guests use Alpine musl. A smaller root filesystem alone
offers little evidence of a speed benefit. Removing BusyBox and selected
development files cut the compressed disk from 107,380,736 to 53,833,728
bytes. Only 83,509 fewer bytes transferred by first output. The full
selection actually received 441,189 fewer bytes by the shell. The two
timing ranges overlap. On-demand loading already avoids most unused files.

## Controls

One fresh run per configuration, in seconds. These test sensitivity and
carry less weight than the three-run comparisons above.

| Guest | MiB | Shell | First | Repeat | Paired | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v64 Debian rc.3 | 256 | 34.66 | 9.63 | 3.11 | 44.29 | 44.72 |
| v64 Alpine ash | 256 | 24.94 | 10.20 | 2.89 | 35.14 | 35.66 |
| v64 trimmed Bash | 256 | 25.51 | 10.12 | 3.11 | 35.63 | 36.21 |
| v64 Alpine Bash | 768 | 27.21 | 9.79 | 2.88 | 37.01 | 37.64 |

All 16 retained runs passed both program executions, diagnostics and compiler
identity checks. At 256 MiB Debian came within a second of its 768 MiB
median on both shell and paired time.

Matching the live guest's 256 MiB still left more than ten seconds
between the Alpine ash shell and the median public prompt. On the same
full disk the Bash prompt fell inside the ash range. We have no evidence
that dropping Bash would recover the difference. Check larger builds,
linking and multi-process workloads before lowering course RAM.

## What to test next

1. **Keep the Debian toolchain and Bash.** The trimmed Bash guest saved
   9.01 seconds to the prompt and 7.50 seconds to the first program on
   paired medians versus rc.3. That measures a combination of a simpler
   boot, different disks, services, libc and compiler. It does not show
   how much any one change contributes.
2. **Isolate startup costs on Debian.** Trace the kernel, first disk,
   second disk, overlay mount, supervisor, course agent and Bash prompt
   on the same image. Compare stock startup with a disposable probe that
   defers nonessential work. Preserve the time to a working course import,
   first build and restart in the comparison. Repeat on a constrained
   network and with a real workspace before changing a profile.
3. **Use the public site as a reference.** A fast prompt and a fast edit,
   compile and run loop are different outcomes. The local machines and
   public service differ too much to rank their CPU engines. Revisit
   self-hosting only with matching x86-64 rights and build evidence and
   a separately cleared guest. Any platform switch also needs a change
   to the shared v64 rule.

The experimental images omit services and development files. The review
does not establish course compatibility, complete source or redistribution
rights. The [licensing hold](../../../docs/licensing/due-diligence.md)
remains in force.
