# Interactive Debian console

The previous base guest at e1eddbe accepted Backspace, displayed the
working directory and recovered from Ctrl+C. Left Arrow, Up Arrow and Tab
failed the editing probes. The Bash candidate passed all six in a separate
base boot. After interrupting sleep the prompt returned in 21 ms on dash
and 26 ms on Bash. These are single functional checks, outside the timed
comparison. The probes use serial bytes and do not test keyboard focus,
screen readers or browser terminal widgets.

The compressed base image grew from 19,099,648 to 19,607,552 bytes
(+496 KiB). The boot image and optional C disk are unchanged. Bash adds
a GPLv3+ executable including Readline. See the [input review](../README.md).
The private source supplement is only for the changed inputs.

## C development comparison

[Raw runs](measurements.json) and [method](README.md). All 20 fresh
guests completed in Chromium 156.0.8078.79 on Linux with four shared
CPUs. Each round ran both variants concurrently. Values are medians
with [minimum, maximum] over five rounds per cache condition. The last
column summarises within-round differences, which can differ from
subtracting the medians. These are comparative timings under contention,
not estimates of a single learner's latency.

### Cold

| Measurement | dash | Bash | Paired Bash minus dash |
|---|---:|---:|---:|
| VM returned (s) | 0.52 [0.43, 0.80] | 0.50 [0.42, 0.78] | -0.02 [-0.04, 0.01] |
| First serial byte (s) | 13.89 [13.78, 15.94] | 14.11 [13.35, 15.60] | -0.29 [-0.60, 0.36] |
| Prompt (s) | 61.80 [61.45, 69.01] | 64.02 [63.06, 70.81] | 1.83 [1.25, 2.26] |
| Root confirmed (s) | 61.85 [61.51, 69.09] | 64.27 [63.36, 71.11] | 2.03 [1.51, 2.46] |
| Agent (s) | 62.39 [61.80, 69.52] | 63.45 [62.40, 69.81] | 0.89 [0.01, 1.19] |
| First program (s) | 75.41 [75.12, 86.32] | 78.05 [77.00, 89.05] | 2.73 [1.88, 3.10] |
| Repeat (s) | 4.86 [4.21, 5.31] | 5.41 [4.60, 6.10] | 0.57 [0.10, 1.01] |
| Renderer RSS (MiB) | 760.93 [739.94, 777.23] | 762.32 [748.77, 785.63] | 9.12 [-14.92, 36.13] |
| Prompt transfer (MB) | 25.73 [25.73, 25.73] | 26.51 [26.51, 26.51] | 0.77 [0.77, 0.77] |
| First transfer (MB) | 51.45 [51.45, 51.45] | 52.22 [52.22, 52.22] | 0.77 [0.77, 0.77] |

### Warm

| Measurement | dash | Bash | Paired Bash minus dash |
|---|---:|---:|---:|
| VM returned (s) | 0.42 [0.31, 0.61] | 0.31 [0.28, 0.53] | -0.09 [-0.34, 0.21] |
| First serial byte (s) | 14.77 [13.35, 15.88] | 13.99 [13.50, 15.37] | -0.29 [-0.77, 0.45] |
| Prompt (s) | 64.17 [60.76, 65.46] | 64.33 [62.96, 65.96] | 0.38 [-0.32, 2.19] |
| Root confirmed (s) | 64.21 [60.82, 65.53] | 64.73 [63.27, 66.24] | 0.71 [-0.06, 2.45] |
| Agent (s) | 64.72 [61.41, 65.94] | 63.71 [62.23, 65.19] | -0.97 [-1.32, 0.82] |
| First program (s) | 77.88 [74.06, 79.44] | 79.16 [76.85, 81.50] | 1.88 [0.96, 2.79] |
| Repeat (s) | 5.36 [4.62, 6.22] | 4.21 [4.13, 6.06] | -0.50 [-1.24, -0.16] |
| Renderer RSS (MiB) | 773.89 [746.74, 788.02] | 775.02 [743.76, 787.18] | 5.87 [-44.25, 40.43] |
| Prompt transfer (MB) | 8.26 [8.26, 8.26] | 8.26 [8.26, 8.26] | 0.00 [0.00, 0.00] |
| First transfer (MB) | 8.26 [8.26, 8.26] | 8.26 [8.26, 8.26] | 0.00 [0.00, 0.00] |

The Bash prompt took 1.25 to 2.26 seconds longer in every cold pair.
The first program also took longer in every cold and warm pair.
Repeat compilation changed direction between cache conditions. The
two processes compete for CPU and the slower guest sometimes finishes
alone. Avoid attributing small memory or repeat timing changes to Bash.

The candidate read 42 disk chunks through the prompt and 140 through
the first program, up from 39 and 137. Cold transfer rose by 771,084
bytes. In each server log linux.bin appeared ten times and all other
runtime paths at most five times. The warm transfer matches the kernel
plus 300 bytes of Resource Timing overhead. Caching substantially reduced
traffic but left most of the wait for a fresh guest intact.

Prefer Bash for learner consoles where command recall and correcting
a long command matter. Retain dash for scripts. Keep startup optimisation
separate and retest with an individual guest on the target devices.

## Verification

Two clean builds on the same host shared authenticated inputs. The
supervisor (29,808 bytes), boot archive, base disk, complete staged site,
package manifest and private supplementary source tar compared byte for
byte. The measured site matched the rebuilt site. See [disk and loader
pins](../outputs.sha256) and [supervisor pins](../supervisor.sha256).
The source tar has 99 inputs plus checksums, 24,709,120 bytes, SHA-256
`5421607fedd155bc1a1563565181318f8d61561507ba5e9b4718f635a8e0bab7`.
Five rejection tests passed, including incomplete Bash and Readline
materials, altered copyright text and disk corruption. These checks
establish local assembly reproducibility with pinned Debian binaries.
They do not rebuild upstream packages from source.

Both profiles passed Chromium checks for serial editing, Ctrl+C, agent
timeout and recovery, console and agent restart, isolation and rejection
of a deliberately incorrect chunk digest. The base exercise issued 47
base requests and zero C requests. The longer C exercise issued 50 base
and 281 C requests. It passed the original 9p fixture, Python, pkg-config
1.8.1, static and shared library clients, C11 pthread flags, Hello C and
compiler error checks. The fixture links a local archive into a client,
not a fully static libc executable.

Still open are full course runs, mobile and accessible terminal testing,
shutdown, other guest profiles and the [distribution review](../README.md).
The C guest lacks perf. Any lab requiring hardware performance counters
needs a separately validated environment. Do not publish this experiment.
